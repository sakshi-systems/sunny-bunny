"""Announcements: the 📌 header, the body's entry words, sizes, flags and deferred takes (FACT-2, FACT-14, FACT-16).

Every grammar variant of scope item 3 has a table test (text → facts), read off the corpus message it
rests on, and the negative cases beside them: a tag inside a commentary list is not an announcement,
hedge prose in commentary creates no deal, and the stream's pinned posts carry a 📌 and no deal.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

import pytest
from mozart_support import (
    EMPTY,
    corpus_message,
    kinds,
    level_dict,
    read,
    sp,
    unresolved,
)

from analyst.domain.channel import Commentary, DealAnnounce, Exit, Unhandled
from analyst.profiles.mozart import MozartProfile, announces

PROFILE = MozartProfile()


def announced(text_or_id: str | int, context: Any = EMPTY) -> DealAnnounce:
    (fact, *rest) = read(text_or_id, context)
    assert isinstance(fact, DealAnnounce) and rest == [], kinds([fact, *rest])
    return fact


def expect(fact: DealAnnounce, **fields: Any) -> None:  # noqa: ANN401 — test helper
    """Compare the fields a row names; ``levels`` and ``stop`` as plain dicts, ``markers_in`` as a subset."""
    markers_in = fields.pop("markers_in", ())
    uncertainties = fields.pop("uncertainties", None)
    for name, value in fields.items():
        got = getattr(fact, name)
        if name == "levels":
            got = [level_dict(level) for level in got]
        elif name == "stop" and got is not None:
            got = {"kind": got.kind, "basis": got.basis, "price": got.price, "timeframe": got.timeframe, "origin": got.origin}
        elif name == "zone_request" and got is not None:
            got = (got.color, got.plural, got.size_sp)
        elif name == "size_sp" and got is not None:
            got = sp(got)
        assert got == value, f"{name}: {got!r} != {value!r}"
    assert set(markers_in) <= set(fact.markers), (markers_in, fact.markers)
    if uncertainties is not None:
        assert tuple(entry.kind for entry in fact.uncertainties) == tuple(uncertainties), fact.uncertainties


ENTRY = unresolved("entry", "purple")
TAKE = unresolved("take", "green")
BLUE = unresolved("zone", "blue")
YELLOW = unresolved("zone", "yellow")
CC_STOP = {"kind": "candle_close", "basis": None, "price": None, "timeframe": "1D", "origin": "chart"}
UNRESOLVED = ("level_unresolved_chart",)


# ---- the standard shapes -----------------------------------------------------------------------------------------------


def test_8700_deferred_announce_with_a_photo_chart() -> None:
    """«📌 1000PEPE / USDT - 1D / Отложка / #1000pepe_l_25»: deferred, pair from the header, the chart's
    entry, take and stop carried unresolved (O8), no size in the text — the engine applies 1 СП (O12)."""
    fact = announced(8700)
    expect(fact, deal="1000pepe_l_25", side="long", symbol="1000PEPE", quote="USDT", timeframe="1D", size_sp=None, entry_kind="deferred", take_deferred=False, flags=(), levels=[ENTRY, TAKE], stop=CC_STOP, zone_request=None, markers_in=UNRESOLVED, uncertainties=UNRESOLVED * 3)
    assert fact.source.message_id == 8700 and fact.id == "export:8700#0" and fact.source.reply_to is None


def test_8704_market_announce() -> None:
    """«С текущих» is the market word (FACT-14)."""
    fact = announced(8704)
    expect(fact, deal="zen_l_1", symbol="ZEN", quote="USDT", timeframe="1D", entry_kind="market", levels=[ENTRY, TAKE], stop=CC_STOP)


@pytest.mark.parametrize(("message_id", "deal", "symbol"), [(8720, "h_l_1", "H"), (8722, "at_l_1", "AT")])
def test_8720_8722_single_and_double_letter_tickers_with_the_risk_flag(message_id: int, deal: str, symbol: str) -> None:
    """«С текущих, но это рисковая сделка» (O1: H and AT are tickers; FACT-16: the risk flag)."""
    fact = announced(message_id)
    expect(fact, deal=deal, symbol=symbol, quote="USDT", timeframe="4H", entry_kind="market", flags=("risk",), levels=[ENTRY, TAKE], stop={**CC_STOP, "timeframe": "4H"})


# The announces whose every word the tables read: nothing was dropped, so the marker «prose was dropped»
# must be absent (FACT-18, O5). «попробую» and «перезайду» are the brief's own «С текущих» variants.
FULLY_PARSED = [8700, 8704, 8720, 8742, 8769, 8777, 8778, 8795, 8821, 8822, 8934, 8767, 8745, 8753, 8984, 9224, 8833, 8835, 8808, 8809, 9287, 9288, 9292]
# The announces that carry prose beyond their instruction: dropped from the facts, and marked so.
PROSE_DROPPED = [8721, 8722, 8790, 9041, 9202, 9294]


@pytest.mark.parametrize("message_id", FULLY_PARSED)
def test_a_fully_parsed_announce_carries_no_ignored_extra_text(message_id: int) -> None:
    for fact in read(message_id):
        assert "ignored_extra_text" not in fact.markers, (message_id, fact.markers)


@pytest.mark.parametrize("message_id", PROSE_DROPPED)
def test_an_announce_that_drops_prose_is_marked(message_id: int) -> None:
    expect(announced(message_id), markers_in=("ignored_extra_text",))


def test_punctuation_and_the_pending_verb_are_not_prose() -> None:
    """«Отложка, на 2 СП»: the comma's token is empty once stripped — not prose; «Поставил новую отложку» is
    the deferred word of FACT-14 with its verb, not a remark beside it."""
    assert announces.drops_prose("Отложка, на 2 СП") is False
    assert announces.drops_prose("С текущих. На 3 СП") is False
    assert announces.drops_prose("Поставил новую отложку по дневке") is False
    assert announces.drops_prose("С текущих, перезайду") is False
    assert announces.drops_prose("С текущих, но с быстрым выходом если сразу не пойдет куда нужно") is True


def test_8777_and_8821_table_rows() -> None:
    """The two rows the review named: «Отложка, на 2 СП» (8777) and «С текущих. На 3 СП» (8821)."""
    expect(announced(8777), markers_in=(), size_sp=Fraction(2))
    expect(announced(8821), markers_in=(), size_sp=Fraction(3), commodity=True)
    assert announced(8777).markers == ("level_unresolved_chart",)
    assert announced(8821).markers == ("level_unresolved_chart",)


def test_8722_trailing_commentary_is_dropped_and_marked() -> None:
    """«… хотя сейчас мало вариантов для торговли, в любом случае» is prose: dropped, marked (FACT-18, O5)."""
    expect(announced(8722), markers_in=("ignored_extra_text",))


def test_8742_deferred_on_blue_zones_size_3_take_deferred() -> None:
    """«Новая отложка на 3 СП по голубым линиям, без тейка»: the zones are delegated to the chart's blue
    lines (O18, a plural zone request with the stated size), the take is deferred (O3)."""
    fact = announced(8742)
    expect(fact, deal="btc_l_23", symbol="BTC", quote="USDT", timeframe="1D", size_sp=Fraction(3), entry_kind="deferred", take_deferred=True, levels=[BLUE], zone_request=("blue", True, Fraction(3)), uncertainties=("level_unresolved_chart",) * 2)


def test_8769_size_2_take_deferred_and_8795_take_deferred() -> None:
    expect(announced(8769), deal="sol_l_24", size_sp=Fraction(2), entry_kind="deferred", take_deferred=True)
    expect(announced(8795), deal="eth_l_20", size_sp=Fraction(3), entry_kind="deferred", take_deferred=True)


@pytest.mark.parametrize(("message_id", "deal", "symbol"), [(8777, "ada_l_18", "ADA"), (8778, "link_l_11", "LINK")])
def test_8777_8778_otlozhka_na_2_sp(message_id: int, deal: str, symbol: str) -> None:
    """«Отложка, на 2 СП»: the size after the comma (FACT-11)."""
    expect(announced(message_id), deal=deal, symbol=symbol, timeframe="1D", size_sp=Fraction(2), entry_kind="deferred", take_deferred=False)


def test_8821_8822_commodities_announced_by_name_with_a_size() -> None:
    """«📌 Золото (XAUT) - 1D / С текущих. На 3 СП»: a commodity by name, no quote, the commodity flag
    (FACT-13); «Серебро (XAG) … На 2 СП» the same."""
    gold = announced(8821)
    expect(gold, deal="xaut_l_1", symbol="XAUT", quote=None, timeframe="1D", size_sp=Fraction(3), commodity=True, entry_kind="market")
    silver = announced(8822)
    expect(silver, deal="xag_l_1", symbol="XAG", quote=None, timeframe="1D", size_sp=Fraction(2), commodity=True, entry_kind="market")


def test_8893_copper_writes_its_quote_into_the_symbol() -> None:
    """«Медь (XCUUSD)»: the tag is xcu, the symbol XCUUSD — the rule of ``tags.TAG_SYMBOLS``."""
    expect(announced(8893), deal="xcu_l_1", symbol="XCUUSD", quote=None, timeframe="4H", commodity=True, entry_kind="deferred")


def test_8946_oil_on_the_24h_timeframe() -> None:
    """«📌 Нефть (UKO) - 24H / Отложка»: deferred, 24H, a commodity without a quote."""
    expect(announced(8946), deal="uko_l_1", symbol="UKO", quote=None, timeframe="24H", commodity=True, entry_kind="deferred", stop={**CC_STOP, "timeframe": "24H"})


@pytest.mark.parametrize(("message_id", "deal", "symbol"), [(9294, "nvtk_l_1", "NVTK"), (9295, "ozon_l_1", "OZON"), (9298, "lkoh_l_1", "LKOH")])
def test_9294_9295_9298_stocks_by_name_are_not_commodities(message_id: int, deal: str, symbol: str) -> None:
    """«НОВАТЭК (NVTK)», «Озон (OZON)», «Лукойл (LKOH)»: announced by name without a quote like a commodity,
    but a stock carries no commodity flag — «Кроме товарки» does not spare them (FACT-13, O23)."""
    expect(announced(message_id), deal=deal, symbol=symbol, quote=None, timeframe="1D", commodity=False, entry_kind="market")


def test_9294_the_ru_fond_remark_is_dropped() -> None:
    """«• Это РУ-фонда, пока стоит рынок крипты…» is accompanying prose (O10): dropped and marked."""
    expect(announced(9294), markers_in=("ignored_extra_text",))


# ---- the entry word and its variants (FACT-14) ------------------------------------------------------------------------


@pytest.mark.parametrize("message_id", [8745, 8753, 8984, 9224, 9041, 8842, 9177, 9102])
def test_market_word_variants(message_id: int) -> None:
    """«С текущих, попробую», «С текущих, перезайду», «С текущих (перезайду еще раз)», «С текущих. Возьму
    допом…», and the plain «С текущих» — all market."""
    fact = announced(message_id)
    expect(fact, entry_kind="market")
    assert fact.symbol == corpus_message(message_id).text.split("\n")[0].split()[1], message_id


def test_8767_8790_a_new_pending_in_the_body_is_deferred() -> None:
    """«Поставил новую отложку по дневке» (8767), «Здесь поставил новую отложку. Готов снова купить, но только
    если даст ниже» (8790): the pending word, deferred; the prose after it dropped."""
    expect(announced(8767), deal="vvv_l_2", entry_kind="deferred", timeframe="1D")
    expect(announced(8790), deal="trx_l_9", entry_kind="deferred", markers_in=("ignored_extra_text",))


def test_8721_a_long_trailing_clause_is_prose_not_a_second_instruction() -> None:
    """«С текущих, но с быстрым выходом если сразу не пойдет куда нужно, сейчас я не буду рисковать…»: the
    conditional exit is prose (FACT-18) — one market announce, no exit fact."""
    fact = announced(8721)
    expect(fact, deal="xtz_l_4", entry_kind="market", flags=(), markers_in=("ignored_extra_text",))


# ---- hedge shorts (O5, FACT-16, UNC-6) -------------------------------------------------------------------------------


@pytest.mark.parametrize(("message_id", "deal", "symbol", "takes"), [(8808, "hype_s_1", "HYPE", None), (8809, "xrp_s_1", "XRP", None)])
def test_8808_8809_hedge_shorts(message_id: int, deal: str, symbol: str, takes: None) -> None:
    """«Хэдж-шорт»: the hedge flag, the side from the tag's ``_s_`` (O5); neither market nor pending word —
    the market kind is FACT-14's reading, carried as ``entry_kind_not_stated`` (UNC-6)."""
    fact = announced(message_id)
    expect(fact, deal=deal, side="short", symbol=symbol, quote="USDT", timeframe="1D", entry_kind="market", flags=("hedge",), uncertainties=UNRESOLVED * 3 + ("entry_kind_not_stated",))


def test_8833_three_shorts_in_one_message_each_with_its_own_size() -> None:
    """«Открыл хэдж-шорты на 1D-ТФ: 1) BTC - на 3 СП 2) ETH - на 3 СП 3) XRP - на 1 СП» with the tags joined by
    ``|``: one announce per instrument, sizes 3/3/1, no quote stated (FACT-17, FACT-13)."""
    facts = read(8833)
    assert kinds(facts) == ["DEAL_ANNOUNCE"] * 3
    assert [fact.id for fact in facts] == ["export:8833#0", "export:8833#1", "export:8833#2"]
    for fact, (deal, symbol, size) in zip(facts, [("btc_s_6", "BTC", Fraction(3)), ("eth_s_5", "ETH", Fraction(3)), ("xrp_s_2", "XRP", Fraction(1))], strict=True):
        assert isinstance(fact, DealAnnounce)
        expect(fact, deal=deal, side="short", symbol=symbol, quote=None, timeframe="1D", size_sp=size, entry_kind="market", flags=("hedge",), uncertainties=UNRESOLVED * 3 + ("entry_kind_not_stated", "panel_mapping_unsettled"))


def test_8835_one_more_hedge_short_with_a_fractional_size() -> None:
    """«Открыл еще один хэдж-шорт по BNB на 1.5 СП»: a short announce of 1.5 СП; the text states no timeframe
    (FACT-11: a fraction is carried as stated)."""
    fact = announced(8835)
    expect(fact, deal="bnb_s_6", side="short", symbol="BNB", quote=None, timeframe=None, size_sp=Fraction(3, 2), entry_kind="market", flags=("hedge",), stop={**CC_STOP, "timeframe": None}, uncertainties=UNRESOLVED * 3 + ("entry_kind_not_stated",))


@pytest.mark.parametrize("message_id", [9287, 9288, 9292])
def test_9287_9288_9292_the_risk_mark(message_id: int) -> None:
    """«⚠️ РИСК» after the entry word (9286 defines the mark): the risk flag (FACT-16)."""
    expect(announced(message_id), flags=("risk",), entry_kind="market")


def test_8934_vysokiy_risk_is_the_risk_flag() -> None:
    """«С текущих. Высокий риск» (8934): the risk flag; the sentence is parsed, nothing dropped."""
    expect(announced(8934), deal="zeta_l_1", flags=("risk",), entry_kind="market")


def test_8935_risk_prose_without_a_tag_is_commentary_and_no_deal() -> None:
    """«Здесь тоже высокий риск …» (8935) replies to the announce and names no tag: commentary, no flag
    reaches any deal (a tag inside a commentary list is not an announcement)."""
    (fact,) = read(8935)
    assert isinstance(fact, Commentary) and fact.flags == () and fact.deal is None


# ---- levels, duplicates and what is not an announcement ---------------------------------------------------------------


def test_every_announce_level_is_carried_unresolved_with_its_role_and_color_o8() -> None:
    """The chart must supply the entry (purple), the take (green) and the stop (red line = candle-close stop on
    the deal's timeframe, FACT-15); the text prices none of them (O8: all price information is on the chart)."""
    fact = announced(8700)
    assert [(level.role, level.price, level.origin, level.color) for level in fact.levels] == [("entry", None, "chart", "purple"), ("take", None, "chart", "green")]
    assert fact.stop is not None
    assert (fact.stop.kind, fact.stop.price, fact.stop.timeframe, fact.stop.origin) == ("candle_close", None, "1D", "chart")
    assert "level_unresolved_chart" in fact.markers and all(entry.kind == "level_unresolved_chart" for entry in fact.uncertainties)


def test_8865_8866_the_repeated_announce_is_emitted_again_identically() -> None:
    """The same announce posted twice within a minute: the profile emits the same facts for both posts; the
    engine resolves the second against the live deal as ``duplicate_announcement`` (NOSIG-4) — see
    ``test_mozart_corpus.test_duplicates_resolve_to_no_signal_through_the_engine``."""
    first, second = read(8865), read(8866)
    assert kinds(first) == kinds(second) == ["DEAL_ANNOUNCE"]
    assert first[0].model_dump(exclude={"id", "source"}) == second[0].model_dump(exclude={"id", "source"})
    assert (first[0].id, second[0].id) == ("export:8865#0", "export:8866#0")


@pytest.mark.parametrize("message_id", [9278, 9281, 9300])
def test_9278_9281_9300_the_streams_pinned_posts_are_commentary(message_id: int) -> None:
    """«📌 Начинаем 23-ый поток», «📌 ТК №23 - Вступление…», «📌 ТК №23 - Актуальное обновление…»: a 📌 of no
    announce shape and no deal tag (NOSIG-1)."""
    (fact,) = read(message_id)
    assert isinstance(fact, Commentary) and fact.deal is None


def test_9280_the_rules_post_is_commentary_and_info_is_not_a_deal() -> None:
    (fact,) = read(9280)
    assert isinstance(fact, Commentary) and fact.deal is None


def test_8712_a_tag_list_inside_a_bulk_exit_is_not_an_announcement() -> None:
    """«Вышел из всех лонгов, кроме: #bnb_l_19 #btc_l_22 …» names tags in an exception list: one scoped exit
    over every open long except them (O7) — never an announce for any listed tag (O5)."""
    (fact,) = read(8712)
    assert isinstance(fact, Exit) and fact.deal is None and fact.side == "long" and fact.scope is not None
    assert fact.scope.kind == "all_open_longs" and fact.scope.excludes == ("bnb_l_19", "btc_l_22", "eth_l_19", "sol_l_23", "zen_l_1", "dash_l_5", "xmr_l_2")


def test_9173_a_status_review_that_names_tags_is_commentary() -> None:
    """«У нас остались некоторые лонги … #btc_l_23 #sol_l_24 …» (9173): a review, no instruction (NOSIG-1)."""
    (fact,) = read(9173)
    assert isinstance(fact, Commentary) and fact.deal is None


def test_8813_hedge_prose_in_commentary_creates_no_deal() -> None:
    """«… придется снова брать хэдж-шорты …» (8813): intent in a market remark, no tag, no deal (FACT-18)."""
    (fact,) = read(8813)
    assert isinstance(fact, Commentary)


def test_9202_a_tag_inside_the_body_is_prose_not_the_announced_deal() -> None:
    """«С текущих (т.к. прошлый #ltc_l_7 выбил последнюю треть в БУ)» announces #ltc_l_8; ltc_l_7 is named in
    prose and gets no fact (O5)."""
    facts = read(9202)
    assert kinds(facts) == ["DEAL_ANNOUNCE"]
    assert isinstance(facts[0], DealAnnounce) and facts[0].deal == "ltc_l_8"
    expect(facts[0], markers_in=("ignored_extra_text",))


def test_a_message_with_a_header_shape_and_no_matching_tag_is_not_an_announce() -> None:
    """The tag line names another instrument than the header: not an announce shape — UNHANDLED, the message
    kept in the note (O4, scope item 6), never a deal guessed from the header."""
    (fact,) = read("📌 BTC / USDT - 1D\n\nОтложка\n\n#eth_l_5")
    assert isinstance(fact, Unhandled) and fact.deal == "eth_l_5" and "Отложка" in fact.notes[1]


def test_a_repeat_under_a_new_tag_is_a_new_deal() -> None:
    """A re-entry under a new tag is a new deal, never a duplicate (scope item 3)."""
    first = announced("📌 ROSE / USDT - 1D\n\nОтложка\n\n#rose_l_7")
    second = announced("📌 ROSE / USDT - 1D\n\nОтложка\n\n#rose_l_8")
    assert (first.deal, second.deal) == ("rose_l_7", "rose_l_8")


def test_the_announce_carries_the_observation_markers_and_the_reply_link() -> None:
    observation = corpus_message(8835)
    assert observation.reply_to == 8833
    assert announced(8835).source.reply_to == 8833


def test_the_profile_satisfies_the_port() -> None:
    from analyst.ports import ChannelProfileProtocol

    profile: ChannelProfileProtocol = PROFILE
    assert callable(profile.interpret)
    assert isinstance(PROFILE.interpret(corpus_message(8700), EMPTY), tuple)

