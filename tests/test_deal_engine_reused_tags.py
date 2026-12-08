from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

import pytest

from analyst.domain.channel import (
    Deal,
    DealEngine,
    Fact,
    FactStop,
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
    Stop,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TICKER = "1000PEPE"
TAG_A = "1000pepe_l_25"
TAG_B = "1000pepe_l_26"
TAG_C = "1000pepe_l_27"
SHORT_S = "1000pepe_s_30"
SHORT_T = "1000pepe_s_31"
LONG_L = "1000pepe_l_40"


def make_fact(
    action_class: ActionClass,
    tag: str = TAG_A,
    ticker: str = TICKER,
    direction: Direction = "long",
    size: Decimal | None = None,
    levels: tuple[Level, ...] = (),
    stop: FactStop | None = None,
    execution_kind: ExecutionKind | None = None,
    timeframe: str | None = "1D",
    message_id: int = 8936,
    reference: TagReference | ReplyReference | None = None,
) -> Fact:
    return Fact(
        reference=TagReference(tag, ticker, direction) if reference is None else reference,
        action_class=action_class,
        source="channel",
        message_id=message_id,
        time=TIME,
        levels=levels,
        size=size,
        execution_kind=execution_kind,
        stop=stop,
        timeframe=timeframe,
        gaps=(),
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
    size: str = "3",
    direction: Direction = "long",
    stop: FactStop | None = FactStop("triggered", Decimal("90")),
) -> None:
    step_one(
        engine,
        make_fact(
            "market entry",
            tag=tag,
            direction=direction,
            size=Decimal(size),
            levels=(entry_level(),),
            stop=stop,
            execution_kind="market",
        ),
    )


def close_deal(engine: DealEngine, tag: str, direction: Direction = "long") -> None:
    step_one(
        engine,
        make_fact(
            "final exit",
            tag=tag,
            direction=direction,
            levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
            execution_kind="market",
        ),
    )


def add_on(
    tag: str = TAG_A,
    size: str | None = "3",
    direction: Direction = "long",
    levels: tuple[Level, ...] | None = None,
    execution_kind: ExecutionKind | None = "market",
    stop: FactStop | None = None,
) -> Fact:
    return make_fact(
        "add-on",
        tag=tag,
        direction=direction,
        size=Decimal(size) if size is not None else None,
        levels=(entry_level("98"),) if levels is None else levels,
        stop=stop,
        execution_kind=execution_kind,
    )


def held(engine: DealEngine, tag: str) -> Deal:
    deal = engine.ledger.get(tag)
    assert deal is not None
    return deal


def test_add_on_under_a_closed_tag_sums_the_position_for_a_following_take() -> None:
    """O14: an add-on joins the open deal; a take of 4/5 of the position keeps its share."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B, "3")
    step_one(engine, add_on(TAG_A, "3"))
    assert held(engine, TAG_B).position == Decimal("6")

    take = make_fact(
        "partial take",
        tag=TAG_A,
        levels=(Level("take", Decimal("110"), Fraction(4, 5), "position"),),
        execution_kind="market",
    )
    result = step_one(engine, take)
    assert result.levels == take.levels
    assert held(engine, TAG_B).position == Decimal("6")


def test_add_on_under_an_open_tag_joins_that_deal() -> None:
    """O14: an add-on under an open tag grows that deal's position and entries."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    result = step_one(engine, add_on(TAG_A, "3"))
    deal = held(engine, TAG_A)
    assert deal.position == Decimal("6")
    assert len(deal.entries) == 2
    assert result.deal == TAG_A
    assert result.size == Decimal("3")
    assert result.action_class == "add-on"


def test_add_on_under_a_closed_tag_joins_the_open_deal_of_the_ticker() -> None:
    """Deal meaning (Deal and position): the result names the fact's own tag."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B, "2")
    result = step_one(engine, add_on(TAG_A, "4"))
    assert result.deal == TAG_A
    assert held(engine, TAG_B).position == Decimal("6")
    assert held(engine, TAG_A).state == "closed"
    assert held(engine, TAG_A).position == Decimal("3")


def test_add_on_does_not_join_a_deal_of_the_other_direction() -> None:
    """Deal meaning (Tags with no open deal): a short add-on never joins a long deal."""
    engine = DealEngine()
    open_deal(engine, SHORT_S, "3", direction="short")
    close_deal(engine, SHORT_S, direction="short")
    open_deal(engine, LONG_L, "3")
    long_deal = held(engine, LONG_L)
    entries_before = list(long_deal.entries)

    fact = add_on(SHORT_S, "3", direction="short")
    (outcome,) = engine.step([fact])
    assert outcome == Outcome(
        kind="not processed",
        reason="unresolved deal",
        source=fact.source,
        message_id=fact.message_id,
        time=fact.time,
    )
    assert long_deal.position == Decimal("3")
    assert long_deal.entries == entries_before


def test_add_on_joins_the_open_deal_of_its_own_direction() -> None:
    """Deal meaning (Tags with no open deal): the short add-on joins the open short deal."""
    engine = DealEngine()
    open_deal(engine, SHORT_S, "3", direction="short")
    close_deal(engine, SHORT_S, direction="short")
    open_deal(engine, LONG_L, "3")
    open_deal(engine, SHORT_T, "2", direction="short")
    step_one(engine, add_on(SHORT_S, "3", direction="short"))
    assert held(engine, SHORT_T).position == Decimal("5")
    assert held(engine, LONG_L).position == Decimal("3")
    assert held(engine, SHORT_S).state == "closed"


@pytest.mark.parametrize("action_class", ["entry", "market entry", "deferred entry"])
def test_entry_class_under_an_open_tag_is_a_repeated_announcement(
    action_class: ActionClass,
) -> None:
    """Deal meaning (Repeated announcement): the open deal is named and left untouched."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    deal = held(engine, TAG_A)
    before = (
        deal.position,
        list(deal.pendings),
        list(deal.entries),
        list(deal.takes),
        deal.stop,
    )

    fact = make_fact(
        action_class,
        tag=TAG_A,
        size=Decimal("2"),
        levels=(entry_level("95"),),
        execution_kind="limit" if action_class == "deferred entry" else "market",
        message_id=8937,
    )
    (outcome,) = engine.step([fact])
    assert outcome == Outcome(
        kind="not processed",
        reason="repeated announcement",
        source=fact.source,
        message_id=fact.message_id,
        time=fact.time,
        deals=(TAG_A,),
    )
    assert (
        deal.position,
        list(deal.pendings),
        list(deal.entries),
        list(deal.takes),
        deal.stop,
    ) == before
    assert deal.state == "open"
    assert engine.ledger.concerned(8937) == (deal,)


@pytest.mark.parametrize("action_class", ["stop set", "partial take"])
def test_reply_to_a_repeated_announcement_reaches_the_deal(
    action_class: ActionClass,
) -> None:
    """Deal meaning (Repeated announcement): the repost's message id is linked to the deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    repost = make_fact(
        "market entry",
        tag=TAG_A,
        size=Decimal("3"),
        levels=(entry_level(),),
        execution_kind="market",
        message_id=8866,
    )
    (outcome,) = engine.step([repost])
    assert isinstance(outcome, Outcome)

    reply = make_fact(
        action_class,
        stop=FactStop("triggered", Decimal("95")) if action_class == "stop set" else None,
        execution_kind="market" if action_class == "partial take" else None,
        message_id=8870,
        reference=ReplyReference(8866),
    )
    result = step_one(engine, reply)
    assert result.deal == TAG_A
    assert engine.ledger.concerned(8866) == (held(engine, TAG_A),)


def test_unresolved_outcome_names_no_deal() -> None:
    """Result contract: an unresolved-deal outcome carries no deals."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    (outcome,) = engine.step(
        [make_fact("stop set", tag=TAG_A, stop=FactStop("triggered", Decimal("95")))]
    )
    assert isinstance(outcome, Outcome)
    assert outcome.reason == "unresolved deal"
    assert outcome.deals == ()


def test_entry_under_a_closed_tag_with_nothing_to_join_opens_a_new_deal() -> None:
    """Deal meaning (Tags with no open deal): the entry opens a fresh deal under the tag."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_A, "2")
    deal = held(engine, TAG_A)
    assert deal.state == "open"
    assert deal.position == Decimal("2")
    assert deal.prior_unknown is False
    assert len(deal.entries) == 1

    closing = make_fact(
        "final exit",
        tag=TAG_A,
        levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
        execution_kind="market",
    )
    assert step_one(engine, closing).redundant_close is False
    assert held(engine, TAG_A).state == "closed"


def test_first_take_on_a_replacing_deal_moves_its_stop_to_breakeven() -> None:
    """O15: a take under a reused tag is the replacing deal's first take."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    step_one(engine, make_fact("partial take", tag=TAG_A, execution_kind="market"))
    close_deal(engine, TAG_A)

    engine.step(
        [
            make_fact(
                "market entry",
                tag=TAG_A,
                size=Decimal("2"),
                levels=(entry_level(),),
                stop=FactStop("triggered", Decimal("90")),
                execution_kind="market",
            ),
            make_fact("partial take", tag=TAG_A, execution_kind="market"),
        ]
    )
    assert held(engine, TAG_A).stop == Stop("breakeven", None, None)


def test_stop_set_under_a_closed_tag_with_nothing_to_join_is_unresolved() -> None:
    """Deal meaning (Tags with no open deal): a stop set finds no deal to act on."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    fact = make_fact("stop set", tag=TAG_A, stop=FactStop("triggered", Decimal("95")))
    (outcome,) = engine.step([fact])
    assert outcome == Outcome(
        kind="not processed",
        reason="unresolved deal",
        source=fact.source,
        message_id=fact.message_id,
        time=fact.time,
    )


def test_final_exit_under_a_closed_tag_with_nothing_to_join_is_redundant() -> None:
    """O16: the close of a closed deal is emitted with the redundant mark."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    fact = make_fact(
        "final exit",
        tag=TAG_A,
        levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
        execution_kind="market",
    )
    result = step_one(engine, fact)
    assert result.redundant_close is True
    assert held(engine, TAG_A).state == "closed"


def test_add_on_under_an_unseen_tag_creates_a_deal_with_its_levels() -> None:
    """Deal meaning (Tags with no open deal): the new deal carries the add-on as stated."""
    engine = DealEngine()
    result = step_one(engine, add_on(TAG_A, "3"))
    deal = held(engine, TAG_A)
    assert deal.entries == [Level("entry", Decimal("98"), Fraction(1), "size")]
    assert deal.pendings == []
    assert deal.position is None
    assert result.size == Decimal("3")


def test_limit_add_on_under_an_unseen_tag_holds_its_level_as_a_pending() -> None:
    """Deal meaning (Tags with no open deal): a limit add-on's level is a pending."""
    engine = DealEngine()
    result = step_one(engine, add_on(TAG_A, "3", execution_kind="limit"))
    deal = held(engine, TAG_A)
    assert deal.pendings == [Level("entry", Decimal("98"), Fraction(1), "size")]
    assert deal.entries == []
    assert deal.position is None
    assert result.execution_kind == "limit"


def test_add_on_without_levels_under_an_unseen_tag_carries_the_size() -> None:
    """Deal meaning (Tags with no open deal): a level-less add-on is not a suppression."""
    engine = DealEngine()
    result = step_one(engine, add_on(TAG_A, "3", levels=()))
    assert result.action_class == "add-on"
    assert result.size == Decimal("3")
    assert held(engine, TAG_A).breakeven_suppressed is False


def test_add_on_without_a_stop_gives_a_none_stop_and_marks_the_stop() -> None:
    """O12, O18; Tags with no open deal: no stop is stated, so the stop is none."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    result = step_one(engine, add_on(TAG_A, None))
    assert result.stop == Stop("none", None, None)
    assert [item.element for item in result.uncertainty] == ["stop"]
    assert result.size == Decimal("1")
    assert held(engine, TAG_A).position == Decimal("4")


@pytest.mark.parametrize("silence", [None, FactStop("none", None)])
def test_stopless_add_on_leaves_the_ledger_stop_for_a_later_stop_out(
    silence: FactStop | None,
) -> None:
    """O15: the add-on's own none stop, stated or silent, is not the deal's stop."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    step_one(engine, add_on(TAG_A, "3", stop=silence))
    stop_out = make_fact(
        "stop-out",
        tag=TAG_A,
        levels=(Level("exit", Decimal("90"), Fraction(1), "remainder"),),
        execution_kind="market",
    )
    result = step_one(engine, stop_out)
    assert result.stop == Stop("triggered", "1D", Decimal("90"))
    assert all(item.element != "stop" for item in result.uncertainty)


def test_add_on_with_a_stop_replaces_the_ledger_stop() -> None:
    """O15: a stop stated by the add-on is the stop a later stop-out reports."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    step_one(
        engine,
        add_on(TAG_A, "3", stop=FactStop("triggered", Decimal("85"))),
    )
    stop_out = make_fact(
        "stop-out",
        tag=TAG_A,
        levels=(Level("exit", Decimal("85"), Fraction(1), "remainder"),),
        execution_kind="market",
    )
    result = step_one(engine, stop_out)
    assert result.stop == Stop("triggered", "1D", Decimal("85"))


def test_fact_under_a_closed_tag_joins_the_later_opened_of_several_open_deals() -> None:
    """Deal meaning (Deal and position): the highest serial wins among open deals."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B, "2")
    open_deal(engine, TAG_C, "4")
    step_one(engine, add_on(TAG_A, "1"))
    assert held(engine, TAG_C).position == Decimal("5")
    assert held(engine, TAG_B).position == Decimal("2")


def test_entry_under_a_closed_tag_joins_the_open_deal() -> None:
    """O14; Deal meaning (Deal and position): the entry's steps join the open deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B, "2")
    result = step_one(
        engine,
        make_fact(
            "entry",
            tag=TAG_A,
            size=Decimal("3"),
            levels=(entry_level("96"),),
            execution_kind="market",
        ),
    )
    deal_b = held(engine, TAG_B)
    assert deal_b.position == Decimal("5")
    assert [level.price for level in deal_b.entries] == [Decimal("100"), Decimal("96")]
    assert held(engine, TAG_A).state == "closed"
    assert result.deal == TAG_A


def test_latest_opened_deal_is_the_one_with_the_highest_serial() -> None:
    """Deal meaning (Deal and position): a reopened tag outranks a later-listed deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A, "3")
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B, "3")
    close_deal(engine, TAG_B)
    open_deal(engine, TAG_A, "2")
    open_deal(engine, TAG_C, "1")
    close_deal(engine, TAG_C)

    step_one(engine, add_on(TAG_C, "4"))
    reopened = held(engine, TAG_A)
    closed = held(engine, TAG_B)
    assert reopened.serial > closed.serial
    assert reopened.position == Decimal("6")
    assert closed.state == "closed"
    assert closed.position == Decimal("3")
