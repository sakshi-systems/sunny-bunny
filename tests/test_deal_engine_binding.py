from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from itertools import count
from typing import Literal

from analyst.domain.channel import (
    BulkReference,
    Deal,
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
    Stop,
    Uncertainty,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
PEPE = "1000PEPE"
BTC = "BTC"
TAG_A = "1000pepe_l_25"
TAG_B = "1000pepe_l_26"
TAG_C = "1000pepe_l_27"
BTC_L = "btc_l_5"
BTC_S = "btc_s_6"
PEPE_S = "1000pepe_s_30"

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


def reply_fact(
    action_class: ActionClass,
    replied: int,
    stop: FactStop | None = None,
    message_id: int | None = None,
) -> Fact:
    return make_fact(
        action_class, ReplyReference(replied), message_id=message_id, stop=stop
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


def held(engine: DealEngine, tag: str) -> Deal:
    deal = engine.ledger.get(tag)
    assert deal is not None
    return deal


def unresolved(fact: Fact) -> Outcome:
    return Outcome(
        kind="not processed",
        reason="unresolved deal",
        source=fact.source,
        message_id=fact.message_id,
        time=fact.time,
    )


def test_reply_to_a_message_of_one_deal_binds_to_that_deal() -> None:
    """Untagged messages: a reply link supplies the deal when the replied message concerns exactly one."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    fact = reply_fact("stop set", 1, stop=FactStop("triggered", Decimal("95")))
    result = step_one(engine, fact)
    assert result.deal == TAG_A
    assert held(engine, TAG_A).stop == Stop("triggered", "1D", Decimal("95"))


def test_reply_to_a_message_of_three_deals_is_unresolved() -> None:
    """Untagged messages: a reply to a message that concerned several deals is not processed."""
    engine = DealEngine()
    for tag in (TAG_A, TAG_B, TAG_C):
        open_deal(engine, tag, message_id=7)
    fact = reply_fact("stop set", 7, stop=FactStop("triggered", Decimal("95")))
    (outcome,) = engine.step([fact])
    assert outcome == unresolved(fact)
    assert held(engine, TAG_A).stop == Stop("triggered", "1D", Decimal("90"))


def test_reply_to_an_unrecorded_message_is_unresolved() -> None:
    """Untagged messages: the engine never guesses a deal for a message id it does not hold."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    fact = reply_fact("stop set", 999, stop=FactStop("triggered", Decimal("95")))
    (outcome,) = engine.step([fact])
    assert outcome == unresolved(fact)


def test_reply_to_a_joined_fact_binds_to_the_open_deal_not_the_closed_tag() -> None:
    """Untagged messages: the record holds the deal a fact resolved to, so a reply acts on the open joined deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B)
    step_one(
        engine,
        tag_fact(
            "add-on",
            tag=TAG_A,
            message_id=40,
            size=Decimal(3),
            levels=(entry_level("98"),),
            execution_kind="market",
        ),
    )
    result = step_one(
        engine, reply_fact("stop set", 40, stop=FactStop("triggered", Decimal("95")))
    )
    assert result.deal == TAG_B
    assert held(engine, TAG_B).stop == Stop("triggered", "1D", Decimal("95"))
    assert held(engine, TAG_A).state == "closed"
    assert held(engine, TAG_A).stop == Stop("triggered", "1D", Decimal("90"))


def test_reply_to_a_closed_deal_closing_action_is_a_redundant_close() -> None:
    """Tags with no open deal: a closing action on a deal the engine saw close carries the mark (O16)."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    close_deal(engine, TAG_A)
    result = step_one(
        engine,
        make_fact(
            "final exit",
            ReplyReference(1),
            levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
            execution_kind="market",
        ),
    )
    assert result.deal == TAG_A
    assert result.redundant_close


def test_reply_to_a_closed_deal_other_action_is_unresolved() -> None:
    """Tags with no open deal: a non-closing action on a closed deal is not processed."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    close_deal(engine, TAG_A)
    fact = reply_fact("stop set", 1, stop=FactStop("triggered", Decimal("95")))
    (outcome,) = engine.step([fact])
    assert outcome == unresolved(fact)


def test_bulk_exit_by_named_tickers_closes_the_latest_deal_of_each_in_opened_order() -> None:
    """O7 and Bulk selectors: a named ticker selects its latest open deal; the list keeps the opened order."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    open_deal(engine, BTC_L, BTC)
    open_deal(engine, TAG_B)
    fact = bulk_fact("bulk exit", "named tickers", (PEPE, BTC), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == (BTC_L, TAG_B)
    assert result.execution_kind == "market"
    assert not result.redundant_close
    assert held(engine, TAG_B).state == "closed"
    assert held(engine, BTC_L).state == "closed"
    assert held(engine, TAG_A).state == "open"


def test_bulk_exit_by_exception_leaves_the_excepted_deals_open() -> None:
    """Bulk selectors: tickers by exception select every open deal of the side except the excepted tickers."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    open_deal(engine, BTC_L, BTC)
    open_deal(engine, TAG_B)
    fact = bulk_fact("bulk exit", "tickers by exception", (BTC,), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == (TAG_A, TAG_B)
    assert held(engine, BTC_L).state == "open"
    assert held(engine, TAG_A).state == "closed"
    assert held(engine, TAG_B).state == "closed"


def test_bulk_exit_by_exception_reaches_only_deals_an_entry_opened() -> None:
    """Bulk selectors: tickers by exception reach only deals an entry fact opened, never one first seen mid-deal (O7)."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    step_one(engine, tag_fact("stop move to breakeven", tag=TAG_B))
    assert held(engine, TAG_B).prior_unknown
    fact = bulk_fact("bulk exit", "tickers by exception", (), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deals == (TAG_A,)
    assert held(engine, TAG_A).state == "closed"
    assert held(engine, TAG_B).state == "open"
    assert held(engine, TAG_B).prior_unknown


def test_bulk_exit_by_exception_over_only_a_stop_move_deal_is_a_redundant_close() -> None:
    """Bulk selectors: a deal made by a stop move is not reached, so the exit selects nothing and carries the mark (O7, O16)."""
    engine = DealEngine()
    step_one(engine, tag_fact("stop move to breakeven", tag=TAG_A))
    assert held(engine, TAG_A).prior_unknown
    fact = bulk_fact("bulk exit", "tickers by exception", (), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deals == ()
    assert result.redundant_close
    assert result.execution_kind == "market"
    assert held(engine, TAG_A).state == "open"


def test_bulk_pending_cancel_of_all_remaining_pendings_still_selects_a_deal_made_by_a_pending_change() -> None:
    """Bulk selectors: all remaining pendings selects by live pending, so a first-seen deal holding one is reached (O23)."""
    engine = DealEngine()
    step_one(
        engine,
        tag_fact(
            "pending change",
            tag=TAG_A,
            levels=(entry_level("95"),),
            execution_kind="limit",
        ),
    )
    assert held(engine, TAG_A).prior_unknown
    assert held(engine, TAG_A).pendings
    result = step_one(engine, bulk_fact("pending cancel", "all remaining pendings"))
    assert result.deals == (TAG_A,)
    assert not result.redundant_close
    assert held(engine, TAG_A).pendings == []


def test_bulk_exit_of_one_direction_leaves_the_other_direction_open() -> None:
    """Bulk selectors: the side is the message's own wording, so a long selector leaves shorts open."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    open_deal(engine, PEPE_S, direction="short")
    open_deal(engine, BTC_S, BTC, direction="short")
    fact = bulk_fact("bulk exit", "tickers by exception", (), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deals == (TAG_A,)
    assert held(engine, PEPE_S).state == "open"
    assert held(engine, BTC_S).state == "open"


def test_bulk_pending_cancel_of_all_remaining_pendings_selects_live_pendings_only() -> None:
    """O23: all remaining pendings selects every open deal with a live pending, whatever its side."""
    engine = DealEngine()
    open_pending_deal(engine, PEPE_S, direction="short")
    open_deal(engine, TAG_A)
    step_one(
        engine,
        tag_fact(
            "add-on",
            tag=TAG_A,
            size=Decimal(3),
            levels=(entry_level("95"),),
            execution_kind="limit",
        ),
    )
    open_deal(engine, BTC_L, BTC)
    assert held(engine, TAG_A).pendings

    fact = bulk_fact("pending cancel", "all remaining pendings")
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == (PEPE_S, TAG_A)
    assert result.execution_kind == "limit"
    assert result.levels == ()
    assert not result.redundant_close
    assert held(engine, PEPE_S).pendings == []
    assert held(engine, PEPE_S).state == "closed"
    assert held(engine, TAG_A).pendings == []
    assert held(engine, TAG_A).state == "open"
    assert held(engine, BTC_L).state == "open"


def test_bulk_pending_cancel_of_a_deal_first_seen_mid_deal_marks_levels_uncertain() -> None:
    """Tags with no open deal: a selected deal with no known pending marks the levels unknown."""
    engine = DealEngine()
    step_one(
        engine,
        tag_fact(
            "stop set", tag=TAG_A, stop=FactStop("triggered", Decimal("95"))
        ),
    )
    fact = bulk_fact("pending cancel", "named tickers", (PEPE,))
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == (TAG_A,)
    assert result.execution_kind == "limit"
    assert result.uncertainty == (
        Uncertainty("levels", "a selected deal holds no known pending to cancel"),
    )
    assert held(engine, TAG_A).state == "open"


def test_bulk_exit_that_selects_nothing_is_a_redundant_close() -> None:
    """O16: a bulk exit that finds no deal is emitted and carries the mark."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    close_deal(engine, TAG_A)
    fact = bulk_fact("bulk exit", "named tickers", (PEPE,), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == ()
    assert result.redundant_close
    assert result.execution_kind == "market"


def test_bulk_pending_cancel_that_selects_nothing_is_not_a_redundant_close() -> None:
    """O23: a bulk pending cancel that finds no deal is emitted without the mark."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    fact = bulk_fact("pending cancel", "all remaining pendings")
    result = step_one(engine, fact)
    assert result.deal is None
    assert result.deals == ()
    assert not result.redundant_close
    assert result.execution_kind == "limit"


def test_bulk_exit_lists_the_open_deals_of_its_selector_and_no_closed_deal() -> None:
    """Bulk selectors: the selector picks from the deals the ledger holds open."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    open_deal(engine, TAG_B)
    open_deal(engine, TAG_C)
    close_deal(engine, TAG_A)
    fact = bulk_fact("bulk exit", "tickers by exception", (), execution_kind="market")
    result = step_one(engine, fact)
    assert result.deals == (TAG_B, TAG_C)
    assert result.deal is None


def test_missed_message_with_the_tag_of_an_open_deal_marks_its_hole() -> None:
    """A hole in a deal's chain: a missed message naming an open deal's tag marks that deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    outcome = engine.step_missed(missed(TagReference(TAG_A, PEPE, "long")))
    assert outcome.deals == (TAG_A,)
    assert held(engine, TAG_A).hole is True


def test_missed_message_with_a_closed_tag_marks_the_open_deal_of_its_ticker_and_direction() -> None:
    """A hole in a deal's chain: a closed tag resolves to the open deal that took its place."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    close_deal(engine, TAG_A)
    open_deal(engine, TAG_B)
    outcome = engine.step_missed(missed(TagReference(TAG_A, PEPE, "long")))
    assert outcome.deals == (TAG_B,)
    assert held(engine, TAG_B).hole is True
    assert held(engine, TAG_A).hole is False


def test_missed_message_with_a_closed_tag_and_nothing_open_marks_the_closed_deal() -> None:
    """A hole in a deal's chain: a closed tag with nothing open to join marks the closed deal."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    close_deal(engine, TAG_A)
    outcome = engine.step_missed(missed(TagReference(TAG_A, PEPE, "long")))
    assert outcome.deals == (TAG_A,)
    assert held(engine, TAG_A).hole is True
    assert held(engine, TAG_A).state == "closed"


def test_missed_reply_to_a_message_of_one_open_deal_marks_that_deal() -> None:
    """A hole in a deal's chain: a reply to a message of one open deal marks it."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    outcome = engine.step_missed(missed(ReplyReference(1)))
    assert outcome.deals == (TAG_A,)
    assert held(engine, TAG_A).hole is True


def test_missed_reply_to_a_message_of_one_closed_deal_marks_that_deal() -> None:
    """A hole in a deal's chain: a reply resolves to the one concerned deal, closed included."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    close_deal(engine, TAG_A)
    outcome = engine.step_missed(missed(ReplyReference(1)))
    assert outcome.deals == (TAG_A,)
    assert held(engine, TAG_A).hole is True
    assert held(engine, TAG_A).state == "closed"


def test_missed_reply_to_a_message_of_two_deals_marks_none() -> None:
    """A hole in a deal's chain: a reply that does not single out one deal marks none."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    open_deal(engine, TAG_B, message_id=1)
    outcome = engine.step_missed(missed(ReplyReference(1)))
    assert outcome.deals == ()
    assert held(engine, TAG_A).hole is False
    assert held(engine, TAG_B).hole is False


def test_missed_message_with_a_tag_never_seen_creates_no_deal() -> None:
    """Tags with no open deal: a missed message never opens a deal for an unseen tag."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    before = len(engine.ledger.deals())
    outcome = engine.step_missed(missed(TagReference(TAG_B, PEPE, "long")))
    assert outcome.deals == ()
    assert engine.ledger.get(TAG_B) is None
    assert len(engine.ledger.deals()) == before


def test_missed_message_naming_a_deal_twice_lists_it_once_and_keeps_one_flag() -> None:
    """A hole in a deal's chain: a deal reached by two references or two messages holds one flag."""
    engine = DealEngine()
    open_deal(engine, TAG_A, message_id=1)
    first = engine.step_missed(
        missed(TagReference(TAG_A, PEPE, "long"), ReplyReference(1))
    )
    assert first.deals == (TAG_A,)
    engine.step_missed(missed(TagReference(TAG_A, PEPE, "long")))
    assert held(engine, TAG_A).hole is True


def test_missed_message_keeps_its_outcome_and_names_the_deals() -> None:
    """A message the profile does not process: the outcome keeps its fields and gains the deals."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    message = missed(TagReference(TAG_A, PEPE, "long"))
    outcome = engine.step_missed(message)
    assert outcome == replace(message.outcome, deals=(TAG_A,))


def test_missed_message_is_recorded_so_a_later_reply_binds_to_its_deal() -> None:
    """A hole in a deal's chain: a reply to the missed message resolves to the deal it reached."""
    engine = DealEngine()
    open_deal(engine, TAG_A)
    message = missed(TagReference(TAG_A, PEPE, "long"))
    engine.step_missed(message)
    result = step_one(
        engine,
        reply_fact(
            "stop set",
            message.outcome.message_id,
            stop=FactStop("triggered", Decimal("95")),
        ),
    )
    assert result.deal == TAG_A
