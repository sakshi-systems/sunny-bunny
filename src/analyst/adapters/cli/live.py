"""CLI: the live loop — Bot API polls → delta JSON lines (013 B2).

``analyst live [--charts] [--polls N] [--media-dir PATH]`` runs the
Phase-7 live composition: Bot API long polls → observations (012) →
:class:`~analyst.app.live_session.LiveSession` (buffer, recompute,
delta) → one JSON line per CHANGED result on stdout — the exact
``serialize`` shape of ``analyst events``, nothing added, nothing
reformatted. stdout carries ONLY those delta lines, each flushed as it
happens (a pipe sees every delta when it happens); diagnostics go to
stderr.

Live-boundary facts (recorded, not papered over):

- A fresh session sees only what Bot API still delivers — its ~24 h
  update window bounds the session's deal context; context before
  session start is invisible to a restarted session (recompute over
  the buffer, no persisted history).
- Deletes are unobservable: Bot API sends no delete events (012).
- Photos are transient session inputs under ``--media-dir`` (default:
  a fresh ``tempfile.mkdtemp`` directory); never cleaned by us, never
  persisted.
- Edits re-emit: an ``edited_channel_post`` replaces the buffer entry,
  and every CHANGED result re-emits — possibly of OTHER messages too
  (an edited take moves the base a later exit's percent divides by).

``--charts`` wires the real OCR chart reader (010) behind the caching
wrapper below: live photo paths are ABSOLUTE (the 012 source saves
them under the media dir), so the export-relative
``PathResolvingChartReader`` is NOT used here — the wrapper bounds OCR
to new/changed photos across the session's recomputes. Without
``--charts`` no reader is ever constructed and the OCR stack never
loads (import at call time, the ``events.py`` pattern).

No ``--limit`` (meaningless for a delta stream), no ``--poll-timeout``
(long polling returns as soon as an update arrives; the source's fixed
long-poll behavior from 012 stands). Transport errors NEVER exit the
loop: the loop backs off — 1 s doubling per consecutive failure, cap
60 s, reset on success (retry belongs here, the 012 rule that the
transport stays fail-fast). Exit codes: 0 normal end — ``--polls N``
stops after N SUCCESSFUL poll calls, SIGINT/SIGTERM stop cleanly (the
current poll may finish or be interrupted; stdout stays
line-consistent either way); 2 configuration errors.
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
from typing import Any

from pydantic import ValidationError

from analyst.adapters.output import serialize
from analyst.adapters.telegram.bot_api import (
    BotApiTransport,
    TelegramLiveSource,
    TelegramTransport,
    TelegramTransportError,
)
from analyst.app.live_session import LiveSession
from analyst.config.settings import AnalystSettings
from analyst.domain.channel.chart import ChartReader, ChartReading

_MIN_BACKOFF_SECONDS = 1
_MAX_BACKOFF_SECONDS = 60

# What ``signal.signal`` hands back (its typeshed union, spelled out:
# a callable, SIG_DFL/SIG_IGN, or None) — kept so the loop can restore
# each signal's previous disposition when it ends.
type _SignalHandler = (
    Callable[[int, FrameType | None], Any] | int | signal.Handlers | None
)


class CachingChartReader:
    """Session-scoped read cache over a ChartReader (013 B2).

    Placement — the CLI module, the ``PathResolvingChartReader``
    pattern: a composition-boundary concern (the session's photo
    lifetime is known here, and only here), the profile stays
    path-agnostic per the 009 seam, and the 010 reader is consumed
    as-is. Live photo paths are ABSOLUTE, so what this wrapper
    resolves is not the path but the FILE's identity.

    The cache key is ``(path, st_mtime_ns, st_size)`` — NOT the bare
    path: an edited post's re-downloaded photo OVERWRITES the same
    absolute path (the 012 source names files by channel and message
    id), and the stat tuple changes with the bytes. A bare-path key
    would serve the pre-edit reading — a stale price after the file
    changed; the stat key turns the overwrite into a cache MISS and
    the inner reader re-reads. A path that does not stat passes
    through uncached — the inner reader's graceful empty reading
    stands (the wrapper never raises and never invents a path). The
    cache lives exactly as long as this session: nothing persists.
    """

    def __init__(self, inner: ChartReader) -> None:
        self._inner = inner
        self._cache: dict[tuple[Path, int, int], ChartReading] = {}

    def read_chart(self, image_path: Path) -> ChartReading:
        try:
            stat = image_path.stat()
        except OSError:
            return self._inner.read_chart(image_path)
        key = (image_path, stat.st_mtime_ns, stat.st_size)
        cached = self._cache.get(key)
        if cached is None:
            cached = self._inner.read_chart(image_path)
            self._cache[key] = cached
        return cached


def _missing_setting_names() -> list[str]:
    """The ANALYST_* env names ``live`` requires, missing or unusable.

    The names come from a disarmed re-read (``source_mode`` pinned to
    ``export`` so the 012 validator stays quiet), never from a
    rendered pydantic error: a model-validator error's context echoes
    the whole parsed input dict — the token VALUE included — when
    another field is the one missing (the 012 verification finding,
    JOURNAL 23:40). Only NAMES are ever returned: the token's absence
    is named, its value never appears.
    """
    names: list[str] = []
    if os.environ.get("ANALYST_SOURCE_MODE") != "telegram":
        names.append("ANALYST_SOURCE_MODE=telegram")
    try:
        probe = AnalystSettings(source_mode="export")
        channel_id = probe.channel_id
        token = probe.telegram_bot_token
    except ValidationError:
        # A field value the types reject (e.g. a non-int channel id):
        # name both env vars — which one is broken is not tellable
        # without echoing pydantic's input context.
        channel_id = None
        token = None
    if channel_id is None:
        names.append("ANALYST_CHANNEL_ID")
    if token is None:
        names.append("ANALYST_TELEGRAM_BOT_TOKEN")
    return names


def run_live(
    charts: bool = False,
    polls: int | None = None,
    media_dir: Path | None = None,
    *,
    transport_factory: Callable[[str], TelegramTransport] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Run the live loop; returns the process exit code.

    ``polls`` caps SUCCESSFUL poll calls (``None`` loops forever).
    ``transport_factory`` defaults to ``BotApiTransport`` — resolved
    from the module namespace at call time, so tests inject fakes
    either here or by patching ``analyst.adapters.cli.live
    .BotApiTransport``. ``sleep`` defaults to ``time.sleep``; tests
    inject a recorder — the suite never really sleeps.
    """
    try:
        settings = AnalystSettings()
    except ValidationError:
        settings = None
    if settings is None or settings.source_mode != "telegram":
        names = ", ".join(_missing_setting_names())
        print(f"analyst live: missing required settings: {names}", file=sys.stderr)
        return 2
    # The 012 validator guarantees both when source_mode is telegram.
    assert settings.channel_id is not None
    assert settings.telegram_bot_token is not None

    media_root = (
        media_dir
        if media_dir is not None
        else Path(tempfile.mkdtemp(prefix="analyst-live-media-"))
    )
    factory = (
        transport_factory if transport_factory is not None else BotApiTransport
    )
    source = TelegramLiveSource(
        factory(settings.telegram_bot_token), settings.channel_id, media_root
    )
    chart_reader: ChartReader | None = None
    if charts:
        # Imported at call time: without --charts the OCR stack never
        # loads and the reader is never constructed (events.py pattern).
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

    offset: int | None = None
    polls_done = 0
    backoff = _MIN_BACKOFF_SECONDS
    try:
        while not stop and (polls is None or polls_done < polls):
            try:
                observations, next_offset = source.poll(offset)
            except TelegramTransportError as error:
                stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                print(f"{stamp} {error}", file=sys.stderr)
                sleep(backoff)
                backoff = min(backoff * 2, _MAX_BACKOFF_SECONDS)
                continue
            backoff = _MIN_BACKOFF_SECONDS
            polls_done += 1
            offset = next_offset if next_offset is not None else offset
            for result in session.apply(observations):
                print(
                    json.dumps(serialize(result), ensure_ascii=False), flush=True
                )
    finally:
        # The loop's job is done: restore whatever disposition each
        # signal had before the session (a host — e.g. the test
        # runner — keeps its own Ctrl-C behavior).
        for signum, previous in previous_handlers.items():
            try:
                signal.signal(signum, previous)
            except (OSError, ValueError):
                pass
    return 0
