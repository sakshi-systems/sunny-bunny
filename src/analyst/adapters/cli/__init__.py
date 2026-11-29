"""Analyst CLI: subcommands over a Telegram HTML export.

``observations`` streams the raw export observations; ``events`` runs
the composed local path (roadmap Phase 6): profile → ledger →
projection → wire serialization (spec 007 Part E, delivered as 008);
``events --charts`` wires the OCR chart reader into that composition
(011).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from analyst.adapters.cli.events import run_events
from analyst.adapters.cli.observations import run_observations


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="analyst", description="Analyst command line tools."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        (
            "observations",
            "Print observations from a Telegram HTML export as JSON lines.",
        ),
        (
            "events",
            (
                "Print broker-shaped message results from a Telegram HTML"
                " export as wire-adapter JSON lines."
            ),
        ),
    ):
        sub = subparsers.add_parser(name, help=help_text)
        sub.add_argument(
            "export_dir", type=Path, help="Directory with messages*.html pages."
        )
        sub.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Print at most N lines.",
        )
        if name == "events":
            sub.add_argument(
                "--charts",
                action="store_true",
                help="Read chart prices from the message photos (OCR).",
            )
    return parser


def main() -> int:
    """Run the analyst CLI; returns the process exit code."""
    args = _build_parser().parse_args()
    export_dir: Path = args.export_dir
    limit: int | None = args.limit
    if args.command == "observations":
        return run_observations(export_dir, limit)
    charts: bool = args.charts
    return run_events(export_dir, limit, charts)
