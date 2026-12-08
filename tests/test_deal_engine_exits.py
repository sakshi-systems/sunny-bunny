from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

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
    ShareBase,
    Stop,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"
OTHER_TAG = "1000pepe_l_26"


def make_fact(
    action_class: ActionClass,
    levels: tuple[Level, ...] = (),
    execution_kind: ExecutionKind | None = None,
    stop: FactStop | None = None,
    timeframe: str | None = "1D",
    tag: str = TAG,
) -> Fact:
    return Fact(
        reference=TagReference(tag, "1000PEPE", "long"),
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


def take(engine: DealEngine) -> None:
    step_one(engine, make_fact("partial take", execution_kind="market"))


def exit_fact(
    action_class: ActionClass = "final exit",
    base: ShareBase = "remainder",
    tag: str = TAG,
    stop: FactStop | None = None,
) -> Fact:
    return make_fact(
        action_class,
        (Level("exit", Decimal("105"), Fraction(1), base),),
        execution_kind="market",
        stop=stop,
        tag=tag,
    )


def state_of(engine: DealEngine, tag: str = TAG) -> str:
    deal = engine.ledger.get(tag)
    assert deal is not None
    return deal.state


def test_final_exit_keeps_stated_share_and_remainder_base() -> None:
    """O21, O16: a final exit keeps its stated level and closes the deal."""
    engine = DealEngine()
    open_deal(engine)
    fact = exit_fact()
    result = step_one(engine, fact)
    assert result.levels == fact.levels
    assert result.execution_kind == "market"
    assert result.stop is None
    assert result.redundant_close is False
    assert state_of(engine) == "closed"


def test_final_exit_keeps_position_base() -> None:
    """O21, O16: a final exit stated against the position keeps that base."""
    engine = DealEngine()
    open_deal(engine)
    fact = exit_fact(base="position")
    result = step_one(engine, fact)
    assert result.levels == fact.levels
    assert state_of(engine) == "closed"


def test_stop_out_after_first_take_in_an_earlier_step_is_breakeven() -> None:
    """O15: the stop-out reports the breakeven stop an earlier take produced."""
    engine = DealEngine()
    open_deal(engine)
    take(engine)
    result = step_one(engine, exit_fact("stop-out"))
    assert result.stop == Stop("breakeven", None, None)
    assert state_of(engine) == "closed"


def test_stop_out_in_the_step_of_the_first_take_is_breakeven() -> None:
    """O15: a stop-out stated with the first take sees the automatic move."""
    engine = DealEngine()
    open_deal(engine)
    _, result = engine.step(
        [make_fact("partial take", execution_kind="market"), exit_fact("stop-out")]
    )
    assert isinstance(result, Result)
    assert result.stop == Stop("breakeven", None, None)


def test_stop_out_keeps_a_stop_re_set_after_the_move() -> None:
    """O15: a stop set after the automatic move is what the stop-out reports."""
    engine = DealEngine()
    open_deal(engine)
    take(engine)
    step_one(
        engine, make_fact("stop set", stop=FactStop("triggered", Decimal("95")))
    )
    result = step_one(engine, exit_fact("stop-out"))
    assert result.stop == Stop("triggered", "1D", Decimal("95"))


def test_stop_out_before_any_take_reports_the_opening_stop() -> None:
    """O15: with no take made, the stop-out reports the opening stop."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(engine, exit_fact("stop-out"))
    assert result.stop == Stop("triggered", "1D", Decimal("90"))
    assert all(item.element != "stop" for item in result.uncertainty)


def test_stop_out_on_a_triggered_stop_without_timeframe_names_the_stop() -> None:
    """O15: an unresolved stop timeframe stays uncertain on the stop-out."""
    engine = DealEngine()
    open_deal(engine, timeframe=None)
    fact = make_fact(
        "stop-out",
        (Level("exit", Decimal("90"), Fraction(1), "remainder"),),
        execution_kind="market",
        timeframe=None,
    )
    result = step_one(engine, fact)
    assert result.stop == Stop("triggered", None, Decimal("90"))
    assert [item.element for item in result.uncertainty].count("stop") == 1


def test_stop_out_reports_the_stop_it_states_and_leaves_the_ledger_stop() -> None:
    """O15: a stop-out reports the stop its own fact states, not the ledger's."""
    engine = DealEngine()
    open_deal(engine)
    result = step_one(
        engine, exit_fact("stop-out", stop=FactStop("breakeven", None))
    )
    assert result.stop == Stop("breakeven", None, None)
    assert all(item.element != "stop" for item in result.uncertainty)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.stop == Stop("triggered", "1D", Decimal("90"))

    engine = DealEngine()
    open_deal(engine)
    result = step_one(
        engine, exit_fact("stop-out", stop=FactStop("triggered", Decimal("50")))
    )
    assert result.stop == Stop("triggered", "1D", Decimal("50"))


def test_stop_out_under_an_unseen_tag_has_an_unknown_stop() -> None:
    """O15; Tags with no open deal: an unseen deal has no known stop."""
    engine = DealEngine()
    result = step_one(engine, exit_fact("stop-out"))
    assert result.stop == Stop("none", None, None)
    assert "stop" in [item.element for item in result.uncertainty]
    assert result.redundant_close is False
    assert state_of(engine) == "closed"


def test_stop_out_after_a_stopless_pending_change_keeps_the_original_stop() -> None:
    """O15, O26: a pending change without a stop leaves the held stop."""
    engine = DealEngine()
    step_one(
        engine,
        make_fact(
            "deferred entry",
            (Level("entry", Decimal("100"), None, None),),
            stop=FactStop("triggered", Decimal("90")),
        ),
    )
    step_one(
        engine,
        make_fact(
            "pending change", (Level("entry", Decimal("99"), None, None),), stop=None
        ),
    )
    result = step_one(engine, exit_fact("stop-out"))
    assert result.stop == Stop("triggered", "1D", Decimal("90"))


def test_second_final_exit_is_marked_redundant() -> None:
    """O16: a second final exit is emitted, marked, and the deal stays closed."""
    engine = DealEngine()
    open_deal(engine)
    first = step_one(engine, exit_fact())
    second = step_one(engine, exit_fact())
    assert first.redundant_close is False
    assert second.redundant_close is True
    assert state_of(engine) == "closed"


def test_partial_take_on_a_closed_deal_is_marked_redundant() -> None:
    """O16: a take after the close is emitted with the mark; the deal stays closed."""
    engine = DealEngine()
    open_deal(engine)
    step_one(engine, exit_fact())
    result = step_one(engine, make_fact("partial take", execution_kind="market"))
    assert result.redundant_close is True
    assert state_of(engine) == "closed"


def test_final_exit_under_an_unseen_tag_marks_only_the_second_close() -> None:
    """O16; Tags with no open deal: the first close of an unseen tag is not redundant."""
    engine = DealEngine()
    first = step_one(engine, exit_fact(tag=OTHER_TAG))
    second = step_one(engine, exit_fact(tag=OTHER_TAG))
    assert first.redundant_close is False
    assert second.redundant_close is True


def test_closed_deal_holds_no_live_pendings() -> None:
    """O22: closing a deal clears its pendings."""
    engine = DealEngine()
    step_one(
        engine,
        make_fact(
            "deferred entry",
            (Level("entry", Decimal("100"), None, None),),
            stop=FactStop("triggered", Decimal("90")),
        ),
    )
    step_one(engine, exit_fact())
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.pendings == []
    assert deal.state == "closed"
