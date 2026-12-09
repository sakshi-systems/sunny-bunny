"""The ``analyst`` console script (``[project.scripts]``).

Exit codes: 0 when the observations were printed, 2 for a usage error, a missing or an invalid export,
with a message on stderr. The CLI is a thin composition over the saved-export observation path; it
carries no engine logic.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from typing import cast

from pydantic import ValidationError

from analyst.adapters.cli import observations
from analyst.adapters.telegram.export import ExportFormatError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analyst",
        description="Local inspection of the Telegram signal engine's input: the observations of a saved export.",
    )
    subparsers = parser.add_subparsers(dest="command_name", required=True, metavar="COMMAND")
    observations.register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI with ``argv`` (the process arguments by default) and return the exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    command = cast("Callable[[argparse.Namespace], int]", args.command)
    try:
        return command(args)
    except (observations.CliUsageError, ExportFormatError, ValidationError) as error:
        print(f"analyst {args.command_name}: error: {error}", file=sys.stderr)
        return 2
