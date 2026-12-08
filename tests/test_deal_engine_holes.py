from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from itertools import count
from typing import Literal

from analyst.domain.channel import (
    BulkReference,
    DealEngine,
    Fact,
    FactStop,
    MissedMessage,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
    Direction,
    ExecutionKind,
    Level,
    Outcome,
    Result,
    Uncertainty,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
PEPE = "1000PEPE"
BTC = "BTC"
TAG_A = "1000pepe_l_25"
BTC_L = "btc_l_5"

Selector = Literal["named tickers", "tickers by exception", "all remaining pendings"]

_ids = count(1000)


def make_fact(
    action_class: ActionClass,
    reference: TagReference | ReplyReference | BulkReference,
    message_id: int | None = None,
    size: Decimal | None = None,
    levels: tuple[Level, ...] = (),
    stop: FactStop | None = None,
    execution_kind: ExecutionKind | None = None,
    timeframe: str | None = "1D",
) -> Fact:
    return Fact(
        reference=reference,
        action_class=action_class,
        source="channel",
        message_id=next(_ids) if message_id is None else message_id,
        time=TIME,
        levels=levels,
        size=size,
        execution_kind=execution_kind,
        stop=stop,
        timeframe=timeframe,
        gaps=(),
    )


def tag_fact(
    action_class: ActionClass,
    tag: str = TAG_A,
    ticker: str = PEPE,
    direction: Direction = "long",
    message_id: int | None = None,
    size: Decimal | None = None,
    levels: tuple[Level, ...] = (),
    stop: FactStop | None = None,
    execution_kind: ExecutionKind | None = None,
) -> Fact:
    return make_fact(
        action_class,
        TagReference(tag, ticker, direction),
        message_id=message_id,
        size=size,
        levels=levels,
        stop=stop,
        execution_kind=execution_kind,
    )


def bulk_fact(
    action_class: ActionClass,
    selector: Selector,
    tickers: tuple[str, ...] = (),
    direction: Direction | None = "long",
    execution_kind: ExecutionKind | None = None,
) -> Fact:
    return make_fact(
        action_class,
        BulkReference(selector, tickers, direction),
        execution_kind=execution_kind,
    )


def entry_level(price: str = "100") -> Level:
    return Level("entry", Decimal(price), None, None)


def step_one(engine: DealEngine, fact: Fact) -> Result:
    (result,) = engine.step([fact])
    assert isinstance(result, Result)
    return result


def open_deal(
    engine: DealEngine,
    tag: str = TAG_A,
    ticker: str = PEPE,
    direction: Direction = "long",
    message_id: int | None = None,
) -> None:
    step_one(
        engine,
        tag_fact(
            "market entry",
            tag=tag,
            ticker=ticker,
            direction=direction,
            message_id=message_id,
            size=Decimal(3),
            levels=(entry_level(),),
            stop=FactStop("triggered", Decimal("90")),
            execution_kind="market",
        ),
    )


def open_pending_deal(
    engine: DealEngine,
    tag: str,
    ticker: str = PEPE,
    direction: Direction = "long",
) -> None:
    step_one(
        engine,
        tag_fact(
            "deferred entry",
            tag=tag,
            ticker=ticker,
            direction=direction,
            size=Decimal(3),
            levels=(entry_level(),),
            stop=FactStop("triggered", Decimal("90")),
        ),
    )


def close_deal(engine: DealEngine, tag: str, direction: Direction = "long") -> None:
    step_one(
        engine,
        tag_fact(
            "final exit",
            tag=tag,
            direction=direction,
            levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
            execution_kind="market",
        ),
    )


def missed(
    *references: TagReference | ReplyReference, message_id: int | None = None
) -> MissedMessage:
    outcome = Outcome(
        kind="not processed",
        reason="outside the vocabulary",
        source="channel",
        message_id=next(_ids) if message_id is None else message_id,
        time=TIME,
    )
    return MissedMessage(outcome, references)


HOLE = "an earlier message of this deal was not processed"


def hole(engine: DealEngine, tag: str, ticker: str, direction: Direction) -> None:
    engine.step_missed(missed(TagReference(tag, ticker, direction)))


def test_remainder_partial_take_is_marked() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "partial take",
            levels=(Level("take", Decimal("120"), Fraction(1, 2), "remainder"),),
        ),
    )

    assert result.uncertainty == (Uncertainty("levels", HOLE),)


def test_stop_out_without_stated_stop_marks_stop_and_levels() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "stop-out",
            levels=(Level("exit", Decimal("90"), Fraction(1), "remainder"),),
        ),
    )

    assert result.uncertainty == (
        Uncertainty("stop", HOLE),
        Uncertainty("levels", HOLE),
    )


def test_stop_out_stating_its_stop_marks_only_levels() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "stop-out",
            levels=(Level("exit", Decimal("90"), Fraction(1), "remainder"),),
            stop=FactStop("breakeven", None),
        ),
    )

    assert result.uncertainty == (Uncertainty("levels", HOLE),)


def test_remainder_take_level_change_is_marked() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "take-level change",
            levels=(Level("take", Decimal("130"), Fraction(1), "remainder"),),
        ),
    )

    assert result.uncertainty == (Uncertainty("levels", HOLE),)


def test_pending_change_without_stated_stop_marks_stop() -> None:
    engine = DealEngine()
    open_pending_deal(engine, TAG_A)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "pending change",
            levels=(Level("placed entry", Decimal("95"), None, None),),
        ),
    )

    assert result.uncertainty == (Uncertainty("stop", HOLE),)


def test_pending_change_stating_a_stop_is_not_marked() -> None:
    engine = DealEngine()
    open_pending_deal(engine, TAG_A)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "pending change",
            levels=(Level("placed entry", Decimal("95"), None, None),),
            stop=FactStop("triggered", Decimal("85")),
        ),
    )

    assert result.uncertainty == ()


def test_redundant_close_marks_deal_and_levels() -> None:
    engine = DealEngine()
    open_deal(engine)
    close_deal(engine, TAG_A)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "final exit",
            levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
            execution_kind="market",
        ),
    )

    assert result.redundant_close is True
    assert result.uncertainty == (
        Uncertainty("deal", HOLE),
        Uncertainty("levels", HOLE),
    )


def test_position_based_partial_take_is_not_marked() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "partial take",
            levels=(Level("take", Decimal("120"), Fraction(1, 2), "position"),),
        ),
    )

    assert result.uncertainty == ()


def test_deal_without_a_hole_is_not_marked() -> None:
    engine = DealEngine()
    open_deal(engine)

    result = step_one(
        engine,
        tag_fact(
            "partial take",
            levels=(Level("take", Decimal("120"), Fraction(1, 2), "remainder"),),
        ),
    )

    assert result.uncertainty == ()


def test_bulk_exit_over_a_holed_deal_carries_no_mark() -> None:
    engine = DealEngine()
    open_deal(engine)
    open_deal(engine, BTC_L, BTC)
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(engine, bulk_fact("bulk exit", "named tickers", (PEPE, BTC)))

    assert result.deals == (TAG_A, BTC_L)
    assert result.uncertainty == ()


def test_an_existing_reason_is_kept() -> None:
    engine = DealEngine()
    step_one(
        engine,
        tag_fact(
            "take-level change",
            levels=(Level("take", Decimal("130"), None, None),),
        ),
    )
    hole(engine, TAG_A, PEPE, "long")

    result = step_one(
        engine,
        tag_fact(
            "stop-out",
            levels=(Level("exit", Decimal("90"), Fraction(1), "remainder"),),
        ),
    )

    assert result.uncertainty == (
        Uncertainty("stop", "the deal holds no known stop"),
        Uncertainty("levels", HOLE),
    )


def test_the_mark_is_per_fact_within_one_message() -> None:
    engine = DealEngine()
    open_deal(engine)
    open_deal(engine, BTC_L, BTC)
    hole(engine, TAG_A, PEPE, "long")
    take = (Level("take", Decimal("120"), Fraction(1, 2), "remainder"),)

    first, second = engine.step(
        [
            tag_fact("partial take", TAG_A, PEPE, message_id=5000, levels=take),
            tag_fact("partial take", BTC_L, BTC, message_id=5000, levels=take),
        ]
    )

    assert isinstance(first, Result)
    assert isinstance(second, Result)
    assert first.uncertainty == (Uncertainty("levels", HOLE),)
    assert second.uncertainty == ()


def test_an_outcome_is_never_marked() -> None:
    engine = DealEngine()
    open_deal(engine)
    hole(engine, TAG_A, PEPE, "long")

    (outcome,) = engine.step(
        [
            tag_fact(
                "market entry",
                message_id=6000,
                size=Decimal(3),
                levels=(entry_level(),),
                stop=FactStop("triggered", Decimal("90")),
                execution_kind="market",
            )
        ]
    )

    assert outcome == Outcome(
        kind="not processed",
        reason="repeated announcement",
        source="channel",
        message_id=6000,
        time=TIME,
        deals=(TAG_A,),
    )
