from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

from analyst.domain.channel import (
    BulkReference,
    DealEngine,
    Fact,
    FactStop,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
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


def make_fact(
    action_class: ActionClass,
    reference: TagReference | ReplyReference | BulkReference,
    message_id: int,
    size: Decimal | None = None,
    levels: tuple[Level, ...] = (),
    stop: FactStop | None = None,
    execution_kind: ExecutionKind | None = None,
) -> Fact:
    return Fact(
        reference=reference,
        action_class=action_class,
        source="channel",
        message_id=message_id,
        time=TIME + timedelta(minutes=message_id),
        levels=levels,
        size=size,
        execution_kind=execution_kind,
        stop=stop,
        timeframe="1D",
        gaps=(),
    )


def tag_ref(tag: str) -> TagReference:
    return TagReference(tag, TICKER, "long")


def entry_level(price: str) -> Level:
    return Level("entry", Decimal(price), None, None)


def exit_level() -> Level:
    return Level("exit", Decimal("105"), Fraction(1), "remainder")


def sequence_a() -> list[Fact]:
    return [
        make_fact(
            "deferred entry",
            tag_ref(TAG_A),
            1,
            size=Decimal(3),
            levels=(entry_level("100"), Level("take", Decimal("110"), None, None)),
            stop=FactStop("triggered", Decimal("90")),
        ),
        make_fact(
            "pending change",
            tag_ref(TAG_A),
            2,
            levels=(entry_level("98"),),
        ),
        make_fact(
            "partial take", tag_ref(TAG_A), 3, execution_kind="market"
        ),
        make_fact(
            "stop move to breakeven",
            tag_ref(TAG_A),
            4,
            stop=FactStop("breakeven", Decimal("98")),
        ),
        make_fact(
            "final exit",
            tag_ref(TAG_A),
            5,
            levels=(exit_level(),),
            execution_kind="market",
        ),
    ]


def sequence_b() -> list[Fact]:
    return [
        make_fact(
            "market entry",
            tag_ref(TAG_A),
            1,
            size=Decimal(3),
            levels=(entry_level("100"),),
            stop=FactStop("triggered", Decimal("90")),
            execution_kind="market",
        ),
        make_fact(
            "final exit",
            tag_ref(TAG_A),
            2,
            levels=(exit_level(),),
            execution_kind="market",
        ),
        make_fact(
            "market entry",
            tag_ref(TAG_B),
            3,
            size=Decimal(3),
            levels=(entry_level("101"),),
            stop=FactStop("triggered", Decimal("91")),
            execution_kind="market",
        ),
        make_fact(
            "add-on",
            tag_ref(TAG_A),
            4,
            size=Decimal(3),
            levels=(entry_level("98"),),
            execution_kind="market",
        ),
        make_fact(
            "bulk exit",
            BulkReference("named tickers", (TICKER,), "long"),
            5,
            execution_kind="market",
        ),
    ]


def sequence_with_reply() -> list[Fact]:
    facts = sequence_b()
    reply = make_fact(
        "stop set",
        ReplyReference(4),
        45,
        stop=FactStop("triggered", Decimal("95")),
    )
    return [*facts[:4], reply, *facts[4:]]


def results_of(engine: DealEngine, facts: list[Fact]) -> list[Result | Outcome]:
    return list(engine.step(facts))


def test_whole_deal_sequence_with_a_placement_a_take_a_stop_move_and_a_close() -> None:
    """A deal runs from a deferred entry through a take closed by hand and a stop move to its final exit."""
    engine = DealEngine()
    placed, changed, taken, moved, exited = (
        engine.step([fact])[0] for fact in sequence_a()
    )
    assert isinstance(placed, Result)
    assert placed.deal == TAG_A
    assert placed.execution_kind == "limit"
    assert len(engine.ledger.deals()) == 1

    assert isinstance(changed, Result)
    assert changed.action_class == "pending change"
    assert [level.role for level in changed.levels] == [
        "cancelled entry",
        "placed entry",
    ]

    assert isinstance(taken, Result)
    assert [level.role for level in taken.levels] == ["cancelled take", "take"]
    assert taken.levels[0].price == Decimal("110")

    assert isinstance(moved, Result)
    assert moved.stop == Stop("breakeven", None, Decimal("98"))

    assert isinstance(exited, Result)
    assert exited.action_class == "final exit"
    assert not exited.redundant_close

    deal = engine.ledger.deals()[0]
    assert deal.state == "closed"
    assert deal.pendings == []
    assert deal.takes == []
    assert deal.stop == Stop("breakeven", None, Decimal("98"))


def test_whole_deal_sequence_with_a_reused_tag_and_a_bulk_exit() -> None:
    """An add-on under a closed tag joins the open deal, and a bulk exit by ticker closes it."""
    engine = DealEngine()
    results = results_of(engine, sequence_b())
    add_on, bulk = results[3], results[4]
    assert isinstance(add_on, Result)
    assert add_on.deal == TAG_A
    assert isinstance(bulk, Result)
    assert bulk.deal is None
    assert bulk.deals == (TAG_B,)
    assert not bulk.redundant_close

    deal_a, deal_b = engine.ledger.deals()
    assert deal_a.state == "closed"
    assert deal_b.state == "closed"
    assert deal_b.position == Decimal(6)
    assert engine.ledger.message_record()[4] == (deal_b.serial,)
    assert engine.ledger.message_record()[5] == (deal_b.serial,)


def assert_replay_equal(facts: list[Fact]) -> None:
    for split in range(len(facts) + 1):
        stepped = DealEngine()
        earlier = stepped.step(facts[:split])
        later = stepped.step(facts[split:])
        whole = DealEngine()
        together = whole.step(facts)
        assert earlier + later == together
        assert stepped.ledger.deals() == whole.ledger.deals()
        assert stepped.ledger.message_record() == whole.ledger.message_record()


def test_replay_equality_over_every_split_between_messages() -> None:
    """A step fed earlier facts and then later facts matches one step fed all of them."""
    assert_replay_equal(sequence_a())
    assert_replay_equal(sequence_b())
    assert_replay_equal(sequence_with_reply())


def test_replay_equality_holds_across_the_automatic_move_to_breakeven() -> None:
    """Deal meaning (Time): a stop set after the automatic move is kept, wherever the steps split."""
    earlier = [
        make_fact(
            "market entry",
            tag_ref(TAG_A),
            1,
            size=Decimal(3),
            levels=(entry_level("100"), Level("take", Decimal("110"), None, None)),
            stop=FactStop("triggered", Decimal("90")),
            execution_kind="market",
        ),
        make_fact("partial take", tag_ref(TAG_A), 2, execution_kind="market"),
    ]
    later = [
        make_fact(
            "stop set",
            tag_ref(TAG_A),
            3,
            stop=FactStop("triggered", Decimal("95")),
        ),
    ]
    stepped = DealEngine()
    first = stepped.step(earlier)
    second = stepped.step(later)
    whole = DealEngine()
    together = whole.step(earlier + later)

    assert first + second == together
    expected = Stop("triggered", "1D", Decimal("95"))
    assert stepped.ledger.deals()[0].stop == expected
    assert whole.ledger.deals()[0].stop == expected
    assert stepped.ledger.deals() == whole.ledger.deals()


def test_no_look_ahead_results_of_a_prefix_do_not_depend_on_later_facts() -> None:
    """O26: the results for the first n facts are the same whether or not later facts follow."""
    for facts in (sequence_a(), sequence_b(), sequence_with_reply()):
        full = DealEngine().step(facts)
        for n in range(len(facts) + 1):
            assert DealEngine().step(facts[:n]) == full[:n]


def test_facts_are_processed_in_the_order_handed_and_never_sorted() -> None:
    """A reply placed before its target is unresolved, and the results keep the handed order."""
    target = make_fact(
        "market entry",
        tag_ref(TAG_A),
        2,
        size=Decimal(3),
        levels=(entry_level("100"),),
        stop=FactStop("triggered", Decimal("90")),
        execution_kind="market",
    )
    reply = make_fact(
        "stop set", ReplyReference(2), 3, stop=FactStop("triggered", Decimal("95"))
    )

    handed = DealEngine().step([reply, target])
    assert handed[0] == Outcome(
        kind="not processed",
        reason="unresolved deal",
        source=reply.source,
        message_id=reply.message_id,
        time=reply.time,
    )
    assert isinstance(handed[1], Result)
    assert handed[1].message_id == target.message_id

    in_time = DealEngine().step([target, reply])
    assert isinstance(in_time[1], Result)
