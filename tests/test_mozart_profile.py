"""The profile's contract with the port: never throws, always yields, carries the observation's identity."""

from __future__ import annotations

import random
import string
from datetime import UTC, datetime, timedelta
from fractions import Fraction

from mozart_support import EMPTY, PROFILE, T0, corpus, message, tombstone

from analyst.domain.channel import (
    Commentary,
    DealEngine,
    MessageDeleted,
    Retraction,
    SourceObservation,
    Take,
    Unhandled,
    Voice,
)
from analyst.domain.signals.values import ShareOfOriginal
from analyst.ports import ChannelProfileProtocol, InterpretationContext, LedgerDeal
from analyst.profiles.mozart import MozartProfile

ARBITRARY = [
    "",
    " ",
    "\n\n\n",
    "📌",
    "📌 ",
    "📌 BTC / USDT - 1D",
    "📌 BTC / USDT - 1D\n\nОтложка",
    "#btc_l_23",
    "#btc_l_23 -",
    "#btc_l_23 - ",
    "#btc_l_23 —",
    "—\n—\n—",
    "#btc_l_23 | #eth_l_5 | #xrp_l_2 | ",
    "#a_l_1 и #b_s_2 и #c_l_3 убрал отложку",
    "поменял отложку",
    "снял все отложки",
    "<b>bold</b> <a href='x'>#btc_l_23</a> &amp; отложка",
    "📌 BTC / USDT - 1D\n\nОтложка\n\n#btc_l_23\n\n—\n\n#eth_l_5\n#xrp_l_2",
    "Отложка на  СП",
    "Отложка на 1.5.3 СП",
    "по голубым линиям добавлюсь еще на  СП",
    "хэдж-шорт " * 50,
    "😀" * 300,
    "".join(random.Random(7).choices(string.printable, k=2000)),
    "📌 Золото (XAUT) - 1D\n\nС текущих\n\n#xaut_l_1\n\n📌 Нефть (UKO) - 24H\n\nОтложка\n\n#uko_l_1",
    "#info\n#btc_l_23\nОтмена, откупаю все это обратно",
    "активировал вручную по $",
    "по 0.4515$",
    "#zec_l_11 - откупился и быстро закрыл тейк\nГотов ✔️" * 3,
]


def test_the_profile_never_throws_on_arbitrary_text_scope_6() -> None:
    profile: ChannelProfileProtocol = PROFILE
    for index, text in enumerate(ARBITRARY):
        facts = profile.interpret(message(text, message_id=9000 + index), EMPTY)
        assert facts, repr(text)
        for fact in facts:
            assert fact.id.startswith(f"export:{9000 + index}#")
            assert not (fact.kind == "UNHANDLED" and fact.notes[0].startswith("not read")), (repr(text), fact.notes)


def test_an_unrecognized_shape_is_unhandled_with_the_message_kept_in_the_note() -> None:
    text = "#zen_l_2 - какая-то невиданная инструкция с тегом"
    (fact,) = PROFILE.interpret(message(text), EMPTY)
    assert isinstance(fact, Unhandled) and fact.deal == "zen_l_2"
    assert fact.notes[0].startswith("not in the standard dictionary") and text.split(" - ", 1)[1] in fact.notes[1], fact.notes


def test_a_tiny_alphabet_fuzz_never_throws_and_always_yields() -> None:
    """Random strings over the channel's own alphabet — tags, header signs, family words, separators —
    concatenated at random: the profile yields a well-formed fact tuple every time."""
    alphabet = ["📌", "Отложка", "С текущих", "Хэдж-шорт", "#btc_l_23", "#h_s_1", "|", "и", "—", "-", "по голубым линиям", "добавлюсь еще на 2 СП", "поменял отложку", "снял эту отложку", "откупился", "зашел по текущим", "закрыл треть", "Без БУ", "\n\n", " ", ",", "на 3 СП", "без тейка", "⚠️ РИСК", "BTC / USDT - 4H", "ТФ на 1D", "$", "0.5", "лимитки снял:", "Кроме товарки"]
    rng = random.Random(2026)
    for step in range(400):
        text = "".join(rng.choices(alphabet, k=rng.randint(1, 12)))
        facts = PROFILE.interpret(message(text, message_id=10000 + step), EMPTY)
        assert facts, repr(text)
        for fact in facts:
            assert fact.id == f"export:{10000 + step}#0" or fact.id.startswith(f"export:{10000 + step}#")


def test_the_profile_is_a_pure_function_of_the_observation_and_the_context() -> None:
    observation = corpus()[8804]
    context = InterpretationContext({"btc_l_22": LedgerDeal(status="closed", fed_by=(8741,)), "btc_l_23": LedgerDeal(status="announced", fed_by=(8742,))})
    assert PROFILE.interpret(observation, context) == MozartProfile().interpret(observation, context)
    assert PROFILE.interpret(observation, context) != PROFILE.interpret(observation, EMPTY), "the context decides extends_deal (O14)"


def test_the_context_is_built_from_the_ledgers_public_snapshot() -> None:
    from fact_builder import Facts

    from analyst.domain.channel import DealEngine

    engine = DealEngine()
    facts = Facts()
    engine.apply(facts.announce(8742, "btc_l_23", zones=["1", "2"], symbol="BTC"))
    engine.apply(facts.change(8768, "btc_l_23", prices=["3"], minutes=1))
    context = InterpretationContext.from_ledger(engine.deals)
    assert context.status("btc_l_23") == "announced" and context.status("btc_l_22") is None
    assert context.fed_by(8742) == ("btc_l_23",) and context.fed_by(8768) == ("btc_l_23",) and context.fed_by(8700) == ()
    assert InterpretationContext.empty().deals == {}


def test_the_facts_carry_the_observation_markers_and_the_edit_time() -> None:
    """An edit the source marks without its time (OBS-2): the revision is observed at its send time and the
    corrected fact carries the marker (the vocabulary includes the observation-level markers). A revision is a
    retraction of its own message carrying the corrected reading (O39)."""
    observation = SourceObservation(
        source="export",
        id=8700,
        kind="edit",
        sent_at=T0,
        observed_at=T0 + timedelta(minutes=5),
        text="📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25",
        edited=True,
        markers=("edit_time_unknown", "time_interpolated"),
    )
    (revision,) = PROFILE.interpret(observation, EMPTY)
    assert isinstance(revision, Retraction) and revision.withdraws_message_id == 8700 and revision.withdraws_deal is None
    assert revision.id == "export:8700#0" and revision.source.observed_at == T0 + timedelta(minutes=5) and revision.source.sent_at == T0
    (fact,) = revision.replacements
    assert fact.source.observed_at == T0 + timedelta(minutes=5) and fact.source.sent_at == T0
    assert "edit_time_unknown" in fact.markers and "time_interpolated" in fact.markers


def test_an_edit_whose_corrected_text_is_a_correction_is_that_correction_and_the_profile_yields_o39() -> None:
    """Review finding 1 of MUSA-15: the profile yields facts for any edit. An edited message whose corrected text
    is itself a correction of a wrong tag (8920: «извиняюсь, это #vet_l_5, а не #neo_l_3», a reply to 8915)
    cannot carry the correction as a replacement — a retraction's replacements are deal facts, not another
    retraction (FACT-8). The correction is the revision: it names the message it revises in ``revises_message_id``
    beside the message it corrects, and it leads; the other facts of the corrected text follow it as the
    message's own."""
    from fact_builder import Facts, bu, half, run

    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], symbol="VET", timeframe="4H"),
        f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], kind="market", symbol="NEO", timeframe="4H"),
        f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1),
        f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1),
    )
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    original = corpus()[8920]
    edit_at = original.observed_at + timedelta(hours=1)
    edit = original.model_copy(update={"kind": "edit", "edited": True, "edited_at": edit_at, "observed_at": edit_at})

    (revision, *rest) = PROFILE.interpret(edit, context)

    assert rest == [] and isinstance(revision, Retraction), "the corrected text is the correction alone"
    assert (revision.withdraws_message_id, revision.withdraws_deal, revision.deal, revision.revises_message_id) == (8915, "neo_l_3", "vet_l_5", 8920)
    assert [fact.kind for fact in revision.replacements] == ["TAKE", "STOP_SET"] and all(fact.deal == "vet_l_5" for fact in revision.replacements), "the correction's reading stands: 8915's facts re-issued under vet_l_5"
    assert revision.id == "export:8920#0" and revision.source.message_id == 8920 and revision.source.observed_at == edit_at and revision.revises_message_id != revision.withdraws_message_id

    at = T0 + timedelta(minutes=5)
    mixed = message("извиняюсь, это #vet_l_5, а не #neo_l_3\n#vet_l_5 - закрыл половину", message_id=8920, reply_to=8915).model_copy(update={"kind": "edit", "edited": True, "edited_at": at, "observed_at": at})
    leading, *rest = PROFILE.interpret(mixed, context)
    assert isinstance(leading, Retraction) and leading.revises_message_id == 8920 and leading.withdraws_message_id == 8915
    assert [fact.kind for fact in rest] == ["TAKE"] and rest[0].deal == "vet_l_5", "the correction leads; the other fact follows it unwrapped, as the message's own"


def test_a_delete_of_any_message_is_the_tombstone_alone() -> None:
    for message_id in (8700, 8803, 8833, 9001, 9280):
        at = datetime(2026, 1, 14, 19, 55, 3, tzinfo=UTC)
        observation = SourceObservation(source="telegram", id=message_id, kind="delete", sent_at=at, observed_at=at + timedelta(hours=1))
        facts = PROFILE.interpret(observation, InterpretationContext({"btc_l_23": LedgerDeal(status="open", fed_by=(8742,))}))
        assert len(facts) == 1 and isinstance(facts[0], MessageDeleted)
        assert (facts[0].source.source, facts[0].source.message_id, facts[0].source.observed_at) == ("telegram", message_id, at + timedelta(hours=1))
        assert facts[0].id == f"telegram:{message_id}#0" and facts[0].source.sent_at is None


def test_an_observation_without_text_and_without_voice_is_a_remark() -> None:
    (fact,) = PROFILE.interpret(tombstone(1).model_copy(update={"kind": "message", "text": ""}), EMPTY)
    assert isinstance(fact, Commentary) and fact.notes == ("no text",)


def test_a_voice_message_with_text_is_still_voice_o11() -> None:
    (fact,) = PROFILE.interpret(message("📌 BTC / USDT - 1D\n\nС текущих\n\n#btc_l_99", voice=True), EMPTY)
    assert isinstance(fact, Voice)


def test_a_position_instruction_under_several_tags_is_one_fact_per_tag_and_never_throws() -> None:
    """«закрыл треть» under six tags: six takes, each under its own tag, each with the share the text states —
    the long prose beside the verb is dropped and marked, and nothing is capped into a pending note (Phase 4b)."""
    clause = "закрыл треть " + "очень длинное пояснение " * 12
    text = "\n".join(f"#{name}_l_1 - {clause.strip()}" for name in ("zen", "dash", "hype", "near", "algo", "ordi"))
    facts = PROFILE.interpret(message(text), EMPTY)
    assert len(facts) == 6 and all(isinstance(fact, Take) and fact.share == ShareOfOriginal(fraction=Fraction(1, 3)) for fact in facts)
    assert all("ignored_extra_text" in fact.markers for fact in facts)
    assert [fact.deal for fact in facts] == ["zen_l_1", "dash_l_1", "hype_l_1", "near_l_1", "algo_l_1", "ordi_l_1"]


def test_every_fact_of_the_export_names_its_source() -> None:
    for observation in corpus().values():
        for fact in PROFILE.interpret(observation, EMPTY):
            assert fact.kind
            assert fact.source.message_id == observation.id and fact.source.source == "export"
