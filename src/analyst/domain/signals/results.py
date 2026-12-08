from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from typing import Literal

ActionClass = Literal[
    "market entry",
    "deferred entry",
    "entry",
    "pending change",
    "pending cancel",
    "add-on",
    "stop set",
    "stop move to breakeven",
    "breakeven suppression",
    "stop-out",
    "partial take",
    "take-level change",
    "final exit",
    "bulk exit",
]
ENTRY_CLASSES = ("entry", "market entry", "deferred entry")
LevelRole = Literal[
    "entry",
    "take",
    "exit",
    "cancelled entry",
    "placed entry",
    "cancelled take",
]
StopKind = Literal["triggered", "breakeven", "none"]
ShareBase = Literal["size", "position", "remainder", "divided take"]
ExecutionKind = Literal["market", "limit", "not stated"]
ReasonCategory = Literal[
    "voice message",
    "commentary",
    "companion label",
    "outside the vocabulary",
    "edit",
    "delete",
    "unresolved deal",
    "repeated announcement",
]
UncertaintyElement = Literal[
    "deal",
    "action class",
    "levels",
    "execution kind",
    "stop",
    "size",
]
Direction = Literal["long", "short"]


def _require_aware(owner: str, time: datetime) -> None:
    if time.tzinfo is None or time.utcoffset() is None:
        raise ValueError(f"{owner}.time must be timezone-aware")


@dataclass(frozen=True, slots=True)
class Level:
    role: LevelRole
    price: Decimal | None
    share: Fraction | None
    share_base: ShareBase | None


@dataclass(frozen=True, slots=True)
class Stop:
    kind: StopKind
    timeframe: str | None
    level: Decimal | None


@dataclass(frozen=True, slots=True)
class Uncertainty:
    element: UncertaintyElement
    reason: str


@dataclass(frozen=True, slots=True)
class Result:
    deal: str | None
    deals: tuple[str, ...]
    action_class: ActionClass
    source: str
    message_id: int
    time: datetime
    levels: tuple[Level, ...]
    execution_kind: ExecutionKind | None
    stop: Stop | None
    size: Decimal | None
    uncertainty: tuple[Uncertainty, ...]
    redundant_close: bool

    def __post_init__(self) -> None:
        _require_aware("Result", self.time)


@dataclass(frozen=True, slots=True)
class Outcome:
    kind: Literal["no signal", "not processed"]
    reason: ReasonCategory
    source: str
    message_id: int
    time: datetime
    deals: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_aware("Outcome", self.time)
