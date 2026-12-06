"""The ``analyst`` console script.

``analyst observations`` reads a saved export through the composition root and prints what the
source yields: one JSON object per observation (JSON lines), or one JSON array with ``--json``.
It interprets nothing; channel grammar belongs to the profile and engine. A wrong command line,
or an environment the settings reject, is a usage error (exit 2); an unreadable source exits 1.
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

from analyst.app.composition import select_source
from analyst.config import AnalystSettings
from analyst.domain.channel.observations import SourceObservation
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
    """A settings validation failure as one line: each offending variable with pydantic's message."""
    parts: list[str] = []
    for error in exc.errors():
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
        source = select_source(settings, export_dir=options.export_dir)
        _write(_select(source.observe(), options), options, sys.stdout)
    except (SourceReadError, SourceUnavailableError) as exc:
        print(f"analyst: error: {exc}", file=sys.stderr)
        return EXIT_UNREADABLE_SOURCE
    return EXIT_OK


def _build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="analyst", description="Read a saved Telegram export into structured observations.")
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
    return parser


def _options_from(namespace: argparse.Namespace) -> ObservationOptions:
    options = ObservationOptions(
        export_dir=namespace.export_dir,
        from_id=namespace.from_id,
        to_id=namespace.to_id,
        limit=namespace.limit,
        as_array=namespace.json,
    )
    if options.limit is not None and options.limit < 1:
        raise UsageError("--limit must be at least 1")
    if options.from_id is not None and options.to_id is not None and options.from_id > options.to_id:
        raise UsageError(f"--from {options.from_id} is above --to {options.to_id}")
    return options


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
