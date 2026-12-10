"""``analyst run``: the saved export through the composed pipeline — one JSON line per result, or a summary
of the run (roadmap Phase 6); with ``--live``, the channel read as it posts (roadmap Phase 7 — the live
command is ``adapters/cli/live.py``).

The command is a thin composition over the application's composition root (``analyst.app.compose``): it
resolves the export directory and the chart switch from the arguments or the environment, composes the
pipeline, selects the observations and prints what the output adapter projects — it holds no engine logic
and interprets nothing. The results are written after the run completes, so a broken export never leaves
half a stream on stdout or in ``--out``.

Selection. Without ``--since``, ``--until`` or ``--id`` every observation of the export is read. A window
``[since, until)`` is served with every earlier observation carried as context through the engine
(``--no-context`` omits it). ``--id`` selects messages by id: the observations up to the last selected one
flow through the engine — the selected ones are emitted, every other one before or between them is carried
as context — so the ledger the selected messages meet is the one a full run builds; ``--no-context`` feeds
the selected ids alone. A carried observation yields no line: the stream holds the selected messages'
results alone, and the summary says how many observations were carried. These selections read a saved
export; ``--live`` accepts none of them.

The summary (``--summary``) is one JSON object over the lines the run emitted and the ledger at its end:
results by action class, no-signals by reason, the records logged as important on their own line (O33),
unhandled messages, support marks, the uncertainty kinds carried, the anomaly markers (the brief's list, as
the contract's vocabulary names them) and every other marker raised, the divergences, the deals announced
/ open / closed / withdrawn at the end, and the time — the chart reads and their per-image cost with them.
It goes to stderr when the results go to stdout, and to stdout when ``--out`` takes the results, so a
stream of results is always one JSON object per line and nothing else.

Errors. A usage error exits 2 with one message on stderr and no result: no export to read, a window
whose ``--since`` is not before ``--until``, an ``--id`` that is not a positive integer or names no
message of the export (an empty stream is not a result), an ``--out`` whose directory does not exist,
a settings value the environment got wrong, a ``--live`` environment read without ``--live``. What the
arguments alone tell is told before anything is read.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from analyst.adapters.cli.common import (
    CliUsageError,
    instant,
    positive_int,
    rfc3339,
    write_lines,
    write_stderr_line,
)
from analyst.adapters.output.json import json_line
from analyst.app.composition import compose
from analyst.app.flow import observation_window
from analyst.app.pipeline import ChartReads, RunState, SignalPipeline
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from analyst.domain.signals.vocabulary import (
    DIVERGENCE_MARKERS,
    MARKERS,
    NO_SIGNAL_KINDS,
    SIGNAL_ACTIONS,
    UNCERTAINTY_KINDS,
    Marker,
)

ANOMALY_MARKERS: tuple[Marker, ...] = (
    "ledger_redundant_close",
    "share_above_free_remaining",
    "never_announced_deal",
    "context_before_window",
    "ledger_no_open_position",
    "no_stop_in_channel",
)
"""The brief's anomaly markers as the contract's vocabulary names them (§6.3): a close on a position the
ledger shows closed (LEDGER-6), a share of the free remaining above 1 (LEDGER-4 — the brief's
``share_exceeds_remaining``), an action under a tag never born — with no announce anywhere
(``never_announced_deal``) or with its announce before what the engine saw (``context_before_window``,
LEDGER-8, O32) — a close under a deal the ledger shows announced or withdrawn (LEDGER-13), and a deal
announced without any stop (READY-7)."""

SUPPORT_MARKS = ("supported", "unsupported", "informational")
DEAL_STATES = ("announced", "open", "closed", "withdrawn", "members")
"""A tag joined to a position by an add (O14, O32) has no life of its own: it is counted a ``member``, never
among the announced."""


def _on_or_off(value: str) -> str:
    """``--charts`` as its metavar advertises it: ``ON|OFF``, in either case, read as the setting's
    ``on`` / ``off`` (the acceptance review found ``--charts OFF`` refused although the usage shows it)."""
    lowered = value.strip().lower()
    if lowered not in ("on", "off"):
        raise argparse.ArgumentTypeError(f"expected ON or OFF, got {value!r}")
    return lowered


def register(subparsers: Any) -> None:
    """Add the ``run`` command to the parser's subcommands."""
    parser = subparsers.add_parser(
        "run",
        help="run the saved export through the engine and print the results, or read the channel live",
        description=(
            "Read a saved Telegram HTML export through the composed engine — profile, chart evidence, "
            "engine — and print one JSON object per line: a signal or a no-signal. With --summary, one "
            "JSON object of tallies (on stderr, or on stdout with --out). With --live, read the channel "
            "as it posts over the Telegram Bot API instead (ANALYST_TELEGRAM_BOT_TOKEN, "
            "ANALYST_CHANNEL_ID); stop with Ctrl-C or SIGTERM. The export needs no network and no "
            "credentials."
        ),
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help=(
            "read the channel as it posts over the Telegram Bot API — ANALYST_TELEGRAM_BOT_TOKEN and "
            "ANALYST_CHANNEL_ID from the environment — and print each result as it comes; takes no "
            "--export, --id, --since, --until or --no-context"
        ),
    )
    parser.add_argument(
        "--observations",
        action="store_true",
        help="with --live: print each observation as it is read, before its results, as `analyst observations` does",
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
        type=positive_int,
        action="append",
        default=None,
        metavar="ID",
        help=(
            "print the results of the observations with these message ids, in original order; every other "
            "observation up to the last selected id is carried through the engine as context; "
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
    parser.add_argument(
        "--charts",
        type=_on_or_off,
        choices=("on", "off"),
        default=None,
        metavar="ON|OFF",
        help="read the message's chart for the prices the text leaves to it, or leave them unresolved (default: ANALYST_CHARTS)",
    )
    parser.add_argument(
        "--context",
        dest="context",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="carry the observations before the window or the selected ids through the engine, emitting nothing for them (default: on)",
    )
    parser.add_argument("--out", type=Path, default=None, metavar="FILE", help="write the JSON lines to this file instead of stdout")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="print one JSON object of tallies over the run (on stderr, or on stdout with --out)",
    )
    parser.set_defaults(command=run)


def run(args: argparse.Namespace) -> int:
    if args.live:
        from analyst.adapters.cli import (
            live,  # imported here: the live command summarizes through this module
        )

        return live.run_live_command(args)
    if args.observations:
        raise CliUsageError("--observations prints what a --live run reads; a saved export's are `analyst observations`")
    settings = resolved_settings(args)
    out: Path | None = args.out
    if out is not None and not out.parent.is_dir():
        # Before anything is read: a four-minute chart run must not end in a traceback over a path.
        raise CliUsageError(f"--out: {out.parent} is not a directory")
    pipeline = compose(settings)
    observations = select(pipeline, args)
    started = time.perf_counter()
    results = pipeline.run(observations)
    seconds = time.perf_counter() - started
    lines = [json_line(result) for result in results]
    if out is not None:
        try:
            out.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8", newline="\n")
        except OSError as error:
            raise CliUsageError(f"--out: {error.strerror or error}: {out}") from error
    else:
        write_lines(lines)
    if args.summary:
        state = pipeline.state
        assert state is not None, "a run always leaves its state"
        line = json.dumps(
            summarize([json.loads(line) for line in lines], state, charts=pipeline.charts, seconds=seconds),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if out is None:
            write_stderr_line(line)
        else:
            write_lines([line])
    return 0


def resolved_settings(args: argparse.Namespace) -> AnalystSettings:
    """The environment's settings with the command's overrides: ``--export`` and ``--charts`` stand over
    ``ANALYST_EXPORT_PATH`` and ``ANALYST_CHARTS``; everything else is the environment's."""
    settings = AnalystSettings()
    if settings.source_mode == "telegram":
        raise CliUsageError(
            "ANALYST_SOURCE_MODE is telegram: pass --live to read the channel as it posts, "
            "or set ANALYST_SOURCE_MODE=export to read a saved export"
        )
    export: Path | None = args.export
    if export is None and settings.export_path is None:
        raise CliUsageError("--export is required when ANALYST_EXPORT_PATH is unset")
    overrides: dict[str, Any] = {}
    if export is not None:
        overrides["export_path"] = export
    if args.charts is not None:
        overrides["charts"] = args.charts
    return settings.model_copy(update=overrides) if overrides else settings


def select(pipeline: SignalPipeline, args: argparse.Namespace) -> list[SourceObservation]:
    """The observations to fold: the whole export, a window with its context, or the selected ids with
    everything up to the last of them carried (``pipeline`` for what carrying means)."""
    if pipeline.source is None:
        raise CliUsageError("the composition holds no source to read")
    ids: list[int] | None = args.ids
    since: datetime | None = args.since
    until: datetime | None = args.until
    if ids is not None and (since is not None or until is not None):
        raise CliUsageError("--id selects from the whole export and cannot be combined with --since or --until")
    if since is not None and until is not None and since >= until:
        raise CliUsageError(f"--since must be before --until (got {rfc3339(since)} and {rfc3339(until)})")
    if ids is None and since is None and until is None:
        return list(pipeline.source.observations())
    if ids is not None:
        wanted = set(ids)
        last = max(wanted)
        selected: list[SourceObservation] = []
        for observation in pipeline.source.observations():
            if observation.id in wanted:
                selected.append(observation)
            elif args.context:
                selected.append(observation.model_copy(update={"context_only": True}))
            if observation.id >= last:
                break  # the last selected id, or past it: nothing after it is read (ids rise with the stream)
        missing = sorted(wanted - {observation.id for observation in selected if not observation.context_only})
        if missing:
            # An empty stream is a usage error, not a result: name the ids the export does not hold.
            raise CliUsageError(f"the export holds no message with id(s) {', '.join(map(str, missing))}")
        return selected
    return list(
        observation_window(
            pipeline.source,
            since if since is not None else datetime.min.replace(tzinfo=UTC),
            until if until is not None else datetime.max.replace(tzinfo=UTC),
            context=bool(args.context),
        )
    )


def summarize(records: Sequence[dict[str, Any]], state: RunState, *, charts: ChartReads | None, seconds: float) -> dict[str, Any]:
    """The tallies of a run over the lines it emitted and the ledger at its end (the module's docstring
    lists them). A count is the number of lines carrying the thing; a retraction's nested replacements
    are inside their retraction's line and are not counted apart."""
    actions = Counter(record["action"] for record in records)
    signals = {action: actions[action] for action in (*SIGNAL_ACTIONS, "retraction") if actions[action]}
    no_signals = {kind: actions[kind] for kind in NO_SIGNAL_KINDS if actions[kind]}
    markers = Counter(marker for record in records for marker in record.get("markers", []))
    divergences = Counter(entry["marker"] for record in records for entry in record.get("divergences", []))
    uncertainties = Counter(entry["kind"] for record in records for entry in record.get("uncertainties", []))
    supports = Counter(record["support"] for record in records if "support" in record)
    deals = Counter("members" if deal.extends_deal is not None else deal.status for deal in state.deals.values())
    return {
        "observations": state.observations,
        "context_observations": state.context_observations,
        "results": len(records),
        "signals": {"total": sum(signals.values()), "by_action": signals},
        "no_signals": {"total": sum(no_signals.values()), "by_reason": no_signals},
        "important": sum(1 for record in records if record.get("importance") == "important"),
        "unhandled_messages": len({record["message_id"] for record in records if record["action"] == "unhandled"}),
        "support": {mark: supports[mark] for mark in SUPPORT_MARKS if supports[mark]},
        "uncertainty": {kind: uncertainties[kind] for kind in UNCERTAINTY_KINDS if uncertainties[kind]},
        "anomaly_markers": {marker: markers[marker] for marker in ANOMALY_MARKERS},
        "markers": {marker: markers[marker] for marker in MARKERS if markers[marker]},
        "divergences": {marker: divergences[marker] for marker in DIVERGENCE_MARKERS if divergences[marker]},
        "deals": {status: deals[status] for status in DEAL_STATES if deals[status]},
        "deletes": len(state.delete_log),
        "charts": None
        if charts is None
        else {
            "images": charts.images,
            "seconds": round(charts.seconds, 3),
            "per_image_seconds": None if charts.per_image_seconds is None else round(charts.per_image_seconds, 4),
        },
        "seconds": round(seconds, 3),
    }


__all__ = ["ANOMALY_MARKERS", "register", "run", "select", "summarize"]
