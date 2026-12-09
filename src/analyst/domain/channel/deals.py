"""The deal state the ledger holds (contract §3, LEDGER-1…LEDGER-14).

One tag is one deal life (LEDGER-1): ``announced`` → ``open`` → ``closed``, or ``withdrawn`` when
every pending was cancelled before any fill. The deal carries what the channel stated and what the
ledger inferred, kept apart: the entries with their state and fill provenance (reported or inferred,
LEDGER-2/LEDGER-13), the take plan with exact shares, the stop as the channel last stated or drew it
and the broker's automatic БУ the ledger records after a first take (LEDGER-11), the size allocated
in СП and the remaining fraction of the original position. A deal the ledger never saw announced is
tracked relatively (LEDGER-8): size, entry and timeframe unknown, the remaining fraction relative.

A position group (O14, LEDGER-3) is formed when an add names the open position it extends: the
member's ``extends_deal`` points at the lead, the lead's ``allocated`` is the group's accumulated
size and its ``remaining`` the fraction of it that is free. Position arithmetic acts on the lead.

These dataclasses are the engine's in-memory state, mutable by the engine alone; ``snapshot`` gives
a copy for inspection. Shares and sizes are ``Fraction``, prices ``Decimal`` — never floats.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from fractions import Fraction

from analyst.domain.signals.values import Level, Stop
from analyst.domain.signals.vocabulary import (
    DealStatus,
    EntryState,
    FillProvenance,
    Flag,
    Side,
    TakeState,
)

ONE = Fraction(1)


@dataclass
class Entry:
    """An entry or zone level of a deal with its state (``pending`` | ``filled`` | ``cancelled``).

    ``fill_provenance`` tells how the ledger learned a fill: ``reported`` by an explicit
    ``ENTRY_FILL`` or a market announce, ``inferred`` from a later close (LEDGER-13), ``None`` while
    pending. ``fill_price`` is the price a report or a hand activation names, when it differs.
    """

    level: Level
    state: EntryState
    fact_id: str
    fill_provenance: FillProvenance | None = None
    fill_price: Decimal | None = None

    @property
    def price(self) -> Decimal | None:
        return self.fill_price if self.fill_price is not None else self.level.price


@dataclass
class TakeLevel:
    """A take of the plan with its exact share of the original allocated position (FACT-12)."""

    level: Level
    share: Fraction
    state: TakeState = "active"
    fact_id: str = ""


@dataclass
class DeletedMessage:
    """The delete's log (LEDGER-14, O29): the tombstone, the deals its message fed and the ones closed."""

    message_id: int
    observed_at: datetime
    deals: tuple[str, ...]
    closed: tuple[str, ...]


@dataclass
class Deal:
    tag: str
    status: DealStatus
    side: Side | None = None
    symbol: str | None = None
    quote: str | None = None
    timeframe: str | None = None
    timeframe_message: int | None = None
    """The message that changed the timeframe: each of its results says so (8752)."""
    commodity: bool = False
    flags: tuple[Flag, ...] = ()
    take_deferred: bool = False
    announced: bool = False
    context_before_window: bool = False
    never_announced: bool = False
    allocated: Fraction | None = None
    remaining: Fraction = ONE
    entries: list[Entry] = field(default_factory=list[Entry])
    takes: list[TakeLevel] = field(default_factory=list[TakeLevel])
    stop: Stop | None = None
    auto_bu: Stop | None = None
    auto_bu_suppressed: bool = False
    extends_deal: str | None = None
    contributes: Fraction | None = None
    announce_fingerprint: tuple[object, ...] | None = None
    fact_ids: list[str] = field(default_factory=list[str])
    first_message_id: int | None = None

    @property
    def open_pendings(self) -> list[Entry]:
        """The pending entries — the limit orders the ledger holds open (LEDGER-1, O22)."""
        return [entry for entry in self.entries if entry.state == "pending"]

    @property
    def active_takes(self) -> list[TakeLevel]:
        return [take for take in self.takes if take.state == "active"]

    @property
    def position_sp(self) -> Fraction | None:
        """The position the ledger holds, in СП — ``None`` while the deal is tracked relatively, except
        that nothing remaining is a position of zero whatever the size was (RES-11)."""
        if self.remaining == 0:
            return Fraction(0)
        if self.allocated is None:
            return None
        return self.allocated * self.remaining

    def snapshot(self) -> Deal:
        """A copy with its own lists, for inspection outside the engine."""
        return replace(
            self,
            entries=[replace(entry, level=entry.level) for entry in self.entries],
            takes=[replace(take, level=take.level) for take in self.takes],
            fact_ids=list(self.fact_ids),
        )


def group_members(deals: dict[str, Deal], lead: Deal) -> Iterator[Deal]:
    """The lead and every deal whose ``extends_deal`` chain ends at it (O14)."""
    yield lead
    for deal in deals.values():
        if deal is lead:
            continue
        hop = deal
        seen = {deal.tag}
        while hop.extends_deal is not None and hop.extends_deal in deals and hop.extends_deal not in seen:
            seen.add(hop.extends_deal)
            hop = deals[hop.extends_deal]
        if hop is lead:
            yield deal


__all__ = ["Deal", "DeletedMessage", "Entry", "TakeLevel", "group_members"]
