"""The entry lifecycle under a tag (scope item 4; FACT-3, FACT-4, O17, O22, O23) and no deal action (item 5).

Table tests of every grammar variant — changes, cancels, cancel-and-enter, fills, adds, bulk cancels —
with the negative cases beside them: «без БУ» creates no entry change, future intent creates no fact,
the O7 re-buy creates no fill, and position grammar is a pending note, never a guessed deal action.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from typing import Any

import pytest
from mozart_support import (
    EMPTY,
    kinds,
    ledger,
    level_dict,
    message,
    read,
    tombstone,
    unresolved,
)

from analyst.domain.channel import (
    Add,
    Commentary,
    DealAnnounce,
    EntryCancel,
    EntryChange,
    EntryFill,
    MessageDeleted,
    Take,
    TakePlanChange,
    Unhandled,
    Voice,
)

UNRESOLVED = ("level_unresolved_chart",)
ENTRY = unresolved("entry", "purple")
CANCELLED_ENTRY = {**unresolved("entry", "purple"), "status": "cancelled"}


def one(text_or_id: str | int, kind: type, context: Any = EMPTY) -> Any:  # noqa: ANN401 — test helper
    (fact, *rest) = read(text_or_id, context)
    assert isinstance(fact, kind) and rest == [], (kinds([fact, *rest]), [f.notes for f in rest])
    return fact


# ---- changes (FACT-3, O17) -------------------------------------------------------------------------------------------


def test_8701_8768_pomenyal_otlozhku_is_an_entry_change() -> None:
    """«поменял отложку»: the pending is replaced — cancel + place (O17); the new level is on the chart,
    carried unresolved (O8)."""
    for message_id, deal in ((8701, "1000pepe_l_25"), (8768, "btc_l_23")):
        fact = one(message_id, EntryChange)
        assert (fact.deal, fact.side, fact.symbol, fact.quote, fact.timeframe, fact.size_sp) == (deal, "long", deal.split("_")[0].upper() if deal != "1000pepe_l_25" else "1000PEPE", None, None, None)
        assert [level_dict(level) for level in fact.levels] == [ENTRY]
        assert "level_unresolved_chart" in fact.markers and fact.zone_request is None


def test_8732_vernal_otlozhku_under_a_withdrawn_deal_is_the_deal_s_announce_again() -> None:
    """«вернул отложку с новыми параметрами» after the cancel-only 8716 withdrew dusk_l_4: nothing is left to
    replace, so the pending is the deal's announce again — a deferred entry the engine marks ``reactivated``
    (LEDGER-1, RES-2, the corpus's reactivation-8732); under a live deal, or with no ledger to ask, the same
    words replace the pendings like «поменял отложку» (O17)."""
    announce = one(8732, DealAnnounce, ledger({"dusk_l_4": "withdrawn"}))
    assert (announce.deal, announce.entry_kind, announce.timeframe, announce.size_sp) == ("dusk_l_4", "deferred", None, None)
    assert [level_dict(level) for level in announce.levels] == [unresolved("entry", "purple"), unresolved("take", "green")]
    assert isinstance(one(8732, EntryChange, ledger({"dusk_l_4": "open"})), EntryChange)
    assert isinstance(one(8732, EntryChange), EntryChange), "no ledger: a change, never a guess that the deal was withdrawn"


def test_8732_through_the_engine_reactivates_the_withdrawn_deal() -> None:
    """8711 → 8716 → 8732 over the export's own text: the announce is born, the cancel withdraws it, the
    restore re-activates it as a deferred entry with the ``reactivated`` marker and the deal's identity."""
    from analyst.adapters.output.json import project
    from analyst.domain.channel import DealEngine
    from analyst.ports import InterpretationContext

    engine = DealEngine()
    for message_id in (8711, 8716, 8732):
        facts = read(message_id, InterpretationContext.from_ledger(engine.deals, engine.journal))
        results = [result for fact in facts for result in engine.apply(fact)]
    (record,) = results
    projected = project(record)
    assert projected["action"] == "entry_deferred" and "reactivated" in projected["markers"] and projected["ledger_state"] == "announced"
    assert (projected["symbol"], projected["quote"], projected["timeframe"], projected["size_sp"]) == ("DUSK", "USDT", "1D", 1.0)
    assert engine.deals["dusk_l_4"].status == "announced" and len(engine.deals["dusk_l_4"].open_pendings) == 1


@pytest.mark.parametrize("message_id", [8974, 8975, 9123, 9133])
def test_snova_pomenyal_otlozhku(message_id: int) -> None:
    assert isinstance(one(message_id, EntryChange), EntryChange)


def test_8751_pomenyal_otlozhku_i_tf_na_4h_carries_the_timeframe() -> None:
    """«поменял отложку и ТФ на 4H»: the timeframe change rides on the change (the engine marks
    ``timeframe_changed``, 8752's rule)."""
    fact = one(8751, EntryChange)
    assert (fact.deal, fact.timeframe) == ("vvv_l_1", "4H")


def test_8774_pomenyal_parametry_dobora_with_the_size() -> None:
    """«поменял параметры добора и увеличил объем добора до 3 СП»: the pending add-zones are replaced with
    the stated size (O17, O14)."""
    fact = one(8774, EntryChange)
    assert (fact.deal, fact.size_sp) == ("eth_l_19", Fraction(3))
    assert [level_dict(level) for level in fact.levels] == [unresolved("zone", None)]
    assert fact.zone_request is None, "no color is named: the zones are the chart's, not delegated by color"


def test_8794_pomenyayu_otlozhku_is_future_intent_and_creates_no_change() -> None:
    """«Поменяю отложку, учитывая …» (8794) is future intent: no entry change (FACT-18); the exit before it
    is the position grammar's (Phase 4b, ``test_mozart_positions``)."""
    facts = read(8794)
    assert kinds(facts) == ["EXIT"] and not any(isinstance(fact, EntryChange) for fact in facts)


# ---- cancels (O17, O22) ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message_id", "deal"),
    [(8706, "wlfi_l_1"), (8716, "dusk_l_4"), (8782, "scrt_l_2"), (8786, "dusk_l_5"), (8788, "zro_l_1"), (9200, "zec_l_16"), (8971, "blur_l_3")],
)
def test_cancel_only_variants(message_id: int, deal: str) -> None:
    """«снял эту отложку», «снял отложку», «эту отложку снял», «эту отложку тоже снял», «убрал отложку»: cancel
    only, nothing re-placed (O17, READY-2); cancelling limit orders is a plain cancel (O22, O23). A cancelled
    pending carries no price and the chart is never asked for one (O30): no unresolved-chart marker, no entry
    to resolve — the corpus's accepted cancel records keep their marker as accepted, not from the profile."""
    fact = one(message_id, EntryCancel)
    assert (fact.deal, fact.scope, fact.side) == (deal, None, "long")
    assert [level_dict(level) for level in fact.levels] == [CANCELLED_ENTRY]
    assert "level_unresolved_chart" not in fact.markers and fact.uncertainties == ()


def test_8803_a_fill_and_two_bound_cancels() -> None:
    """«#link_l_11 - этот откупился / А вот эти 2 лимитки снял: #zec_l_10 #trx_l_9»: the fill for the tag the
    clause opens with, and one cancel per listed tag (FACT-17, O22)."""
    facts = read(8803)
    assert kinds(facts) == ["ENTRY_FILL", "ENTRY_CANCEL", "ENTRY_CANCEL"]
    assert [fact.deal for fact in facts] == ["link_l_11", "zec_l_10", "trx_l_9"]
    assert all("ignored_extra_text" in fact.markers for fact in facts), "the prose after the separator is dropped and marked"


def test_8803_the_fill_is_reported_not_manual() -> None:
    fill = read(8803)[0]
    assert isinstance(fill, EntryFill) and fill.manual is False
    assert [level_dict(level) for level in fill.levels] == [ENTRY]


# ---- cancel + market entry (FACT-3, FACT-14) -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message_id", "deal"),
    [(8755, "jto_l_3"), (8752, "chz_l_4"), (8908, "icp_l_2"), (8918, "aero_l_1"), (8926, "safe_l_1"), (8943, "ldo_l_5"), (8950, "tia_l_3"), (8999, "dydx_l_3"), (9000, "zec_l_12"), (9143, "ondo_l_10")],
)
def test_cancel_and_market_entry(message_id: int, deal: str) -> None:
    """«убрал отложку, поменял параметры сделки и зашел по текущим», «убрал отложку и вошел по текущим с
    другими параметрами», «поменял ТФ на 4H, параметры сделки и вошел по текущим», «активировал вручную прямо у
    ТВХ»: ENTRY_CANCEL + ENTRY_FILL at market (a hand activation, FACT-3)."""
    facts = read(message_id)
    assert kinds(facts)[:2] == ["ENTRY_CANCEL", "ENTRY_FILL"], (message_id, kinds(facts))
    cancel, fill = facts[0], facts[1]
    assert isinstance(cancel, EntryCancel) and isinstance(fill, EntryFill)
    assert cancel.deal == fill.deal == deal and fill.manual is True
    assert all(fact.kind != "ENTRY_CHANGE" for fact in facts), message_id


def test_8755_the_manual_activation_carries_the_text_price() -> None:
    """«активировал вручную прямо у ТВХ, по 0.4515$»: the price from the text, origin text (FACT-10)."""
    fill = read(8755)[1]
    assert isinstance(fill, EntryFill)
    assert [(level.role, level.price, level.origin) for level in fill.levels] == [("entry", Decimal("0.4515"), "text")]
    assert "level_unresolved_chart" not in fill.markers


def test_8752_the_timeframe_change_rides_on_the_market_entry() -> None:
    fill = read(8752)[1]
    assert isinstance(fill, EntryFill) and fill.timeframe == "4H"


def test_8752_the_take_plan_beside_the_market_entry_is_a_plan_change() -> None:
    """«поменял ТФ на 4H, параметры сделки и вошел по текущим (на равных 2 тейка)»: the cancel and the market
    entry, then the take plan as a plan change of two equal takes (FACT-17; corpus ``cancel-fill-plan-8752``)."""
    facts = read(8752)
    assert kinds(facts) == ["ENTRY_CANCEL", "ENTRY_FILL", "TAKE_PLAN_CHANGE"]
    plan = facts[2]
    assert isinstance(plan, TakePlanChange) and plan.deal == "chz_l_4" and plan.change == "equal"
    assert [level_dict(level) for level in plan.levels] == [unresolved("take", "green")] * 2
    assert "ignored_extra_text" not in facts[0].markers and "ignored_extra_text" not in facts[1].markers


def test_8908_the_entry_level_stays_unresolved() -> None:
    """«вошел по текущим с новыми параметрами сделки»: the entry price is the chart's (O8)."""
    fill = read(8908)[1]
    assert isinstance(fill, EntryFill) and [level_dict(level) for level in fill.levels] == [ENTRY]


# ---- fills (FACT-3, LEDGER-2) ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(("message_id", "deal"), [(8843, "zec_l_11"), (8735, "dusk_l_4"), (8766, "vvv_l_1"), (8885, "comp_l_2"), (9113, "xag_l_3"), (9116, "uni_l_9"), (9172, "strk_l_2"), (9056, "xcu_l_1")])
def test_otkupilsya_is_a_reported_fill(message_id: int, deal: str) -> None:
    """«откупился», «этот откупился», «Откупилось 4 мая»: an explicit fill report — limit, not manual
    (FACT-3, LEDGER-2: never inferred, never announced by the channel otherwise)."""
    facts = read(message_id)
    fill = next(fact for fact in facts if isinstance(fact, EntryFill))
    assert fill.deal == deal and fill.manual is False
    assert [level_dict(level) for level in fill.levels] == [ENTRY]


def test_8843_the_take_beside_the_fill_is_a_take() -> None:
    """«откупился и быстро закрыл тейк»: the entry fact, then a take the text prices nowhere — at market, its level
    the chart's current-price marker (O37; O8); «Готов ✔️» is praise beside the action — a note on the result,
    never a second close (O16, NOSIG-5)."""
    facts = read(8843)
    assert kinds(facts) == ["ENTRY_FILL", "TAKE"]
    take = facts[1]
    assert isinstance(take, Take) and take.deal == "zec_l_11" and [level_dict(level) for level in take.levels] == [unresolved("take", None)]
    assert any("O16" in note for note in take.notes) and "ignored_extra_text" in facts[0].markers


def test_9165_otkupayu_vse_obratno_is_not_a_fill() -> None:
    """«Отмена, откупаю все это обратно» (O7): outside the standard set — UNHANDLED, not processed; no fill,
    no re-entry (NOSIG-2)."""
    (fact,) = read(9165)
    assert isinstance(fact, Unhandled) and fact.deal is None and "O7" in fact.notes[0]
    (fact,) = read(9166)
    assert isinstance(fact, Unhandled)


# ---- adds (FACT-4, O14, O18) -----------------------------------------------------------------------------------------


def test_8779_an_add_on_the_blue_lines_with_the_size_and_a_deferred_take() -> None:
    """«по голубым линиям добавлюсь еще на 2 СП / Без тейка»: ADD of 2 СП on the chart's blue zones — a plural
    zone request (O18) — with the take deferred (O3)."""
    (fact,) = read(8779)
    assert isinstance(fact, Add)
    assert (fact.deal, fact.size_sp, fact.take_deferred, fact.extends_deal) == ("bnb_l_19", Fraction(2), True, None)
    assert fact.zone_request is not None
    assert (fact.zone_request.color, fact.zone_request.plural, fact.zone_request.size_sp) == ("blue", True, Fraction(2))
    assert [level_dict(level) for level in fact.levels] == [unresolved("zone", "blue")]


def test_a_singular_zone_request_and_an_add_without_a_size() -> None:
    """«по голубой линии добавлюсь» (singular, O18: exactly one zone) with no size — the engine applies the
    1 СП default (O12, FACT-11); the request carries no size."""
    (fact,) = read("#zen_l_2 - по голубой линии добавлюсь")
    assert isinstance(fact, Add) and fact.size_sp is None
    assert fact.zone_request is not None and (fact.zone_request.color, fact.zone_request.plural, fact.zone_request.size_sp) == ("blue", False, None)
    assert [level_dict(level) for level in fact.levels] == [unresolved("zone", "blue")]


def test_a_zone_request_on_a_change_names_the_color() -> None:
    (fact,) = read("#eth_l_20 - поменял отложку по желтым линиям")
    assert isinstance(fact, EntryChange)
    assert fact.zone_request is not None and (fact.zone_request.color, fact.zone_request.plural) == ("yellow", True)
    assert [level_dict(level) for level in fact.levels] == [unresolved("zone", "yellow")]


def test_8804_an_add_under_the_closed_tag_extends_the_replied_to_deal_o14() -> None:
    """«#btc_l_22 - по желтым линиям добору BTC еще на 3 СП, если даст» replies to 8742, the announce of the open
    btc_l_23: with the ledger holding btc_l_22 closed, the add extends btc_l_23; the hedge prose in the
    remainder is ignored (O5), the condition dropped (FACT-18)."""
    context = ledger({"btc_l_22": ("closed", (8741,)), "btc_l_23": ("announced", (8742, 8768))})
    (fact,) = read(8804, context)
    assert isinstance(fact, Add)
    assert (fact.deal, fact.extends_deal, fact.size_sp) == ("btc_l_22", "btc_l_23", Fraction(3))
    assert fact.zone_request is not None and (fact.zone_request.color, fact.zone_request.plural) == ("yellow", True)
    assert [level_dict(level) for level in fact.levels] == [unresolved("zone", "yellow")]
    assert fact.flags == () and "ignored_extra_text" in fact.markers


def test_8804_without_a_closed_tag_the_add_names_no_deal_to_extend() -> None:
    """The ledger does not hold btc_l_22 closed (an empty context): nothing names the position the add
    extends — carried as none, never guessed (FACT-19)."""
    (fact,) = read(8804, EMPTY)
    assert isinstance(fact, Add) and fact.extends_deal is None


def test_8804_an_open_tag_does_not_extend() -> None:
    (fact,) = read(8804, ledger({"btc_l_22": "open", "btc_l_23": "announced"}))
    assert isinstance(fact, Add) and fact.extends_deal is None


def test_8804_under_a_tag_never_born_extends_the_replied_to_deal_o32() -> None:
    """Under O32 the ledger holds no deal for btc_l_22 (its announce lies before what the engine saw, and 8702–8741
    yield the unborn record): a tag that is not alive — closed or never born — extends the replied-to live deal.
    A withdrawn tag is born and led under its own tag: it does not extend, and no deal ever extends itself."""
    (fact,) = read(8804, ledger({"btc_l_23": ("announced", (8742, 8768))}))
    assert isinstance(fact, Add) and (fact.deal, fact.extends_deal) == ("btc_l_22", "btc_l_23")
    (fact,) = read(8804, ledger({"btc_l_22": "closed", "btc_l_23": ("announced", (8742, 8768))}))
    assert isinstance(fact, Add) and (fact.deal, fact.extends_deal) == ("btc_l_22", "btc_l_23")
    (fact,) = read(8804, ledger({"btc_l_22": "withdrawn", "btc_l_23": ("announced", (8742, 8768))}))
    assert isinstance(fact, Add) and fact.extends_deal is None, "a withdrawn tag is led under its own tag (FACT-4 names closed or never born only)"
    # the self-reply shape: a withdrawn tag's add replying to the tag's own announce names no deal to extend
    (fact,) = read(8779, ledger({"bnb_l_19": ("withdrawn", (8674,))}))
    assert isinstance(fact, Add) and fact.extends_deal is None, "a deal never extends itself"
    (fact,) = read(8779, ledger({"bnb_l_19": ("closed", (8674,)), "eth_l_19": ("open", (8674,))}))
    assert isinstance(fact, Add) and fact.extends_deal == "eth_l_19", "a closed tag beside a live one fed by the reply: the live one is extended"


def test_8804_an_ambiguous_reply_names_no_deal() -> None:
    """A reply that fed several live deals (8833's three shorts) does not pick one."""
    (fact,) = read(8804, ledger({"btc_l_22": ("closed", (8741,)), "btc_s_6": "open", "eth_s_5": "open"}))
    assert isinstance(fact, Add) and fact.extends_deal is None


def test_8806_hedge_prose_under_a_tag_is_a_remark_not_a_deal() -> None:
    """«82837$ получается у меня сейчас средняя ТВХ по битку» (8806): the author's average entry — information,
    no instruction (O10): commentary, no hedge flag, no add."""
    (fact,) = read(8806)
    assert isinstance(fact, Commentary) and fact.deal == "btc_l_22"


# ---- an announce inside an update (FACT-17) --------------------------------------------------------------------------


def test_8723_a_new_pending_inside_an_update_is_an_announce_beside_the_update() -> None:
    """«#xmr_l_2 - выбил остатки в БУ / Поставил новую отложку по дневке / #xmr_l_3»: the stop-out of xmr_l_2
    (O15), the new pending a deferred announce of xmr_l_3 on 1D, in the text's order."""
    facts = read(8723)
    assert kinds(facts) == ["STOP_OUT", "DEAL_ANNOUNCE"]
    assert facts[0].deal == "xmr_l_2"
    announce = facts[1]
    assert isinstance(announce, DealAnnounce)
    assert (announce.deal, announce.entry_kind, announce.timeframe, announce.symbol, announce.quote) == ("xmr_l_3", "deferred", "1D", "XMR", None)
    assert [level_dict(level) for level in announce.levels] == [ENTRY, unresolved("take", "green")]


# ---- bulk cancels (O23, LEDGER-12, RES-12) ---------------------------------------------------------------------------


def test_9001_all_remaining_pendings_except_commodities() -> None:
    """«⚠️ ВСЕ оставшиеся отложки пока что снял / * Кроме товарки»: a scope, not a deal — every open pending the
    ledger holds minus the commodity deals (O23)."""
    (fact,) = read(9001)
    assert isinstance(fact, EntryCancel) and fact.deal is None and fact.levels == ()
    assert fact.scope is not None and (fact.scope.kind, fact.scope.excludes) == ("all_open_pendings", ("commodities",))


def test_9046_all_remaining_pendings() -> None:
    """«Снял все оставшимся отложки, которые не откупились»: the scope without an exclusion; the ledger cannot
    know which pendings filled without a message (LEDGER-12, O26)."""
    (fact,) = read(9046)
    assert isinstance(fact, EntryCancel) and fact.scope is not None
    assert (fact.scope.kind, fact.scope.excludes) == ("all_open_pendings", ())


def test_9056_snyatiya_vseh_ostavshihsya_otlozhek_is_a_noun_and_no_bulk_cancel() -> None:
    """«до снятия всех оставшихся отложек» (9056) recalls the bulk cancel; the verb «снял» is what instructs."""
    assert all(not isinstance(fact, EntryCancel) for fact in read(9056))


# ---- no deal action (FACT-9) -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("message_id", [8710, 8813, 8955, 9015, 9173])
def test_market_commentary_is_commentary(message_id: int) -> None:
    (fact,) = read(message_id)
    assert isinstance(fact, Commentary) and fact.deal is None


def test_8996_zatsepio_is_unhandled_under_its_tag() -> None:
    """«зацепило )»: slang the standard dictionary does not parse — UNHANDLED under the tag, nothing guessed
    from it (O4, NOSIG-2)."""
    (fact,) = read(8996)
    assert isinstance(fact, Unhandled) and fact.deal == "xag_l_2" and fact.notes[0] == "not in the standard dictionary; not processed (O4)"


@pytest.mark.parametrize("message_id", [8713, 8743, 8925, 9066, 8776, 9274, 9090, 9014])
def test_position_grammar_only_is_never_an_entry_fact(message_id: int) -> None:
    """Takes, stops, exits, stop-outs — the position grammar alone: no entry change, no cancel, no fill, no
    announce (the task's negative case for the entry families)."""
    facts = read(message_id)
    assert facts and not any(isinstance(fact, (EntryChange, EntryCancel, EntryFill, Add, DealAnnounce)) for fact in facts), kinds(facts)


def test_8925_bez_bu_creates_no_entry_change() -> None:
    """«закрыл треть / Стоп в БУ пока что НЕ перевожу»: a take and the BU withheld (O3) — nothing of the entry
    lifecycle (the task's negative case)."""
    facts = read(8925)
    assert kinds(facts) == ["TAKE", "STOP_SUPPRESS"]


def test_9191_bez_bu_creates_no_entry_change() -> None:
    assert kinds(read(9191)) == ["TAKE", "STOP_SUPPRESS"]


def test_a_tag_list_without_an_instruction_is_commentary() -> None:
    (fact,) = read("#zen_l_1\n#dash_l_5")
    assert isinstance(fact, Commentary) and fact.deal is None


def test_8856_8941_completion_remarks_under_a_tag_are_commentary_o16() -> None:
    """«готово ✔️ / Сделка закрыта за 40 минут», «готово, можно было и подождать …»: retrospective praise and
    completion — commentary, never a close (O16, LEDGER-7)."""
    for message_id in (8856, 8941):
        (fact,) = read(message_id)
        assert isinstance(fact, Commentary), (message_id, kinds([fact]))


def test_8921_a_status_remark_naming_a_tag_is_commentary() -> None:
    (fact,) = read(8921)
    assert isinstance(fact, Commentary)


# ---- voice and deletes (O11, OBS-3) ----------------------------------------------------------------------------------


def test_a_voice_message_is_voice_and_the_engine_reads_it_as_no_signal() -> None:
    (fact,) = read(message("", voice=True, message_id=8787))
    assert isinstance(fact, Voice) and fact.id == "export:8787#0"


def test_8787_9284_the_corpus_voice_messages() -> None:
    for message_id in (8787, 9284):
        (fact,) = read(message_id)
        assert isinstance(fact, Voice)


def test_a_delete_is_the_tombstone_verbatim_and_nothing_else() -> None:
    """A delete observation carries no text: the profile emits MESSAGE_DELETED with the message id and the
    observed time alone, and interprets nothing (OBS-3, FACT-20); the engine applies O29."""
    from datetime import UTC, datetime

    from analyst.profiles.mozart import MozartProfile

    at = datetime(2026, 1, 14, 19, 55, 3, tzinfo=UTC)
    observation = message("📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1", message_id=8704).model_copy(update={"kind": "delete", "observed_at": at, "text": ""})
    (fact,) = MozartProfile().interpret(observation, ledger({"zen_l_1": "open"}))
    assert isinstance(fact, MessageDeleted)
    assert fact.id == "export:8704#0"
    assert (fact.source.message_id, fact.source.observed_at, fact.source.sent_at, fact.source.reply_to) == (8704, at, None, None)
    assert (fact.deal, fact.side, fact.symbol, fact.quote, fact.timeframe, fact.size_sp, fact.commodity, fact.flags, fact.markers, fact.notes, fact.uncertainties) == (None, None, None, None, None, None, False, (), (), (), ())


def test_a_tombstone_through_the_port() -> None:
    from analyst.profiles.mozart import MozartProfile

    (fact,) = MozartProfile().interpret(tombstone(8706), EMPTY)
    assert isinstance(fact, MessageDeleted) and fact.source.message_id == 8706
