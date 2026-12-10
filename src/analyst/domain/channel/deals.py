"""The deal state the ledger holds (contract §3, LEDGER-1…LEDGER-14).

One tag is one deal life (LEDGER-1): ``announced`` → ``open`` → ``closed``, or ``withdrawn`` when
every pending was cancelled before any fill. The deal carries what the channel stated and what the
ledger inferred, kept apart: the entries with their state and fill provenance (reported or inferred,
LEDGER-2/LEDGER-13), the take plan with exact shares, the stop as the channel last stated or drew it
(O31: never one presumed from the broker's law), the size allocated in СП and the remaining fraction
of the original position. A deal is born only from its announce (LEDGER-8, O32): a tag first met
through an action gets no ``Deal`` at all — the engine emits the unborn-deal record for the action.

A position group (O14, LEDGER-3) is formed when an add names the open position it extends: the
member's ``extends_deal`` points at the lead, the lead's ``allocated`` is the group's accumulated
size and its ``remaining`` the fraction of it that is free. Position arithmetic acts on the lead.
A member whose own tag was never born in the engine (8804 under ``btc_l_22``, whose announce lies
before the window) carries the standing marker that says so (``context_before_window`` or
``never_announced_deal``) and a placeholder life state: the group's life is the lead's, and the
engine reports the lead's state for every result under the member's tag.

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
    """A take of the plan with its exact share of the original allocated position (FACT-12). ``filled`` is
    the share of it a close already took: a close smaller than the take's share leaves the take active
    with its remainder — the channel keeps the line drawn and what is left of the level is still a take
    (9175) — so the share a close can still take is ``share - filled``, and ``state`` goes ``filled`` when
    nothing of it is left."""

    level: Level
    share: Fraction
    state: TakeState = "active"
    fact_id: str = ""
    filled: Fraction = Fraction(0)

    @property
    def remaining_share(self) -> Fraction:
        """What a close can still take of this take: its share less what a close already filled."""
        return self.share - self.filled


@dataclass
class DeletedMessage:
    """The delete's log (LEDGER-14, O29, O40): the tombstone, the deals its message fed, the ones it closed and
    the ones whose pendings it withdrew."""

    message_id: int
    observed_at: datetime
    deals: tuple[str, ...]
    closed: tuple[str, ...]
    withdrawn: tuple[str, ...] = ()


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
    """True once the engine saw the deal's announce — the only way a deal is born (O32)."""

    context_before_window: bool = False
    """The tag's announce lies before the first observation the engine saw, so the tag was never born
    here: raised on the unborn-deal record of an action under it, and on the results an add that
    extends a born position lets through under the tag (LEDGER-8)."""

    never_announced: bool = False
    """As ``context_before_window``, for a tag with no announce anywhere in the observations."""
    allocated: Fraction | None = None
    remaining: Fraction = ONE
    entries: list[Entry] = field(default_factory=list[Entry])
    takes: list[TakeLevel] = field(default_factory=list[TakeLevel])
    stop: Stop | None = None
    """The stop as the channel last stated or drew it (RES-6, O31); none when the channel gave none."""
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
        """The position the ledger holds, in СП — ``None`` while nothing is allocated, except that
        nothing remaining is a position of zero whatever the size was (RES-11)."""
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
