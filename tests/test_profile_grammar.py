"""The first channel's grammar, one test per message class, on inline snippets.

Each test feeds the profile a synthetic observation (or a few, where the reading leans on what
came before) and checks the facts by kind, deal and the fields the wording settles. The
negatives are here too: the wording the standard dictionary does not settle must come out
``Unprocessed``, never a guess. The cases themselves are in :mod:`tests.test_profile_cases`.
"""

from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any

import pytest

from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.app import select_profile
from analyst.config import AnalystSettings
from analyst.domain.channel import (
    DealEngine,
    EntryAnnounced,
    Fact,
    FactSource,
    NoSignal,
    Unprocessed,
)
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals import Result
from analyst.domain.vocabulary import FLAGS
from analyst.ports.profile import ChannelProfileProtocol, MessageWindow, ProfileContext
from tests.engine_support import DEFAULT_TIME, at, d, dicts
from tests.profile_messages import EXPORT_IDS, MESSAGES

WINDOW = MessageWindow(EXPORT_IDS)
NOTHING = MessageWindow(frozenset())


def read(text: str, *, reply_to: int | None = None, window: MessageWindow = WINDOW, profile: TelegramTextProfile | None = None, message_id: int = 99001) -> list[Fact]:
    """One synthetic message read by a fresh profile (or the given one) over the observed window."""
    owner = profile if profile is not None else TelegramTextProfile()
    observation = SourceObservation(
        source="telegram",
        message_id=message_id,
        time=datetime.strptime(f"{DEFAULT_TIME} UTC+06:00", "%d.%m.%Y %H:%M:%S UTC%z"),
        text=text,
        reply_to=reply_to,
    )
    return list(owner.interpret(observation, window))


def reasons(facts: Sequence[Fact]) -> list[str | None]:
    """The reason of each fact, as the no-signal and unprocessed facts carry one."""
    return [fact.reason if isinstance(fact, NoSignal | Unprocessed) else None for fact in facts]


def described(facts: Sequence[Fact]) -> list[tuple[str, str | None, str | None]]:
    """Each fact's kind, deal and reason (``None`` where the fact carries none)."""
    return [(fact.kind, fact.deal_id, fact.reason if isinstance(fact, NoSignal | Unprocessed) else None) for fact in facts]


def kinds(facts: Sequence[Fact]) -> list[tuple[str, str | None]]:
    return [(fact.kind, fact.deal_id) for fact in facts]


def one(facts: Sequence[Fact], kind: str, deal: str | None = None) -> Any:
    """The one fact of the kind (for the deal) among the facts; the tests read the kind's own fields freely."""
    matching = [fact for fact in facts if fact.kind == kind and (deal is None or fact.deal_id == deal)]
    assert len(matching) == 1, f"expected one {kind} for {deal}, got {kinds(facts)}"
    return matching[0]


# -- tags and the header ----------------------------------------------------------------------------------------


def test_single_and_double_letter_tickers_are_deals_and_the_side_comes_from_the_tag() -> None:
    long_ = one(read("📌 H / USDT - 4H\n\nС текущих\n\n#h_l_1"), "entry_announced", "h_l_1")
    short = one(read("📌 AT / USDT - 4H\n\nОтложка\n\n#at_s_2"), "entry_announced", "at_s_2")
    assert long_.side == "long" and short.side == "short"
    assert long_.instrument.ticker == "H" and short.instrument.ticker == "AT"
    assert long_.instrument.timeframe == "4H"


def test_vocabulary_outside_the_dictionary_is_unprocessed_not_guessed() -> None:
    for text in ("#crypto_invest\n\nПокупаем", "#table\n\nОбновил", "МДС по всем сделкам", "#x_l_1 - зацепило )"):
        facts = read(text)
        assert [(fact.kind, fact.reason) for fact in facts if isinstance(fact, Unprocessed)] == [("unprocessed", "not_in_standard_dictionary")], text


def test_the_header_names_ticker_quote_display_and_timeframe() -> None:
    plain = one(read("📌 TRX / USDT - 1D\n\nОтложка\n\n#trx_l_9"), "entry_announced")
    assert (plain.instrument.ticker, plain.instrument.quote, plain.instrument.display, plain.instrument.timeframe) == ("TRX", "USDT", None, "1D")
    named = one(read("📌 НОВАТЭК (NVTK) - 1D\n\nС текущих\n\n#nvtk_l_1"), "entry_announced")
    assert (named.instrument.ticker, named.instrument.display, named.instrument.timeframe) == ("NVTK", "НОВАТЭК", "1D")
    split = one(read("📌 Медь (XCUUSD) - 4H\n\nОтложка\n\n#xcu_l_1"), "entry_announced")
    assert (split.instrument.ticker, split.instrument.quote) == ("XCU", "USD")


@pytest.mark.parametrize(
    ("header", "asset_class"),
    [
        ("📌 Золото (XAUT) - 1D\n\nС текущих\n\n#xaut_l_1", "commodity"),
        ("📌 Серебро (XAG) - 1D\n\nС текущих\n\n#xag_l_1", "commodity"),
        ("📌 Нефть (UKO) - 24H\n\nОтложка\n\n#uko_l_1", "commodity"),
        ("📌 Медь (XCUUSD) - 4H\n\nОтложка\n\n#xcu_l_1", "commodity"),
        ("📌 Озон (OZON) - 1D\n\nС текущих\n\n#ozon_l_1", "stock"),
        ("📌 Лукойл (LKOH) - 1D\n\nС текущих\n\n#lkoh_l_1", "stock"),
        ("📌 NVTK / USDT - 1D\n\nС текущих\n\n• Это РУ-фонда\n\n#nvtk_l_1", "stock"),
        ("📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1", "crypto"),
    ],
)
def test_the_display_name_settles_the_asset_class(header: str, asset_class: str) -> None:
    assert one(read(header), "entry_announced").instrument.asset_class == asset_class


# -- announcements ----------------------------------------------------------------------------------------------


def test_deferred_and_market_announcements_with_a_default_size() -> None:
    deferred = one(read("📌 DUSK / USDT - 1D\n\nОтложка\n\n#dusk_l_4"), "entry_announced")
    market = one(read("📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"), "entry_announced")
    assert deferred.entry.kind == "deferred" and market.entry.kind == "market"
    assert deferred.entry.size is not None and deferred.entry.size.units == "1" and deferred.entry.size.basis == "default"
    assert deferred.entry.levels == market.entry.levels
    assert [level.price for level in deferred.entry.levels] == [None]
    assert [level.source for level in deferred.entry.levels] == ["chart"]
    assert "U-LEVEL-ON-CHART" in deferred.flags
    # the text prices neither the takes nor the stop: nothing is guessed
    assert deferred.takes is None and deferred.takes_count is None and deferred.stop is None and not deferred.take_deferred


def test_a_hedge_short_leaves_the_entry_kind_to_the_chart_unless_it_was_opened() -> None:
    hedge = one(read("📌 HYPE / USDT - 1D\n\nХэдж-шорт\n\n#hype_s_1"), "entry_announced")
    assert hedge.entry.kind is None and hedge.side == "short" and hedge.instrument.timeframe == "1D"

    opened = one(read("📌 Открыл еще один хэдж-шорт по BNB на 1.5 СП\n\n#bnb_s_6"), "entry_announced")
    assert opened.entry.kind == "market" and opened.entry.size is not None and opened.entry.size.units == "1.5"


@pytest.mark.parametrize(("body", "units", "basis"), [("Отложка, на 2 СП", "2", "explicit"), ("Отложка на 2 СП", "2", "explicit"), ("С текущих. На 3 СП", "3", "explicit"), ("Отложка на 1.5 СП", "1.5", "explicit"), ("Отложка", "1", "default")])
def test_the_size_is_read_from_the_text_with_one_standard_position_by_default(body: str, units: str, basis: str) -> None:
    entry = one(read(f"📌 ADA / USDT - 1D\n\n{body}\n\n#ada_l_18"), "entry_announced").entry
    assert entry.size is not None and (entry.size.units, entry.size.basis) == (units, basis)


def test_a_deferred_take_coloured_zones_and_the_risk_mark() -> None:
    cyan = one(read("📌 BTC / USDT - 1D\n\nНовая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23"), "entry_announced")
    yellow = one(read("📌 BTC / USDT - 1D\n\nОтложка на 2 СП по желтым линиям\n\n#btc_l_23"), "entry_announced")
    assert cyan.entry.zones == "cyan" and yellow.entry.zones == "yellow"
    assert cyan.take_deferred and not yellow.take_deferred
    risk = one(read("📌 OP / USDT - 1D\n\nС текущих\n\n⚠️ РИСК\n\n#op_l_7"), "entry_announced")
    prose = one(read("📌 H / USDT - 4H\n\nС текущих, но это рисковая сделка\n\n#h_l_1"), "entry_announced")
    assert risk.risk_mark and not prose.risk_mark


def test_one_message_may_announce_several_deals() -> None:
    facts = read("📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n3) XRP - на 1 СП\n\n#btc_s_6 | #eth_s_5 | #xrp_s_2")
    announced: list[Any] = [fact for fact in facts if fact.kind == "entry_announced"]
    assert [(fact.deal_id, fact.instrument.ticker, fact.entry.size.units if fact.entry.size else None) for fact in announced] == [
        ("btc_s_6", "BTC", "3"),
        ("eth_s_5", "ETH", "3"),
        ("xrp_s_2", "XRP", "1"),
    ]
    assert {fact.side for fact in announced} == {"short"}
    assert {fact.entry.kind for fact in announced} == {"market"}  # «Открыл хэдж-шорты» opens positions (T5)
    assert {fact.pinned for fact in announced} == {True}  # every 📌 reaches the engine, which alone judges a re-post


# -- pending operations -----------------------------------------------------------------------------------------


def test_a_changed_pending_is_a_new_chart_level_and_a_new_timeframe() -> None:
    changed = one(read("#vvv_l_1 - поменял отложку и ТФ на 4H"), "entry_changed")
    assert changed.instrument.timeframe == "4H" and changed.instrument.ticker == "VVV"
    assert [(level.price, level.source) for level in changed.levels] == [(None, "chart")]
    assert "U-LEVEL-ON-CHART" in changed.flags and changed.size is None
    again = one(read("#ordi_l_4 - снова поменял отложку"), "entry_changed")
    assert again.deal_id == "ordi_l_4"


@pytest.mark.parametrize("text", ["#wlfi_l_1 - снял эту отложку", "#dusk_l_4 - снял отложку", "#scrt_l_2 - эту отложку снял", "#dusk_l_5 - эту отложку тоже снял", "#blur_l_3 - убрал отложку"])
def test_a_cancelled_pending_is_cancel_only(text: str) -> None:
    assert kinds(read(text)) == [("entry_cancelled", text.split(" - ")[0][1:])]


def test_a_replaced_pending_is_placed_again_as_deferred() -> None:
    facts = read("#dusk_l_4 - вернул отложку с новыми параметрами")
    announced = one(facts, "entry_announced")
    assert announced.entry.kind == "deferred" and announced.deal_id == "dusk_l_4"


@pytest.mark.parametrize("text", ["#icp_l_2 - убрал отложку, вошел по текущим с новыми параметрами сделки", "#aero_l_1 - убрал отложку, поменял параметры сделки и зашел по текущим", "#zec_l_12 - убрал отложку и вошел по текущим с другими параметрами"])
def test_a_pending_replaced_by_a_market_entry_is_cancel_plus_market(text: str) -> None:
    facts = read(text)
    deal = text.split(" - ")[0][1:]
    assert kinds(facts) == [("entry_cancelled", deal), ("entry_replaced_with_market", deal)]
    replaced = one(facts, "entry_replaced_with_market")
    assert replaced.entry.kind == "market" and replaced.takes_count is None


def test_a_replacement_with_equal_takes_names_their_count_and_the_new_timeframe() -> None:
    facts = read("#chz_l_4 - поменял ТФ на 4H, параметры сделки и вошел по текущим (на равных 2 тейка)")
    replaced = one(facts, "entry_replaced_with_market")
    assert replaced.takes_count == 2 and replaced.take_source == "chart" and replaced.instrument.timeframe == "4H"


def test_a_manual_activation_names_its_price_and_a_reported_fill_does_not() -> None:
    manual = one(read("#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$"), "entry_activated")
    assert manual.price == "0.4515" and manual.manual
    reported = one(read("#link_l_11 - этот откупился"), "entry_activated")
    assert reported.price is None and not reported.manual and not reported.reported_late


def test_a_fill_reported_with_its_date_is_a_late_report() -> None:
    late = one(read("#xcu_l_1 - Откупилось 4 мая, до снятия всех оставшихся отложек"), "entry_activated")
    assert late.reported_late and late.filled_on == "2026-05-04" and late.price is None


def test_add_on_parameters_changed_with_the_size_raised() -> None:
    changed = one(read("#eth_l_19 - поменял параметры добора и увеличил объем добора до 3 СП"), "entry_changed")
    assert changed.size == "3" and changed.size_basis == "added" and changed.instrument.ticker == "ETH"


@pytest.mark.parametrize(("text", "zones"), [("#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка", "cyan"), ("#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст", "yellow")])
def test_an_add_on_by_the_coloured_lines(text: str, zones: str) -> None:
    facts = read(text)
    added = one(facts, "size_added")
    assert added.size == ("2" if zones == "cyan" else "3") and added.zones == zones
    # the plural wording leaves the count of lines to the chart (O18, O24): no level is invented
    assert added.levels == () and "U-LEVEL-ON-CHART" in added.flags
    assert added.take_deferred == (zones == "cyan")


def test_an_add_on_by_a_single_line_carries_one_chart_level() -> None:
    added = one(read("#bnb_l_19 - добавлюсь еще на 2 СП по голубой линии"), "size_added")
    assert [(level.price, level.source) for level in added.levels] == [(None, "chart")]


def test_an_add_on_that_names_no_colour_means_the_cyan_zones() -> None:
    """T6: a добор with no colour word reads the cyan zones; without a reading their count is the chart's to give."""
    changed = one(read("#eth_l_19 - поменял параметры добора и увеличил объем добора до 3 СП"), "entry_changed")
    assert changed.zones == "cyan" and [(level.price, level.source) for level in changed.levels] == [(None, "chart")]
    assert changed.stop is None and "U-CHART-UNREAD" not in changed.flags

    added = one(read("#eth_l_19 - добавлюсь еще на 2 СП"), "size_added")
    assert added.zones == "cyan" and added.levels == () and "U-LEVEL-ON-CHART" in added.flags


# -- exits ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "basis", "fraction", "final"),
    [
        ("#rose_l_7 - закрыл 2/3 позы", "original", "2/3", False),
        ("#aave_l_17 - закрыл треть", "original", "1/3", False),
        ("#dash_l_6 - закрыл половину", "original", "1/2", False),
        ("#xmr_l_2 - закрыл 75% позы", "original", "75/100", False),
        ("#inj_l_5 - закрыл еще 17% позы", "original", "17/100", False),
        ("#dusk_l_7 - закрыл еще треть", "original", "1/3", False),
        ("#dydx_l_3 - закрыл 2/3", "original", "2/3", False),
        ("#rose_l_7 - закрыл остаток", "remainder", "1", False),
        ("#cc_l_1 - закрыл остатки по текущим", "remainder", "1", False),
        ("#fil_l_3 - закрыл оставшиеся 20% в текущий профит", "remainder", "1", False),
        ("#xag_l_1 - закрыл половину остатка", "remainder", "1/2", False),
        ("#aave_l_17 - закрыл половину оставшегося", "remainder", "1/2", False),
        ("#inj_l_8 - закрыл последнюю треть по текущим", "remainder", "1", True),
        ("#eth_l_20 - закрыл вторую половину этого лонга по текущим", "remainder", "1", False),
        ("#pippin_l_2 - тоже вышел", "remainder", "1", False),
    ],
)
def test_exit_shares_of_the_position_or_of_the_remainder(text: str, basis: str, fraction: str, final: bool) -> None:
    exit_ = one(read(text), "exit")
    assert exit_.share is not None and (exit_.share.basis, exit_.share.fraction) == (basis, fraction)
    assert exit_.final is final and exit_.price is None and exit_.execution == "market" and exit_.trigger == "manual"


def test_a_remaining_percent_is_the_remainder_with_its_percent_stated_for_the_ledger() -> None:
    """T10(c): «закрыл оставшиеся 20%» closes the remainder, and the 20% is what the wording says was left, for the ledger to check."""
    exit_ = one(read("#fil_l_3 - закрыл оставшиеся 20% в текущий профит"), "exit")
    assert exit_.share is not None and (exit_.share.basis, exit_.share.fraction) == ("remainder", "1")
    assert exit_.remainder_before == "20/100"
    assert one(read("#rose_l_7 - закрыл остаток"), "exit").remainder_before is None
    assert one(read("#inj_l_8 - закрыл последнюю треть по текущим"), "exit").remainder_before is None


def test_a_price_in_the_text_makes_the_exit_a_limit_at_that_price() -> None:
    exit_ = one(read("#rose_l_7 - закрыл 2/3 позы по 0.0197"), "exit")
    assert (exit_.price, exit_.execution, exit_.trigger) == ("0.0197", "limit", "take")
    dollar = one(read("#xag_l_1 - закрыл 2/3 позы по 73$"), "exit")
    assert dollar.price == "73"


def test_an_approximate_price_is_flagged_and_the_market_wording_wins_over_the_price() -> None:
    exit_ = one(read("#btc_l_22 - закрыл оставшуюся 1/3 лонга от 86230, по текущей цене (~87900$)"), "exit")
    assert exit_.price == "87900" and "U-PRICE-APPROXIMATE" in exit_.flags
    assert (exit_.execution, exit_.trigger) == ("market", "manual")
    assert exit_.share is not None and exit_.share.basis == "remainder"


def test_take_indices_and_the_manual_wording() -> None:
    first = one(read("#hype_l_8 - закрыл первый тейк"), "exit")
    second = one(read("#link_l_11 - закрыл второй тейк"), "exit")
    bare = one(read("#dusk_l_4 - откупился и быстро закрыл тейк"), "exit")
    last = one(read("#xag_l_1 - серебро закрыло последний тейк"), "exit")
    hit = one(read("#ar_l_7 - прошил финальный тейк"), "exit")
    for exit_, index in ((first, 1), (second, 2)):
        assert exit_.take_index == index and (exit_.execution, exit_.trigger) == ("limit", "take")
    # «закрыл тейк» names a take by no index: the ledger resolves the deal's one live take, or leaves the share unknown
    assert bare.take_index is None and bare.share is None and (bare.execution, bare.trigger) == ("limit", "take")
    for exit_ in (last, hit):
        assert exit_.take_index is None and exit_.share is not None and exit_.share.basis == "remainder"
        assert (exit_.execution, exit_.trigger) == ("limit", "take")


def test_a_take_hit_is_a_take_exit_not_a_manual_close() -> None:
    """S1: «ударил в тейк» (8885) is the take taken at its level; «ударил в финальный тейк» (9051) the last one; never a close by hand."""
    hit = one(read("#comp_l_2 - откупился и прямо идеально ударил в тейк\n\nГотово ✔️"), "exit")
    assert hit.take_index is None and hit.share is None and hit.price is None
    assert (hit.execution, hit.trigger) == ("limit", "take")
    assert one(read("#comp_l_2 - откупился и прямо идеально ударил в тейк\n\nГотово ✔️"), "close_confirmed")

    final = one(read("#icp_l_3 - откупился и ударил в финальный тейк"), "exit")
    assert final.share is not None and final.share.basis == "remainder" and (final.execution, final.trigger) == ("limit", "take")

    # the verb alone is still not an exit: «зацепило» / «ударил» without a take word are not in the dictionary
    assert reasons(read("#xag_l_2 - зацепило )")) == ["not_in_standard_dictionary"]
    assert kinds(read("#x_l_1 - ударил по рыночке")) == [("no_signal", "x_l_1")]


def test_the_only_take_closes_the_whole_position_by_its_wording() -> None:
    """E29: «единственный тейк» is the deal's one take and the whole position; the wording states the share the ledger may not know."""
    only = one(read("#xcu_l_1 - да, и про медь совсем забыл. Вчера закрылся единственный тейк"), "exit")
    assert only.take_index == 1 and only.share is not None and (only.share.basis, only.share.fraction) == ("original", "1")
    assert (only.execution, only.trigger) == ("limit", "take")


def test_a_position_that_closes_herself_is_an_exit_too() -> None:
    """T10(d): «закрылась» / «закрылось» are exit verbs, as «закрылся» is."""
    for text in ("#a_l_1 - сделка закрылась в плюс", "#b_l_1 - все закрылось", "#c_l_1 - тейк закрылся сам"):
        exit_ = one(read(text), "exit")
        assert exit_.share is not None and exit_.share.basis == "remainder"


def test_one_exit_per_deal_per_message_even_when_the_prose_retells_it() -> None:
    facts = read("#aero_l_3 - остаток закрыл в небольшой минус\n\nУчитывая профит сверху в общем закрыл около ноля")
    assert [kind for kind, _ in kinds(facts)] == ["exit"]


def test_a_stated_remainder_annotates_the_exit_without_a_result_of_its_own() -> None:
    facts = read("#inj_l_5 - закрыл еще 17% позы, на руках осталась половина")
    stated = one(facts, "no_signal")
    assert stated.reason == "stated_remainder" and stated.stated_remainder == "1/2" and not stated.report


def test_a_fifty_percent_remainder_is_stated_as_a_half() -> None:
    stated = one(read("#ondo_l_10 - закрыл еще 17%, на руках осталось 50% позы"), "no_signal")
    assert stated.stated_remainder == "1/2"


# -- stop events and changes ------------------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["#xmr_l_2 - выбил остатки в БУ", "#dash_l_6  - этот выбил остатки в БУ", "#dusk_l_7 - оставшаяся треть вылетела в БУ", "#ada_l_18 - эта также наконец-то вышла в ноль"])
def test_a_position_that_came_out_at_breakeven_is_a_stop_hit(text: str) -> None:
    deal = text.split()[0][1:]
    assert kinds(read(text)) == [("stop_hit", deal)]


@pytest.mark.parametrize("text", ["#xrp_l_16 - здесь вышел в ноль на отскоке", "#near_l_4 - закрыл около ноля", "#ordi_l_5 - закрылся в микро-профит, считаю что в ноль", "#zec_l_12 - вышел в микро-убыток (-0.08 СП)", "#zen_l_2 - вышел около ноля", "#safe_l_1 - тоже выхожу с небольшим убытком в -0.19 СП"])
def test_a_trader_leaving_near_zero_is_a_manual_exit_of_the_remainder(text: str) -> None:
    exit_ = one(read(text), "exit")
    assert exit_.share is not None and exit_.share.basis == "remainder" and exit_.share.fraction == "1"
    assert (exit_.execution, exit_.trigger) == ("market", "manual")
    assert [fact for fact in read(text) if fact.kind == "stop_hit"] == []


def test_a_future_knockout_is_not_a_stop_hit_and_prose_risk_is_not_a_mark() -> None:
    facts = read("#hype_l_10 - закрыл остаток по текущим, шанс что выбьет БУ теперь высокий")
    assert [kind for kind, _ in kinds(facts)] == ["exit"]


@pytest.mark.parametrize(("text", "price"), [("#inj_l_5 - стоп перевел в БУ", None), ("#aero_l_1 - закрыл половину\n\nСтоп в БУ", None), ("#aero_l_1 - закрыл половину, стоп в БУ", None), ("#link_l_12 - закрыл половину\n\nСтоп сразу в БУ", None), ("#btc_l_22 - закрываю 80% позы\n\nСтоп в БУ, на 64330$", "64330")])
def test_the_stop_moved_to_breakeven_with_its_price_when_stated(text: str, price: str | None) -> None:
    moved = one(read(text), "stop_moved")
    assert moved.action == "to_breakeven" and moved.price == price
    assert moved.level_source == ("text" if price else None)


def test_a_stop_standing_at_breakeven_is_a_status_not_a_change() -> None:
    facts = read("#link_l_12 - закрыл еще половину оставшегося\n\nСтоп стоит в БУ")
    assert [kind for kind, _ in kinds(facts)] == ["exit"]


@pytest.mark.parametrize("text", ["#ton_l_9 - закрыл треть\n\nСтоп в БУ пока что НЕ перевожу", "#aave_l_17 - закрыл треть\n\nБез БУ пока что", "#rune_l_11 - закрыл треть\n\nПока что без БУ", "#sber_l_10 - закрыл треть\n\nпока что без БУ", "#ltc_l_7 - закрыл треть\n\nБез БУ", "#inj_l_8 - закрыл 1/3\n\nБез БУ", "#bnb_l_19 - закрыл треть, без БУ пока что"])
def test_the_automatic_breakeven_withheld_persists_as_a_state(text: str) -> None:
    facts = read(text)
    assert [kind for kind, _ in kinds(facts)] == ["exit", "auto_bu_withheld"]
    assert "U-LEVEL-ON-CHART" not in one(facts, "auto_bu_withheld").flags


def test_a_status_statement_borrowing_the_withhold_words_is_not_a_withhold() -> None:
    facts = read("по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ", reply_to=8915)
    assert [(kind, reason) for kind, _, reason in described(facts)] == [("no_signal", "status_statement")]


# -- take structure ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["#hype_l_8 - разделил тейк пополам", "#jto_l_3 - разбил тейк пополам", "#rose_l_8 - это разделил на 2 тейка"])
def test_a_take_split_in_two(text: str) -> None:
    split = one(read(text), "take_split")
    assert split.parts == 2


def test_two_equal_takes_are_set_on_the_position() -> None:
    set_ = one(read("#sol_l_24 - выставил 2 равных тейка"), "take_levels_set")
    assert set_.takes_count == 2 and set_.on is None and set_.change == "set" and set_.level_source == "chart"
    assert "U-LEVEL-ON-CHART" in set_.flags


@pytest.mark.parametrize(("text", "price", "count", "change"), [("#btc_l_22 - по 97000$ закрыл 2/3 позы\n\nНа остаток тейк на 103890$", "103890", None, "set"), ("#btc_l_22 - закрываю 80% позы\n\nНа остаток ставлю тейк - 77690$", "77690", None, "set"), ("#aave_l_17 - закрыл половину оставшегося\n\nНа остаток поднял тейк повыше (см. скрин)", None, None, "raise"), ("#chz_l_5 - закрыл половину остатка\n\nНа оставшееся поставил ТП повыше", None, None, "raise"), ("#aero_l_1 - закрыл ещё половину остатка\n\nПоследний ТП поднял повыше (см. скрин)", None, None, "raise"), ("#ordi_l_4 - закрыл половину, на остаток сделал 2 тейка (см. скрин)", None, 2, "set")])
def test_takes_set_on_the_remainder(text: str, price: str | None, count: int | None, change: str) -> None:
    set_ = one(read(text), "take_levels_set")
    assert set_.on == "remainder" and set_.change == change
    if price is not None:
        assert set_.takes is not None and [(take.price, take.source) for take in set_.takes] == [(price, "text")]
    else:
        assert set_.takes_count == count
        assert ("U-LEVEL-ON-CHART" in set_.flags) is True


def test_a_first_take_closed_by_hand_cancels_the_level_and_exits_it_by_index() -> None:
    facts = read("#cc_l_1 - первый тейк закрыл вручную")
    assert kinds(facts) == [("take_level_cancelled", "cc_l_1"), ("exit", "cc_l_1")]
    exit_ = one(facts, "exit")
    assert exit_.take_index == 1 and (exit_.execution, exit_.trigger) == ("manual", "manual")


# -- bulk -------------------------------------------------------------------------------------------------------


def test_a_bulk_exit_except_named_deals() -> None:
    facts = read("Вышел из всех лонгов, кроме:\n\n#bnb_l_19\n#btc_l_22\n\n—\n\nТрамп внёс коррективы")
    bulk = one(facts, "bulk_exit")
    assert bulk.side == "long" and bulk.scope == "all_open_positions" and bulk.deals is None
    assert bulk.except_deals == ("bnb_l_19", "btc_l_22")


def test_a_bulk_exit_except_named_tickers() -> None:
    bulk = one(read("Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB, XMR, SOL, ADA, TRX и AVAX\n\nВ остальном около нуля"), "bulk_exit")
    assert bulk.except_tickers == ("BTC", "ETH", "BNB", "XMR", "SOL", "ADA", "TRX", "AVAX") and bulk.side == "long"
    assert bulk.except_deals == ()


def test_keeping_only_one_hedge_short_implies_the_exit_of_the_others() -> None:
    bulk = one(read("Из хэдж-шортов оставляю только #btc_s_6\n\nС ним буду работать"), "bulk_exit")
    assert bulk.side == "short" and bulk.except_deals == ("btc_s_6",) and bulk.implied


def test_keeping_only_a_ticker_without_a_qualifier_implies_a_bulk_exit_by_ticker() -> None:
    bulk = one(read("из лонгов оставил только ICP"), "bulk_exit")
    assert bulk.except_tickers == ("ICP",) and bulk.side == "long" and bulk.implied


def test_an_implied_scope_the_ledger_cannot_resolve_is_no_signal_not_a_guess() -> None:
    facts = read("из последних лонгов оставил только ICP")
    assert [fact.flags for fact in facts] == [("U-BULK-SCOPE-IMPLIED",)] and [(k, r) for k, _, r in described(facts)] == [("no_signal", "bulk_scope_unresolved")]


@pytest.mark.parametrize(("text", "exceptions"), [("⚠️ ВСЕ оставшиеся отложки пока что снял\n\n* Кроме товарки", ("commodity",)), ("Снял все оставшимся отложки, которые не откупились", ())])
def test_every_pending_cancelled_with_or_without_an_exception(text: str, exceptions: tuple[str, ...]) -> None:
    bulk = one(read(text), "bulk_cancel")
    assert bulk.scope == "all_unfilled_pendings" and bulk.except_asset_classes == exceptions


@pytest.mark.parametrize("text", ["#zen_l_1\n#dash_l_5\n#h_l_1\n\n—\n\nЗакрыл эти лонги", "#vvv_l_2 и #trx_l_8\n\nЗакрыл этих с мини-профитом", "#hype_s_1 | #xrp_s_1\n\nЗакрыл оба вчерашних хэджа", "#algo_l_11 и #near_l_6 закрыл с небольшим убытком", "#sei_l_12\n#tia_l_3\n\n—\n\nЭти закрыл с убытком перед ФРС", "#icp_l_4\n#fil_l_4\n\n—\n\n⚠️ Снова закрыл все эти лонги"])
def test_a_tag_list_followed_by_a_close_is_one_bulk_fact_naming_the_deals(text: str) -> None:
    facts = read(text)
    bulk = one(facts, "bulk_exit")
    tags = [part for part in text.replace("\n", " ").replace("|", " ").split() if part.startswith("#")]
    assert bulk.deals == tuple(tag[1:] for tag in tags) and bulk.except_deals == ()
    assert all(fact.kind == "bulk_exit" for fact in facts)


def test_limits_named_as_removed_cancel_the_listed_deals() -> None:
    facts = read("#link_l_11 - этот откупился\n\nА вот эти 2 лимитки снял:\n\n#zec_l_10\n#trx_l_9\n\n—\n\nДостаточно, теперь просто жду")
    assert kinds(facts) == [("entry_activated", "link_l_11"), ("entry_cancelled", "zec_l_10"), ("entry_cancelled", "trx_l_9")]


def test_a_new_pending_placed_in_the_same_message_is_announced_for_the_listed_tag() -> None:
    facts = read("#xmr_l_2 - выбил остатки в БУ\n\nПоставил новую отложку по дневке\n\n#xmr_l_3")
    assert kinds(facts) == [("stop_hit", "xmr_l_2"), ("entry_announced", "xmr_l_3")]
    announced = one(facts, "entry_announced")
    assert announced.entry.kind == "deferred" and announced.instrument.timeframe == "1D" and announced.instrument.ticker == "XMR"


def test_a_status_list_of_remaining_positions_reports_each_tag_as_a_position() -> None:
    facts = read("⬆️Нормально полетел рынок\n\nУ нас остались некоторые лонги на высоком объеме, которые, возможно, все-таки выйдут хотя бы в ноль:\n\n#btc_l_23\n#sol_l_24\n#ada_l_18\n\nПо товарке - #xaut_l_2 и #xag_l_3")
    assert [(fact.kind, fact.deal_id, fact.reason, fact.position) for fact in facts if isinstance(fact, NoSignal)] == [
        ("no_signal", "btc_l_23", "status_statement", True),
        ("no_signal", "sol_l_24", "status_statement", True),
        ("no_signal", "ada_l_18", "status_statement", True),
        ("no_signal", "xaut_l_2", "status_statement", True),
        ("no_signal", "xag_l_3", "status_statement", True),
    ]


# -- corrections ------------------------------------------------------------------------------------------------


def test_a_retargeting_correction_names_the_replied_message_and_both_deals() -> None:
    profile = TelegramTextProfile()
    profile.interpret(_observation(8915, "#neo_l_3 - закрыл половину, стоп в БУ"), WINDOW)
    facts = read("извиняюсь, это #vet_l_5, а не #neo_l_3", reply_to=8915, profile=profile, message_id=8920)
    correction = one(facts, "correction")
    assert correction.deal_id == "vet_l_5" and correction.retargets == 8915 and correction.from_deal == "neo_l_3"


def test_an_amendment_prices_the_replied_stop_change_through_the_profiles_recall() -> None:
    profile = TelegramTextProfile()
    profile.interpret(_observation(8702, "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\nНа остаток тейк на 103890$\n\nСтоп в БУ", reply_to=8682), WINDOW)
    facts = read("БУ на 86230 имеется ввиду", reply_to=8702, profile=profile, message_id=8703)
    correction = one(facts, "correction")
    assert correction.deal_id == "btc_l_22" and correction.amends == 8702
    assert correction.stop is not None and (correction.stop.action, correction.stop.price, correction.stop.source) == ("to_breakeven", "86230", "text")


def test_an_amendment_of_a_message_outside_the_window_is_unprocessed_not_guessed() -> None:
    facts = read("БУ на 86230 имеется ввиду", reply_to=8682, message_id=8703)
    assert [(kind, reason) for kind, _, reason in described(facts)] == [("unprocessed", "target_not_in_window")]


def test_an_amendment_of_a_message_the_profile_did_not_read_names_that() -> None:
    window = MessageWindow(frozenset({8682}))
    facts = read("БУ на 86230 имеется ввиду", reply_to=8682, window=window, message_id=8703)
    assert [(kind, reason) for kind, _, reason in described(facts)] == [("unprocessed", "target_not_read")]


# -- no signal and unprocessed ----------------------------------------------------------------------------------


def test_a_voice_message_the_pinned_rules_and_a_textless_message_are_no_signal() -> None:
    voice = SourceObservation(source="telegram", message_id=99001, time=_time(), media="voice")
    assert reasons(TelegramTextProfile().interpret(voice, WINDOW)) == ["voice_message"]
    pinned = read("🔶 Вся важная информация по работе в текущем потоке собрана здесь.\n\n—\n\n1) САМОЕ ВАЖНОЕ - Как читать мои сделки")
    assert reasons(pinned) == ["pinned_rules"]
    assert reasons(read("")) == ["no_text"]


def test_market_commentary_and_a_status_statement_are_no_signal() -> None:
    assert reasons(read("Сократился в позах, т.к. прошлая 4H-свеча в BTC спорная")) == ["commentary"]
    assert reasons(read("#xmr_l_3 - монеро оживает, спустя долгое время")) == ["commentary"]
    status = one(read("#btc_l_22 - 82837$ получается у меня сейчас средняя ТВХ по битку"), "no_signal")
    assert status.reason == "status_statement" and status.deal_id == "btc_l_22"


def test_a_tagless_reply_is_attributed_to_the_replied_deal_unless_it_apologizes() -> None:
    profile = TelegramTextProfile()
    profile.interpret(_observation(8933, "📌 SCRT / USDT - 4H\n\nС текущих\n\n#scrt_l_3"), WINDOW)
    profile.interpret(_observation(8809, "📌 XRP / USDT - 1D\n\nХэдж-шорт\n\n#xrp_s_1"), WINDOW)
    comment = one(read("Здесь тоже высокий риск, прошли хорошие объемы", reply_to=8933, profile=profile, message_id=8935), "no_signal")
    apology = one(read("второй XRP, извиняюсь", reply_to=8809, profile=profile, message_id=8810), "no_signal")
    assert comment.deal_id == "scrt_l_3" and comment.reason == "commentary"
    assert apology.deal_id is None and apology.reason == "commentary"


def test_a_restated_size_and_a_future_intent_annotate_without_a_result() -> None:
    facts = read("#bnb_l_19 - закрыл треть\n\nТоже еще из старых лонгов, на 2 СП")
    restated = one(facts, "no_signal")
    assert restated.reason == "size_restated" and not restated.report
    stated = one(read("#sol_l_24 - спустя долгое время закрыт первый тейк\n\nВ сделке 2 СП"), "no_signal")
    assert stated.reason == "size_restated"
    hypothetical = one(read("#eth_l_19 - здесь вышел по 2375$, около ноля\n\nПоменяю отложку, учитывая объем"), "no_signal")
    assert hypothetical.reason == "hypothetical"


def test_a_bare_ready_acknowledges_the_exit_and_never_closes() -> None:
    facts = read("#btc_l_22 - готово, можно было и подождать, буквально через пол часа Ормуз был открыт", reply_to=8936)
    assert described(facts) == [("no_signal", "btc_l_22", "exit_acknowledged")]
    ready = read("📌 TRX / USDT - 1D\n\nЗдесь поставил новую отложку. Готов снова купить, но только если даст ниже\n\n#trx_l_9")
    assert [kind for kind, _ in kinds(ready)] == ["entry_announced"]


@pytest.mark.parametrize("text", ["Отмена, откупаю все это обратно, плюс-минус по тем же ценам", "Откупаю но тот же объем что оставался в сделках, имеется ввиду\n\nПока что без стопа и тейка, выставлю позже"])
def test_a_buy_back_is_outside_the_standard_set(text: str) -> None:
    assert [(kind, reason) for kind, _, reason in described(read(text))] == [("unprocessed", "not_in_standard_dictionary")]


def test_a_close_confirmation_follows_the_exit_and_retrospective_praise_is_not_one() -> None:
    facts = read("#xaut_l_1 - закрыл оставшуюся половину по 4700$\n\nВся сделка закрыта в профит со средней 4620$")
    assert kinds(facts) == [("exit", "xaut_l_1"), ("close_confirmed", "xaut_l_1")]
    assert one(facts, "exit").price == "4700"
    praise = read("#dusk_l_7 - оставшаяся треть вылетела в БУ\n\nТем не менее, бОльшая часть сделка закрыта с профитом ✔️")
    assert kinds(praise) == [("stop_hit", "dusk_l_7")]
    almost = read("#fil_l_3 - закрыл оставшиеся 20% в текущий профит\n\nЗдесь почти вся сделка закрыта в ожидаемый профит ✔️")
    assert [kind for kind, _ in kinds(almost)] == ["exit"]


# -- the profile context ----------------------------------------------------------------------------------------


def test_a_bare_cancel_whose_target_is_outside_the_window_is_marked_not_guessed() -> None:
    facts = read("Отмена 🤪", reply_to=8823)
    assert described(facts) == [("unprocessed", None, "target_not_in_window")]


def test_a_bare_cancel_whose_target_is_in_the_window_is_outside_the_dictionary() -> None:
    window = MessageWindow(EXPORT_IDS | {8823})
    profile = TelegramTextProfile()
    profile.interpret(_observation(8823, "📌 UKO / USD - 4H\n\nОтложка\n\n#uko_l_1"), window)
    facts = read("Отмена 🤪", reply_to=8823, window=window, profile=profile, message_id=8824)
    assert [(kind, reason) for kind, _, reason in described(facts)] == [("unprocessed", "not_in_standard_dictionary")]


def test_the_window_is_asked_through_the_context_protocol() -> None:
    class OnlyWhatWasRead:
        """A context that knows only the messages it was handed: the live path's shape."""

        def __init__(self) -> None:
            self.seen: set[int] = set()

        def has_message(self, message_id: int) -> bool:
            return message_id in self.seen

    context = OnlyWhatWasRead()
    assert isinstance(context, ProfileContext)
    observation = SourceObservation(source="telegram", message_id=8824, time=_time(), text="Отмена 🤪", reply_to=8823)
    assert reasons(TelegramTextProfile().interpret(observation, context)) == ["target_not_in_window"]
    # the window holds the target but this profile never read it: that is said too, not guessed
    context.seen.add(8823)
    assert reasons(TelegramTextProfile().interpret(observation, context)) == ["target_not_read"]


def test_an_empty_window_marks_every_reply_target_outside() -> None:
    facts = read("БУ на 86230 имеется ввиду", reply_to=8702, window=NOTHING)
    assert reasons(facts) == ["target_not_in_window"]


# -- duplicates and revisions -----------------------------------------------------------------------------------


def test_a_repeated_pin_reaches_the_engine_and_is_judged_an_immediate_repost() -> None:
    """S2: the profile hands every 📌 to the engine as an announcement; the engine alone tells the re-post of a live deal from a new deal."""
    profile = TelegramTextProfile()
    first = profile.interpret(_observation(8865, "📌 TON / USDT - 4H\n\nОтложка\n\n#ton_l_9"), WINDOW)
    second = profile.interpret(_observation(8866, "📌 TON / USDT - 4H\n\nОтложка\n\n#ton_l_9"), WINDOW)
    assert [fact.kind for fact in first] == ["entry_announced"]
    assert [(fact.kind, fact.deal_id) for fact in second] == [("entry_announced", "ton_l_9")]
    assert all(isinstance(fact, EntryAnnounced) and fact.pinned for fact in (*first, *second))

    engine = DealEngine()
    assert [result.kind for result in engine.apply(list(first))] == ["entry"]
    repost = engine.apply(list(second))
    assert [(result.kind, getattr(result, "reason", None)) for result in repost] == [("no_signal", "duplicate_announcement")]
    assert len(engine.snapshot().announced) == 1


def test_a_pending_placed_again_is_an_announcement_and_an_edit_is_the_same_one() -> None:
    profile = TelegramTextProfile()
    profile.interpret(_observation(8711, "📌 DUSK / USDT - 1D\n\nОтложка\n\n#dusk_l_4"), WINDOW)
    again = profile.interpret(_observation(8732, "#dusk_l_4 - вернул отложку с новыми параметрами"), WINDOW)
    assert [fact.kind for fact in again] == ["entry_announced"]
    assert not one(again, "entry_announced").pinned  # placed again by its wording, not a 📌: the engine updates the deal
    edited = SourceObservation(
        source="telegram",
        message_id=8711,
        time=_at(8711) + timedelta(hours=2),
        text="📌 DUSK / USDT - 1D\n\nОтложка на 2 СП\n\n#dusk_l_4",
        edited=True,
    )
    revision = profile.interpret(edited, WINDOW)
    announced = one(revision, "entry_announced")
    assert announced.entry.size is not None and announced.entry.size.units == "2"
    # the edit's facts keep the original time the run first saw the message at, not the edit's (O26)
    assert announced.source.time == _at(8711)


def test_an_edit_of_a_message_the_run_never_saw_carries_the_time_it_arrived_at() -> None:
    edited = SourceObservation(
        source="telegram",
        message_id=8711,
        time=_at(8711) + timedelta(hours=2),
        text="📌 DUSK / USDT - 1D\n\nОтложка на 2 СП\n\n#dusk_l_4",
        edited=True,
    )

    announced = one(TelegramTextProfile().interpret(edited, WINDOW), "entry_announced")

    assert announced.source.time == _at(8711) + timedelta(hours=2)


def test_a_deleted_message_is_no_signal_naming_its_reason() -> None:
    """No ruling says a deletion closes a position or retracts a signal: the message is reported, nothing is acted on."""
    deleted = SourceObservation(source="telegram", message_id=8711, time=_time(), deleted=True)

    facts = TelegramTextProfile().interpret(deleted, WINDOW)

    assert [fact.kind for fact in facts] == ["no_signal"]
    assert reasons(facts) == ["message_deleted"]
    assert facts[0].deal_id is None and facts[0].source.message_id == 8711


# -- the fact contract ------------------------------------------------------------------------------------------


def test_every_fact_names_its_message_time_reply_and_photo() -> None:
    observation = SourceObservation(
        source="telegram", message_id=8701, time=_time(), text="#1000pepe_l_25 - поменял отложку", reply_to=8700, photo="photos/x.jpg"
    )
    fact = one(TelegramTextProfile().interpret(observation, WINDOW), "entry_changed")
    assert (fact.source.message_id, fact.source.reply_to, fact.source.photo) == (8701, 8700, "photos/x.jpg")
    assert fact.source.time.tzinfo is not None and fact.source.time.utcoffset() is not None


def test_no_flag_outside_the_contract_vocabulary_can_be_emitted() -> None:
    with pytest.raises(ValueError, match="outside the vocabulary"):
        NoSignal(kind="no_signal", deal_id=None, source=_source(1), reason="x", flags=("U-MADE-UP",))  # type: ignore[arg-type]
    assert "U-LEVEL-ON-CHART" in FLAGS


# -- composition ------------------------------------------------------------------------------------------------


def test_select_profile_returns_the_first_channels_profile_and_the_flow_composes() -> None:
    profile = select_profile(AnalystSettings())
    assert isinstance(profile, ChannelProfileProtocol)
    engine = DealEngine()
    results: list[Result] = []
    for message_id in (8700, 8701, 8706):
        results.extend(engine.apply(profile.interpret(_export_observation(message_id), WINDOW)))
    assert [result.kind for result in results] == ["entry", "entry_resend", "entry_cancel"]
    assert d(results[0])["deal"] == "1000pepe_l_25" and d(results[0])["execution"] == "limit"
    assert dicts(results)[2]["deal"] == "wlfi_l_1"


# -- helpers ----------------------------------------------------------------------------------------------------


def _time() -> datetime:
    return datetime.strptime(f"{DEFAULT_TIME} UTC+06:00", "%d.%m.%Y %H:%M:%S UTC%z")


def _at(message_id: int) -> datetime:
    return at(message_id).time


def _source(message_id: int) -> FactSource:
    return FactSource(message_id=message_id, time=_time())


def _observation(message_id: int, text: str, reply_to: int | None = None) -> SourceObservation:
    return SourceObservation(source="telegram", message_id=message_id, time=_at(message_id), text=text, reply_to=reply_to)


def _export_observation(message_id: int) -> SourceObservation:
    message = MESSAGES[message_id]
    return SourceObservation(
        source="export",
        message_id=message_id,
        time=_at(message_id),
        text=message.text,
        photo=message.photo,
        reply_to=message.reply_to,
        joined=message.joined,
        media=message.media,
    )
