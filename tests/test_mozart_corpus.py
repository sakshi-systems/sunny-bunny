"""The profile over the whole export, through the Phase 2 reader (the task's corpus smoke test).

``reference/`` is test input only: the export is read here, never by the profile. No exception on any of
the 576 messages, every observation yields at least one fact, and the counts are pinned with the
tolerance each test justifies. The messages the task names are asserted individually from the reader's
own observations, beside the family tests of ``test_mozart_announces`` and ``test_mozart_lifecycle``.
"""

from __future__ import annotations

import re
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
        facts = PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals, engine.journal))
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
    """O8: a price is carried only when the text states it — the hand activation of 8755, the closes and the stops
    Phase 4b reads with their figures (8702 «по 97000$ … тейк на 103890$», 8936 «77690$ … БУ, на 64330$», …). Every
    priced level's figure is literally in its message; the exact list is pinned so a drift is seen."""
    def priced(fact: Fact) -> list[str]:
        figures = [str(level.price) for level in getattr(fact, "levels", ()) if level.price is not None]
        stop = getattr(fact, "stop", None)
        reference = getattr(fact, "reference_price", None)
        return figures + ([str(stop.price)] if stop is not None and stop.price is not None else []) + ([str(reference)] if reference is not None else [])

    carried = sorted({(fact.source.message_id, figure) for _, facts, _ in stream for fact in facts for figure in priced(fact)})
    assert carried == [
        (8702, "103890"), (8702, "97000"), (8703, "86230"), (8741, "87900"), (8743, "0.0197"), (8746, "0.515"),
        (8755, "0.4515"), (8794, "2375"), (8831, "73"), (8832, "4540"), (8834, "4700"), (8936, "64330"),
        (8936, "77690"), (9047, "81240"), (9048, "2.73"), (9050, "0.145"), (9052, "0.1264"), (9053, "3.89"),
        (9054, "79.9"), (9055, "4733"),
    ]
    by_id = {observation.id: observation.text for observation, _, _ in stream}
    for message_id, figure in carried:
        assert figure in by_id[message_id], (message_id, figure)


# ---- the pinned counts, each with its tolerance -----------------------------------------------------------------------


def test_deal_announcements_recognized(stream: Stream) -> None:
    """188 📌 messages: 185 announces (183 of the standard header shapes, 8833 and 8835) and 3 pinned posts; the
    inline announce of 8723 («Поставил новую отложку по дневке») and the restore of 8732 («вернул отложку с новыми
    параметрами» under its withdrawn deal — the corpus's reactivation-8732) make 187 messages. The four second
    posts of the duplicate pairs count as announces too — the engine resolves them. The task's floor is ≥ 180; the
    exact count is pinned so a drift is seen."""
    assert len(messages(stream, "DEAL_ANNOUNCE")) == 187
    assert sum(1 for _, facts, _ in stream for fact in facts if fact.kind == "DEAL_ANNOUNCE") == 189, "8833 yields three"
    pinned = {observation.id for observation, _, _ in stream if observation.text.startswith("📌")} - set(messages(stream, "DEAL_ANNOUNCE"))
    assert pinned == {9278, 9281, 9300}, "the 📌 messages that are not announces are the pinned posts"


def test_pomenyal_otlozhku_entry_changes(stream: Stream) -> None:
    """98 messages carry «поменял отложку» (96 plain, «снова поменял отложку» included, and 8751 «… и ТФ на 4H»);
    with 8774 «поменял параметры добора … до 3 СП», an entry change by the task's scope item 4, 99 messages
    yield ENTRY_CHANGE. 8732 «вернул отложку с новыми параметрами», the scope's other entry change, is the
    withdrawn deal's announce again (LEDGER-1, RES-2, the corpus's reactivation-8732). The task's figure is the 98."""
    changed = messages(stream, "ENTRY_CHANGE")
    assert len(changed) == 99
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


# ---- the messages the task names, asserted from the reader ----------------------------------------------------------

EXPECTED_KINDS: dict[int, list[str]] = {
    8700: ["DEAL_ANNOUNCE"], 8704: ["DEAL_ANNOUNCE"], 8720: ["DEAL_ANNOUNCE"], 8722: ["DEAL_ANNOUNCE"],
    8742: ["DEAL_ANNOUNCE"], 8777: ["DEAL_ANNOUNCE"], 8808: ["DEAL_ANNOUNCE"], 8809: ["DEAL_ANNOUNCE"],
    8810: ["COMMENTARY"], 8821: ["DEAL_ANNOUNCE"], 8822: ["DEAL_ANNOUNCE"], 8833: ["DEAL_ANNOUNCE"] * 3,
    8835: ["DEAL_ANNOUNCE"], 8946: ["DEAL_ANNOUNCE"], 9287: ["DEAL_ANNOUNCE"], 9288: ["DEAL_ANNOUNCE"],
    9294: ["DEAL_ANNOUNCE"], 9295: ["DEAL_ANNOUNCE"],
    8701: ["ENTRY_CHANGE"], 8768: ["ENTRY_CHANGE"], 8774: ["ENTRY_CHANGE"], 8732: ["DEAL_ANNOUNCE"],
    8706: ["ENTRY_CANCEL"], 8716: ["ENTRY_CANCEL"], 8782: ["ENTRY_CANCEL"], 8786: ["ENTRY_CANCEL"], 8788: ["ENTRY_CANCEL"], 9200: ["ENTRY_CANCEL"],
    8803: ["ENTRY_FILL", "ENTRY_CANCEL", "ENTRY_CANCEL"], 9001: ["ENTRY_CANCEL"], 9046: ["ENTRY_CANCEL"],
    8804: ["ADD"], 8755: ["ENTRY_CANCEL", "ENTRY_FILL"], 8752: ["ENTRY_CANCEL", "ENTRY_FILL", "TAKE_PLAN_CHANGE"],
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
    """The reading over the whole channel, for the record (Phase 4b included): 189 announces (187 messages), 99
    changes, 22 cancels (20 bound to a deal, 2 bulk), 21 fills, 2 adds; 126 takes, 16 plan changes, 52 stop
    messages, 43 suppressions, 115 exits (69 messages — the bulk exits one fact per target) and 4 stop-outs; one
    retraction (8920); 54 remarks, 2 voice messages and 4 unhandled messages (8824, 8996, 9165, 9166) — the
    non-standard texts alone (O4, O7). Pinned so a drift is seen: «Оставил только …» (8940, 9025) are bulk
    exits since MUSA-14, and no longer remarks."""
    counter = Counter(fact.kind for _, facts, _ in stream for fact in facts)
    assert counter == {
        "DEAL_ANNOUNCE": 189, "ENTRY_CHANGE": 99, "ENTRY_CANCEL": 22, "ENTRY_FILL": 21, "ADD": 2,
        "TAKE": 126, "TAKE_PLAN_CHANGE": 16, "STOP_SET": 52, "STOP_SUPPRESS": 43, "EXIT": 115, "STOP_OUT": 4,
        "RETRACTION": 1, "UNHANDLED": 4, "COMMENTARY": 54, "VOICE": 2,
    }


ACTION_LINE = re.compile(
    r"^(?:снова\s+|тоже\s+|также\s+|и\s+)?(?:по\s+[\d.,]+\s*\$\s+)?(?:закрыл|закрылся|зафиксировал|вышел|выбил|выбило|вылетел|улетел|ударил|прошил|зацепил)\b",
    flags=re.IGNORECASE,
)
"""A line that opens with the trader's close verbs: an action, never prose (RETROSPECTIVE lines excepted)."""


def action_lines_dropped(text: str) -> list[str]:
    """The tagged segments' action lines that no take, exit or stop-out reading covers — what the profile would
    have dropped as prose. «Учитывая профит … закрыл около ноля» (9103) sums up and is not an action line."""
    from analyst.profiles.mozart import positions
    from analyst.profiles.mozart.text import structure

    dropped: list[str] = []
    for segment in structure(text):
        if not segment.tags or not segment.clause:
            continue
        covered = [(reading.start, reading.end) for reading in positions.scan(segment.clause).readings if reading.family in ("take", "exit", "stop_out")]
        offset = 0
        for line in segment.clause.split("\n"):
            stripped = line.lstrip("⚠️ ,.;:()–—")
            base = offset + (len(line) - len(line.lstrip()))
            if ACTION_LINE.match(stripped) and not any(pattern.search(stripped) for pattern in positions.RETROSPECTIVE):
                start, end = base + (len(line) - len(line.lstrip())) - (len(line) - len(line.lstrip())) + (len(line.lstrip()) - len(stripped)) + 0, base + len(line)
                if not any(start < cover_end and end > cover_start for cover_start, cover_end in covered):
                    dropped.append(stripped)
            offset += len(line) + 1
    return dropped


def test_no_action_line_is_dropped_as_prose(stream: Stream) -> None:
    """The sweep behind the 8843 rule, Phase 4b's version: under a tag, a line that opens with a close verb is
    read into a take, an exit or a stop-out — never dropped as the channel's prose. Over the export none is."""
    dropped = [(observation.id, lines) for observation, _, _ in stream if (lines := action_lines_dropped(observation.text))]
    assert dropped == []


def test_the_unhandled_messages_are_the_non_standard_texts_alone(stream: Stream) -> None:
    """O4, O7: over the export the UNHANDLED messages are exactly the non-standard ones — 8824 «Отмена 🤪» (a
    cancel of nothing named), 8996 «зацепило )» under its tag, and the re-buy family 9165/9166 «откупаю все это
    обратно». Every other message read into a fact or a remark. The list is the evidence; a drift is seen."""
    unhandled = sorted({observation.id for observation, facts, _ in stream if any(fact.kind == "UNHANDLED" for fact in facts)})
    assert unhandled == [8824, 8996, 9165, 9166]
    notes = {(fact.source.message_id, fact.notes[0]) for _, facts, _ in stream for fact in facts if fact.kind == "UNHANDLED"}
    assert notes == {
        (8824, "outside the standard set; not processed (O7)"),
        (8996, "not in the standard dictionary; not processed (O4)"),
        (9165, "outside the standard set; not processed (O7)"),
        (9166, "outside the standard set; not processed (O7)"),
    }


def test_no_entry_fact_is_emitted_for_a_message_without_an_entry_family(stream: Stream) -> None:
    """The tag lists of the bulk exits carry exits alone — never an entry family (O5, O7)."""
    for message_id in (8712, 8734, 8760, 8811, 8870, 8957, 8958, 8978, 9023, 9119, 9130, 9164, 9171, 9277):
        _, facts, _ = next(entry for entry in stream if entry[0].id == message_id)
        assert facts and all(fact.kind in ("EXIT", "COMMENTARY") for fact in facts), (message_id, kinds(facts))
    _, facts, _ = next(entry for entry in stream if entry[0].id == 9173)
    assert kinds(facts) == ["COMMENTARY"]


def test_reading_the_export_twice_yields_the_same_facts() -> None:
    def once() -> Iterator[str]:
        engine = DealEngine()
        for observation in ExportReader(EXPORT).observations():
            for fact in PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals, engine.journal)):
                yield fact.model_dump_json()
                engine.apply(fact)

    assert list(once()) == list(once())
