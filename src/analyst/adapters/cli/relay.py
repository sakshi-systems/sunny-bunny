"""CLI: the MTProto relay loop — userbot polls → tombstones + delta
JSON lines (026, ORACLE O28 part 3).

``analyst relay [--charts] [--polls N] [--media-dir PATH]
[--backfill N]`` composes the two landed O28 halves: 024's typed
intake seam (:class:`MtprotoLiveSource`) over 025's Telethon wire
transport (:class:`TelethonMtprotoTransport`), resolved from this
module's namespace at call time so tests inject fakes. The loop is
the 013 ``run_live`` mirror — the same composition, the same stdout
discipline (ONLY tombstone + delta lines, each flushed as it
happens; ALL diagnostics on stderr) — with the relay's own
differences, recorded here:

- ``connect()`` fail-fast: a transport error (including the 025
  ``"login required"`` reason) is one stderr line and exit 2 — no
  retry loop around connect; relaunch is the launcher's business
  (the runbook). NO ``code_callback`` is passed: an unattended relay
  requires an already-authorized session; the one-time login is the
  owner-gated runbook step.
- ``--backfill N`` (default 0 — the Bot-API-live behavior) applies
  the N most recent channel messages BEFORE the poll loop, through
  the transport's ``backfill`` (the 026 :class:`MtprotoBackfill`
  protocol — presence-checked with ``isinstance``; an unsupported
  transport or a fetch failure is exit 2: the relay's VALUE is full
  channel context, a context-less silent start is worse than a
  visible death). The snapshot is ascending and every backfilled
  message is new to the session, so the initial burst emits as
  deltas. NO tombstones during backfill: a history snapshot cannot
  observe deletes — pre-session deletions are invisible even on
  MTProto; honest, recorded here. A photo-download failure during
  the snapshot does NOT abort it: the message maps photo-less and
  its id is logged to stderr (ids only, never a path error text) —
  the chart machinery flags photo-less readings honestly
  downstream.
- TOMBSTONES FIRST: each successful poll prints one
  ``{"message_id": N, "deleted": true}`` line per deleted id (wire
  order, verbatim, NO dedup — including ids never buffered: the
  source's deletion list is the wire fact), THEN the batch's delta
  lines in the exact ``analyst events`` serialize shape. Tombstones
  carry no semantics beyond the wire fact (O28's owed ruling:
  surface, never interpret) and are live-ONLY — the export path
  never emits them.

Transport errors NEVER exit the poll loop: the 013 backoff — 1 s
doubling per consecutive failure, cap 60 s, reset on success (an
empty batch still counts as a successful poll). Exit codes: 0
normal end — ``--polls N`` stops after N SUCCESSFUL polls,
SIGINT/SIGTERM stop cleanly (a poll in flight may finish); 2
configuration errors (the gate, connect, backfill).
``transport.close()`` (idempotent by the 025 contract) runs in
``finally`` on every exit path, BEFORE the previous signal
dispositions are restored.

The config gate names ANALYST_* env NAMES only (the live.py probe
pattern: a disarmed re-read, never a rendered pydantic error — a
model-validator error echoes the whole parsed input dict INCLUDING
the credential values; only NAMES are ever printed). This module
contains ZERO telethon references beyond the 025 class import:
importing ``telethon_transport`` never imports telethon (025's
lazy-import seam).

``--charts`` wires the real OCR chart reader (010) behind 013's
``CachingChartReader``, imported from ``cli.live`` (013 pins the
wrapper's stat-tuple cache key, the photo-overwrite semantics and
its module placement — reuse, never re-implement); without
``--charts`` the OCR stack never loads (import at call time, the
events.py/live.py pattern). ``media_dir`` defaults to a fresh
``tempfile.mkdtemp`` directory; photos are transient session
inputs, never cleaned by us (013).
"""

from __future__ import annotations

import json
import os
import signal
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from types import FrameType
from typing import Any, Protocol

from pydantic import ValidationError

from analyst.adapters.cli.live import CachingChartReader
from analyst.adapters.output import serialize
from analyst.adapters.telegram.mtproto import (
    MtprotoBackfill,
    MtprotoLiveSource,
    MtprotoTransport,
    MtprotoTransportError,
)
from analyst.adapters.telegram.telethon_transport import TelethonMtprotoTransport
from analyst.app.live_session import LiveSession
from analyst.config.settings import AnalystSettings
from analyst.domain.channel.chart import ChartReader

_MIN_BACKOFF_SECONDS = 1
_MAX_BACKOFF_SECONDS = 60

# What ``signal.signal`` hands back (its typeshed union, spelled out:
# a callable, SIG_DFL/SIG_IGN, or None) — kept so the loop can restore
# each signal's previous disposition when it ends.
type _SignalHandler = (
    Callable[[int, FrameType | None], Any] | int | signal.Handlers | None
)


class RelayTransport(MtprotoTransport, Protocol):
    """The seam the relay drives: 024's :class:`MtprotoTransport`
    plus the connect/close lifecycle the Telethon transport (and
    every test fake) carries.

    The spec's ``MtprotoTransport`` factory annotation widened by
    exactly the two lifecycle methods the relay calls — the spelling
    that keeps the factory contract fully typed without a single
    pragma. ``backfill`` is NOT here on purpose: it stays a presence
    check (``isinstance`` of the runtime-checkable
    :class:`MtprotoBackfill` protocol), so transports without
    history support keep implementing this seam.
    """

    def connect(self) -> None:
        """Start the transport (fail-fast; no retry around it)."""
        ...

    def close(self) -> None:
        """Stop the transport; idempotent (the 025 contract)."""
        ...


def _missing_setting_names() -> list[str]:
    """The ANALYST_* env names ``relay`` requires, missing or unusable.

    The names come from a disarmed re-read (``source_mode`` pinned to
    ``export`` so the 024 validator stays quiet), never from a
    rendered pydantic error: a model-validator error's context echoes
    the whole parsed input dict — the credential VALUES included —
    when another field is the one missing (the 012 verification
    finding, the live.py probe pattern). Only NAMES are ever
    returned: an absent value is named, a value never appears. A
    non-int channel id / api_id names the affected vars the same way
    (which one is broken is not tellable without echoing pydantic's
    input context).
    """
    names: list[str] = []
    if os.environ.get("ANALYST_SOURCE_MODE") != "mtproto":
        names.append("ANALYST_SOURCE_MODE=mtproto")
    try:
        probe = AnalystSettings(source_mode="export")
        channel_id = probe.channel_id
        mtproto_api_id = probe.mtproto_api_id
        mtproto_api_hash = probe.mtproto_api_hash
        mtproto_session = probe.mtproto_session
    except ValidationError:
        channel_id = None
        mtproto_api_id = None
        mtproto_api_hash = None
        mtproto_session = None
    if channel_id is None:
        names.append("ANALYST_CHANNEL_ID")
    if mtproto_api_id is None:
        names.append("ANALYST_MTPROTO_API_ID")
    if mtproto_api_hash is None:
        names.append("ANALYST_MTPROTO_API_HASH")
    if mtproto_session is None:
        names.append("ANALYST_MTPROTO_SESSION")
    return names


def run_relay(
    charts: bool = False,
    polls: int | None = None,
    media_dir: Path | None = None,
    backfill: int = 0,
    *,
    transport_factory: Callable[[int, str, str, int], RelayTransport] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Run the relay loop; returns the process exit code.

    ``polls`` caps SUCCESSFUL poll calls (``None`` loops forever);
    ``backfill`` applies the N most recent channel messages before
    the loop (0 = none, the Bot-API-live behavior).
    ``transport_factory`` defaults to ``TelethonMtprotoTransport`` —
    resolved from the module namespace at call time, so tests inject
    fakes either here or by patching
    ``analyst.adapters.cli.relay.TelethonMtprotoTransport``.
    ``sleep`` defaults to ``time.sleep``; tests inject a recorder —
    the suite never really sleeps.
    """
    try:
        settings = AnalystSettings()
    except ValidationError:
        settings = None
    if settings is None or settings.source_mode != "mtproto":
        names = ", ".join(_missing_setting_names())
        print(f"analyst relay: missing required settings: {names}", file=sys.stderr)
        return 2
    # The 024 validator guarantees all four when source_mode is mtproto.
    assert settings.channel_id is not None
    assert settings.mtproto_api_id is not None
    assert settings.mtproto_api_hash is not None
    assert settings.mtproto_session is not None

    media_root = (
        media_dir
        if media_dir is not None
        else Path(tempfile.mkdtemp(prefix="analyst-relay-media-"))
    )
    factory = (
        transport_factory if transport_factory is not None else TelethonMtprotoTransport
    )
    transport = factory(
        settings.mtproto_api_id,
        settings.mtproto_api_hash,
        settings.mtproto_session,
        settings.channel_id,
    )
    source = MtprotoLiveSource(transport, settings.channel_id, media_root)
    chart_reader: ChartReader | None = None
    if charts:
        # Imported at call time: without --charts the OCR stack never
        # loads and the reader is never constructed (the events.py /
        # live.py pattern).
        from analyst.adapters.chart_ocr import RapidOcrChartReader

        chart_reader = CachingChartReader(RapidOcrChartReader())
    session = LiveSession(chart_reader)

    stop = False

    def _request_stop(signum: int, frame: FrameType | None) -> None:
        nonlocal stop
        stop = True

    previous_handlers: dict[int, _SignalHandler] = {}
    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            previous_handlers[signum] = signal.signal(signum, _request_stop)
        except (OSError, ValueError):
            # Not the main thread / unsupported platform: the default
            # disposition stands; the flag check still ends the loop.
            pass

    try:
        try:
            transport.connect()
        except MtprotoTransportError as error:
            print(f"analyst relay: connect failed: {error}", file=sys.stderr)
            return 2
        if backfill > 0:
            if not isinstance(transport, MtprotoBackfill):
                print(
                    "analyst relay: transport does not support backfill",
                    file=sys.stderr,
                )
                return 2
            try:
                events = transport.backfill(backfill)
            except MtprotoTransportError as error:
                print(f"analyst relay: backfill failed: {error}", file=sys.stderr)
                return 2
            observations, skipped_ids = source.backfill_observations(events)
            if skipped_ids:
                print(
                    "analyst relay: backfill skipped photo downloads for"
                    f" message ids: {skipped_ids}",
                    file=sys.stderr,
                )
            # The initial burst: every backfilled message is new to
            # the session, so the deltas emit ascending (the
            # session's emission order). NO tombstones here.
            for result in session.apply(observations):
                print(
                    json.dumps(serialize(result), ensure_ascii=False), flush=True
                )
        backoff = _MIN_BACKOFF_SECONDS
        polls_done = 0
        while not stop and (polls is None or polls_done < polls):
            try:
                observations, deletions = source.poll()
            except MtprotoTransportError as error:
                stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                print(f"{stamp} {error}", file=sys.stderr)
                sleep(backoff)
                backoff = min(backoff * 2, _MAX_BACKOFF_SECONDS)
                continue
            backoff = _MIN_BACKOFF_SECONDS
            polls_done += 1
            # Tombstones FIRST — wire order, verbatim, NO dedup,
            # never-buffered ids included (the source's deletion
            # list is the wire fact; what a delete MEANS is O28's
            # owed ruling — surface, never interpret).
            for message_id in deletions:
                print(
                    json.dumps(
                        {"message_id": message_id, "deleted": True},
                        ensure_ascii=False,
                    ),
                    flush=True,
                )
            for result in session.apply(observations, deletions):
                print(
                    json.dumps(serialize(result), ensure_ascii=False), flush=True
                )
    finally:
        # The relay's job is done (any exit path): close the
        # transport — idempotent by the 025 contract — BEFORE
        # restoring whatever disposition each signal had before the
        # session.
        transport.close()
        for signum, previous in previous_handlers.items():
            try:
                signal.signal(signum, previous)
            except (OSError, ValueError):
                pass
    return 0
