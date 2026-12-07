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
    """What a row's wording gives at the messages the docs table cites.

    `at` gives the literal for an export message where the row's slot or
    qualifier states a different value than `fact` does.
    """

    fact: ExpectedFact
    no_fact_at: tuple[int, ...] = ()
    at: tuple[tuple[int, ExpectedFact], ...] = ()


def _take(
    share: Fraction | None,
    base: ShareBase,
    *,
    price: Decimal | None = None,
    kind: ExecutionKind = "not stated",
) -> ExpectedFact:
    """A partial take with no size and no stop; the gap goes with kind `not stated`."""
    levels = (
        ()
        if share is None
        else (ExpectedLevel(role="take", price=price, share=share, share_base=base),)
    )
    return ExpectedFact(
        action_class="partial take",
        execution_kind=kind,
        size=None,
        levels=levels,
        stop=None,
        gaps=("execution kind",) if kind == "not stated" else (),
    )


def _exit(
    base: ShareBase,
    *,
    price: Decimal | None = None,
    kind: ExecutionKind = "not stated",
) -> ExpectedFact:
    """A final exit with no size and no stop; the gap goes with kind `not stated`."""
    return ExpectedFact(
        action_class="final exit",
        execution_kind=kind,
        size=None,
        levels=(
            ExpectedLevel(role="exit", price=price, share=Fraction(1), share_base=base),
        ),
        stop=None,
        gaps=("execution kind",) if kind == "not stated" else (),
    )


def _suppression() -> ExpectedFact:
    """A breakeven suppression: the take is made and no stop is stated."""
    return ExpectedFact(
        action_class="breakeven suppression",
        execution_kind=None,
        size=None,
        levels=(),
        stop=None,
        gaps=(),
    )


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
    "закрыл ⟨N⟩/⟨M⟩": Expectation(
        _take(Fraction(2, 3), "position"),
        at=((9207, _take(Fraction(1, 3), "position")),),
    ),
    "закрыл еще ⟨N⟩/⟨M⟩": Expectation(_take(Fraction(1, 3), "position")),
    "закрыл ⟨P⟩% позы": Expectation(
        _take(Fraction(3, 4), "position"),
        at=((9068, _take(Fraction(4, 5), "position")),),
    ),
    "закрыл еще треть": Expectation(_take(Fraction(1, 3), "position")),
    "закрыл половину": Expectation(
        _take(Fraction(1, 2), "position"),
        at=((8832, _take(Fraction(1, 2), "position", price=Decimal("4540"))),),
    ),
    "закрыл половину остатка": Expectation(_take(Fraction(1, 2), "remainder")),
    "по текущим": Expectation(
        _take(Fraction(1, 3), "position", kind="market"),
        at=((9233, _take(Fraction(1, 2), "remainder", kind="market")),),
    ),
    "Без БУ пока что": Expectation(_suppression()),
    "Без БУ пока": Expectation(_suppression()),
    "Пока что без БУ": Expectation(_suppression()),
    "закрыл в микро-профит": Expectation(_exit("position")),
    "этого лонга": Expectation(
        _exit("remainder"),
        at=((9199, _take(Fraction(1, 2), "position")),),
    ),
    "закрыл остаток": Expectation(_exit("remainder")),
    "закрыл остаток по текущим": Expectation(_exit("remainder", kind="market")),
    "закрыл остаток в текущий профит": Expectation(_exit("remainder")),
    "закрыл в оставшийся профит": Expectation(_exit("remainder")),
    "закрыл все в остаточный профит": Expectation(_exit("remainder")),
    "закрыл финальный тейк": Expectation(_exit("remainder")),
    "закрыл последний тейк": Expectation(_exit("remainder")),
    "прошил финальный тейк": Expectation(_exit("remainder")),
    "закрыл его руками": Expectation(_exit("remainder", kind="market")),
    "Закрыл эти лонги": Expectation(_exit("remainder")),
}
