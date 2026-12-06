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
    pendings: list[Level] = field(default_factory=list[Level])
    entries: list[Level] = field(default_factory=list[Level])
    takes: list[Level] = field(default_factory=list[Level])


class DealLedger:
    def __init__(self) -> None:
        self._deals: dict[str, Deal] = {}

    def get(self, tag: str) -> Deal | None:
        return self._deals.get(tag)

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
            pendings=list(pendings),
            entries=list(entries),
            takes=list(takes),
        )
        self._deals[tag] = deal
        return deal
