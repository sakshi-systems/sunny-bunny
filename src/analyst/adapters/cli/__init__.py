"""Analyst CLI: subcommands over a Telegram HTML export or live polls.

``observations`` streams the raw export observations; ``events`` runs
the composed local path (roadmap Phase 6): profile → ledger →
projection → wire serialization (spec 007 Part E, delivered as 008);
``events --charts`` wires the OCR chart reader into that composition
(011); ``live`` runs the Phase-7 live path over Bot API polls (013) —
the same composition, another input adapter, delta lines only;
``relay`` runs it over MTProto userbot polls (026) with deletion
tombstones and an optional channel-history backfill, appending every
raw observation to ``--raw-log`` (027 — restarts idempotent).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from analyst.adapters.cli.events import run_events
from analyst.adapters.cli.live import run_live
from analyst.adapters.cli.observations import run_observations
from analyst.adapters.cli.relay import run_relay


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
    live = subparsers.add_parser(
        "live",
        help=(
            "Stream live Telegram channel posts as delta JSON lines"
            " (Bot API long polls)."
        ),
    )
    live.add_argument(
        "--charts",
        action="store_true",
        help="Read chart prices from the message photos (OCR).",
    )
    live.add_argument(
        "--polls",
        type=int,
        default=None,
        help="Stop after N successful polls.",
    )
    live.add_argument(
        "--media-dir",
        type=Path,
        default=None,
        help="Directory for transient photo downloads (default: a temp dir).",
    )
    relay = subparsers.add_parser(
        "relay",
        help=(
            "Stream live Telegram channel posts as delta JSON lines"
            " (MTProto userbot relay)."
        ),
    )
    relay.add_argument(
        "--charts",
        action="store_true",
        help="Read chart prices from the message photos (OCR).",
    )
    relay.add_argument(
        "--polls",
        type=int,
        default=None,
        help="Stop after N successful polls.",
    )
    relay.add_argument(
        "--media-dir",
        type=Path,
        default=None,
        help="Directory for transient photo downloads (default: a temp dir).",
    )
    relay.add_argument(
        "--backfill",
        type=int,
        default=0,
        help="Apply the N most recent channel messages before polling.",
    )
    relay.add_argument(
        "--raw-log",
        type=Path,
        default=None,
        help=(
            "Append one raw JSON line per observed message and"
            " deletion to this file (the observation journal)."
        ),
    )
    return parser


def main() -> int:
    """Run the analyst CLI; returns the process exit code."""
    args = _build_parser().parse_args()
    if args.command == "live":
        polls: int | None = args.polls
        media_dir: Path | None = args.media_dir
        return run_live(charts=args.charts, polls=polls, media_dir=media_dir)
    if args.command == "relay":
        return run_relay(
            charts=args.charts,
            polls=args.polls,
            media_dir=args.media_dir,
            backfill=args.backfill,
            raw_log=args.raw_log,
        )
    export_dir: Path = args.export_dir
    limit: int | None = args.limit
    if args.command == "observations":
        return run_observations(export_dir, limit)
    charts: bool = args.charts
    return run_events(export_dir, limit, charts)
