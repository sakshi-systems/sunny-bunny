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
    ExecutionKind,
    Level,
    Result,
    Stop,
    Uncertainty,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"


def entry_level(price: str) -> Level:
    return Level("entry", Decimal(price), None, None)


def take_level(price: str, share: Fraction | None = None) -> Level:
    return Level("take", Decimal(price), share, "position" if share else None)


def make_fact(
    action_class: ActionClass = "entry",
    levels: tuple[Level, ...] = (),
    size: Decimal | None = None,
    execution_kind: ExecutionKind | None = None,
    stop: FactStop | None = FactStop("triggered", Decimal("0.0100")),
    timeframe: str | None = "1D",
    gaps: tuple[Uncertainty, ...] = (),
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
        execution_kind=execution_kind,
        stop=stop,
        timeframe=timeframe,
        gaps=gaps,
    )


def run(fact: Fact) -> tuple[DealEngine, Result]:
    engine = DealEngine()
    (entry,) = engine.step([fact])
    assert isinstance(entry, Result)
    return engine, entry


def test_size_stated_and_default() -> None:
    """O12, O18: a stated size stays; an absent size is one СП."""
    _, stated = run(make_fact(size=Decimal("3"), levels=(entry_level("1"),)))
    assert stated.size == Decimal("3")

    engine, default = run(make_fact("market entry"))
    assert default.size == Decimal(1)
    assert default.levels == ()
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.position == Decimal(1)
    assert deal.entries == []


def test_entry_split_sums_to_one() -> None:
    """O18: n entry levels each take 1/n of the size."""
    for n in (2, 3):
        prices = tuple(entry_level(str(p)) for p in range(1, n + 1))
        _, result = run(make_fact(levels=prices))
        shares = [level.share for level in result.levels]
        assert shares == [Fraction(1, n)] * n
        assert all(level.share_base == "size" for level in result.levels)
        assert sum((s for s in shares if s is not None), Fraction(0)) == 1


def test_default_take_shares() -> None:
    """O13 and Deal meaning (Takes): unstated take shares split the position equally."""
    _, one = run(make_fact(levels=(entry_level("1"), take_level("2"))))
    takes = [level for level in one.levels if level.role == "take"]
    assert [(t.share, t.share_base) for t in takes] == [(Fraction(1), "position")]

    _, two = run(make_fact(levels=(entry_level("1"), take_level("2"), take_level("3"))))
    takes = [level for level in two.levels if level.role == "take"]
    assert [(t.share, t.share_base) for t in takes] == [(Fraction(1, 2), "position")] * 2


def test_stated_take_share_stays() -> None:
    """Deal meaning (Takes): a stated share stays as stated."""
    stated = Level("take", Decimal("2"), Fraction(1, 4), "remainder")
    _, result = run(make_fact(levels=(entry_level("1"), stated)))
    assert result.levels[-1] == stated


def test_levels_list_entries_first() -> None:
    """A result lists entry levels first, then take levels."""
    _, result = run(make_fact(levels=(take_level("5"), entry_level("1"), entry_level("2"))))
    assert [level.role for level in result.levels] == ["entry", "entry", "take"]


def test_execution_kind() -> None:
    """O17: a deferred entry is a limit; other entries keep the fact's kind."""
    _, deferred = run(make_fact("deferred entry", execution_kind="not stated"))
    assert deferred.execution_kind == "limit"
    _, market = run(make_fact("market entry", execution_kind="market"))
    assert market.execution_kind == "market"
    _, plain = run(make_fact("entry", execution_kind="not stated"))
    assert plain.execution_kind == "not stated"


def test_source_fields_copied() -> None:
    fact = make_fact()
    _, result = run(fact)
    assert (result.source, result.message_id, result.time) == (
        fact.source,
        fact.message_id,
        fact.time,
    )
    assert result.deal == TAG
    assert result.deals == ()
    assert result.redundant_close is False


def test_no_stop() -> None:
    """O19, O26: no stop gives kind none and one uncertainty on stop."""
    for stop in (None, FactStop("none", None)):
        _, result = run(make_fact(stop=stop))
        assert result.stop == Stop("none", None, None)
        assert [u.element for u in result.uncertainty] == ["stop"]


def test_triggered_stop_without_timeframe() -> None:
    """Deal meaning (Stops): a triggered stop with no timeframe is marked uncertain."""
    _, result = run(make_fact(timeframe=None))
    assert result.stop == Stop("triggered", None, Decimal("0.0100"))
    assert [u.element for u in result.uncertainty] == ["stop"]


def test_triggered_stop_with_timeframe_is_certain() -> None:
    _, result = run(make_fact())
    assert result.stop == Stop("triggered", "1D", Decimal("0.01"))
    assert result.uncertainty == ()


def test_breakeven_stop_keeps_level() -> None:
    """Deal meaning (Stops): a breakeven stop keeps its stated level."""
    _, result = run(make_fact(stop=FactStop("breakeven", Decimal("5"))))
    assert result.stop == Stop("breakeven", None, Decimal("5"))
    assert result.uncertainty == ()


def test_uncertainty_listed_once_per_element() -> None:
    """O20: the fact's gaps come first; each element is listed once with the first reason."""
    gap = Uncertainty("execution kind", "message leaves it open")
    _, result = run(make_fact(stop=None, gaps=(gap,)))
    assert [u.element for u in result.uncertainty] == ["execution kind", "stop"]
    assert result.uncertainty[0] == gap

    stop_gap = Uncertainty("stop", "chart doubt")
    _, result = run(make_fact(stop=None, gaps=(stop_gap,)))
    assert result.uncertainty == (stop_gap,)


def test_short_deal() -> None:
    engine, _ = run(make_fact(direction="short"))
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.direction == "short"


def test_no_take_announced() -> None:
    """O3: an entry announced without a take yields none."""
    engine, result = run(make_fact(levels=(entry_level("1"),)))
    assert all(level.role != "take" for level in result.levels)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.takes == []


def test_ledger_after_deferred_entry() -> None:
    """O22: the pendings are a blueprint; the engine learns no fills."""
    fact = make_fact(
        "deferred entry",
        levels=(entry_level("1"), entry_level("2"), take_level("3")),
        size=Decimal("2"),
    )
    engine, result = run(fact)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert (deal.tag, deal.ticker, deal.direction, deal.timeframe) == (
        TAG,
        "1000PEPE",
        "long",
        "1D",
    )
    assert deal.state == "open"
    assert deal.prior_unknown is False
    assert deal.pendings == [level for level in result.levels if level.role == "entry"]
    assert deal.entries == []
    assert deal.takes == [level for level in result.levels if level.role == "take"]
    assert deal.position == Decimal("2")
    assert deal.stop == result.stop


def test_market_entry_levels_go_to_entries() -> None:
    engine, result = run(make_fact("market entry", levels=(entry_level("1"),)))
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.entries == list(result.levels)
    assert deal.pendings == []


def test_exact_prices() -> None:
    """Prices built from text compare by number."""
    _, result = run(make_fact(levels=(entry_level("706.70"),)))
    assert result.levels[0].price == Decimal("706.7")
