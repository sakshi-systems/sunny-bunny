"""The ``analyst`` console script (``[project.scripts]``).

Exit codes: 0 when the command ran, 2 for a usage error, a missing or an invalid export, a settings value
the environment got wrong, a channel the Bot API would not let the live run read, with a message on
stderr. The CLI is a thin composition over the application's composition root, the saved-export
observation path and the live loop; it carries no engine logic.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from typing import cast

from pydantic import ValidationError

from analyst.adapters.cli import observations, run
from analyst.adapters.cli.common import CliUsageError
from analyst.adapters.telegram.export import ExportFormatError
from analyst.adapters.telegram.live import TelegramClientError
from analyst.app.composition import CompositionError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analyst",
        description=(
            "Inspection of the Telegram signal engine: the observations of a saved export, the results "
            "the composed engine yields for them, and the channel read live through the same engine."
        ),
    )
    subparsers = parser.add_subparsers(dest="command_name", required=True, metavar="COMMAND")
    observations.register(subparsers)
    run.register(subparsers)
    return parser


def describe(error: ValidationError) -> str:
    """A settings validation error as one line: where it failed and why — never the values it was given,
    which pydantic's own text quotes and one of which can be the bot token."""
    return "; ".join(f"{'.'.join(str(part) for part in entry['loc']) or 'settings'}: {entry['msg']}" for entry in error.errors())


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI with ``argv`` (the process arguments by default) and return the exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    command = cast("Callable[[argparse.Namespace], int]", args.command)
    try:
        return command(args)
    except ValidationError as error:
        print(f"analyst {args.command_name}: error: {describe(error)}", file=sys.stderr)
        return 2
    except (CliUsageError, CompositionError, ExportFormatError, TelegramClientError) as error:
        print(f"analyst {args.command_name}: error: {error}", file=sys.stderr)
        return 2
