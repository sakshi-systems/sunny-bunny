"""The profile over the whole export, through the Phase 2 reader (the task's corpus smoke test).

``reference/`` is test input only: the export is read here, never by the profile. No exception on any of
the 576 messages, every observation yields at least one fact, and the counts are pinned with the
tolerance each test justifies. The messages the task names are asserted individually from the reader's
own observations, beside the family tests of ``test_mozart_announces`` and ``test_mozart_lifecycle``.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import Any

import pytest
from mozart_support import PROFILE, ROOT, kinds

from analyst.adapters.output.json import project
from analyst.adapters.telegram.export import ExportReader
from analyst.domain.channel import DealAnnounce, DealEngine, Fact, SourceObservation
from analyst.domain.signals.results import NoSignal, Result
from analyst.ports import InterpretationContext
from analyst.profiles.mozart import lifecycle

EXPORT = ROOT / "reference" / "telegram-signals" / "ChatExport_2026-11-02_sample"


Stream = list[tuple[SourceObservation, tuple[Fact, ...], tuple[Result, ...]]]


@pytest.fixture(scope="module")
def stream() -> Stream:
    """Every observation of the export with the profile's facts and the engine's results for them, read in
    original order with the ledger context rebuilt before each observation."""
    assert EXPORT.is_dir(), f"the canonical export is missing at {EXPORT}"
    engine = DealEngine()
    out: Stream = []
    for observation in ExportReader(EXPORT).observations():
        facts = PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals))
        results = tuple(result for fact in facts for result in engine.apply(fact))
        out.append((observation, facts, results))
    return out


def messages(stream: Stream, kind: str) -> list[int]:
    return [observation.id for observation, facts, _ in stream if any(fact.kind == kind for fact in facts)]


# ---- the smoke --------------------------------------------------------------------------------------------------------


def test_the_whole_export_through_the_reader_yields_facts_and_no_exception(stream: Stream) -> None:
    assert len(stream) == 576
    for observation, facts, _ in stream:
        assert facts, f"message {observation.id} yielded no fact"
        assert not any(fact.kind == "UNHANDLED" and note.startswith("not read") for fact in facts for note in fact.notes), observation.id
        assert [fact.id for fact in facts] == [f"export:{observation.id}#{index}" for index in range(len(facts))], observation.id
        for fact in facts:
            assert fact.source.message_id == observation.id
            assert fact.source.observed_at == observation.observed_at and fact.source.sent_at == observation.sent_at
            assert fact.source.reply_to == observation.reply_to


def test_every_fact_yields_at_least_one_result_through_the_engine_ledger10(stream: Stream) -> None:
    for _, facts, results in stream:
        for fact in facts:
            assert any(result.event_id == fact.id or result.event_id.startswith(fact.id + "/") for result in results), fact.id


def test_the_facts_never_carry_a_price_the_text_did_not_state(stream: Stream) -> None:
    """O8: all price information is on the chart; the text states a price only for the hand activation of 8755."""
    priced = [(fact.source.message_id, level.price) for _, facts, _ in stream for fact in facts for level in getattr(fact, "levels", ()) if level.price is not None]
    assert [message_id for message_id, _ in priced] == [8755]


# ---- the pinned counts, each with its tolerance -----------------------------------------------------------------------


def test_deal_announcements_recognized(stream: Stream) -> None:
    """188 📌 messages: 185 announces (183 of the standard header shapes, 8833 and 8835) and 3 pinned posts; the
    inline announce of 8723 («Поставил новую отложку по дневке») makes 186 messages. The four second posts of
    the duplicate pairs count as announces too — the engine resolves them. The task's floor is ≥ 180; the exact
    count is pinned so a drift is seen."""
    assert len(messages(stream, "DEAL_ANNOUNCE")) == 186
    assert sum(1 for _, facts, _ in stream for fact in facts if fact.kind == "DEAL_ANNOUNCE") == 188, "8833 yields three"
    pinned = {observation.id for observation, _, _ in stream if observation.text.startswith("📌")} - set(messages(stream, "DEAL_ANNOUNCE"))
    assert pinned == {9278, 9281, 9300}, "the 📌 messages that are not announces are the pinned posts"


def test_pomenyal_otlozhku_entry_changes(stream: Stream) -> None:
    """98 messages carry «поменял отложку» (96 plain, «снова поменял отложку» included, and 8751 «… и ТФ на 4H»);
    with 8732 «вернул отложку с новыми параметрами» and 8774 «поменял параметры добора … до 3 СП», both entry
    changes by the task's scope item 4, 100 messages yield ENTRY_CHANGE. The task's figure is the 98."""
    changed = messages(stream, "ENTRY_CHANGE")
    assert len(changed) == 100
    assert sum(1 for observation, _, _ in stream if observation.id in changed and "поменял отложку" in observation.text) == 98


def test_explicit_cancel_messages(stream: Stream) -> None:
    """19 messages yield a cancel bound to a deal (the task's floor is 15): 8 cancel-only under a tag (8706, 8716,
    8782, 8783, 8786, 8788, 8971, 9200), 8803's two bound cancels, 8 «убрал отложку … и зашел по текущим», and
    the two the market entry implies (8752 «вошел по текущим», 8755 «активировал вручную»). The bulk cancels are
    not among them."""
    cancelled = messages(stream, "ENTRY_CANCEL")
    bulk = {9001, 9046}
    explicit = sorted(set(cancelled) - bulk)
    assert len(explicit) == 19 and len(explicit) >= 15
    assert set(cancelled) >= {8706, 8716, 8782, 8786, 8788, 9200, 8803, 8971, 8752, 8755}


def test_bulk_cancels(stream: Stream) -> None:
    scoped = [observation.id for observation, facts, _ in stream for fact in facts if fact.kind == "ENTRY_CANCEL" and fact.scope is not None]
    assert scoped == [9001, 9046]


def test_8833_yields_three_facts(stream: Stream) -> None:
    (_, facts, results) = next(entry for entry in stream if entry[0].id == 8833)
    assert kinds(facts) == ["DEAL_ANNOUNCE"] * 3
    assert [project(result)["action"] for result in results] == ["entry_market"] * 3
    assert [fact.deal for fact in facts if isinstance(fact, DealAnnounce)] == ["btc_s_6", "eth_s_5", "xrp_s_2"]


# ---- through the engine: duplicates, the bound cancels, the bulk records ----------------------------------------------


def test_duplicates_resolve_to_no_signal_through_the_engine(stream: Stream) -> None:
    """8865/8866, 8896/8897, 8909/8910, 9008/9009: the first post is the signal, the second a
    ``duplicate_announcement`` naming the deal — never a second deal (NOSIG-4; the engine compares content)."""
    duplicates = {result.source.message_id: result for _, _, results in stream for result in results if isinstance(result, NoSignal) and result.kind == "duplicate_announcement"}
    assert sorted(duplicates) == [8866, 8897, 8910, 9009]
    assert duplicates[8866].deal == "ton_l_9" and duplicates[9009].deal == "sei_l_12"
    firsts = [project(result)["action"] for observation, _, results in stream if observation.id in (8865, 8896, 8909, 9008) for result in results]
    assert firsts == ["entry_deferred", "entry_market", "entry_deferred", "entry_market"]


def test_8803_through_the_engine_is_a_fill_and_two_cancels(stream: Stream) -> None:
    results = next(results for observation, _, results in stream if observation.id == 8803)
    projected = [project(result) for result in results]
    assert [record["action"] for record in projected] == ["entry_filled", "entry_cancel", "entry_cancel"]
    assert [record["deal"] for record in projected] == ["link_l_11", "zec_l_10", "trx_l_9"]
    assert all(record["support"] == "informational" for record in projected[:1])


def test_9001_and_9046_through_the_engine_are_scoped_records(stream: Stream) -> None:
    for message_id, excludes in ((9001, ["commodities"]), (9046, [])):
        results = next(results for observation, _, results in stream if observation.id == message_id)
        record = project(results[0])
        assert record["action"] == "entry_cancel" and record["deal"] is None and record["ledger_state"] == "unknown"
        scope: dict[str, Any] = record["scope"]
        assert scope["kind"] == "all_open_pendings"
        assert scope.get("except", []) == excludes
        assert all(project(result)["action"] == "entry_cancel" for result in results[1:]), "one concrete cancel per deal the ledger holds"


def remainder_after_entry_families(text: str) -> str:
    """The clause text no entry family covers, for the sweep: the segments' clauses minus their readings —
    and minus «Без тейка» on its own line, which the add or the announce reads (O3), not drops."""
    from analyst.profiles.mozart.announces import TAKE_DEFERRED_WORDS
    from analyst.profiles.mozart.lifecycle import scan
    from analyst.profiles.mozart.text import structure

    pieces: list[str] = []
    for segment in structure(text):
        if not segment.tags or not segment.clause:
            continue
        found = scan(segment.clause)
        if found.readings:
            pieces.extend(piece for _, piece in found.leftovers if not any(pattern.fullmatch(piece.strip(" ,.;:()")) for pattern in TAKE_DEFERRED_WORDS))
    return " | ".join(pieces)


# ---- the messages the task names, asserted from the reader ----------------------------------------------------------

EXPECTED_KINDS: dict[int, list[str]] = {
    8700: ["DEAL_ANNOUNCE"], 8704: ["DEAL_ANNOUNCE"], 8720: ["DEAL_ANNOUNCE"], 8722: ["DEAL_ANNOUNCE"],
    8742: ["DEAL_ANNOUNCE"], 8777: ["DEAL_ANNOUNCE"], 8808: ["DEAL_ANNOUNCE"], 8809: ["DEAL_ANNOUNCE"],
    8810: ["COMMENTARY"], 8821: ["DEAL_ANNOUNCE"], 8822: ["DEAL_ANNOUNCE"], 8833: ["DEAL_ANNOUNCE"] * 3,
    8835: ["DEAL_ANNOUNCE"], 8946: ["DEAL_ANNOUNCE"], 9287: ["DEAL_ANNOUNCE"], 9288: ["DEAL_ANNOUNCE"],
    9294: ["DEAL_ANNOUNCE"], 9295: ["DEAL_ANNOUNCE"],
    8701: ["ENTRY_CHANGE"], 8768: ["ENTRY_CHANGE"], 8732: ["ENTRY_CHANGE"], 8774: ["ENTRY_CHANGE"],
    8706: ["ENTRY_CANCEL"], 8716: ["ENTRY_CANCEL"], 8782: ["ENTRY_CANCEL"], 8786: ["ENTRY_CANCEL"], 8788: ["ENTRY_CANCEL"], 9200: ["ENTRY_CANCEL"],
    8803: ["ENTRY_FILL", "ENTRY_CANCEL", "ENTRY_CANCEL"], 9001: ["ENTRY_CANCEL"], 9046: ["ENTRY_CANCEL"],
    8804: ["ADD"], 8755: ["ENTRY_CANCEL", "ENTRY_FILL"], 8752: ["ENTRY_CANCEL", "ENTRY_FILL", "UNHANDLED"],
    8908: ["ENTRY_CANCEL", "ENTRY_FILL"], 8918: ["ENTRY_CANCEL", "ENTRY_FILL"], 8926: ["ENTRY_CANCEL", "ENTRY_FILL"],
    8943: ["ENTRY_CANCEL", "ENTRY_FILL"], 8950: ["ENTRY_CANCEL", "ENTRY_FILL"], 8999: ["ENTRY_CANCEL", "ENTRY_FILL"],
    9000: ["ENTRY_CANCEL", "ENTRY_FILL"], 9143: ["ENTRY_CANCEL", "ENTRY_FILL"],
    8865: ["DEAL_ANNOUNCE"], 8866: ["DEAL_ANNOUNCE"],
    9278: ["COMMENTARY"], 9281: ["COMMENTARY"], 9300: ["COMMENTARY"],
}


@pytest.mark.parametrize("message_id", sorted(EXPECTED_KINDS))
def test_the_named_messages_from_the_reader(stream: Stream, message_id: int) -> None:
    observation, facts, _ = next(entry for entry in stream if entry[0].id == message_id)
    assert kinds(facts) == EXPECTED_KINDS[message_id], observation.text
    assert all(fact.source.message_id == message_id for fact in facts)


def test_the_action_mix_over_the_export(stream: Stream) -> None:
    """The reading over the whole channel, for the record: 188 announces (186 messages), 100 changes, 22
    cancels (20 bound to a deal, 2 bulk), 21 fills, 2 adds, 210 unhandled notes (207 of Phase 4b's position
    grammar, 3 of the O7 re-buy family), 57 remarks and 2 voice messages."""
    counter = Counter(fact.kind for _, facts, _ in stream for fact in facts)
    assert counter == {
        "DEAL_ANNOUNCE": 188, "ENTRY_CHANGE": 100, "ENTRY_CANCEL": 22, "ENTRY_FILL": 21, "ADD": 2,
        "UNHANDLED": 210, "COMMENTARY": 57, "VOICE": 2,
    }


def test_no_entry_fact_drops_text_that_reports_a_deal_event_or_a_take_plan(stream: Stream) -> None:
    """The sweep behind the 8843 rule: a message with an entry fact — or an inline announce — whose clause
    still reports a deal event or a take plan (Phase 4b's vocabulary) carries the pending note for it; the
    text is never dropped as prose. Over the export the messages with such a remainder are exactly these."""
    with_note: list[int] = []
    for observation, facts, _ in stream:
        if not any(fact.kind in ("ENTRY_CHANGE", "ENTRY_CANCEL", "ENTRY_FILL", "ADD", "DEAL_ANNOUNCE") for fact in facts):
            continue
        remainder = remainder_after_entry_families(observation.text)
        if lifecycle.reports_action(remainder) or lifecycle.reports_plan(remainder):
            with_note.append(observation.id)
            assert any(fact.kind == "UNHANDLED" and fact.notes[0] == "position_grammar_pending" for fact in facts), observation.id
    assert with_note == [8723, 8735, 8752, 8766, 8785, 8843, 8885, 9056, 9113, 9116, 9172]


def test_the_position_grammar_notes_are_all_pending_phase_4b(stream: Stream) -> None:
    """Every UNHANDLED under a tag is Phase 4b's grammar or the O7 family — never an entry family misread."""
    for observation, facts, _ in stream:
        for fact in facts:
            if fact.kind == "UNHANDLED":
                assert fact.notes[0] in ("position_grammar_pending", "outside the standard set; not processed (O7)", "not in the standard dictionary; not processed (O4)"), (observation.id, fact.notes)


def test_no_entry_fact_is_emitted_for_a_message_without_an_entry_family(stream: Stream) -> None:
    """The hedge prose of 8804 and the tag lists of the bulk exits create no deal facts (O5, O7)."""
    for message_id in (8712, 8734, 8760, 8811, 8870, 8957, 8958, 8978, 9023, 9119, 9130, 9164, 9171, 9173, 9277):
        _, facts, _ = next(entry for entry in stream if entry[0].id == message_id)
        assert all(fact.kind in ("UNHANDLED", "COMMENTARY") for fact in facts), (message_id, kinds(facts))


def test_reading_the_export_twice_yields_the_same_facts() -> None:
    def once() -> Iterator[str]:
        engine = DealEngine()
        for observation in ExportReader(EXPORT).observations():
            for fact in PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals)):
                yield fact.model_dump_json()
                engine.apply(fact)

    assert list(once()) == list(once())
