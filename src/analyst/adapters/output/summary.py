"""The run summary: the engine's ledger snapshot beside counts of the results it yielded.

The summary says what the engine said and nothing more. The snapshot lists the open positions
with their remainder and accumulated size, the announced (unfilled) pendings, the closed count
and the withdrawn tally; the counts come from the run's own results, by kind, by uncertainty
flag and by wire note (and by wire support). A count is never computed from the message text
or from anything but the results themselves.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Mapping

from analyst.domain.channel.ledger import DealSummary, LedgerSnapshot
from analyst.domain.signals.results import Result

__all__ = ["RunSummary", "format_summary", "summarize"]


def _ordered(counts: Mapping[str, int]) -> dict[str, int]:
    """The counts most frequent first, ties by name, so two runs of the same export read alike."""
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


@dataclass(frozen=True, slots=True, kw_only=True)
class RunSummary:
    """What one run ended with: the ledger as the engine holds it, and the results by category."""

    open: tuple[DealSummary, ...]
    announced: tuple[DealSummary, ...]
    closed: tuple[DealSummary, ...]
    withdrawn: int
    results: int
    by_kind: dict[str, int]
    by_flag: dict[str, int]
    by_wire_note: dict[str, int]
    by_wire_support: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        """The summary as a JSON-ready mapping; a deal is its id, side, ticker, remainder and size."""
        return {
            "open": [_deal(deal) for deal in self.open],
            "announced": [_deal(deal) for deal in self.announced],
            "closed": len(self.closed),
            "withdrawn": self.withdrawn,
            "results": self.results,
            "by_kind": dict(self.by_kind),
            "by_flag": dict(self.by_flag),
            "by_wire_note": dict(self.by_wire_note),
            "by_wire_support": dict(self.by_wire_support),
        }


def _deal(deal: DealSummary) -> dict[str, object]:
    return {
        "deal": deal.deal_id,
        "side": deal.side,
        "ticker": deal.ticker,
        "remaining": deal.remaining,
        "accumulated_size": deal.accumulated_size,
    }


def summarize(snapshot: LedgerSnapshot, results: Iterable[Result]) -> RunSummary:
    """The summary of a run: ``snapshot`` is the engine's ledger after the last observation, ``results`` every result the run yielded."""
    collected = list(results)
    return RunSummary(
        open=snapshot.open,
        announced=snapshot.announced,
        closed=snapshot.closed,
        withdrawn=snapshot.withdrawn,
        results=len(collected),
        by_kind=_ordered(Counter(result.kind for result in collected)),
        by_flag=_ordered(Counter(flag for result in collected for flag in result.flags)),
        by_wire_note=_ordered(Counter(note for result in collected for note in result.wire.notes)),
        by_wire_support=_ordered(Counter(result.wire.support for result in collected)),
    )


def _counts(counts: Mapping[str, int]) -> str:
    return ", ".join(f"{name} {count}" for name, count in counts.items()) or "none"


def _line(deal: DealSummary) -> str:
    ticker = f" {deal.ticker}" if deal.ticker is not None else ""
    return f"  {deal.deal_id} {deal.side or 'side?'}{ticker} remaining {deal.remaining} of {deal.accumulated_size}"


def format_summary(summary: RunSummary) -> str:
    """The summary as plain text, one section per line; deal lists are indented under their heading."""
    lines = [f"open deals: {len(summary.open)}", *(_line(deal) for deal in summary.open)]
    lines += [f"announced pendings: {len(summary.announced)}", *(_line(deal) for deal in summary.announced)]
    lines += [
        f"closed deals: {len(summary.closed)}",
        f"withdrawn: {summary.withdrawn}",
        f"results: {summary.results}",
        f"  by kind: {_counts(summary.by_kind)}",
        f"  by flag: {_counts(summary.by_flag)}",
        f"  by wire note: {_counts(summary.by_wire_note)}",
        f"  by wire support: {_counts(summary.by_wire_support)}",
    ]
    return "\n".join(lines)
