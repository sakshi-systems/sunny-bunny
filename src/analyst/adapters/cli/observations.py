"""CLI entry point: stream export observations as JSON lines."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.observation import SourceObservation


def _to_json_line(observation: SourceObservation) -> str:
    """Render one observation as a single JSON line."""
    record = asdict(observation)
    time = observation.time
    record["time"] = time.isoformat() if time is not None else None
    return json.dumps(record, ensure_ascii=False)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analyst", description="Analyst command line tools."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    observations = subparsers.add_parser(
        "observations",
        help="Print observations from a Telegram HTML export as JSON lines.",
    )
    observations.add_argument(
        "export_dir", type=Path, help="Directory with messages*.html pages."
    )
    observations.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Print at most N observations.",
    )
    return parser


def main() -> int:
    """Run the analyst CLI; returns the process exit code."""
    args = _build_parser().parse_args()
    export_dir: Path = args.export_dir
    limit: int | None = args.limit
    printed = 0
    for observation in read_export(export_dir):
        if limit is not None and printed >= limit:
            break
        print(_to_json_line(observation))
        printed += 1
    return 0
