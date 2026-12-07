"""The ``analyst`` console script.

``analyst observations`` reads a saved export through the composition root and prints what the
source yields: one JSON object per observation (JSON lines), or one JSON array with ``--json``.
It interprets nothing; channel grammar belongs to the profile and engine.

``analyst run`` composes the saved export with the channel profile, the engine and the output
adapter (:func:`analyst.app.run_export`) and prints the results, each exactly as ``to_dict()``
gives it: one JSON object per line, or one JSON array with ``--json``. ``--from``/``--to`` bound
the ids printed; the engine still applies every earlier observation, so the ledger behind the
printed results is in the state the export left it. ``--photos`` reads chart photos with the
configured OCR engine. ``--summary`` appends the ledger summary; ``--quiet`` prints no results.
The command prints; it decides nothing about the results.

``analyst live`` receives the channel's posts over the Bot API (:func:`analyst.app.run_live`:
``ANALYST_SOURCE_MODE=telegram`` with the bot token and channel id) and prints each post's
results as it arrives, through the same output adapter: one JSON object per line, flushed, or
one JSON array at exit with ``--json``. ``--limit N`` stops after N updates were processed. A
fresh start confirms what the Bot API queued from before, so nothing old is emitted as new;
``--from-backlog`` yields it instead. ``--state-file PATH`` keeps the last confirmed update offset
between runs — the offset alone, never a result — so a restart resumes where the last run
stopped. ``--summary`` prints the ledger summary on exit; ``--quiet`` prints no results; Ctrl-C
ends the run cleanly, summary included. The ledger lives for the process only.

A wrong command line, or an environment the settings reject, is a usage error (exit 2); an
unreadable source, or a transport that failed after its retries, exits 1.
"""

import argparse
import json
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path
from typing import NoReturn, TextIO

from pydantic import ValidationError

from analyst.adapters.output import (
    format_summary,
    result_to_json,
    summarize,
    write_json_array,
    write_json_lines,
)
from analyst.app.composition import select_source
from analyst.app.flow import run_export, run_live
from analyst.config import AnalystSettings
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals.results import Result
from analyst.ports.source import SourceReadError, SourceUnavailableError

EXIT_OK = 0
EXIT_UNREADABLE_SOURCE = 1
EXIT_USAGE = 2


class UsageError(Exception):
    """The command line itself is wrong: unknown command, bad flag value, inverted range."""


class _Parser(argparse.ArgumentParser):
    """An ArgumentParser that hands usage errors to the caller instead of exiting."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        raise UsageError(message)


@dataclass(frozen=True, slots=True)
class ObservationOptions:
    """The validated ``observations`` command line."""

    export_dir: Path
    from_id: int | None
    to_id: int | None
    limit: int | None
    as_array: bool


@dataclass(frozen=True, slots=True)
class RunOptions:
    """The validated ``run`` command line."""

    export_dir: Path
    from_id: int | None
    to_id: int | None
    photos: bool
    as_array: bool
    summary: bool
    quiet: bool


@dataclass(frozen=True, slots=True)
class LiveOptions:
    """The validated ``live`` command line."""

    limit: int | None
    from_backlog: bool
    state_file: Path | None
    as_array: bool
    summary: bool
    quiet: bool


def observation_to_json(observation: SourceObservation) -> dict[str, object]:
    """The observation as a JSON-ready mapping; ``time`` keeps its original offset."""
    return {
        "source": observation.source,
        "message_id": observation.message_id,
        "time": observation.time.isoformat(),
        "text": observation.text,
        "photo": observation.photo,
        "reply_to": observation.reply_to,
        "joined": observation.joined,
        "edited": observation.edited,
        "deleted": observation.deleted,
        "media": observation.media,
    }


def describe_validation_error(exc: ValidationError) -> str:
    """A settings validation failure as one line: each offending variable with pydantic's message.

    The record is read without pydantic's ``input`` — the rejected value, a token included — so
    the description is built from a record that never holds it, not only printed without it.
    """
    parts: list[str] = []
    for error in exc.errors(include_input=False):
        location = ".".join(str(piece) for piece in error["loc"]) or "settings"
        parts.append(f"{location}: {error['msg']}")
    return "; ".join(parts)


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the command line and returns the process exit status."""
    try:
        options = _options_from(_build_parser().parse_args(argv))
    except UsageError as exc:
        print(f"analyst: error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    try:
        settings = AnalystSettings()
    except ValidationError as exc:
        # the environment names a settings value the configuration rejects: a usage error, not a crash
        print(f"analyst: error: invalid settings: {describe_validation_error(exc)}", file=sys.stderr)
        return EXIT_USAGE
    try:
        if isinstance(options, LiveOptions):
            return _live(settings, options)
        if isinstance(options, RunOptions):
            return _run(settings, options)
        source = select_source(settings, export_dir=options.export_dir)
        _write(_select(source.observe(), options), options, sys.stdout)
    except (SourceReadError, SourceUnavailableError) as exc:
        print(f"analyst: error: {exc}", file=sys.stderr)
        return EXIT_UNREADABLE_SOURCE
    return EXIT_OK


def _build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="analyst", description="Read a saved Telegram export, or the live channel, into structured observations and results.")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    observations = commands.add_parser(
        "observations",
        help="print the observations of a saved export as JSON lines",
        description="Print the observations of a saved Telegram export, one JSON object per line.",
    )
    observations.add_argument(
        "--export",
        dest="export_dir",
        required=True,
        type=Path,
        metavar="DIR",
        help="saved export directory",
    )
    observations.add_argument("--from", dest="from_id", type=int, metavar="ID", help="first message id, inclusive")
    observations.add_argument("--to", dest="to_id", type=int, metavar="ID", help="last message id, inclusive")
    observations.add_argument("--limit", type=int, metavar="N", help="print at most N observations")
    observations.add_argument("--json", action="store_true", help="print one JSON array instead of JSON lines")

    run = commands.add_parser(
        "run",
        help="run a saved export through the channel profile and the engine, print the results",
        description=(
            "Run a saved Telegram export through the channel profile and the deal engine and print the results, "
            "each as the engine yields it: one JSON object per line, or one JSON array with --json."
        ),
    )
    run.add_argument(
        "--export",
        dest="export_dir",
        required=True,
        type=Path,
        metavar="DIR",
        help="saved export directory",
    )
    run.add_argument(
        "--from",
        dest="from_id",
        type=int,
        metavar="ID",
        help="first message id whose results are printed, inclusive; earlier messages still build the ledger",
    )
    run.add_argument("--to", dest="to_id", type=int, metavar="ID", help="last message id whose results are printed, inclusive")
    run.add_argument(
        "--photos",
        action="store_true",
        help="read each message's chart photo with the configured OCR engine (ANALYST_OCR_ENGINE); "
        "without it chart-sourced prices stay null with their flags",
    )
    run.add_argument("--json", action="store_true", help="print one JSON array instead of JSON lines")
    run.add_argument("--summary", action="store_true", help="print the ledger summary after the results (plain text)")
    run.add_argument("--quiet", action="store_true", help="print no results; the run still applies every message")

    live = commands.add_parser(
        "live",
        help="receive the channel's posts live over the Bot API and print the results as they arrive",
        description=(
            "Receive the channel's posts live over the Telegram Bot API (ANALYST_SOURCE_MODE=telegram with "
            "ANALYST_TELEGRAM_BOT_TOKEN and ANALYST_CHANNEL_ID), run them through the same channel profile and deal "
            "engine as a saved export, and print the results as they arrive: one JSON object per line, or one JSON "
            "array at exit with --json. A fresh start confirms what the Bot API queued from before, so nothing old is "
            "emitted as new; --from-backlog yields it instead. Ctrl-C ends the run cleanly. The ledger lives for this "
            "process only; a state file, when one is named, carries the update offset alone."
        ),
    )
    live.add_argument("--limit", type=int, metavar="N", help="stop after N updates were processed (posts of other chats included)")
    live.add_argument(
        "--from-backlog",
        action="store_true",
        help="also yield the updates the Bot API queued from before this run (by default a fresh start confirms them and emits nothing old)",
    )
    live.add_argument(
        "--state-file",
        type=Path,
        metavar="PATH",
        help="keep the last confirmed update offset in PATH so a restart resumes where this run stopped (the offset alone, never results)",
    )
    live.add_argument("--json", action="store_true", help="print the results as one JSON array at exit instead of lines as they arrive")
    live.add_argument("--summary", action="store_true", help="print the ledger summary on exit, after the results (plain text)")
    live.add_argument("--quiet", action="store_true", help="print no results; the run still applies every message")
    return parser


def _options_from(namespace: argparse.Namespace) -> ObservationOptions | RunOptions | LiveOptions:
    if namespace.command == "live":
        if namespace.limit is not None and namespace.limit < 1:
            raise UsageError("--limit must be at least 1")
        return LiveOptions(
            limit=namespace.limit,
            from_backlog=namespace.from_backlog,
            state_file=namespace.state_file,
            as_array=namespace.json,
            summary=namespace.summary,
            quiet=namespace.quiet,
        )
    if namespace.command == "run":
        options = RunOptions(
            export_dir=namespace.export_dir,
            from_id=namespace.from_id,
            to_id=namespace.to_id,
            photos=namespace.photos,
            as_array=namespace.json,
            summary=namespace.summary,
            quiet=namespace.quiet,
        )
        _check_range(options.from_id, options.to_id)
        return options
    observation_options = ObservationOptions(
        export_dir=namespace.export_dir,
        from_id=namespace.from_id,
        to_id=namespace.to_id,
        limit=namespace.limit,
        as_array=namespace.json,
    )
    if observation_options.limit is not None and observation_options.limit < 1:
        raise UsageError("--limit must be at least 1")
    _check_range(observation_options.from_id, observation_options.to_id)
    return observation_options


def _check_range(from_id: int | None, to_id: int | None) -> None:
    if from_id is not None and to_id is not None and from_id > to_id:
        raise UsageError(f"--from {from_id} is above --to {to_id}")


def _select(observations: Iterable[SourceObservation], options: ObservationOptions) -> Iterator[SourceObservation]:
    """The observations whose id falls in the inclusive range, in source order, up to the limit."""
    in_range = (
        observation
        for observation in observations
        if (options.from_id is None or observation.message_id >= options.from_id)
        and (options.to_id is None or observation.message_id <= options.to_id)
    )
    if options.limit is None:
        return in_range
    return islice(in_range, options.limit)


def _write(observations: Iterator[SourceObservation], options: ObservationOptions, stream: TextIO) -> None:
    if options.as_array:
        records = [observation_to_json(observation) for observation in observations]
        json.dump(records, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        return
    for observation in observations:
        stream.write(json.dumps(observation_to_json(observation), ensure_ascii=False) + "\n")


def _run(settings: AnalystSettings, options: RunOptions) -> int:
    """``analyst run``: the composed path over the export, printed by the output adapter."""
    run = run_export(settings, options.export_dir, photos=options.photos, from_id=options.from_id, to_id=options.to_id)
    counted: list[Result] | None = [] if options.summary else None
    results = _counted(run.results(), counted)
    if options.quiet:
        for _ in results:
            pass  # every message is applied even when nothing is printed
    elif options.as_array:
        write_json_array(results, sys.stdout)
    else:
        write_json_lines(results, sys.stdout)
    if counted is not None:
        sys.stdout.write(format_summary(summarize(run.snapshot(), counted)) + "\n")
    return EXIT_OK


def _counted(per_observation: Iterator[list[Result]], counted: list[Result] | None) -> Iterator[Result]:
    """The results of each observation in turn, kept for the summary when one is asked for."""
    for results in per_observation:
        if counted is not None:
            counted.extend(results)
        yield from results


# -- analyst live --------------------------------------------------------------------------------------


def _live(settings: AnalystSettings, options: LiveOptions) -> int:
    """``analyst live``: the composed live path, each post's results printed by the output adapter as it arrives.

    Lines are flushed as they are written so a pipe sees them at once; an array or a summary is
    written at exit, also after an interrupt. A transport that failed after its retries is exit 1;
    the environment not being the live one, or a state file that is not one, is a usage error.
    """
    try:
        run = run_live(settings, limit=options.limit, from_backlog=options.from_backlog, state_file=options.state_file)
    except SourceUnavailableError as exc:
        print(f"analyst: error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if not options.quiet:
        channel = settings.channel_id if settings.channel_id is not None else "?"
        print(f"analyst: live: polling the Bot API for channel {channel}; Ctrl-C to stop", file=sys.stderr)
    counted: list[Result] | None = [] if options.summary or options.as_array else None
    try:
        for results in run.results():
            for result in results:
                if counted is not None:
                    counted.append(result)
                if not options.quiet and not options.as_array:
                    sys.stdout.write(result_to_json(result) + "\n")
                    sys.stdout.flush()
    except KeyboardInterrupt:
        pass  # the run ends as asked: what arrived was printed, and the summary follows
    except SourceReadError as exc:
        print(f"analyst: error: {exc}", file=sys.stderr)
        return EXIT_UNREADABLE_SOURCE
    if counted is not None and not options.quiet and options.as_array:
        write_json_array(counted, sys.stdout)
    if options.summary and counted is not None:
        sys.stdout.write(format_summary(summarize(run.snapshot(), counted)) + "\n")
    return EXIT_OK
