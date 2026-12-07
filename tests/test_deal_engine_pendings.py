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
    Direction,
    Level,
    Result,
    Stop,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"
OTHER_TAG = "1000pepe_l_26"


def entry_level(price: str) -> Level:
    return Level("entry", Decimal(price), None, None)


def take_level(price: str) -> Level:
    return Level("take", Decimal(price), None, None)


def named_level(price: str | None) -> Level:
    return Level("entry", None if price is None else Decimal(price), None, None)


def make_fact(
    action_class: ActionClass,
    levels: tuple[Level, ...] = (),
    size: Decimal | None = None,
    stop: FactStop | None = None,
    timeframe: str | None = "1D",
    direction: Direction = "long",
    tag: str = TAG,
) -> Fact:
    return Fact(
        reference=TagReference(tag, "1000PEPE", direction),
        action_class=action_class,
        source="channel",
        message_id=8700,
        time=TIME,
        levels=levels,
        size=size,
        execution_kind=None,
        stop=stop,
        timeframe=timeframe,
        gaps=(),
    )


def step_one(engine: DealEngine, fact: Fact) -> Result:
    (result,) = engine.step([fact])
    assert isinstance(result, Result)
    return result


def elements(result: Result) -> list[str]:
    return [item.element for item in result.uncertainty]


def deferred(engine: DealEngine, *prices: str, size: Decimal | None = None) -> Result:
    return step_one(
        engine,
        make_fact(
            "deferred entry", tuple(entry_level(p) for p in prices), size=size
        ),
    )


def test_change_lists_cancelled_then_placed() -> None:
    """O17, O18: a change cancels the live pendings, then places new ones as a limit."""
    engine = DealEngine()
    deferred(engine, "706.7", "710", size=Decimal("2"))
    result = step_one(
        engine,
        make_fact("pending change", (entry_level("700"), entry_level("701"))),
    )
    assert [(lv.role, lv.price) for lv in result.levels] == [
        ("cancelled entry", Decimal("706.7")),
        ("cancelled entry", Decimal("710")),
        ("placed entry", Decimal("700")),
        ("placed entry", Decimal("701")),
    ]
    placed = result.levels[2:]
    assert [(lv.share, lv.share_base) for lv in placed] == [(Fraction(1, 2), "size")] * 2
    assert result.execution_kind == "limit"
    assert result.size == Decimal("2")
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.state == "open"


def test_change_restates_ledger() -> None:
    """O18: a change replaces pendings, takes and a stated stop; a second change cancels only the first's placement."""
    engine = DealEngine()
    deferred(engine, "706.7")
    first = step_one(
        engine,
        make_fact(
            "pending change",
            (entry_level("700"), entry_level("701"), take_level("720")),
            stop=FactStop("triggered", Decimal("690")),
        ),
    )
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert [lv.price for lv in deal.pendings] == [Decimal("700"), Decimal("701")]
    assert [lv.role for lv in deal.pendings] == ["placed entry"] * 2
    assert [lv.price for lv in deal.takes] == [Decimal("720")]
    assert deal.stop is not None
    assert deal.stop.level == Decimal("690")
    assert first.stop == deal.stop

    second = step_one(engine, make_fact("pending change", (entry_level("695"),)))
    cancelled = [lv.price for lv in second.levels if lv.role == "cancelled entry"]
    assert cancelled == [Decimal("700"), Decimal("701")]
    assert deal.state == "open"


def test_change_without_stop_or_takes_keeps_ledger() -> None:
    """Deal meaning (Changes and cancels): a change restates only what the message says."""
    engine = DealEngine()
    opened = step_one(
        engine,
        make_fact(
            "deferred entry",
            (entry_level("706.7"), take_level("720")),
            stop=FactStop("triggered", Decimal("690")),
        ),
    )
    deal = engine.ledger.get(TAG)
    assert deal is not None
    takes_before, stop_before, position_before = list(deal.takes), deal.stop, deal.position

    result = step_one(engine, make_fact("pending change", (entry_level("700"),)))
    assert result.stop == Stop("triggered", "1D", Decimal("690")) == deal.stop
    assert "stop" not in elements(result)
    assert [lv for lv in result.levels if lv.role == "take"] == []
    assert deal.takes == takes_before
    assert deal.stop == stop_before == opened.stop
    assert deal.position == position_before


def test_change_restating_a_stop_reports_it() -> None:
    """Deal meaning (Changes and cancels), O19: a stated stop replaces the held one and the result carries it."""
    engine = DealEngine()
    step_one(
        engine,
        make_fact(
            "deferred entry",
            (entry_level("706.7"),),
            stop=FactStop("triggered", Decimal("690")),
        ),
    )
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.stop == Stop("triggered", "1D", Decimal("690"))

    result = step_one(
        engine,
        make_fact(
            "pending change",
            (entry_level("700"),),
            stop=FactStop("triggered", Decimal("680")),
        ),
    )
    assert result.stop == Stop("triggered", "1D", Decimal("680"))
    assert deal.stop == result.stop
    assert "stop" not in elements(result)


def test_change_reports_a_held_stop_of_kind_none() -> None:
    """Deal meaning (Changes and cancels), O20: a deal held without a stop reports kind none with the gap named once."""
    engine = DealEngine()
    deferred(engine, "706.7")
    result = step_one(engine, make_fact("pending change", (entry_level("700"),)))
    assert result.stop is not None
    assert result.stop.kind == "none"
    assert elements(result).count("stop") == 1


def test_change_reports_a_held_stop_without_timeframe() -> None:
    """Deal meaning (Changes and cancels), O26: a held triggered stop with no timeframe names the missing timeframe."""
    engine = DealEngine()
    step_one(
        engine,
        make_fact(
            "deferred entry",
            (entry_level("706.7"),),
            stop=FactStop("triggered", Decimal("690")),
            timeframe=None,
        ),
    )
    result = step_one(
        engine, make_fact("pending change", (entry_level("700"),), timeframe=None)
    )
    assert result.stop == Stop("triggered", None, Decimal("690"))
    reasons = [u.reason for u in result.uncertainty if u.element == "stop"]
    assert reasons == ["no stop timeframe was announced"]


def test_partial_cancel_matches_by_value() -> None:
    """O24: a price names a pending by Decimal value, so 706.7 equals 706.70."""
    engine = DealEngine()
    deferred(engine, "706.70", "710")
    cancel = step_one(engine, make_fact("pending cancel", (named_level("706.7"),)))
    assert cancel.levels == ()
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.state == "open"

    change = step_one(engine, make_fact("pending change", (entry_level("700"),)))
    cancelled = [lv.price for lv in change.levels if lv.role == "cancelled entry"]
    assert cancelled == [Decimal("710")]


def test_cancel_all_closes_only_a_deal_without_entries() -> None:
    """O22, O23: cancelling every pending closes a deal that holds no entry."""
    engine = DealEngine()
    deferred(engine, "706.7", "710")
    result = step_one(engine, make_fact("pending cancel"))
    assert result.levels == ()
    assert result.stop is None
    assert result.size is None
    assert result.execution_kind == "limit"
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.state == "closed"

    held = DealEngine()
    step_one(
        held, make_fact("market entry", (entry_level("706"),), tag=OTHER_TAG)
    )
    change = step_one(
        held, make_fact("pending change", (entry_level("700"),), tag=OTHER_TAG)
    )
    assert [lv.role for lv in change.levels] == ["placed entry"]
    assert "levels" not in elements(change)
    step_one(held, make_fact("pending cancel", tag=OTHER_TAG))
    other = held.ledger.get(OTHER_TAG)
    assert other is not None
    assert other.state == "open"


def test_levelless_market_entry_stays_open_after_cancel() -> None:
    """O22: a deal that entered without stated levels holds a position and is not closed by cancel."""
    for action in ("market entry", "entry"):
        engine = DealEngine()
        step_one(engine, make_fact(action))
        step_one(engine, make_fact("pending change", (entry_level("5"),)))
        step_one(engine, make_fact("pending cancel"))
        deal = engine.ledger.get(TAG)
        assert deal is not None
        assert deal.entries == []
        assert deal.pendings == []
        assert deal.state == "open"


def test_change_on_unseen_tag() -> None:
    """Deal meaning (Tags with no open deal): no price is known to cancel and no size is held."""
    engine = DealEngine()
    result = step_one(engine, make_fact("pending change", (entry_level("700"),)))
    cancelled = [lv for lv in result.levels if lv.role == "cancelled entry"]
    assert [lv.price for lv in cancelled] == [None]
    assert "levels" in elements(result)
    assert result.size is None
    assert "size" in elements(result)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.prior_unknown is True
    assert result.stop is None
    assert "stop" not in elements(result)


def test_cancel_on_unseen_tag_marks_levels_and_stays_open() -> None:
    """Deal meaning (Tags with no open deal), O22: an unknown deal is never closed by cancel."""
    engine = DealEngine()
    result = step_one(engine, make_fact("pending cancel"))
    assert "levels" in elements(result)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.state == "open"

    other = DealEngine()
    step_one(other, make_fact("pending change", (entry_level("700"),)))
    step_one(other, make_fact("pending cancel"))
    held = other.ledger.get(TAG)
    assert held is not None
    assert held.pendings == []
    assert held.state == "open"


def test_cancel_with_unpriced_named_level_cancels_nothing() -> None:
    """O24: a named level with no price names nothing and marks levels."""
    engine = DealEngine()
    deferred(engine, "706.7")
    result = step_one(engine, make_fact("pending cancel", (named_level(None),)))
    assert "levels" in elements(result)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert len(deal.pendings) == 1
    assert deal.state == "open"


def test_one_message_two_deals() -> None:
    """O23: a message naming two deals is two facts and gives two results."""
    engine = DealEngine()
    deferred(engine, "706.7")
    step_one(engine, make_fact("deferred entry", (entry_level("5"),), tag=OTHER_TAG))
    results = engine.step(
        [
            make_fact("pending cancel", tag=TAG),
            make_fact("pending cancel", tag=OTHER_TAG),
        ]
    )
    assert [r.deal for r in results if isinstance(r, Result)] == [TAG, OTHER_TAG]
    for tag in (TAG, OTHER_TAG):
        deal = engine.ledger.get(tag)
        assert deal is not None
        assert deal.state == "closed"


def test_change_size_falls_back_to_position() -> None:
    """O18: a change without a stated size takes the deal's position; a stated size overrides."""
    engine = DealEngine()
    deferred(engine, "706.7", size=Decimal("3"))
    inherited = step_one(engine, make_fact("pending change", (entry_level("700"),)))
    assert inherited.size == Decimal("3")
    assert "size" not in elements(inherited)
    stated = step_one(
        engine, make_fact("pending change", (entry_level("701"),), size=Decimal("5"))
    )
    assert stated.size == Decimal("5")
