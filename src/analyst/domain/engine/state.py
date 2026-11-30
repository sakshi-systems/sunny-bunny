"""Deal-state records of the temporal deal engine (spec 005, Part B).

The ledger applies interpreted facts to ``DealState`` records in source
order; every field here mirrors the fact contract — nothing is invented:
a level the facts never carried stays ``None``, an unknown remaining
share is ``None``, a closure the stream never said stays unset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from analyst.domain.channel.facts import Level, Side


class DealStatus(StrEnum):
    """ANNOUNCED → ACTIVE → CLOSED (+ the CLOSED → ACTIVE reopen path)."""

    ANNOUNCED = "announced"
    ACTIVE = "active"
    CLOSED = "closed"


@dataclass
class StopState:
    """The stop of one deal: its level, deferred and breakeven marks.

    ``breakeven`` tracks BREAKEVEN_MOVE facts only: a «Стоп в БУ»
    fixed-stop statement sets the level (the level note carries the
    meaning) without the flag — the two families stay distinct the way
    the profile emits them.
    """

    level: Level | None = None
    deferred: bool = False
    breakeven: bool = False


@dataclass(frozen=True)
class TpLevel:
    """One ladder level: the level, its share and the share verbatim."""

    level: Level
    share: float | None
    share_verbatim: str | None


@dataclass(frozen=True)
class TakeRecord:
    """One applied take (exit_partial).

    ``consumed`` is the fraction of the ORIGINAL allocation the take
    ate (float or ``None`` — unknown when the share was unstated or the
    remaining base was unknown at that point).
    """

    message_id: int
    time: datetime | None
    share: float | None
    share_verbatim: str | None
    share_scope: str | None
    consumed: float | None


@dataclass
class DealState:
    """Everything the ledger knows about one deal.

    ``status``: ANNOUNCED (announced, no post-announcement fact applied
    yet) → ACTIVE (a fact applied) → CLOSED; a post-close engine action
    reopens (CLOSED → ACTIVE, ``reopened=True``, remaining unknown) —
    unless O14 routes it to the economic successor instead (014).
    The fill-vs-move distinction is NOT in the fact contract (recorded
    gap) — ACTIVE only says facts were applied.

    ``announced``: the FIRST announcement (message_id, time); a stub
    created by an orphan action fact has ``announced=None`` and
    ``never_announced=True``.

    ``entry_levels``: the current pending entry levels — announcement
    levels, superseded by every entry_change (the which-level gap is
    recorded, not guessed).

    ``remaining_share``: 1.0 at creation; the O2 accounting rules
    consume it; ``None`` = unknown. Only stop_out and exit_final set it
    to 0.0 — an exit_bulk/bulk-keep close leaves it as it stood (the
    spec's exit rules name those two closers only).

    ``position_size_sp``: O14 — the accumulated position size, the SUM
    of all rungs (announcement size, O12 default 1 СП without one, plus
    add-on purchases). ``None`` for a never-announced stub (the base
    rung was never observed — never invented). Engine state only: not
    in the summary, never serialized, never an event field.
    ``remaining_size_sp`` (read-only property) is the share math on
    top of it: ``position_size_sp * remaining_share``, ``None`` when
    either factor is unknown.

    ``closed``: (closer, message_id, time) of the LAST closure.
    """

    deal_id: str
    ticker: str
    side: Side | None = None
    timeframe: str | None = None
    mode: str | None = None
    status: DealStatus = DealStatus.ANNOUNCED
    announced: tuple[int, datetime | None] | None = None
    never_announced: bool = False
    entry_levels: tuple[Level, ...] = ()
    size_directive: int | None = None
    size_report: int | None = None
    position_size_sp: float | None = None
    stop: StopState = field(default_factory=StopState)
    tp_ladder: tuple[TpLevel, ...] = ()
    tp_deferred: bool = False
    takes: tuple[TakeRecord, ...] = ()
    remaining_share: float | None = 1.0
    closed: tuple[str, int, datetime | None] | None = None
    reopened: bool = False
    corrected: bool = False
    re_announced: bool = False

    @property
    def remaining_size_sp(self) -> float | None:
        """O14: position size × remaining share (None if either is)."""
        if self.position_size_sp is None or self.remaining_share is None:
            return None
        return self.position_size_sp * self.remaining_share


@dataclass(frozen=True)
class LedgerSummary:
    """The counts of the integrator corpus check (computed, not stored).

    ``unknown_remaining_deal_ids``: deals that took a share=None take —
    the remaining share became unknown at that point (a later
    exit_final/stop_out close still zeroes it; the take history stands).
    """

    deals_total: int
    announced_deals: int
    never_announced_deals: int
    re_announced_deals: int
    closed_total: int
    closed_bulk_keep: int
    closed_exit_bulk: int
    closed_exit_final: int
    closed_stop_out: int
    open_deal_ids: tuple[str, ...]
    untargeted_count: int
    unknown_remaining_deal_ids: tuple[str, ...]
    unprocessed_message_ids: tuple[int, ...]
