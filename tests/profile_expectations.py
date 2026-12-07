"""Literal expectations of the first channel's table rows, keyed by wording.

Each literal is written from the docs table and never read from the profile's
rows: values copied from the code make a check agree with the code whatever the
code does. A key is a docs wording as the table quotes it, slots included.
"""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    LevelRole,
    ShareBase,
    StopKind,
    UncertaintyElement,
)


@dataclass(frozen=True, slots=True)
class ExpectedLevel:
    role: LevelRole
    price: Decimal | None
    share: Fraction | None
    share_base: ShareBase | None


@dataclass(frozen=True, slots=True)
class ExpectedStop:
    kind: StopKind
    level: Decimal | None


@dataclass(frozen=True, slots=True)
class ExpectedFact:
    action_class: ActionClass
    execution_kind: ExecutionKind | None
    size: Decimal | None
    levels: tuple[ExpectedLevel, ...]
    stop: ExpectedStop | None
    gaps: tuple[UncertaintyElement, ...]


@dataclass(frozen=True, slots=True)
class Expectation:
    fact: ExpectedFact
    no_fact_at: tuple[int, ...] = ()


EXPECTED: dict[str, Expectation] = {
    "Поставил новую отложку по дневке": Expectation(
        ExpectedFact(
            action_class="deferred entry",
            execution_kind="limit",
            size=None,
            levels=(),
            stop=None,
            gaps=("levels", "stop"),
        ),
        no_fact_at=(8723,),
    ),
    "снова поменял отложку": Expectation(
        ExpectedFact(
            action_class="pending change",
            execution_kind="limit",
            size=None,
            levels=(),
            stop=None,
            gaps=("levels",),
        )
    ),
}
