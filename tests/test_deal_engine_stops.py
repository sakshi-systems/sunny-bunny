from datetime import datetime, timedelta, timezone
from decimal import Decimal

from analyst.domain.channel import (
    DealEngine,
    Fact,
    FactStop,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    Level,
    Result,
    Stop,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"


def make_fact(
    action_class: ActionClass,
    levels: tuple[Level, ...] = (),
    execution_kind: ExecutionKind | None = None,
    stop: FactStop | None = None,
    timeframe: str | None = "1D",
) -> Fact:
    return Fact(
        reference=TagReference(TAG, "1000PEPE", "long"),
        action_class=action_class,
        source="channel",
        message_id=8700,
        time=TIME,
        levels=levels,
        size=None,
        execution_kind=execution_kind,
        stop=stop,
        timeframe=timeframe,
        gaps=(),
    )


def step_one(engine: DealEngine, fact: Fact) -> Result:
    (result,) = engine.step([fact])
    assert isinstance(result, Result)
    return result


def open_deal(
    engine: DealEngine,
    stop: FactStop | None = FactStop("triggered", Decimal("90")),
    timeframe: str | None = "1D",
) -> None:
    step_one(
        engine,
        make_fact(
            "market entry",
            (
                Level("entry", Decimal("100"), None, None),
                Level("take", Decimal("110"), None, None),
                Level("take", Decimal("120"), None, None),
            ),
            execution_kind="market",
            stop=stop,
            timeframe=timeframe,
        ),
    )


def held_stop(engine: DealEngine) -> Stop | None:
    deal = engine.ledger.get(TAG)
    assert deal is not None
    return deal.stop


def test_first_take_moves_triggered_stop_to_breakeven() -> None:
    """O15: the first take moves a triggered stop to breakeven."""
    engine = DealEngine()
    open_deal(engine)
    step_one(engine, make_fact("partial take", execution_kind="market"))
    assert held_stop(engine) == Stop("breakeven", None, None)


def test_suppression_in_the_same_step_holds_the_stop() -> None:
    """O3, O15: a suppression stated with the take keeps the stop triggered."""
    engine = DealEngine()
    open_deal(engine)
    engine.step(
        [
            make_fact("partial take", execution_kind="market"),
            make_fact("breakeven suppression"),
        ]
    )
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.stop == Stop("triggered", "1D", Decimal("90"))
    assert deal.breakeven_suppressed is True


def test_automatic_move_yields_no_result() -> None:
    """O15: the move appends nothing to the step's results."""
    engine = DealEngine()
    open_deal(engine)
    results = engine.step([make_fact("partial take", execution_kind="market")])
    assert len(results) == 1
    assert isinstance(results[0], Result)
    assert results[0].action_class == "partial take"


def test_stop_set_breakeven_keeps_its_level() -> None:
    """O19; Deal meaning, Stops: a stated breakeven stop keeps its level."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(
        engine,
        make_fact("stop set", stop=FactStop("breakeven", Decimal("715.1"))),
    )
    expected = Stop("breakeven", None, Decimal("715.1"))
    assert result.stop == expected
    assert held_stop(engine) == expected


def test_stop_set_triggered_takes_the_deal_timeframe() -> None:
    """Stop resolution; Deal meaning, Stops: a triggered stop with no timeframe of its own takes the deal's."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(
        engine,
        make_fact(
            "stop set",
            stop=FactStop("triggered", Decimal("95")),
            timeframe=None,
        ),
    )
    expected = Stop("triggered", "1D", Decimal("95"))
    assert result.stop == expected
    assert held_stop(engine) == expected
    assert all(item.element != "stop" for item in result.uncertainty)


def test_stop_set_without_any_timeframe_is_uncertain() -> None:
    """Stop resolution; Deal meaning, Stops: with no timeframe on the fact or the deal, the stop is marked uncertain."""
    engine = DealEngine()
    open_deal(engine, timeframe=None)
    result = step_one(
        engine,
        make_fact(
            "stop set",
            stop=FactStop("triggered", Decimal("95")),
            timeframe=None,
        ),
    )
    assert result.stop == Stop("triggered", None, Decimal("95"))
    assert [item.element for item in result.uncertainty] == ["stop"]


def test_stop_move_to_breakeven_replaces_the_stop() -> None:
    """O15: an explicit move to breakeven holds a breakeven stop."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(engine, make_fact("stop move to breakeven"))
    expected = Stop("breakeven", None, None)
    assert result.action_class == "stop move to breakeven"
    assert result.stop == expected
    assert held_stop(engine) == expected

    with_level = step_one(
        engine,
        make_fact("stop move to breakeven", stop=FactStop("breakeven", Decimal("101"))),
    )
    assert with_level.stop == Stop("breakeven", None, Decimal("101"))
    assert held_stop(engine) == with_level.stop


def test_second_take_leaves_the_breakeven_stop() -> None:
    """O15: only the first take moves the stop; a later take leaves it."""
    engine = DealEngine()
    open_deal(engine)
    step_one(engine, make_fact("partial take", execution_kind="market"))
    step_one(engine, make_fact("partial take", execution_kind="market"))
    assert held_stop(engine) == Stop("breakeven", None, None)


def test_none_stop_stays_none_after_first_take() -> None:
    """O19: a deal with no stop is not given one by the first take."""
    engine = DealEngine()
    open_deal(engine, stop=None)
    assert held_stop(engine) == Stop("none", None, None)
    step_one(engine, make_fact("partial take", execution_kind="market"))
    assert held_stop(engine) == Stop("none", None, None)


def test_suppression_stating_a_stop_sets_it() -> None:
    """O3: a suppression that states a stop holds that stop and the suppression."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(
        engine,
        make_fact(
            "breakeven suppression", stop=FactStop("triggered", Decimal("92"))
        ),
    )
    expected = Stop("triggered", "1D", Decimal("92"))
    assert result.stop == expected
    assert held_stop(engine) == expected
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.breakeven_suppressed is True
