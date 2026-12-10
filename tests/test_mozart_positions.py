"""The first channel's position grammar, family by family (Phase 4b's table tests).

Every table pairs a clause with the facts the profile reads from it under a tag — the export's own wording and
synthetic variants of the same grammar as positive cases, and what must not be read as negative cases (FACT-9,
O4, O7, O10, O16). The subject test (9274 against 9014, 9090 against 8797: the position in «вышла в ноль» makes a
stop-out, the trader in «вышел в ноль» a manual exit — O15, O21) and the retrospective-praise rule (9090, 8843
«Готово», 9175: praise beside a close is a note, never a second close — O16) are their own tables. A few cases go
through the engine to pin the execution a reading yields (limit at the stated price, market by hand or by result).
Prices are Decimals and shares Fractions, as the contract demands (FACT-10, FACT-12).
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction
from typing import Any, TypeVar

import pytest
from fact_builder import Facts, bu, cc
from mozart_support import (
    EMPTY,
    PROFILE,
    T0,
    kinds,
    ledger,
    level_dict,
    message,
    read,
    unresolved,
)

from analyst.adapters.output.json import project
from analyst.domain.channel import (
    Commentary,
    DealAnnounce,
    DealEngine,
    EntryCancel,
    EntryFill,
    Exit,
    Fact,
    Retraction,
    StopOut,
    StopSet,
    StopSuppress,
    Take,
    TakePlanChange,
    Unhandled,
)
from analyst.domain.signals.values import (
    Share,
    ShareOfOriginal,
    ShareOfRemainder,
    WholeRemainder,
)
from analyst.ports import InterpretationContext
from analyst.profiles.mozart.profile import BARE_BU_NOTE

TAG = "#zen_l_1"
DEAL = "zen_l_1"


def of_original(numerator: int, denominator: int) -> ShareOfOriginal:
    return ShareOfOriginal(fraction=Fraction(numerator, denominator))


def of_remainder(numerator: int, denominator: int) -> ShareOfRemainder:
    return ShareOfRemainder(fraction=Fraction(numerator, denominator))


def facts(text: str, *, context: InterpretationContext | None = None, reply_to: int | None = None, tagged: bool = True, message_id: int = 101) -> tuple[Fact, ...]:
    """The profile's facts for ``text`` under the tag (or as written), read at T0 + 1 minute."""
    observation = message(f"{TAG} - {text}" if tagged else text, message_id=message_id, minutes=1, reply_to=reply_to)
    return PROFILE.interpret(observation, EMPTY if context is None else context)


_FactT = TypeVar("_FactT")


def one(text: str, kind: type[_FactT], **keywords: Any) -> _FactT:  # noqa: ANN401 — forwarded to ``facts``
    """The one fact of ``kind`` a clause yields; a test's own mistake if there is not exactly one."""
    read_facts = facts(text, **keywords)
    matching = [fact for fact in read_facts if isinstance(fact, kind)]
    assert len(read_facts) == 1 and len(matching) == 1, f"expected one {kind.__name__}, got {kinds(read_facts)}"
    return matching[0]


def engine_with(*, entry: str = "10", takes: Sequence[str] = ("12",), stop: str = "8") -> DealEngine:
    """An engine holding one open long under the tag: announced from the current price with a chart take and a
    candle-close stop (the context the chart supplies in the real flow)."""
    engine = DealEngine()
    builder = Facts(start=T0)
    engine.apply(builder.announce(100, DEAL, entry_price=entry, takes=list(takes), stop=cc(stop, "1D"), kind="market", symbol="ZEN", timeframe="1D"))
    return engine


def results(text: str, engine: DealEngine) -> list[dict[str, Any]]:
    """The engine's projected results for the profile's reading of ``text`` under the tag, at T0 + 1 minute."""
    observation = message(f"{TAG} - {text}", message_id=101, minutes=1)
    read_facts = PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals, engine.journal))
    return [project(result) for fact in read_facts for result in engine.apply(fact)]


def signals(text: str, engine: DealEngine) -> list[dict[str, Any]]:
    return [record for record in results(text, engine) if record["action"] not in ("commentary", "unhandled")]


# ---- takes: the share, the level, the hand (scope item 1) ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("clause", "share"),
    [
        ("закрыл 2/3 позы", of_original(2, 3)),
        ("закрыл половину", of_original(1, 2)),
        ("закрыл треть", of_original(1, 3)),  # «треть» is always 1/3 (O2)
        ("закрыл 75% позы", of_original(3, 4)),
        ("закрыл еще 17% позы", of_original(17, 100)),
        ("зафиксировал треть", of_original(1, 3)),
        ("закрыл оставшуюся 1/3 лонга", WholeRemainder()),  # «оставшуюся»: all that remains, at its level (O2)
        ("закрыл последнюю треть", WholeRemainder()),
        ("закрыл половину остатка", of_remainder(1, 2)),
        ("закрыл половину оставшегося", of_remainder(1, 2)),
        ("закрыл еще половину остатка", of_remainder(1, 2)),
    ],
)
def test_a_take_with_a_share_keeps_its_basis_and_leaves_the_level_to_the_chart(clause: str, share: Share) -> None:
    take = one(clause, Take)
    assert (take.deal, take.side, take.symbol) == (DEAL, "long", "ZEN")
    assert take.share == share and take.manual is False and take.take_index is None and take.reference_price is None and take.names_take is False
    assert [level_dict(level) for level in take.levels] == [unresolved("take", None)], "the text names no price: the close is at market, at the chart's current price (O37, O8, UNC-1)"
    assert "level_unresolved_chart" in take.markers and [uncertainty.kind for uncertainty in take.uncertainties] == ["level_unresolved_chart"]


@pytest.mark.parametrize(
    ("clause", "index"),
    [
        ("закрыл первый тейк", 1),
        ("закрыл второй тейк", 2),
        ("закрыл третий тейк", 3),
        ("закрыл финальный тейк", None),
        ("закрыл последний тейк", None),
        ("закрыл последний тейк прямо у цели", None),
        ("закрылся единственный тейк", None),
        ("спустя долгое время закрыт первый тейк", 1),
        ("прошил финальный тейк", None),
        ("ударил в финальный тейк", None),
        ("ударил ровно в финальный тейк и откатил", None),
        ("зацепил последний тейк", None),
    ],
)
def test_a_take_by_index_is_the_chart_default_share_and_names_a_take(clause: str, index: int | None) -> None:
    take = one(clause, Take)
    assert take.take_index == index and take.share is None, "no share in the text: the plan's level closes its own share (FACT-12)"
    assert take.names_take is True and take.manual is False, "the message names a take of the plan — by its index, or as the remaining one (O38)"
    assert [level_dict(level) for level in take.levels] == [unresolved("take", None)], "at market, at the chart's current price (O37)"


@pytest.mark.parametrize(
    ("clause", "share", "price"),
    [
        ("закрыл треть по 81240$", of_original(1, 3), "81240"),
        ("закрыл половину по 79.9$", of_original(1, 2), "79.9"),
        ("по 97000$ закрыл 2/3 позы", of_original(2, 3), "97000"),
        ("закрыл 2/3 позы по 0.0197", of_original(2, 3), "0.0197"),
        ("закрыл оставшуюся половину по 4700$", WholeRemainder(), "4700"),
    ],
)
def test_a_take_with_its_price_carries_the_texts_price(clause: str, share: Share, price: str) -> None:
    take = one(clause, Take)
    assert take.share == share and take.manual is False
    assert [(level.role, level.price, level.origin) for level in take.levels] == [("take", Decimal(price), "text")], "a price is carried only when the text states it (O8)"
    assert "level_unresolved_chart" not in take.markers and take.uncertainties == ()


@pytest.mark.parametrize(
    ("clause", "index", "share", "names_take"),
    [
        ("закрыл тейк вручную", None, None, True),
        ("закрыл тейк по текущим", None, None, True),
        ("закрыл тейк руками", None, None, True),
        ("первый тейк закрыл вручную", 1, None, True),
        ("у последнего тейка, закрыл его вручную", None, None, True),
        ("закрыл половину по текущим", None, of_original(1, 2), False),
    ],
)
def test_a_take_by_hand_is_at_market_and_leaves_the_current_price_to_the_chart(clause: str, index: int | None, share: Share | None, names_take: bool) -> None:
    take = one(clause, Take)
    assert take.manual is True and take.take_index == index and take.share == share, "«вручную», «по текущим», «руками»: market (O9)"
    assert take.names_take is names_take, "a close by hand that names no take leaves the plan standing (O38)"
    assert [level_dict(level) for level in take.levels] == [unresolved("take", None)], "no price in the text: the close is at market, at the chart's current price (O37)"
    assert "level_unresolved_chart" in take.markers and take.reference_price is None


def test_a_take_by_hand_with_a_price_the_text_states_carries_it_as_its_reference_o9() -> None:
    """«закрыл половину по 12.5$ вручную»: the text's price is the close's reference, not a level — the close is at
    market all the same (O9) and the chart is not asked for it; without a price the level is the chart's current
    price (O37), as for any take the text does not price."""
    take = one("закрыл половину по 12.5$ вручную", Take)
    assert take.manual is True and take.share == of_original(1, 2) and take.names_take is False
    assert take.reference_price == Decimal("12.5") and [(level.role, level.price, level.origin) for level in take.levels] == [("take", Decimal("12.5"), "text")]
    assert "level_unresolved_chart" not in take.markers and take.uncertainties == ()
    unpriced = one("закрыл половину по текущим", Take)
    assert unpriced.manual is True and unpriced.reference_price is None and "level_unresolved_chart" in unpriced.markers


def test_through_the_engine_a_priced_take_is_a_limit_and_a_take_by_hand_is_market_o37_o38() -> None:
    (record, *rest) = signals("закрыл треть по 12$", engine_with())
    assert rest == [] and record["action"] == "take" and record["execution"] == "limit"
    assert record["share"] == {"basis": "original", "of_original": round(1 / 3, 6), "of_free_remaining": round(1 / 3, 6)}
    assert record["levels"][0]["price"] == 12 and record["levels"][0]["origin"] == "text" and record["closes_deal"] is False
    (record, *rest) = signals("закрыл тейк вручную", engine_with())
    assert rest == [] and record["execution"] == "market" and record["closes_deal"] is True, "«закрыл тейк» names the plan's one take, taken by hand (O9)"
    assert [(level["price"], level.get("status")) for level in record["levels"]] == [(12, "cancelled"), (None, None)], "the plan's take as the ledger knows it, cancelled — then the close's own level, active: the current price, unread here (O37)"
    (record, *rest) = signals("закрыл половину по текущим", engine_with())
    assert rest == [] and record["execution"] == "market" and record["share"]["of_original"] == 0.5 and record["closes_deal"] is False
    assert [(level["price"], level.get("status")) for level in record["levels"]] == [(None, None)], "a close by hand that names no take cancels no level (O38)"


@pytest.mark.parametrize("clause", ["закрыли половину", "закрыла половину", "закрыть половину"])
def test_another_subject_or_mood_is_not_the_traders_take(clause: str) -> None:
    """«закрыли», «закрыла», «закрыть»: not the trader's first-person close — nothing is guessed from it (O4)."""
    (fact,) = facts(clause)
    assert isinstance(fact, Unhandled) and fact.deal == DEAL and fact.notes[0] == "not in the standard dictionary; not processed (O4)"


# ---- take-plan changes (scope item 2, O13, O13a) ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("clause", "change", "count", "price"),
    [
        ("разделил тейк пополам", "split", 2, None),  # one take becomes two, each half of its share (O13a)
        ("разбил тейк пополам", "split", 2, None),
        ("разделил на 2 тейка", "split", 2, None),  # the take divided into two, each half of it (O13a: 8763)
        ("выставил 2 равных тейка", "equal", 2, None),
        ("на равных 2 тейка", "equal", 2, None),
        ("на остаток сделал 2 тейка", "equal", 2, None),
        ("поднял тейк повыше", "raise", 1, None),
        ("поставил ТП повыше (см. скрин)", "raise", 1, None),
        ("На остаток поставил ТП повыше", "raise", 1, None),
        ("Последний ТП поднял повыше", "raise", 1, None),
        ("На остаток тейк на 103890$", "set", 1, "103890"),
        ("На остаток ставлю тейк - 77690$", "set", 1, "77690"),
    ],
)
def test_a_take_plan_change_names_its_change_and_levels(clause: str, change: str, count: int, price: str | None) -> None:
    plan = one(clause, TakePlanChange)
    assert plan.deal == DEAL and plan.change == change and plan.replaces is None and plan.take_index is None
    if price is None:
        assert [level_dict(level) for level in plan.levels] == [unresolved("take", "green")] * count, "the price is on the chart (O8)"
        assert "level_unresolved_chart" in plan.markers
    else:
        assert [(level.price, level.origin) for level in plan.levels] == [(Decimal(price), "text")]
        assert "level_unresolved_chart" not in plan.markers


@pytest.mark.parametrize("clause", ["верхний ТП без изменений", "Оба ранее поставленных тейка актуальны"])
def test_a_status_remark_about_the_plan_is_commentary(clause: str) -> None:
    """«верхний ТП без изменений» (8882), «оба … тейка актуальны» (9176): status remarks (O10)."""
    (fact,) = facts(clause)
    assert isinstance(fact, Commentary) and "O10" in fact.notes[0]


def test_a_deferred_take_at_an_announce_stays_deferred() -> None:
    """8742 «Новая отложка … без тейка»: the announce carries ``take_deferred`` (O3) — never a plan cancel."""
    (announce, *rest) = PROFILE.interpret(message("📌 ZEN / USDT - 1D\n\nНовая отложка на 3 СП, без тейка\n\n#zen_l_9", message_id=8742, minutes=1), EMPTY)
    assert rest == [] and isinstance(announce, DealAnnounce) and announce.deal == "zen_l_9" and announce.take_deferred is True


def test_through_the_engine_a_split_halves_the_split_takes_share() -> None:
    (record, *rest) = signals("разделил тейк пополам", engine_with())
    assert rest == [] and record["action"] == "take_plan_change" and record["plan_change"] == "split"
    placed = [level for level in record["levels"] if level.get("status", "active") == "active"]
    assert [level["share"] for level in placed] == [0.5, 0.5] and record["wire_notes"] == ["level_change_cancel_place"], "«на равных»: two equal shares of the position (O13a)"


# ---- stops and their suppression (scope item 3, O3, O4) ----------------------------------------------------------------------

NO_PRICE: str | None = None


@pytest.mark.parametrize(
    ("clause", "price"),
    [
        ("Стоп в БУ", NO_PRICE),
        ("стоп в БУ", NO_PRICE),
        ("Стоп сразу в БУ", NO_PRICE),
        ("стоп перевел в БУ", NO_PRICE),
        ("стоп стоит в БУ", NO_PRICE),
        ("Стоп в БУ здесь", NO_PRICE),
        ("Стоп в БУ, на 64330$", "64330"),
    ],
)
def test_a_stop_to_breakeven_is_fixed_at_the_entry_or_at_the_stated_price(clause: str, price: str | None) -> None:
    stop_set = one(clause, StopSet)
    assert stop_set.deal == DEAL
    assert stop_set.stop.kind == "fixed" and stop_set.stop.basis == "breakeven", "БУ is a fixed stop, never a trigger one (PIN-4)"
    assert stop_set.stop.price == (None if price is None else Decimal(price))
    assert stop_set.stop.origin == (None if price is None else "text"), "without a price the engine resolves it at the entry (FACT-15)"


@pytest.mark.parametrize(
    ("clause", "price"),
    [
        ("Стоп в ГП", NO_PRICE),
        ("стоп в гп", NO_PRICE),
        ("Стоп в гарантированный профит", NO_PRICE),
        ("ГП на 64330 имеется ввиду", "64330"),
        ("Стоп в ГП, на 64330$", "64330"),
    ],
)
def test_o42_a_stop_to_guaranteed_profit_is_a_fixed_stop_with_a_basis_of_its_own(clause: str, price: str | None) -> None:
    """«гп (гарантированный профит) отличается от бу (безубыток) тем что стоп может стоять выше точки входа.
    гп и бу - никогда не триггерные.» (O42): ГП is a fixed stop as БУ is — never a trigger one (PIN-4's «СТ и ГП —
    триггерные» does not hold for it) — with a basis of its own; its price is the text's, else the chart's, and
    it is never resolved at the entry. No message of the export uses the wording: the profile test is the evidence."""
    stop_set = one(clause, StopSet)
    assert stop_set.deal == DEAL
    assert stop_set.stop.kind == "fixed" and stop_set.stop.basis == "guaranteed_profit" and stop_set.stop.timeframe is None
    assert stop_set.stop.price == (None if price is None else Decimal(price)) and stop_set.stop.origin == (None if price is None else "text")


def test_o42_through_the_engine_a_guaranteed_profit_is_never_resolved_at_the_entry() -> None:
    engine = engine_with(entry="10")
    (record, *rest) = signals("Стоп в ГП", engine)
    assert rest == [] and record["action"] == "stop_set"
    assert record["stop"] == {"kind": "fixed", "basis": "guaranteed_profit", "price": None, "timeframe": None, "origin": None}, "not the entry's 10: a ГП may stand above it"
    assert "stop_price_unresolved" in record["markers"] and record["support"] == "unsupported"
    (record, *rest) = signals("Стоп в ГП, на 12$", engine)
    assert rest == [] and record["stop"]["price"] == 12 and record["stop"]["origin"] == "text" and "stop_price_unresolved" not in record["markers"]


def test_a_follow_up_fixing_the_breakevens_price_acts_on_the_replied_to_deal() -> None:
    """8703 «БУ на 86230 имеется ввиду» replies to 8702: the price of the BU 8702 set, under the deal 8702 named —
    no tag in the text, the deal read off the replied-to message's facts (the journal, since the deal may never
    have been born — O32)."""
    builder = Facts(start=T0)
    context = InterpretationContext(deals={}, facts={8702: (builder.take(8702, "btc_l_22", price="97000"), builder.stop_set(8702, "btc_l_22", stop=bu()))})
    (stop_set, *rest) = facts("БУ на 86230 имеется ввиду", context=context, reply_to=8702, tagged=False, message_id=8703)
    assert rest == [] and isinstance(stop_set, StopSet)
    assert (stop_set.deal, stop_set.side, stop_set.symbol) == ("btc_l_22", "long", "BTC")
    assert stop_set.stop.kind == "fixed" and stop_set.stop.basis == "breakeven" and stop_set.stop.price == Decimal("86230") and stop_set.stop.origin == "text"


def test_through_the_engine_a_breakeven_without_a_price_resolves_at_the_entry() -> None:
    (record, *rest) = signals("Стоп в БУ", engine_with(entry="10"))
    assert rest == [] and record["action"] == "stop_set" and record["support"] == "supported"
    assert record["stop"] == {"kind": "fixed", "basis": "breakeven", "price": 10, "timeframe": None, "origin": "chart"}


@pytest.mark.parametrize(
    "clause",
    [
        "закрыл треть\n\nБез БУ пока что",
        "закрыл треть\n\nПока что без БУ",
        "закрыл треть\n\nпока что без БУ",
        "закрыл треть\n\nбез БУ",
        "закрыл треть\n\nБез БУ пока",
        "закрыл треть\n\nбез ГП",
        "закрыл треть\n\nСтоп в БУ пока что НЕ перевожу",
        "зафиксировал треть\n\nБез БУ пока",
    ],
)
def test_a_withheld_breakeven_beside_a_take_is_a_suppression(clause: str) -> None:
    """O3: «без БУ» = take now, the stop is not moved; «Стоп в БУ пока что НЕ перевожу» is no stop set."""
    read_facts = facts(clause)
    assert [fact.kind for fact in read_facts] == ["TAKE", "STOP_SUPPRESS"], kinds(read_facts)
    assert isinstance(read_facts[0], Take) and read_facts[0].share == of_original(1, 3)
    assert isinstance(read_facts[1], StopSuppress) and read_facts[1].deal == DEAL


@pytest.mark.parametrize("clause", ["Без БУ пока что", "Пока что без БУ", "без БУ", "Без БУ"])
def test_a_bare_withheld_breakeven_suppresses_nothing_and_is_not_processed(clause: str) -> None:
    (fact,) = facts(clause)
    assert isinstance(fact, Unhandled) and fact.deal == DEAL and fact.notes[0] == BARE_BU_NOTE


def test_through_the_engine_the_withheld_breakeven_leaves_the_channel_stop_alone() -> None:
    """O31: the take carries the stop the channel itself stated — here the announce's candle-close stop — and the
    broker's automatic БУ is marked suppressed; no stop set results."""
    records = signals("закрыл треть\n\nБез БУ пока что", engine_with(entry="10", stop="8"))
    assert [record["action"] for record in records] == ["take", "stop_suppress"]
    assert "auto_bu_suppressed" not in records[0]["markers"] and records[0]["stop"]["kind"] == "candle_close", "the take carries the channel's own stop"
    assert "auto_bu_suppressed" in records[1]["markers"] and records[1]["wire_notes"] == ["auto_bu_suppression_not_carryable"]


@pytest.mark.parametrize("clause", ["закрыл остаток по текущим, шанс что выбьет БУ теперь высокий\n\nСделка закрыта ✔️", "закрыл остаток по текущим, шанс что выбьет БУ теперь высокий"])
def test_a_hypothetical_stop_out_is_commentary(clause: str) -> None:
    """«шанс что выбьет БУ теперь высокий» (9268) is a forecast, not a stop-out; the close that is named stands alone."""
    read_facts = facts(clause)
    assert [fact.kind for fact in read_facts] == ["EXIT"], kinds(read_facts)


# ---- stop-outs and zero exits by subject (scope item 4, O15, O21) -----------------------------------------------------------


@pytest.mark.parametrize(
    ("clause", "share"),
    [
        ("выбил остатки в БУ", None),
        ("выбило остаток в БУ", None),
        ("выбил последнюю треть в БУ", of_original(1, 3)),
        ("вылетела последняя треть в БУ", of_original(1, 3)),
        ("оставшаяся треть вылетела в БУ", of_original(1, 3)),
        ("эта вышла в ноль", None),
        ("эта также спустя долгое время наконец-то вышла в ноль", None),
        ("вышла в ноль на отскоке", None),
        ("поза вышла в ноль", None),
    ],
)
def test_the_position_as_the_subject_makes_a_stop_out(clause: str, share: Share | None) -> None:
    """O15: «выбил / вылетела / вышла в ноль» with the position as the subject — the BU stop fired."""
    stop_out = one(clause, StopOut)
    assert stop_out.deal == DEAL and stop_out.share == share


@pytest.mark.parametrize(
    ("clause", "note"),
    [
        ("вышел в ноль", "в ноль"),
        ("закрыл в ноль", "в ноль"),
        ("закрылся в ноль", "в ноль"),
        ("вышел около ноля", "около ноля"),
        ("закрыл около ноля", "около ноля"),
        ("закрыл в микро-убыток (-0.08 СП)", "микро-убыток"),
        ("закрыл в микро-профит", "микро-профит"),
        ("закрыл в небольшой минус", "небольшой минус"),
        ("закрыл в остаточный профит", "остаточный профит"),
        ("закрыл в текущий профит", "текущий профит"),
        ("тоже выхожу с небольшим убытком в -0.19 СП, не пошло сразу", "небольшим убытком"),
        ("закрыл с небольшим убытком", "небольшим убытком"),
    ],
)
def test_the_trader_as_the_subject_makes_a_manual_exit(clause: str, note: str) -> None:
    """O21: the trader's own close described by its result — an exit at market for all that remains; the result
    phrase is a note, never a number."""
    exit_ = one(clause, Exit)
    assert exit_.deal == DEAL and exit_.share is None and exit_.reference_price is None
    assert any(note in text for text in exit_.notes) and "size_note" not in exit_.markers, "«-0.08 СП» is a result, not a size (RES-11)"


@pytest.mark.parametrize(
    ("clause", "share"),
    [
        ("закрыл остаток", None),
        ("закрыл все", None),
        ("закрыл оставшиеся 20% по текущим", WholeRemainder()),
        ("закрыл оставшиеся 20% в небольшой минус", WholeRemainder()),
        ("закрыл последнюю треть по текущим", WholeRemainder()),
        ("закрыл остатки по текущим", None),
        ("закрыл остаток по текущим", None),
        ("закрыл оставшуюся 1/3 лонга по текущей цене", WholeRemainder()),  # 8741: at market
        ("зафиксировал остаток руками", None),
        ("закрыл все эти лонги", None),
    ],
)
def test_the_close_that_is_named_is_an_exit(clause: str, share: Share | None) -> None:
    """«закрыл остаток», «закрыл все», «закрыл оставшиеся 20% по текущим», «закрыл последнюю треть по текущим»: the close
    that is named, at market; the share is all that remains unless the text states one."""
    exit_ = one(clause, Exit)
    assert exit_.share == share and exit_.deal == DEAL


def test_the_subject_decides_stop_out_from_manual_zero_exit() -> None:
    """The task's subject test on the export's own messages: 9274 «эта … вышла в ноль» against 9014 «вышел в ноль»,
    9090 «оставшаяся треть вылетела в БУ» against 8797 «закрыл остатки по текущим»."""
    (fact, *rest) = read(9274)
    assert rest == [] and isinstance(fact, StopOut) and fact.deal == "ada_l_18", "the position is the subject: the BU stop fired (O15)"
    assert "reading_contested" in fact.markers and [uncertainty.kind for uncertainty in fact.uncertainties] == ["reading_contested"], "«Оба ранее поставленных тейка актуальны» contradicts it (UNC-6)"
    (fact, *rest) = read(9014)
    assert rest == [] and isinstance(fact, Exit) and fact.deal == "rsr_l_7", "the trader is the subject: a manual exit (O21)"
    (fact, *rest) = read(9090)
    assert rest == [] and isinstance(fact, StopOut) and fact.deal == "dusk_l_7" and fact.share == of_original(1, 3)
    (fact, *rest) = read(8797)
    assert rest == [] and isinstance(fact, Exit) and fact.deal == "cc_l_1"


def test_through_the_engine_both_close_the_deal_at_market() -> None:
    (record, *rest) = signals("эта вышла в ноль", engine_with())
    assert rest == [] and record["action"] == "stop_out" and record["execution"] == "market" and record["closes_deal"] is True
    (record, *rest) = signals("вышел в ноль", engine_with())
    assert rest == [] and record["action"] == "exit" and record["execution"] == "market" and record["closes_deal"] is True


# ---- retrospective praise is commentary, never a close (O16, LEDGER-7) --------------------------------------------------------

@pytest.mark.parametrize("clause", ["Сделка закрыта ✔", "Готово ✔", "Well Done", "готово ✔️\n\nСделка закрыта за 40 минут", "Сделка закрыта на 2 СП", "Вся сделка закрыта в профит со средней 4620$"])
def test_praise_alone_is_commentary(clause: str) -> None:
    (fact,) = facts(clause)
    assert isinstance(fact, Commentary) and fact.deal == DEAL and "O16" in fact.notes[0]


@pytest.mark.parametrize("clause", ["+1.5 СП (в сделке было 2СП)", "-0.19 СП"])
def test_a_result_figure_alone_is_commentary(clause: str) -> None:
    (fact,) = facts(clause)
    assert isinstance(fact, Commentary) and "O16" in fact.notes[0]


@pytest.mark.parametrize(
    ("message_id", "kinds_expected", "praise"),
    [
        (9090, ["STOP_OUT"], "профитом"),  # «бОльшая часть сделка закрыта с профитом ✔️» beside the stop-out
        (8843, ["ENTRY_FILL", "TAKE"], "Готов"),  # «Готов ✔️» beside the take
        (9175, ["TAKE"], "Сделка закрыта"),  # «Сделка закрыта ✔», «+1.5 СП (в сделке было 2СП)» beside the take
        (9238, ["TAKE"], "Сняли"),  # «Сняли более +42% роста» beside the take
        (9019, ["TAKE"], "Сделка закрыта"),
    ],
)
def test_praise_beside_a_close_is_a_note_never_a_second_close(message_id: int, kinds_expected: list[str], praise: str) -> None:
    read_facts = read(message_id)
    assert [fact.kind for fact in read_facts] == kinds_expected, kinds(read_facts)
    closing = next(fact for fact in read_facts if fact.kind in ("TAKE", "EXIT", "STOP_OUT"))
    assert any("O16" in note and praise in note for note in closing.notes), closing.notes


def test_the_size_aside_marks_the_close_and_a_signed_figure_does_not() -> None:
    """«(в сделке было 2СП)», «В сделке 2 СП»: a size stated as an aside marks the close (RES-8); «-0.08 СП» is a result."""
    (take,) = read(9175)
    assert isinstance(take, Take) and "size_note" in take.markers
    read_facts = read(9255)
    assert [fact.kind for fact in read_facts] == ["TAKE", "STOP_SUPPRESS"]
    assert "size_note" in read_facts[0].markers and "size_note" not in read_facts[1].markers, "the aside describes the position: the close alone carries it"
    (exit_, *rest) = facts("закрыл в микро-убыток (-0.08 СП)")
    assert rest == [] and isinstance(exit_, Exit) and "size_note" not in exit_.markers


def test_a_late_report_and_a_reconciliation_are_marked_on_the_facts() -> None:
    """«Вчера закрылся единственный тейк / Откупилось 4 мая» (9056): the result reports what happened earlier (RES-10,
    O26); «на руках осталась половина» (9067): a remark that reconciles the position, not an action."""
    read_facts = read(9056)
    assert [fact.kind for fact in read_facts] == ["ENTRY_FILL", "TAKE"] and all("late_report" in fact.markers for fact in read_facts)
    (take, *rest) = facts("Вчера закрыл тейк")
    assert rest == [] and isinstance(take, Take) and "late_report" in take.markers
    (take, *rest) = facts("закрыл тейк, объемом больше чем позавчера")
    assert rest == [] and isinstance(take, Take) and "late_report" not in take.markers, "a date the prose compares against dates nothing"
    (take, *rest) = read(9067)
    assert rest == [] and isinstance(take, Take) and take.share == of_original(17, 100) and "reconciliation_note" in take.markers


# ---- exits per target and by scope (scope item 5, O7) ------------------------------------------------------------------------


def test_a_bulk_close_under_a_tag_list_is_one_exit_per_tag() -> None:
    read_facts = facts("#zen_l_1\n#dash_l_5\n\nЭти лонги закрыл, здесь не пошло сразу", tagged=False)
    assert [fact.kind for fact in read_facts] == ["EXIT", "EXIT"] and [fact.deal for fact in read_facts] == ["zen_l_1", "dash_l_5"]
    read_facts = read(9130)
    assert [fact.kind for fact in read_facts] == ["EXIT"] * 4 and all("небольшим убытком" in note for fact in read_facts for note in fact.notes)
    assert [fact.kind for fact in read(9171)] == ["EXIT"] * 12, "«⚠️ Снова закрыл все эти лонги»: one exit per listed tag"
    assert [fact.kind for fact in read(8789)] == ["EXIT", "EXIT"], "«#vvv_l_2 и #trx_l_8 — Закрыл этих с мини-профитом»"


def test_a_scope_of_every_open_long_except_the_listed_tags() -> None:
    """8712 «Вышел из всех лонгов, кроме: #bnb_l_19 …»: one scoped exit, its exceptions the listed tags (O7)."""
    (exit_, *rest) = read(8712)
    assert rest == [] and isinstance(exit_, Exit) and exit_.deal is None and exit_.side == "long" and exit_.share is None
    assert exit_.scope is not None and exit_.scope.kind == "all_open_longs"
    assert exit_.scope.excludes == ("bnb_l_19", "btc_l_22", "eth_l_19", "sol_l_23", "zen_l_1", "dash_l_5", "xmr_l_2")
    assert exit_.scope.note == "Resolved against the ledger's latest state per deal (O7)."


def test_bare_tickers_map_to_the_latest_open_deal_and_the_mapping_is_recorded() -> None:
    """9277 «Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB»: a bare ticker is the latest open deal the ledger holds
    under it (O7); a ticker with no open deal is kept as written and excludes nothing (O32)."""
    context = ledger({"btc_l_23": ("open", [8742]), "eth_l_19": ("closed", [8705])})
    read_facts = PROFILE.interpret(message("Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB\n\nВ остальном всё спокойно", message_id=9277, minutes=1), context)
    (exit_, *rest) = read_facts
    assert rest == [] and isinstance(exit_, Exit) and exit_.scope is not None
    assert exit_.scope.excludes == ("btc_l_23", "ETH", "BNB") and exit_.scope.kind == "all_open_longs"
    assert any("BTC" in note and "btc_l_23" in note for note in exit_.notes) and any("ETH" in note and "no open deal" in note for note in exit_.notes)
    (bare, *rest) = read(9277)
    assert rest == [] and isinstance(bare, Exit) and bare.scope is not None
    assert bare.scope.excludes[:3] == ("BTC", "ETH", "BNB"), "with no ledger: the names as written"


def test_a_close_with_a_reference_price_and_a_result_is_one_exit() -> None:
    """8794 «здесь вышел по 2375$, около ноля»: one exit at market with the reference price; «Поменяю отложку» is
    future intent and creates nothing (FACT-18)."""
    (exit_, *rest) = read(8794)
    assert rest == [] and isinstance(exit_, Exit) and exit_.deal == "eth_l_19" and exit_.reference_price == Decimal("2375")
    (exit_, *rest) = read(8741)
    assert rest == [] and isinstance(exit_, Exit) and exit_.share == WholeRemainder() and exit_.reference_price == Decimal("87900")
    assert "reference_price_approximate" in exit_.markers, "«(~87900$)» (RES-3)"


# ---- corrections (scope item 6, FACT-8, O10) ----------------------------------------------------------------------------------


def earlier_facts() -> tuple[Fact, ...]:
    builder = Facts(start=T0)
    return (builder.take(8915, "neo_l_3", price="0.007848"), builder.stop_set(8915, "neo_l_3", stop=bu()))


def test_a_correction_withdraws_the_replied_to_facts_and_re_issues_them_under_the_right_tag() -> None:
    """8920 «извиняюсь, это #vet_l_5, а не #neo_l_3», a reply to 8915: RETRACTION of 8915 re-attributed to vet_l_5 with
    the replacement facts (FACT-8)."""
    context = InterpretationContext(deals={}, facts={8915: earlier_facts()})
    (retraction, *rest) = facts("извиняюсь, это #vet_l_5, а не #neo_l_3", context=context, reply_to=8915, tagged=False, message_id=8920)
    assert rest == [] and isinstance(retraction, Retraction)
    assert (retraction.deal, retraction.side, retraction.symbol) == ("vet_l_5", "long", "VET")
    assert (retraction.withdraws_message_id, retraction.withdraws_deal) == (8915, "neo_l_3")
    assert [fact.kind for fact in retraction.replacements] == ["TAKE", "STOP_SET"] and all(fact.deal == "vet_l_5" for fact in retraction.replacements)


@pytest.mark.parametrize("reply_to", [None, 8915])
def test_a_correction_the_ledger_cannot_back_is_not_processed(reply_to: int | None) -> None:
    """No reply, or a reply to a message whose facts the ledger does not hold: nothing is withdrawn, nothing guessed (O4)."""
    (fact, *rest) = facts("извиняюсь, это #vet_l_5, а не #neo_l_3", reply_to=reply_to, tagged=False)
    assert rest == [] and isinstance(fact, Unhandled) and "cannot back" in fact.notes[0]


def test_status_remarks_and_a_duplicates_correction_are_commentary() -> None:
    """8921 «по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ»: supplementary information carries nothing for
    the engine (O10), even when the replied-to message fed one deal; 8810 «второй XRP, извиняюсь» corrects a duplicate
    the engine already resolved (NOSIG-4)."""
    context = InterpretationContext(deals={}, facts={8915: earlier_facts()})
    (fact, *rest) = facts("по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ", context=context, reply_to=8915, tagged=False, message_id=8921)
    assert rest == [] and isinstance(fact, Commentary)
    (fact, *rest) = read(8810)
    assert rest == [] and isinstance(fact, Commentary)
    for message_id in (8806, 9173, 9176, 9185, 9190, 8941, 8856):
        assert [fact.kind for fact in read(message_id)] == ["COMMENTARY"], message_id


def test_vsyu_malinu_without_a_size_leaves_the_default_size() -> None:
    """«на всю малину» is a deal instruction with no size: the fact carries none, and the engine's 1 СП default applies
    (O12, FACT-11); the phrase is not a size aside and marks nothing."""
    (announce, *rest) = PROFILE.interpret(message("📌 ZEN / USDT - 1D\n\nС текущих, на всю малину\n\n#zen_l_9", message_id=101, minutes=1), EMPTY)
    assert rest == [] and isinstance(announce, DealAnnounce) and announce.deal == "zen_l_9" and announce.size_sp is None
    assert "size_note" not in announce.markers


def test_the_future_and_the_conditional_yield_nothing() -> None:
    """FACT-18: «Поменяю отложку», «шорты пока не закрываю», «если будет расти … можно будет закрыть» — intent, not action."""
    for text in ("#zen_l_1 - Поменяю отложку, учитывая объем", "#zen_l_1 - шорты пока не закрываю, перевес в лонг выше"):
        read_facts = PROFILE.interpret(message(text, message_id=101, minutes=1), EMPTY)
        assert all(not isinstance(fact, (Take, Exit, StopOut, StopSet, StopSuppress, TakePlanChange, EntryCancel)) for fact in read_facts), (text, kinds(read_facts))
    assert [fact.kind for fact in read(8839)] == ["COMMENTARY"]
    assert [fact.kind for fact in read(8794)] == ["EXIT"], "the exit before the future intent stands"


# ---- mixed messages keep the text's order (scope item 7) ---------------------------------------------------------------------

MIXED: dict[int, list[str]] = {
    8702: ["TAKE", "TAKE_PLAN_CHANGE", "STOP_SET"],
    8936: ["EXIT", "TAKE_PLAN_CHANGE", "STOP_SET"],
    9068: ["TAKE", "TAKE_PLAN_CHANGE", "STOP_SET"],
    9113: ["ENTRY_FILL", "TAKE", "STOP_SUPPRESS"],
    8723: ["STOP_OUT", "DEAL_ANNOUNCE"],
    8752: ["ENTRY_CANCEL", "ENTRY_FILL", "TAKE_PLAN_CHANGE"],
    8785: ["ENTRY_FILL", "ENTRY_FILL", "EXIT", "EXIT"],
    9056: ["ENTRY_FILL", "TAKE"],
    8735: ["ENTRY_FILL", "TAKE"],
    8766: ["ENTRY_FILL", "EXIT"],
    9172: ["ENTRY_FILL", "EXIT"],
    9233: ["TAKE", "STOP_SET"],
    9255: ["TAKE", "STOP_SUPPRESS"],
}


@pytest.mark.parametrize("message_id", sorted(MIXED))
def test_a_mixed_message_yields_its_facts_in_the_texts_order(message_id: int) -> None:
    assert kinds(read(message_id)) == MIXED[message_id]


def test_the_named_mixed_messages_carry_their_values() -> None:
    take, plan, stop_set = read(8702)
    assert isinstance(take, Take) and take.share == of_original(2, 3) and take.levels[0].price == Decimal("97000")
    assert isinstance(plan, TakePlanChange) and plan.change == "set" and plan.levels[0].price == Decimal("103890")
    assert isinstance(stop_set, StopSet) and stop_set.stop.price is None and stop_set.stop.basis == "breakeven"
    exit_, plan, stop_set = read(8936)
    assert isinstance(exit_, Exit) and exit_.share == of_original(4, 5), "«закрываю 80% позы»: a close being made, at market"
    assert isinstance(plan, TakePlanChange) and plan.levels[0].price == Decimal("77690")
    assert isinstance(stop_set, StopSet) and stop_set.stop.price == Decimal("64330") and stop_set.stop.basis == "breakeven"
    fill, take, suppress = read(9113)
    assert isinstance(fill, EntryFill) and isinstance(take, Take) and take.share == of_original(1, 3) and isinstance(suppress, StopSuppress)
    stop_out, announce = read(8723)
    assert isinstance(stop_out, StopOut) and stop_out.deal == "xmr_l_2" and isinstance(announce, DealAnnounce) and announce.deal == "xmr_l_3"
    cancel, fill, plan = read(8752)
    assert isinstance(cancel, EntryCancel) and cancel.timeframe == "4H" and isinstance(fill, EntryFill) and fill.timeframe == "4H"
    assert isinstance(plan, TakePlanChange) and plan.change == "equal" and len(plan.levels) == 2


# ---- what stays unhandled or commentary (O4, O7) -----------------------------------------------------------------------------

UNHANDLED: dict[int, tuple[str | None, str]] = {
    9165: (None, "outside the standard set; not processed (O7)"),
    9166: (None, "outside the standard set; not processed (O7)"),
    8824: (None, "outside the standard set; not processed (O7)"),
    8996: ("xag_l_2", "not in the standard dictionary; not processed (O4)"),
}


@pytest.mark.parametrize("message_id", sorted(UNHANDLED))
def test_the_non_standard_messages_are_unhandled_and_nothing_is_guessed(message_id: int) -> None:
    (fact, *rest) = read(message_id)
    deal, note = UNHANDLED[message_id]
    assert rest == [] and isinstance(fact, Unhandled) and fact.deal == deal and fact.notes[0] == note


def test_the_export_yields_exactly_these_unhandled_messages() -> None:
    """Over the export the UNHANDLED messages are the non-standard texts alone; the list is the evidence (O4, O7).
    Read without a ledger context, 8920 joins them: a correction needs the facts of the message it corrects, which
    only the journal holds — through the fold it is the retraction (``test_mozart_corpus`` pins the fold's four)."""
    from mozart_support import corpus

    unhandled = sorted({observation.id for observation in corpus().values() if any(isinstance(fact, Unhandled) for fact in PROFILE.interpret(observation, EMPTY))})
    assert unhandled == sorted([*UNHANDLED, 8920])


def test_ostavil_tolko_is_a_bulk_exit_of_the_side_minus_the_listed() -> None:
    """MUSA-14, item 6, on O7 («массовый выход - да, по последним состояниям»): «Из хэдж-шортов оставляю только
    #btc_s_6» (8940) is an EXIT of every other open hedge short — a scope of the shorts' side minus the tag
    written whole; «из последних лонгов оставил только ICP» (9025) is the longs' instruction, and its «последних»
    narrows the set to positions the text does not name: that scope is unclear and resolves no target (O33).
    Neither is a remark any more.

    The family is what those two messages are and nothing wider (the MUSA-14 review, finding 1): with two open
    longs and two open shorts in the ledger, a remark on one deal in the singular, a conditional and a pronoun for
    the kept deal close nothing — an UNHANDLED fact, no Exit of either side, every deal still open (FACT-9, O4;
    FACT-18 for the conditional). The kept list may hold several whole tags or bare tickers, and a sentence-final
    point may follow it."""
    read_facts = read(8940)
    (exit_, *rest) = read_facts
    assert rest == [] and isinstance(exit_, Exit) and exit_.deal is None and exit_.side == "short" and exit_.share is None
    assert exit_.scope is not None and exit_.scope.kind == "all_open_shorts" and exit_.scope.excludes == ("btc_s_6",)
    assert (exit_.scope.note or "").startswith("Of the side's open positions only the listed stay open"), exit_.scope.note
    read_facts = read(9025)
    (exit_, *rest) = read_facts
    assert rest == [] and isinstance(exit_, Exit) and exit_.side == "long" and exit_.scope is not None
    assert exit_.scope.kind == "unclear" and exit_.scope.excludes == ("ICP",), "a bare ticker is mapped against the ledger, never here"
    assert "«последних»" in (exit_.scope.note or ""), exit_.scope.note
    for text, side, kind, excludes in (
        ("#btc_s_6\n\nИз хэдж-шортов оставляю только #btc_s_6 и #eth_s_5.", "short", "all_open_shorts", ("btc_s_6", "eth_s_5")),
        ("из лонгов оставил только ZEN, DASH", "long", "all_open_longs", ("ZEN", "DASH")),
    ):
        (exit_, *rest) = facts(text, tagged=False)
        assert rest == [] and isinstance(exit_, Exit) and exit_.side == side and exit_.scope is not None, text
        assert (exit_.scope.kind, exit_.scope.excludes) == (kind, excludes), text
    engine = DealEngine()
    builder = Facts()
    for fact in (
        builder.announce(9000, "zen_l_1", entry_price="10", takes=["12"], kind="market", symbol="ZEN", timeframe="4H"),
        builder.announce(9001, "dash_l_5", entry_price="20", takes=["24"], kind="market", symbol="DASH", timeframe="4H"),
        builder.announce(9002, "btc_s_6", entry_price="60000", takes=["55000"], kind="market", side="short", symbol="BTC", timeframe="4H"),
        builder.announce(9003, "eth_s_5", entry_price="3000", takes=["2800"], kind="market", side="short", symbol="ETH", timeframe="4H"),
    ):
        engine.apply(fact)
    assert len(engine.deals) == 4 and {deal.status for deal in engine.deals.values()} == {"open"}
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    for text in (
        "#zen_l_1 - лонг оставил только один тейк",
        "#zen_l_1 - от лонга оставил только половину",
        "#btc_s_6 - хэдж-шорт оставляю только если биток не пробьёт 70к",
        "#btc_s_6 - из хэдж-шортов оставляю только его",
        "#zen_l_1 - оставил только один тейк",
        "#zen_l_1 - тейк оставил только один",
    ):
        read_facts = facts(text, context=context, message_id=9100)
        assert [fact.kind for fact in read_facts] == ["UNHANDLED"], (text, [fact.kind for fact in read_facts])
        records = [project(result) for fact in read_facts for result in engine.apply(fact)]
        assert [record["action"] for record in records] == ["unhandled"], (text, records)
    assert {deal.status for deal in engine.deals.values()} == {"open"}, "no deal of either side was closed"


def test_a_remark_names_the_deal_its_prose_names_by_tag() -> None:
    """MUSA-14, item 4b (NOSIG-1, O10): a tag in the prose is still a reference — «по #neo_l_3 сделка открыта,
    там пока без фиксаций и без БУ» (8921) names ``neo_l_3`` on its remark and stays informational; several tags
    name no one deal (O5)."""
    (remark, *rest) = read(8921)
    assert rest == [] and isinstance(remark, Commentary) and remark.deal == "neo_l_3"
    assert [fact.deal for fact in facts("по #zen_l_1 сделка открыта, там пока без фиксаций и без БУ", tagged=False)] == ["zen_l_1"]
    assert all(fact.deal is None for fact in facts("по #zen_l_1 и #dash_l_5 сделка открыта, там пока без фиксаций и без БУ", tagged=False))
