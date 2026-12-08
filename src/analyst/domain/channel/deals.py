from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

from analyst.domain.signals import Direction, Level, Stop


@dataclass(slots=True)
class Deal:
    tag: str
    ticker: str
    direction: Direction
    timeframe: str | None
    state: Literal["open", "closed"]
    position: Decimal | None
    prior_unknown: bool
    stop: Stop | None
    serial: int
    pendings: list[Level] = field(default_factory=list[Level])
    entries: list[Level] = field(default_factory=list[Level])
    takes: list[Level] = field(default_factory=list[Level])
    entered: bool = False
    first_take_made: bool = False
    breakeven_suppressed: bool = False
    hole: bool = False

    def cancel_pendings(self, prices: Sequence[Decimal] | None) -> list[Level]:
        """Remove and return the named pendings, or all of them when `prices` is None."""
        if prices is None:
            removed, self.pendings = self.pendings, []
            return removed
        removed: list[Level] = []
        kept: list[Level] = []
        for pending in self.pendings:
            hit = pending.price is not None and pending.price in prices
            (removed if hit else kept).append(pending)
        self.pendings = kept
        return removed

    def add_steps(self, levels: Sequence[Level], size: Decimal, pending: bool) -> None:
        """Join the steps of an add-on: levels go to pendings or entries, size to the position."""
        if pending:
            self.pendings.extend(levels)
        else:
            self.entries.extend(levels)
            self.entered = True
        if self.position is not None:
            self.position = self.position + size

    def close_if_spent(self) -> None:
        """Close a deal known from its start that never entered and holds no pending."""
        if not self.prior_unknown and not self.entered and not self.pendings:
            self.close()

    def close(self) -> None:
        """Close the deal: a closed deal holds no live pendings."""
        self.state = "closed"
        self.pendings = []

    def replace_pendings(self, placed: Sequence[Level]) -> None:
        self.pendings = list(placed)

    def make_take(self) -> Level | None:
        """Count a take: remove and return the first held take, if any, and mark the first take made."""
        self.first_take_made = True
        if not self.takes:
            return None
        return self.takes.pop(0)

    def restate(self, takes: Sequence[Level] | None, stop: Stop | None) -> None:
        """Replace takes and stop where stated; None leaves the field as held."""
        if takes is not None:
            self.takes = list(takes)
        if stop is not None:
            self.stop = stop

    def set_stop(self, stop: Stop) -> None:
        """Hold the stop as stated, including a stop of kind none."""
        self.stop = stop

    def move_to_breakeven(self, level: Decimal | None) -> None:
        """Replace the stop with a breakeven stop at `level`, None when no level is known."""
        self.stop = Stop("breakeven", None, level)

    def suppress_breakeven(self) -> None:
        """Forbid the automatic move to breakeven after the first take."""
        self.breakeven_suppressed = True

    def record_hole(self) -> None:
        """Mark that a message of this deal was not processed."""
        self.hole = True

    def move_after_first_take(self) -> None:
        """Move a triggered stop to breakeven once the first take is made, unless suppressed."""
        if (
            self.first_take_made
            and not self.breakeven_suppressed
            and self.stop is not None
            and self.stop.kind == "triggered"
        ):
            self.move_to_breakeven(None)


class DealLedger:
    def __init__(self) -> None:
        self._deals: dict[str, Deal] = {}
        self._record: dict[int, list[Deal]] = {}
        self._next_serial = 0

    def _take_serial(self) -> int:
        serial = self._next_serial
        self._next_serial += 1
        return serial

    def get(self, tag: str) -> Deal | None:
        return self._deals.get(tag)

    def deals(self) -> tuple[Deal, ...]:
        return tuple(self._deals.values())

    def record(self, message_id: int, deals: Sequence[Deal]) -> None:
        """Add the deals a message concerned to its entry, once per deal serial."""
        if not deals:
            return
        concerned = self._record.setdefault(message_id, [])
        for deal in deals:
            if all(held.serial != deal.serial for held in concerned):
                concerned.append(deal)

    def concerned(self, message_id: int) -> tuple[Deal, ...]:
        """The deals recorded for the message id, empty for an unrecorded id."""
        return tuple(self._record.get(message_id, ()))

    def message_record(self) -> dict[int, tuple[int, ...]]:
        """A snapshot from message id to the serials of the deals it concerned."""
        return {
            message_id: tuple(deal.serial for deal in deals)
            for message_id, deals in self._record.items()
        }

    def open_deals(self) -> tuple[Deal, ...]:
        """The open deals in the order they were opened."""
        return tuple(
            sorted(
                (deal for deal in self._deals.values() if deal.state == "open"),
                key=lambda deal: deal.serial,
            )
        )

    def latest_open(self, ticker: str, direction: Direction) -> Deal | None:
        """The open deal of the ticker and direction with the highest serial, if any."""
        latest: Deal | None = None
        for deal in self._deals.values():
            if (
                deal.state == "open"
                and deal.ticker == ticker
                and deal.direction == direction
                and (latest is None or deal.serial > latest.serial)
            ):
                latest = deal
        return latest

    def open(
        self,
        tag: str,
        ticker: str,
        direction: Direction,
        timeframe: str | None,
        position: Decimal | None,
        stop: Stop | None,
        pendings: tuple[Level, ...],
        entries: tuple[Level, ...],
        takes: tuple[Level, ...],
        entered: bool,
    ) -> Deal:
        deal = Deal(
            tag=tag,
            ticker=ticker,
            direction=direction,
            timeframe=timeframe,
            state="open",
            position=position,
            prior_unknown=False,
            stop=stop,
            serial=self._take_serial(),
            pendings=list(pendings),
            entries=list(entries),
            takes=list(takes),
            entered=entered,
        )
        self._deals[tag] = deal
        return deal

    def create_unknown(
        self,
        tag: str,
        ticker: str,
        direction: Direction,
        timeframe: str | None,
    ) -> Deal:
        deal = Deal(
            tag=tag,
            ticker=ticker,
            direction=direction,
            timeframe=timeframe,
            state="open",
            position=None,
            prior_unknown=True,
            stop=None,
            serial=self._take_serial(),
        )
        self._deals[tag] = deal
        return deal
