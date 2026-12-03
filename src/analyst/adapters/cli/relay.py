"""CLI: the MTProto relay loop — userbot polls → tombstones + delta
JSON lines (026, ORACLE O28 part 3).

``analyst relay [--charts] [--polls N] [--media-dir PATH]
[--backfill N] [--raw-log PATH]`` composes the two landed O28 halves: 024's typed
intake seam (:class:`MtprotoLiveSource`) over 025's Telethon wire
transport (:class:`TelethonMtprotoTransport`), resolved from this
module's namespace at call time so tests inject fakes. The loop is
the 013 ``run_live`` mirror — the same composition, the same stdout
discipline (ONLY tombstone + delta lines, each flushed as it
happens; ALL diagnostics on stderr) — with the relay's own
differences, recorded here:

- ``connect()`` fail-fast: a connect failure is ONE stderr line
  (names, no secrets) — exit 3 when the transport reason is the 025
  ``"login required"`` (028: an unauthorized session must STOP the
  service, never retry against Telegram — exit 3 is the systemd
  unit's stop signal, its ``RestartPreventExitStatus=3``), exit 2
  for every other transport error — no retry loop around connect;
  relaunch is the launcher's business (the runbook). NO
  ``code_callback`` is passed: an unattended relay requires an
  already-authorized session; the one-time login is the owner-gated
  runbook step.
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
- ``--raw-log PATH`` (027; default ``None`` — the 026 behavior is
  unchanged when the flag is absent): the raw log, every message of
  the watched channel logged RAW, as it came — the point of the
  production service (the owner's rule: events are derived and
  recomputable, the raw log is the truth). One JSON line per
  OBSERVED message — new, edited, backfilled, a re-observed backfill
  after a restart included (an observation is an observation) —
  appended and flushed per line, fields verbatim from the
  :class:`SourceObservation`: ``message_id``, ``date`` (the
  observation's own time, ISO-8601), ``text``, ``from`` (as
  resolved), ``edited``, ``media`` (the absolute path the photo was
  saved to, ``""`` when none), ``source_page``. Deletions log one
  ``{"message_id", "deleted": true, "date"}`` line per deleted id —
  wire order, NO dedup, the tombstone contract; the date is the
  observation MOMENT (MTProto delete events carry no wire
  timestamp), one stamp per poll batch. Within a batch the raw
  lines mirror the stdout discipline (deletions first, then
  observations) — the source already flattened the wire
  interleaving, and the record is written BEFORE any derived
  emission. The raw log is a FILE, never stdout; a write failure
  propagates (the relay dies visibly rather than silently dropping
  observations — the launcher restarts it).
- ``--raw-log`` + restart idempotency (027): at startup the set of
  already-logged message ids is loaded from the raw log — the raw
  log IS the seen-store. Backfill still feeds EVERY backfilled
  observation into the session buffer (the engine's context must be
  rebuilt: deltas of LATER messages depend on it), but a
  NEW-message observation whose id is already logged emits NO delta
  line — a restart duplicates no output. Edits are never skipped
  (an edit is a new wire event); deletions never skipped. Live
  polls are unchanged: Telethon's session update-state already
  prevents redelivery after a restart.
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
configuration errors (the gate, connect, backfill); 3 unauthorized
session (028) — connect failed with the ``"login required"``
reason: the service stops itself (the unit's
``RestartPreventExitStatus=3``, no 10 s restart loop against
Telegram on a dead session), the owner re-authorizes, nothing else
may act.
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
from typing import Any, Protocol, TextIO, cast

from pydantic import ValidationError

from analyst.adapters.cli.live import CachingChartReader
from analyst.adapters.output.serialize import JsonValue, serialize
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
from analyst.domain.channel.observation import SourceObservation

_MIN_BACKOFF_SECONDS = 1
_MAX_BACKOFF_SECONDS = 60

# The 025 connect fail-fast reason for an unauthorized session. 028
# classifies it at this CLI boundary — the seam's contract stays: the
# transport raises ONE MtprotoTransportError naming the operation and
# a short reason; the relay decides what it means.
_LOGIN_REQUIRED_REASON = "login required"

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


class _RawLogWriter:
    """The raw observation journal (027): append-only, flush per line.

    One JSON line per OBSERVED message — new, edited or backfilled,
    a re-observed backfill after a restart included — fields verbatim
    from the :class:`SourceObservation` (text as the observation
    holds it, ``from`` as resolved, ``media`` the absolute path the
    photo was saved to or ``""``), and one line per deleted id (wire
    order, no dedup — the tombstone contract; the date is the
    observation moment, MTProto delete events carry no wire
    timestamp). The raw log is the truth the derived events are
    recomputable from, so every line is flushed the moment it is
    written and a write failure propagates — a relay that cannot
    record its observations dies visibly, never runs silent.

    The handle is opened for APPEND at construction (the parent dir
    is created on demand, the media-dir pattern; an unwritable path
    raises :class:`OSError` for the caller's fail-fast). A restart
    appends after the existing lines — the file itself is the
    seen-store (027 gap 2), never rewritten.
    """

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._handle: TextIO = path.open("a", encoding="utf-8")

    def write_observation(self, observation: SourceObservation) -> None:
        """One line for one observed message, the observation's own
        fields verbatim."""
        record: dict[str, JsonValue] = {
            "message_id": observation.message_id,
            "date": (
                observation.time.isoformat()
                if observation.time is not None
                else None
            ),
            "text": observation.text,
            "from": observation.from_name,
            "edited": observation.edited,
            "media": observation.photo_paths[0] if observation.photo_paths else "",
            "source_page": observation.source_page,
        }
        self._handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._handle.flush()

    def write_deletion(self, message_id: int, date: datetime) -> None:
        """One line for one deleted id (the tombstone contract)."""
        record: dict[str, JsonValue] = {
            "message_id": message_id,
            "deleted": True,
            "date": date.isoformat(),
        }
        self._handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._handle.flush()

    def close(self) -> None:
        """Close the handle (every line was already flushed)."""
        self._handle.close()


def _load_seen_ids(path: Path) -> set[int]:
    """The restart seen-store: every message id the raw log already
    holds (message lines and deletion lines alike — a deletion is an
    observation too).

    Unparsable lines are skipped: a torn last line (a crash between
    write and flush) loses only its id's suppression — the worst case
    is one re-emitted delta after a restart, never a lost observation.
    """
    if not path.exists():
        return set()
    seen: set[int] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            parsed: Any = json.loads(line)
        except ValueError:
            continue
        record = cast(dict[str, Any], parsed) if isinstance(parsed, dict) else None
        if record is None:
            continue
        message_id = record.get("message_id")
        if isinstance(message_id, int):
            seen.add(message_id)
    return seen


def run_relay(
    charts: bool = False,
    polls: int | None = None,
    media_dir: Path | None = None,
    backfill: int = 0,
    raw_log: Path | None = None,
    *,
    transport_factory: Callable[[int, str, str, int], RelayTransport] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Run the relay loop; returns the process exit code.

    ``polls`` caps SUCCESSFUL poll calls (``None`` loops forever);
    ``backfill`` applies the N most recent channel messages before
    the loop (0 = none, the Bot-API-live behavior). ``raw_log``
    (027; ``None`` = the 026 behavior) appends one raw JSON line per
    observed message and per deleted id to that path — and, when the
    file already holds lines, suppresses backfill delta emission for
    the already-logged ids (restart idempotency; the raw log is the
    seen-store).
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

    # The raw log (027) is the service's truth: it must be writable
    # BEFORE the wire opens (fail-fast, the connect pattern — one
    # stderr line, exit 2, the error CLASS only: an OSError message
    # can echo the path's errno text). The ids it already holds are
    # the seen-store for restart idempotency.
    raw_writer: _RawLogWriter | None = None
    seen_ids: set[int] = set()
    if raw_log is not None:
        try:
            raw_writer = _RawLogWriter(raw_log)
        except OSError as error:
            print(
                "analyst relay: cannot open raw log"
                f" {raw_log}: {type(error).__name__}",
                file=sys.stderr,
            )
            return 2
        seen_ids = _load_seen_ids(raw_log)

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
            if error.reason == _LOGIN_REQUIRED_REASON:
                # 028: a lost/revoked session must STOP the service —
                # exit 3 is the unit's RestartPreventExitStatus stop
                # signal; a 10 s restart loop against Telegram on a
                # dead session is exactly what it exists to prevent.
                # Re-authorization is the owner's step, never a retry.
                return 3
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
            if raw_writer is not None:
                # Backfilled messages are observations too (027): the
                # raw lines are written first, verbatim — the derived
                # deltas follow.
                for observation in observations:
                    raw_writer.write_observation(observation)
            # The initial burst: every backfilled message is new to
            # the session, so the deltas emit ascending (the
            # session's emission order). NO tombstones here. The
            # restart exception (027): an observation whose id the
            # raw log already holds still feeds the buffer (the
            # engine's context is rebuilt — deltas of LATER messages
            # depend on it) but its delta line is NOT emitted — a
            # restart duplicates no output. Edits are never
            # suppressed (an edit is a new wire event).
            suppressed_ids = {
                observation.message_id
                for observation in observations
                if not observation.edited
                and observation.message_id in seen_ids
            } - {
                observation.message_id
                for observation in observations
                if observation.edited
            }
            for result in session.apply(observations):
                if result.message_id in suppressed_ids:
                    continue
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
            if raw_writer is not None:
                # The observation is recorded BEFORE any derived
                # emission (the raw log is the truth, 027):
                # deletions first, then observations — mirroring the
                # tombstone-first stdout discipline (the source
                # already flattened the wire interleaving).
                if deletions:
                    deletion_stamp = datetime.now(timezone.utc)
                    for message_id in deletions:
                        raw_writer.write_deletion(message_id, deletion_stamp)
                for observation in observations:
                    raw_writer.write_observation(observation)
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
        # transport — idempotent by the 025 contract — then the raw
        # log's handle (every line was already flushed), BEFORE
        # restoring whatever disposition each signal had before the
        # session.
        transport.close()
        if raw_writer is not None:
            raw_writer.close()
        for signum, previous in previous_handlers.items():
            try:
                signal.signal(signum, previous)
            except (OSError, ValueError):
                pass
    return 0
