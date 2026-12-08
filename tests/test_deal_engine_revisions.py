from decimal import Decimal
from fractions import Fraction
from typing import Literal

from test_deal_engine_holes import (
    BTC,
    BTC_L,
    PEPE,
    TAG_A,
    TIME,
    make_fact,
    open_deal,
    step_one,
    tag_fact,
)

from analyst.domain.channel import BulkReference, DealEngine
from analyst.domain.channel.engine import HOLE_REASON
from analyst.domain.signals import Level, Outcome, Result, Uncertainty


def revision(message_id: int, reason: Literal["edit", "delete"] = "edit") -> Outcome:
    return Outcome(
        kind="not processed",
        reason=reason,
        source="channel",
        message_id=message_id,
        time=TIME,
    )


def test_message_that_opened_a_deal_holes_it() -> None:
    engine = DealEngine()
    open_deal(engine, message_id=10)

    got = engine.step_revised(revision(10))

    deal = engine.ledger.get(TAG_A)
    assert deal is not None
    assert deal.hole is True
    assert got.deals == (TAG_A,)


def test_bulk_message_holes_each_deal_in_recorded_order() -> None:
    engine = DealEngine()
    open_deal(engine)
    open_deal(engine, BTC_L, BTC)
    (result,) = engine.step(
        [make_fact("bulk exit", BulkReference("named tickers", (PEPE, BTC), "long"), 20)]
    )
    assert isinstance(result, Result)

    got = engine.step_revised(revision(20, "delete"))

    assert got.deals == (TAG_A, BTC_L)
    for tag in (TAG_A, BTC_L):
        deal = engine.ledger.get(tag)
        assert deal is not None
        assert deal.hole is True


def test_closed_deal_takes_the_hole() -> None:
    engine = DealEngine()
    open_deal(engine)
    step_one(
        engine,
        tag_fact(
            "final exit",
            message_id=30,
            levels=(Level("exit", Decimal("105"), Fraction(1), "remainder"),),
            execution_kind="market",
        ),
    )

    got = engine.step_revised(revision(30))

    deal = engine.ledger.get(TAG_A)
    assert deal is not None
    assert deal.state != "open"
    assert deal.hole is True
    assert got.deals == (TAG_A,)


def test_unrecorded_id_names_no_deal_and_records_nothing() -> None:
    engine = DealEngine()
    open_deal(engine)
    before = engine.ledger.message_record()

    got = engine.step_revised(revision(999))

    assert got.deals == ()
    assert [deal.tag for deal in engine.ledger.deals()] == [TAG_A]
    assert engine.ledger.message_record() == before
    assert 999 not in engine.ledger.message_record()
    deal = engine.ledger.get(TAG_A)
    assert deal is not None
    assert deal.hole is False


def test_next_remainder_take_after_a_revision_hole_is_marked() -> None:
    engine = DealEngine()
    open_deal(engine, message_id=10)
    engine.step_revised(revision(10))

    result = step_one(
        engine,
        tag_fact(
            "partial take",
            levels=(Level("take", Decimal("120"), Fraction(1, 2), "remainder"),),
        ),
    )

    assert result.uncertainty == (Uncertainty("levels", HOLE_REASON),)


def test_delete_and_edit_give_the_same_holes() -> None:
    edited = DealEngine()
    deleted = DealEngine()
    for engine in (edited, deleted):
        open_deal(engine, message_id=10)
        open_deal(engine, BTC_L, BTC, message_id=11)

    got_edit = edited.step_revised(revision(10, "edit"))
    got_delete = deleted.step_revised(revision(10, "delete"))

    assert got_edit.deals == got_delete.deals == (TAG_A,)
    for engine in (edited, deleted):
        holes = {deal.tag: deal.hole for deal in engine.ledger.deals()}
        assert holes == {TAG_A: True, BTC_L: False}
