import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from analyst.app import MissingRelaySettingsError, SourceFailedError, check_live


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="analyst-live-check",
        description=(
            "Fetch the live channel's history over the saved export's id range, "
            "compare it with the export and print whether both mean the same."
        ),
    )
    parser.add_argument("export", help="path to the saved export directory")
    args = parser.parse_args(argv)
    export: str = args.export

    try:
        result = check_live(Path(export))
    except MissingRelaySettingsError as error:
        print(error, file=sys.stderr)
        return 2
    except SourceFailedError as error:
        print(error, file=sys.stderr)
        return 1

    for line in result.lines:
        print(line)
    return 0 if result.same else 1
