import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from analyst.app import (
    MissingRelaySettingsError,
    SourceFailedError,
    SourceModeMismatchError,
    UnknownSourceIdentityError,
    run,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="analyst-signals",
        description=(
            "Run the configured source, a saved Telegram export or a live channel, "
            "and print one result line per message."
        ),
    )
    parser.add_argument(
        "export",
        nargs="?",
        help="path to the saved export directory; given in export mode, omitted in telegram mode",
    )
    args = parser.parse_args(argv)
    export: str | None = args.export

    try:
        lines = run(Path(export) if export is not None else None)
    except (
        UnknownSourceIdentityError,
        SourceModeMismatchError,
        MissingRelaySettingsError,
    ) as error:
        print(error, file=sys.stderr)
        return 2

    try:
        for line in lines:
            print(line, flush=True)
    except SourceFailedError as error:
        print(error, file=sys.stderr)
        return 1
    return 0
