from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from analyst.domain.signals import (
    ActionClass,
    Direction,
    ExecutionKind,
    Level,
    Outcome,
    StopKind,
    Uncertainty,
)


@dataclass(frozen=True, slots=True)
class TagReference:
    tag: str
    ticker: str
    direction: Direction


@dataclass(frozen=True, slots=True)
class ReplyReference:
    message_id: int


@dataclass(frozen=True, slots=True)
class MissedMessage:
    outcome: Outcome
    references: tuple[TagReference | ReplyReference, ...]


@dataclass(frozen=True, slots=True)
class BulkReference:
    selector: Literal["named tickers", "tickers by exception", "all remaining pendings"]
    tickers: tuple[str, ...]
    direction: Direction | None


@dataclass(frozen=True, slots=True)
class FactStop:
    kind: StopKind
    level: Decimal | None


@dataclass(frozen=True, slots=True)
class Fact:
    reference: TagReference | ReplyReference | BulkReference
    action_class: ActionClass
    source: str
    message_id: int
    time: datetime
    levels: tuple[Level, ...]
    size: Decimal | None
    execution_kind: ExecutionKind | None
    stop: FactStop | None
    timeframe: str | None
    gaps: tuple[Uncertainty, ...]

    def __post_init__(self) -> None:
        if self.time.tzinfo is None or self.time.utcoffset() is None:
            raise ValueError("Fact.time must be timezone-aware")
