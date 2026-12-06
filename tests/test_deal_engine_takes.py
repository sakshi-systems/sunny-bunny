from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

from analyst.domain.channel import (
    DealEngine,
    Fact,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    Level,
    Result,
    ShareBase,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"


def take_level(
    price: str | None = None,
    share: Fraction | None = None,
    base: ShareBase | None = None,
) -> Level:
    return Level("take", None if price is None else Decimal(price), share, base)


def entry_level(price: str) -> Level:
    return Level("entry", Decimal(price), None, None)


def make_fact(
    action_class: ActionClass,
    levels: tuple[Level, ...] = (),
    size: Decimal | None = None,
    execution_kind: ExecutionKind | None = None,
) -> Fact:
    return Fact(
        reference=TagReference(TAG, "1000PEPE", "long"),
        action_class=action_class,
        source="channel",
        message_id=8700,
        time=TIME,
        levels=levels,
        size=size,
        execution_kind=execution_kind,
        stop=None,
        timeframe="1D",
        gaps=(),
    )


def step_one(engine: DealEngine, fact: Fact) -> Result:
    (result,) = engine.step([fact])
    assert isinstance(result, Result)
    return result


def market_entry(engine: DealEngine, *take_prices: str) -> Result:
    return step_one(
        engine,
        make_fact(
            "market entry",
            (entry_level("100"), *(take_level(p) for p in take_prices)),
            execution_kind="market",
        ),
    )


def held_takes(engine: DealEngine) -> list[Level]:
    deal = engine.ledger.get(TAG)
    assert deal is not None
    return deal.takes


def test_partial_take_takes_consumed_take_share() -> None:
    """O13, Deal meaning (Takes): a level with no stated share takes the share of the held take the partial take consumes."""
    engine = DealEngine()
    market_entry(engine, "110", "120", "130")
    result = step_one(engine, make_fact("partial take", (take_level("110"),)))
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 3), "position")
    ]
    assert [lv.price for lv in held_takes(engine)] == [
        Decimal("120"),
        Decimal("130"),
    ]


def test_partial_take_carries_consumed_take_base() -> None:
    """O2, Deal meaning (Takes): the consumed take's base carries over with its share, not position."""
    engine = DealEngine()
    market_entry(engine)
    step_one(
        engine,
        make_fact(
            "take-level change",
            (take_level("110", Fraction(1, 2), "remainder"),),
        ),
    )
    result = step_one(engine, make_fact("partial take", (take_level("110"),)))
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 2), "remainder")
    ]
    assert held_takes(engine) == []


def test_partial_take_splits_shares_equally_without_held_take() -> None:
    """O13, Deal meaning (Takes): with no held take, unstated shares split the position equally and sum to exactly 1."""
    engine = DealEngine()
    market_entry(engine)
    two = step_one(
        engine, make_fact("partial take", (take_level("110"), take_level("120")))
    )
    assert [(lv.share, lv.share_base) for lv in two.levels] == [
        (Fraction(1, 2), "position")
    ] * 2
    three = step_one(
        engine,
        make_fact(
            "partial take", (take_level("1"), take_level("2"), take_level("3"))
        ),
    )
    assert [lv.share for lv in three.levels] == [Fraction(1, 3)] * 3
    assert sum((lv.share or Fraction(0) for lv in three.levels), Fraction(0)) == 1


def test_partial_take_keeps_stated_shares() -> None:
    """O2, O14, Deal meaning (Takes): a stated share keeps its value and base."""
    engine = DealEngine()
    market_entry(engine, "110", "120")
    result = step_one(
        engine,
        make_fact(
            "partial take",
            (take_level("110", Fraction(1, 3), "position"),),
        ),
    )
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 3), "position")
    ]
    remainder = step_one(
        engine,
        make_fact(
            "partial take",
            (take_level("120", Fraction(1, 2), "remainder"),),
        ),
    )
    assert [(lv.share, lv.share_base) for lv in remainder.levels] == [
        (Fraction(1, 2), "remainder")
    ]


def test_partial_take_consumes_one_take_per_level() -> None:
    """O13, Deal meaning (Takes): each level consumes one held take, so two price-only levels take 1/3 each and leave one take."""
    engine = DealEngine()
    market_entry(engine, "110", "120", "130")
    result = step_one(
        engine, make_fact("partial take", (take_level("110"), take_level("120")))
    )
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 3), "position")
    ] * 2
    assert [lv.price for lv in held_takes(engine)] == [Decimal("130")]


def test_partial_take_splits_levels_beyond_held_takes() -> None:
    """O2, O13, Deal meaning (Takes): a level beyond the held takes splits equally among the levels beyond, on base position."""
    engine = DealEngine()
    market_entry(engine)
    step_one(
        engine,
        make_fact(
            "take-level change",
            (take_level("110", Fraction(1, 2), "remainder"),),
        ),
    )
    result = step_one(
        engine, make_fact("partial take", (take_level("110"), take_level("120")))
    )
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 2), "remainder"),
        (Fraction(1), "position"),
    ]
    assert held_takes(engine) == []


def test_partial_take_stated_share_still_consumes_its_take() -> None:
    """O2, Deal meaning (Takes): a level that states its share keeps it and still consumes its paired take."""
    engine = DealEngine()
    market_entry(engine, "110", "120", "130")
    result = step_one(
        engine,
        make_fact(
            "partial take",
            (take_level("110", Fraction(1, 4), "position"), take_level("120")),
        ),
    )
    assert [(lv.share, lv.share_base) for lv in result.levels] == [
        (Fraction(1, 4), "position"),
        (Fraction(1, 3), "position"),
    ]
    assert [lv.price for lv in held_takes(engine)] == [Decimal("130")]


def test_divided_take_replaces_earlier_take() -> None:
    """O13a: a divided take's halves keep base divided take and replace the earlier take."""
    engine = DealEngine()
    market_entry(engine, "110")
    halves = (
        take_level("108", Fraction(1, 2), "divided take"),
        take_level("112", Fraction(1, 2), "divided take"),
    )
    result = step_one(engine, make_fact("take-level change", halves))
    assert result.levels == halves
    assert held_takes(engine) == list(halves)


def test_take_closed_by_hand_cancels_first_take() -> None:
    """O9: a market partial take with no levels cancels the first take and adds a market take."""
    engine = DealEngine()
    market_entry(engine, "110", "120")
    result = step_one(
        engine, make_fact("partial take", (), execution_kind="market")
    )
    assert result.levels == (
        Level("cancelled take", Decimal("110"), Fraction(1, 2), "position"),
        Level("take", None, Fraction(1, 2), "position"),
    )
    assert result.execution_kind == "market"
    assert [lv.price for lv in held_takes(engine)] == [Decimal("120")]


def test_take_closed_by_hand_without_takes() -> None:
    """O9, Deal meaning (Tags with no open deal): no known take leaves an uncertain bare take."""
    engine = DealEngine()
    market_entry(engine)
    result = step_one(
        engine, make_fact("partial take", (), execution_kind="market")
    )
    assert result.levels == (Level("take", None, None, None),)
    assert [item.element for item in result.uncertainty] == ["levels"]
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.first_take_made


def test_takes_set_after_no_take_announcement() -> None:
    """O3: a take-level change fills an empty takes list with equal shares and no other element."""
    engine = DealEngine()
    market_entry(engine)
    result = step_one(
        engine,
        make_fact("take-level change", (take_level("110"), take_level("120"))),
    )
    assert [(lv.price, lv.share, lv.share_base) for lv in result.levels] == [
        (Decimal("110"), Fraction(1, 2), "position"),
        (Decimal("120"), Fraction(1, 2), "position"),
    ]
    assert held_takes(engine) == list(result.levels)
    assert result.execution_kind is None
    assert result.stop is None
    assert result.size is None
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert not deal.first_take_made


def test_moved_take_replaces_and_is_cancelled_later() -> None:
    """O8: a moved take replaces the earlier one, and a later hand-closed take cancels the new price."""
    engine = DealEngine()
    market_entry(engine, "100")
    step_one(engine, make_fact("take-level change", (take_level("105"),)))
    assert [lv.price for lv in held_takes(engine)] == [Decimal("105")]
    result = step_one(
        engine, make_fact("partial take", (), execution_kind="market")
    )
    assert result.levels[0].role == "cancelled take"
    assert result.levels[0].price == Decimal("105")


def test_partial_take_size() -> None:
    """Result contract: a stated size is carried, an unstated one stays None."""
    engine = DealEngine()
    market_entry(engine, "110", "120")
    sized = step_one(
        engine,
        make_fact("partial take", (take_level("110"),), size=Decimal("2")),
    )
    assert sized.size == Decimal("2")
    bare = step_one(engine, make_fact("partial take", (take_level("120"),)))
    assert bare.size is None


def test_first_take_made_and_takes_consumed() -> None:
    """Deal meaning (Takes): each ordinary partial take counts and removes one held take."""
    engine = DealEngine()
    market_entry(engine, "110", "120", "130")
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert not deal.first_take_made
    step_one(engine, make_fact("partial take", (take_level("110"),)))
    assert deal.first_take_made
    assert len(deal.takes) == 2
    step_one(engine, make_fact("partial take", (take_level("120"),)))
    assert deal.first_take_made
    assert len(deal.takes) == 1


def test_take_closed_by_hand_after_pending_change() -> None:
    """O9: a pending change with no take levels leaves the held take, which the hand-closed take cancels."""
    engine = DealEngine()
    step_one(
        engine,
        make_fact(
            "deferred entry",
            (entry_level("100"), take_level("110", Fraction(1, 4), "position")),
        ),
    )
    step_one(engine, make_fact("pending change", (entry_level("99"),)))
    result = step_one(
        engine, make_fact("partial take", (), execution_kind="market")
    )
    assert result.levels[0] == Level(
        "cancelled take", Decimal("110"), Fraction(1, 4), "position"
    )
