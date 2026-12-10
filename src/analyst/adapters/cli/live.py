"""``analyst run --live``: the channel read as it posts, through the composed pipeline (roadmap Phase 7).

The command is a thin composition over the application's composition root and live loop: it resolves the
settings (``--live`` stands over ``ANALYST_SOURCE_MODE``; the token and the channel are the
environment's alone), composes the pipeline, and prints what the output adapter projects — one JSON
object per line as each result comes, never held back — or, with ``--observations``, each observation as
it is read before its results, in the form of ``analyst observations``. It holds no engine logic and
interprets nothing.

``--out FILE`` takes the result lines, written and flushed as they come. ``--summary`` prints one JSON
object of tallies over the session — the export summary's, with a ``live`` block naming the channel,
what stopped the loop, how many posts in other chats or redeliveries were passed over and the messages
whose chart could not be read (``charts_unread``) — on stderr when the results go to stdout, on stdout
with ``--out``.

The log. A message whose chart could not be read — the photo the network failed to deliver, after the
client's retries, or one the Bot API refuses — is still interpreted from its text, and one line on
stderr says so as its results are printed: ``important: message <id> (<time>): its chart could not be
read …``. A message one of whose results the engine logs as important — the warning log: the revision
of an edited message (O39), a chart that gives no level (O41, O43), a deal never announced (O44), an
unclear bulk instruction (O33), a close the engine cannot size (O46) — gets a line the same way. The
log is always on stderr, whatever stream takes the results.

Errors. A usage error exits 2 with one message on stderr and no result: a selection flag beside
``--live`` (``--id``, ``--since``, ``--until`` and ``--no-context`` read a saved export), ``--export``
beside ``--live``, a missing token or channel id, an ``--out`` whose directory does not exist. When the
Bot API cannot be read — a token refused, the network gone — the loop ends with that cause, the token
redacted, and exit 2. SIGINT and SIGTERM stop the loop where it waits: the observation in flight is
finished and printed, the client is closed, and the command exits 0.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from typing import Any, TextIO

from analyst.adapters.cli.common import CliUsageError, rfc3339, write_stderr_line
from analyst.adapters.cli.observations import observation_line
from analyst.adapters.cli.run import summarize
from analyst.adapters.output.json import json_line
from analyst.adapters.telegram.live import LiveTelegramSource
from analyst.app.composition import compose
from analyst.app.live import run_live
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from analyst.domain.signals.results import Result


class _Lines:
    """One JSON line at a time on a stream — each in one write, so a stop signal never leaves half a
    line — flushed as it comes, UTF-8 whatever the terminal's locale."""

    def __init__(self, stream: TextIO) -> None:
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", newline="\n")
        self._stream: TextIO = stream

    def __call__(self, line: str) -> None:
        self._stream.write(f"{line}\n")
        self._stream.flush()


def check_arguments(args: argparse.Namespace) -> None:
    """What the arguments alone tell, before anything is read."""
    if args.ids is not None or args.since is not None or args.until is not None or not args.context:
        raise CliUsageError(
            "--live reads the channel as it posts; --id, --since, --until and --no-context select from a saved export"
        )
    if args.export is not None:
        raise CliUsageError("--export names a saved export and --live reads the channel: one of the two")


def live_settings(args: argparse.Namespace) -> AnalystSettings:
    """The environment's settings in telegram mode: ``--live`` stands over ``ANALYST_SOURCE_MODE`` and
    ``--charts`` over ``ANALYST_CHARTS``; the token and the channel are the environment's alone."""
    overrides: dict[str, Any] = {"source_mode": "telegram"}
    if args.charts is not None:
        overrides["charts"] = args.charts
    return AnalystSettings(**overrides)


def run_live_command(args: argparse.Namespace) -> int:
    check_arguments(args)
    settings = live_settings(args)
    out: Path | None = args.out
    if out is not None and not out.parent.is_dir():
        # Before anything is read: a live session must not die on a path after its first result.
        raise CliUsageError(f"--out: {out.parent} is not a directory")
    pipeline = compose(settings)
    source = pipeline.source
    if not isinstance(source, LiveTelegramSource):
        raise CliUsageError("--live reads the channel: the composition holds another source")
    records: list[dict[str, Any]] = []
    started = time.perf_counter()
    with ExitStack() as stack:
        stdout = _Lines(sys.stdout)
        results = _Lines(stack.enter_context(out.open("w", encoding="utf-8", newline="\n"))) if out is not None else stdout

        def on_observation(observation: SourceObservation) -> None:
            if args.observations:
                stdout(observation_line(observation))

        def on_result(result: Result) -> None:
            line = json_line(result)
            results(line)
            if args.summary:
                records.append(json.loads(line))  # kept for the tallies alone, and only when they are asked

        def on_important(observation: SourceObservation, reason: str) -> None:
            # The session's log, one line on stderr whatever the results' stream: a message whose chart could
            # not be read is still interpreted from its text, and the operator is told what its results lack;
            # a message the engine logged as important — the warning log — is told the same way.
            write_stderr_line(f"important: message {observation.id} ({rfc3339(observation.sent_at)}): {reason}")

        state = run_live(pipeline, on_result=on_result, on_observation=on_observation, on_important=on_important)
        if args.summary:
            summary = summarize(records, state.run, charts=pipeline.charts, seconds=time.perf_counter() - started)
            summary["live"] = {
                "channel": settings.channel_id,
                "stopped_by": state.stopped_by,
                "ignored_updates": source.ignored_updates,
                "duplicate_updates": source.duplicate_updates,
                "charts_unread": list(state.important),
            }
            line = json.dumps(summary, ensure_ascii=False, separators=(",", ":"))
            if out is None:
                write_stderr_line(line)
            else:
                stdout(line)
    return 0


__all__ = ["check_arguments", "live_settings", "run_live_command"]
