"""What the ``analyst`` commands share: the usage error they raise, the argument types they parse, and
the UTF-8 line writer they print through. No engine logic lives here."""

from __future__ import annotations

import argparse
import io
import json
import sys
from collections.abc import Iterable
from datetime import datetime, timezone
from typing import Any

RFC3339_UTC = "%Y-%m-%dT%H:%M:%SZ"


class CliUsageError(ValueError):
    """The command was invoked in a way no export could answer; the message names what to change."""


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


def json_line(record: dict[str, Any]) -> str:
    """One JSON object on one line, UTF-8, unescaped, with no line break inside."""
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


def write_lines(lines: Iterable[str]) -> None:
    """Write UTF-8 lines to stdout whatever the terminal's locale."""
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(encoding="utf-8", newline="\n")
    for line in lines:
        print(line)


def write_stderr_line(line: str) -> None:
    """One UTF-8 line on stderr whatever the terminal's locale — the summary when the results go to stdout."""
    stream = sys.stderr
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8", newline="\n")
    stream.write(f"{line}\n")
    stream.flush()


__all__ = ["CliUsageError", "RFC3339_UTC", "instant", "json_line", "positive_int", "rfc3339", "write_lines", "write_stderr_line"]
