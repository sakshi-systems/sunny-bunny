"""``analyst observations``: the observations of a saved export as JSON lines, or as counts."""

import argparse
import io
import json
import sys
from collections.abc import Iterable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from analyst.adapters.telegram.export import ExportReader
from analyst.app.flow import observation_window
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation

RFC3339_UTC = "%Y-%m-%dT%H:%M:%SZ"


class CliUsageError(ValueError):
    """The command was invoked in a way no export could answer; the message names what to change."""


def register(subparsers: Any) -> None:
    """Add the ``observations`` command to the parser's subcommands."""
    parser = subparsers.add_parser(
        "observations",
        help="print the observations of a saved export",
        description=(
            "Print the source observations of a saved Telegram HTML export — one JSON object per line, "
            "UTF-8, stable key order, times as RFC 3339 UTC — or their counts with --summary. "
            "No network, no credentials."
        ),
    )
    parser.add_argument(
        "--export",
        type=Path,
        default=None,
        metavar="DIR",
        help="the saved export directory (default: ANALYST_EXPORT_PATH)",
    )
    parser.add_argument(
        "--id",
        dest="ids",
        type=int,
        action="append",
        default=None,
        metavar="ID",
        help=(
            "print only the observations with these message ids, in original order; "
            "cannot be combined with --since or --until"
        ),
    )
    parser.add_argument(
        "--since",
        type=instant,
        default=None,
        metavar="ISO",
        help="start of the window [since, until); a date or a time without an offset is UTC",
    )
    parser.add_argument("--until", type=instant, default=None, metavar="ISO", help="end of the window, exclusive")
    parser.add_argument("--limit", type=positive_int, default=None, metavar="N", help="print at most N lines")
    parser.add_argument(
        "--context",
        dest="context",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="precede the window with every earlier observation flagged context_only (default: on)",
    )
    parser.add_argument("--summary", action="store_true", help="print one JSON object of counts instead of observations")
    parser.set_defaults(command=run)


def run(args: argparse.Namespace) -> int:
    export: Path | None = args.export
    if export is None:
        settings = AnalystSettings()
        export = settings.export_path
        if export is None:
            raise CliUsageError("--export is required when ANALYST_EXPORT_PATH is unset")
    ids: list[int] | None = args.ids
    since: datetime | None = args.since
    until: datetime | None = args.until
    if ids is not None and (since is not None or until is not None):
        raise CliUsageError("--id selects from the whole export and cannot be combined with --since or --until")
    reader = ExportReader(export)
    if ids is not None:
        wanted = set(ids)
        selected = [observation for observation in reader.observations() if observation.id in wanted]
    elif since is not None or until is not None:
        selected = list(
            observation_window(
                reader,
                since if since is not None else datetime.min.replace(tzinfo=timezone.utc),
                until if until is not None else datetime.max.replace(tzinfo=timezone.utc),
                context=bool(args.context),
            )
        )
    else:
        selected = list(reader.observations())
    limit: int | None = args.limit
    if limit is not None:
        selected = selected[:limit]
    if args.summary:
        write_lines([summary_line(selected)])
    else:
        write_lines(observation_line(observation) for observation in selected)
    return 0


def instant(value: str) -> datetime:
    """An ISO 8601 instant; a value without an offset is taken as UTC."""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"{value!r} is not an ISO 8601 date or time") from error
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError(f"{value!r} is not a positive integer")
    return number


def rfc3339(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime(RFC3339_UTC)


def observation_line(observation: SourceObservation) -> str:
    """One observation as one JSON object: the observation's fields in a fixed key order."""
    record: dict[str, Any] = {
        "source": observation.source,
        "id": observation.id,
        "kind": observation.kind,
        "sent_at": rfc3339(observation.sent_at),
        "observed_at": rfc3339(observation.observed_at),
        "reply_to": observation.reply_to,
        "text": observation.text,
        "media": [{"kind": reference.kind, "path": reference.path} for reference in observation.media],
        "forwarded": observation.forwarded,
        "voice": observation.voice,
        "edited": observation.edited,
        "edited_at": None if observation.edited_at is None else rfc3339(observation.edited_at),
        "joined": observation.joined,
        "context_only": observation.context_only,
        "markers": list(observation.markers),
    }
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


def summary_line(observations: Sequence[SourceObservation]) -> str:
    """Counts over the selected observations: messages, photos, replies, edits, deletes, voice, window vs context."""
    counts = {
        "messages": sum(1 for observation in observations if observation.kind == "message"),
        "photos": sum(1 for observation in observations if observation.photos),
        "replies": sum(1 for observation in observations if observation.reply_to is not None),
        "edits": sum(1 for observation in observations if observation.kind == "edit" or observation.edited),
        "deletes": sum(1 for observation in observations if observation.kind == "delete"),
        "voice": sum(1 for observation in observations if observation.voice),
        "window": sum(1 for observation in observations if not observation.context_only),
        "context": sum(1 for observation in observations if observation.context_only),
    }
    return json.dumps(counts, separators=(",", ":"))


def write_lines(lines: Iterable[str]) -> None:
    """Write UTF-8 lines whatever the terminal's locale."""
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(encoding="utf-8", newline="\n")
    for line in lines:
        print(line)
