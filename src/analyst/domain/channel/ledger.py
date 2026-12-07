"""The deal ledger: what the engine remembers of each deal between observations.

A deal's state is the engine's own reconstruction from the facts it has seen, never broker
position truth. Sizes and remainders are exact fractions: ``accumulated_size`` is the position in
standard units after every add-on, ``remaining`` the part of it still open, so an exit percentage
is always ``share ÷ remaining``. A deal the window never announced is created pre-existing with
an unknown original size of one unit and a remainder of one.
"""

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Literal

from analyst.domain.channel.facts import Instrument, Level
from analyst.domain.format import format_decimal, format_fraction
from analyst.domain.signals.results import (
    DealStateView,
    LevelView,
    StopKindView,
    TakeView,
)
from analyst.domain.vocabulary import DealStatus, LevelSource, Side, StopKind

ONE = Fraction(1)


@dataclass(slots=True)
class TakeState:
    """One take level as the ledger holds it.

    ``index`` is the take's 1-based position when it was set and never shifts: a cancelled take
    keeps its place so that «первый тейк закрыл вручную» can still exit with its share (O9).
    ``share`` is the take's share of the accumulated position, ``None`` when unknown.
    """

    index: int
    price: str | None
    share: Fraction | None
    source: LevelSource | None
    on: Literal["remainder"] | None = None
    cancelled: bool = False
    filled: bool = False

    @property
    def live(self) -> bool:
        return not self.cancelled and not self.filled

    def view(self) -> TakeView:
        return TakeView(
            price=self.price,
            share_of_original=format_fraction(self.share) if self.share is not None else None,
            source=self.source,
            on=self.on,
        )


@dataclass(slots=True)
class StopState:
    """The deal's stop as last stated: how it acts, its price, where the price is from."""

    kind: StopKind
    price: str | None
    source: LevelSource | None

    def view(self) -> StopKindView:
        return StopKindView(kind=self.kind, price=self.price, source=self.source)


@dataclass(slots=True)
class PendingFill:
    """An activation the message's own exit absorbs: the exit carries the fill evidence instead.

    ``filled_on`` is the day the message says the fill happened (a late report, O26), kept so the
    exit can name it.
    """

    price: str | None
    manual: bool
    reported_late: bool
    filled_on: str | None = None


@dataclass(slots=True)
class DealState:
    """One deal life under one tag."""

    deal_id: str
    side: Side | None = None
    instrument: Instrument = Instrument()
    announced: bool = False
    """False for a deal the window never announced: created pre-existing by its first activity."""

    status: DealStatus = "open"
    withdrawn_once: bool = False
    """Every pending was cancelled before a fill was proven (O22, O23)."""

    fill_inferred: bool = False
    """The fill is known only from an exit or a status list, never reported (U-ACTIVATION-INFERRED)."""

    accumulated_size: Fraction = ONE
    remaining: Fraction = ONE
    open_levels: list[Level] = field(default_factory=list[Level])
    takes: list[TakeState] = field(default_factory=list[TakeState])
    stop: StopState | None = None
    auto_bu_withheld: bool = False
    take_taken: bool = False
    pending_fill: PendingFill | None = None
    announced_by: int | None = None
    """The message whose announcement began this life."""

    last_message: int | None = None
    """The last message that acted on the deal: what tells an immediate re-post from a 📌 that follows activity."""

    def take_at(self, index: int) -> TakeState | None:
        """The take with this 1-based index, cancelled or not, when the ledger knows it."""
        for take in self.takes:
            if take.index == index:
                return take
        return None

    def live_takes(self) -> tuple[TakeState, ...]:
        return tuple(take for take in self.takes if take.live)

    def view(self) -> DealStateView:
        return DealStateView(
            status=self.status,
            remaining=format_decimal(self.remaining),
            accumulated_size=format_decimal(self.accumulated_size),
            open_levels=tuple(LevelView.of(level) for level in self.open_levels),
            takes=tuple(take.view() for take in self.live_takes()),
            stop=self.stop.view() if self.stop is not None else None,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class DealSummary:
    """A deal as the snapshot lists it."""

    deal_id: str
    side: Side | None
    ticker: str | None
    status: DealStatus
    remaining: str
    accumulated_size: str


@dataclass(frozen=True, slots=True, kw_only=True)
class LedgerSnapshot:
    """The ledger at one moment: open positions, unfilled pendings, closed deals and withdrawn count.

    Pendings are blueprints, not positions (O22), so they are listed apart from open deals.
    """

    open: tuple[DealSummary, ...]
    announced: tuple[DealSummary, ...]
    closed: tuple[DealSummary, ...]
    withdrawn: int


def summarize(state: DealState) -> DealSummary:
    return DealSummary(
        deal_id=state.deal_id,
        side=state.side,
        ticker=state.instrument.ticker,
        status=state.status,
        remaining=format_decimal(state.remaining),
        accumulated_size=format_decimal(state.accumulated_size),
    )
