import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from analyst.app import UnknownSourceIdentityError, run_export


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="analyst-signals",
        description="Run one saved Telegram export and print one result line per message.",
    )
    parser.add_argument("export", help="path to the saved export directory")
    args = parser.parse_args(argv)
    export: str = str(args.export)

    try:
        lines = run_export(Path(export))
    except UnknownSourceIdentityError as error:
        print(error, file=sys.stderr)
        return 2

    for line in lines:
        print(line, flush=True)
    return 0
