"""The acceptance harness (roadmap Phase 6, scope item 5): the composed pipeline over the export, case by case.

``tests/test_acceptance.py`` loads ``reference/telegram-signals/expectations/cases.json``, composes the pipeline
through the application's composition root exactly as ``analyst run`` does — the export reader, the first
channel's profile over the chart extractor, the engine; charts on — and folds the whole export once. Each case's
results are then compared with its expectation on every field the corpus pins: the action classes and their
order, the deal ids, sides, symbols, quotes, timeframes, sizes, levels (role, price, share, origin, color,
status), the representative price, the execution types, the shares and the shares of free remaining (the exit
percentages), the stops, the scopes, the support marks, the wire notes, the markers, the divergences, the ledger
states and the importance; the uncertainty kinds where the case says explicit uncertainty. A differing case
fails with a readable diff — one line per differing field, the expected value beside the engine's.

**The chart provider.** The image-text provider is a replay: ``tests/fixtures/ocr/export_readings.json.gz`` holds
the RapidOCR engine's reading of every photo of the export (recorded by ``tests/record_ocr_readings.py``), and
``FakeImageText`` answers from it. Everything downstream runs for real on every photo — the chart extractor's
color segmentation, axis checks and line confirmation, the profile's arbitration (O18, O24), the engine and the
output adapter — so the harness exercises the composed product on the whole export without the models' cost in
the suite; the models themselves are exercised on the pinned photos by ``test_chart_extractor.py``.

**The delete cases** (``delete-*``) feed their synthetic tombstone after the end state of the case they name in
``after``: the export's observations up to and including that case's last message, then the tombstone, through
a fresh pipeline — the ledger the tombstone meets is the one the export builds by then.

**Declared differences.** ``KNOWN`` names, per case and record, the fields on which the composed run departs from
the corpus and why — a contract ambiguity, a grammar gap, a chart gap or a corpus record that rests on a
hand-built context the export does not match. A declared difference that no longer exists fails the case as
loudly as an undeclared one, so the table is evidence, not a blanket. Nothing of the corpus is edited to match
the engine here; the ``in_review`` comment lists every declared case with its cause. Two markers the corpus
does not pin are not compared at all: ``ignored_extra_text`` (FACT-18 — the profile's marker that prose was
dropped beside the action, which the corpus's hand-built facts never carried) and, on the corpus's cancel
records, ``level_unresolved_chart`` (UNC-1 keeps it on those accepted records as accepted; the profile raises
none on a cancel since O30). The corpus is test input, never an engine dependency.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import pytest
from acceptance_report import BEGIN, END, render
from corpus_support import CASES, differences
from mozart_support import EXPORT, ROOT

from analyst.adapters.cli.run import summarize
from analyst.adapters.ocr.rapidocr import FakeImageText
from analyst.adapters.output.json import json_line, project
from analyst.app.composition import compose
from analyst.app.pipeline import SignalPipeline
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from analyst.domain.signals.results import Result
from analyst.domain.signals.vocabulary import Marker

SCRIPT = ROOT / "tests" / "fixtures" / "ocr" / "export_readings.json.gz"
DELETE_CASES = {"delete-open-8704", "delete-no-open-8716", "delete-multi-8833", "delete-pendings-8700"}
EDIT_CASES = {"edit-take-8713"}
SYNTHETIC_CASES = DELETE_CASES | EDIT_CASES
"""The cases fed a synthetic observation after their anchor: four tombstones (O29, O40) and one edit (O39)."""
SCOPED_RECORD_ONLY = {"bulk-cancel-9001", "bulk-cancel-9046", "keep-only-9025"}
"""The bulk-cancel cases pin the scoped record alone; the per-deal expansion is the ledger's (RES-12). So does
9025: its scope is unclear and the engine emits the scoped record alone (O33)."""
NOT_PINNED_MARKERS: frozenset[Marker] = frozenset({"ignored_extra_text"})
"""The profile's prose marker (FACT-18) the corpus's hand-built facts never carried."""
ACCEPTED_CANCEL_MARKER: Marker = "level_unresolved_chart"
"""On the corpus's cancel records the marker stays as accepted (UNC-1); the profile raises none on a cancel (O30)."""


@dataclass
class Composed:
    """One composed run: the pipeline, its results and the records per message."""

    pipeline: SignalPipeline
    results: list[Result]
    by_message: dict[int, list[dict[str, Any]]]


def compose_replaying() -> SignalPipeline:
    """The composition root over the replayed OCR: ``analyst run``'s pipeline with the models' readings
    scripted. Charts are on — the settings' default."""
    settings = AnalystSettings(export_path=EXPORT)
    return compose(settings, image_text=FakeImageText.from_json(SCRIPT, EXPORT))


def fold(pipeline: SignalPipeline, observations: Iterable[SourceObservation]) -> Composed:
    results = pipeline.run(observations)
    by_message: dict[int, list[dict[str, Any]]] = {}
    for result in results:
        by_message.setdefault(result.source.message_id, []).append(project(result))
    return Composed(pipeline, results, by_message)


@pytest.fixture(scope="module")
def composed() -> Composed:
    """The whole export through the composed pipeline, charts on, read once for the module."""
    assert SCRIPT.is_file(), f"the OCR replay is missing at {SCRIPT}; record it with `uv run python tests/record_ocr_readings.py`"
    pipeline = compose_replaying()
    assert pipeline.source is not None
    return fold(pipeline, pipeline.source.observations())


def export_observations(pipeline: SignalPipeline, through: int) -> list[SourceObservation]:
    """The export's observations up to and including the message ``through``, in the source's order."""
    assert pipeline.source is not None
    taken: list[SourceObservation] = []
    for observation in pipeline.source.observations():
        taken.append(observation)
        if observation.id == through:
            break
    return taken


def tombstone_time(case_id: str) -> datetime:
    (synthetic,) = CASES[case_id]["synthetic_observations"]
    return datetime.fromisoformat(synthetic["observed_at"].replace("Z", "+00:00"))


def synthetic_observation(pipeline: SignalPipeline, case_id: str) -> SourceObservation:
    """The case's synthetic observation: a tombstone — kind ``delete``, the message id and the delete time, nothing
    else — or an edit (O39): the export's own observation of the message under the same id, with the corrected text
    at the edit's observed time."""
    synthetic = CASES[case_id]["synthetic_observations"][0]
    moment = tombstone_time(case_id)
    if synthetic["kind"] == "edit":
        original = export_observations(pipeline, synthetic["message_id"])[-1]
        return original.model_copy(update={"kind": "edit", "observed_at": moment, "edited": True, "edited_at": moment, "text": synthetic["text"]})
    return SourceObservation(source="export", kind="delete", id=synthetic["message_id"], sent_at=moment, observed_at=moment)


def actual_records(composed: Composed, case_id: str) -> list[dict[str, Any]]:
    """The engine's records for the case, in the case's order: the messages' records off the one run, or — for a
    synthetic case — a fresh fold of the export up to the anchored case's end and the synthetic observation, taking
    the synthetic observation's own records (the tombstone's id is the deleted message's; an edit's id is the edited
    message's, at the edit's time)."""
    case = CASES[case_id]
    if case_id in SYNTHETIC_CASES:
        pipeline = compose_replaying()
        anchor = CASES[case["after"]]["message_ids"][0]
        fed = synthetic_observation(pipeline, case_id)
        run = fold(pipeline, [*export_observations(pipeline, anchor), fed])
        return [project(result) for result in run.results if result.source.message_id == fed.id and result.source.observed_at == fed.observed_at]
    records = [record for message_id in case["message_ids"] for record in composed.by_message.get(message_id, [])]
    if case_id in SCOPED_RECORD_ONLY:
        records = records[:1]
    return records


def compared(expected: dict[str, Any], mine: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The two records as the harness compares them: the markers the corpus does not pin taken out, the
    corpus's accepted cancel marker taken out of its cancel records."""
    wanted = dict(expected)
    got = dict(mine)
    wanted["markers"] = [marker for marker in expected.get("markers", []) if marker not in NOT_PINNED_MARKERS]
    got["markers"] = [marker for marker in mine.get("markers", []) if marker not in NOT_PINNED_MARKERS]
    if expected["action"] == "entry_cancel":
        wanted["markers"] = [marker for marker in wanted["markers"] if marker != ACCEPTED_CANCEL_MARKER]
    return wanted, got


def readable_diff(case_id: str, expected: list[dict[str, Any]], actual: list[dict[str, Any]], known: dict[int, dict[str, str]]) -> list[str]:
    """One line per difference: a record count, or a field with the corpus's value and the engine's."""
    lines: list[str] = []
    if len(actual) != len(expected):
        lines.append(f"record count: the corpus expects {len(expected)} ({[r['action'] for r in expected]}), the engine yields {len(actual)} ({[r['action'] for r in actual]})")
    for index, (wanted_record, mine_record) in enumerate(zip(expected, actual, strict=False)):
        wanted, got = compared(wanted_record, mine_record)
        for field, (wanted_value, got_value) in differences(wanted, got).items():
            if field in known.get(index, {}):
                continue
            lines.append(f"[{index}] {wanted_record['action']} {wanted_record.get('deal')} · {field}: expected {json.dumps(wanted_value, ensure_ascii=False, default=str)[:400]} — got {json.dumps(got_value, ensure_ascii=False, default=str)[:400]}")
        if wanted_record["action"] == "entry_cancel" and ACCEPTED_CANCEL_MARKER in mine_record.get("markers", []):
            lines.append(f"[{index}] {wanted_record['action']} · markers: the engine raises {ACCEPTED_CANCEL_MARKER!r} on a cancel (O30 says it must not)")
    return lines


def uncertainty_gaps(case_id: str, actual: list[dict[str, Any]]) -> list[str]:
    """Where the case says explicit uncertainty, every kind it names is carried by one of the records."""
    wanted = {entry["kind"] for entry in CASES[case_id].get("uncertainty", [])}
    carried = {entry["kind"] for record in actual for entry in record.get("uncertainties", [])}
    return [f"uncertainty {kind!r} is explicit in the case and carried by none of the records" for kind in sorted(wanted - carried)]


# ---- the declared differences, each with its cause ----------------------------------------------------------------
#
# A contract ambiguity, a grammar gap, a chart gap or a corpus record that rests on a hand-built context the
# export does not match. The in_review comment lists each; a declaration whose difference is gone fails.

WITHDRAWN_AT_THAT_INSTANT = "the cancel half records the withdrawal it causes at that instant (O22, FACT-17: the engine applies a message's facts in the text's order and never looks ahead); the corpus omits it when the same message reports the fill"
ACCEPTED_LEVEL_MARKER = "the corpus keeps level_unresolved_chart on its accepted cancel record (UNC-1); the profile raises none on a cancel since O30"
NO_QUOTE_IN_TEXT = "the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT"
NO_TIMEFRAME_IN_TEXT = "the announce's text states no timeframe; the engine never invents one — the corpus derives 1D"


KNOWN: dict[str, dict[int, dict[str, str]]] = {
    "cancel-8706": {0: {"markers": "the corpus keeps level_unresolved_chart on the unborn record, carried from the cancel record before O32 re-derived it; the profile's cancel fact carries none (O30) and the unborn record carries no level for it to be true of (NOSIG-8)"}},
    "fill-manual-8755": {
        0: {"markers": WITHDRAWN_AT_THAT_INSTANT},
        1: {"markers": "the profile compares the text's 0.4515 with the chart's purple 0.4510 and marks price_from_text_overrides_chart (FACT-10, O8) — a marker the corpus's record does not carry"},
    },
    "cancel-fill-plan-8752": {
        0: {"markers": WITHDRAWN_AT_THAT_INSTANT},
        1: {"markers": "«вошел по текущим» is a hand entry at market: the engine marks manual_activation (FACT-3, RES-4), which the corpus's record of the fill omits"},
        2: {"levels": "the plan set anew replaces the announce's take 0.06195, and the record lists it cancelled with its original share (READY-1: cancel + place, as the split records do); the corpus's record names the note and omits the cancelled level"},
    },
    "bulk-cancel-9001": {0: {"scope": "the scope's kind and exceptions equal; its note is the profile's one wording where the corpus writes a note per message"}},
    "bulk-cancel-9046": {0: {"scope": "the scope's kind and exceptions equal; its note is the profile's one wording where the corpus writes a note per message"}},
    # take-8713 (its stop) and split-take-8756 (its cancelled level) were declared here until MUSA-14 completed the
    # corpus's contexts from the export's own announces; the commentary trio (8806, 8941, 8921) until its records
    # named the deal the profile names. The composed run agrees with the corpus on all five.
    "take-8915": {
        0: {"stop": "the export's announce 8850 (photo 5863) carries a chart of another instrument (prices 2.4–3.25, no header); the corpus rests on a synthetic announce with NEO prices — the engine carries the stop the announce drew (RES-6)"},
        1: {"stop": "the БУ is the entry point (PIN-4), and the entry the announce's chart shows is 2.835, not the NEO entry the corpus's synthetic announce carries"},
    },
    "late-report-9056": {
        0: {"symbol": "the export's announce of xcu_l_1 is 8893 «Медь (XCUUSD) - 4H»; the corpus's context is a synthetic announce with symbol XCU on 24H", "markers": "timeframe_changed rests on a 24H announce the export does not hold: 8893 is on 4H and the message's chart is on 4H — nothing changes (O34)"},
        1: {"symbol": "as the fill: XCUUSD is the announce's own token (8893)", "markers": "as the fill: no timeframe changes"},
    },
    "stop-out-and-announce-8723": {1: {"quote": NO_QUOTE_IN_TEXT}},
    "exit-shorts-8937-8939": {
        0: {"quote": NO_QUOTE_IN_TEXT},
        1: {"quote": NO_QUOTE_IN_TEXT, "timeframe": NO_TIMEFRAME_IN_TEXT},
        2: {"quote": NO_QUOTE_IN_TEXT},
    },
    "shorts-8833": {
        0: {"quote": NO_QUOTE_IN_TEXT, "markers": "the image phase mapped the three panels to the three deals in the text's order and marks it (panel_mapping_by_order, UNC-7) beside the standing panel_mapping_unsettled; the corpus's records carry neither marker"},
        1: {"quote": NO_QUOTE_IN_TEXT, "markers": "as the first: panel_mapping_by_order"},
        2: {"quote": NO_QUOTE_IN_TEXT, "markers": "as the first: panel_mapping_by_order"},
    },
    "delete-multi-8833": {0: {"quote": NO_QUOTE_IN_TEXT}, 1: {"quote": NO_QUOTE_IN_TEXT}, 2: {"quote": NO_QUOTE_IN_TEXT}},
    "short-8835": {0: {"quote": NO_QUOTE_IN_TEXT, "timeframe": NO_TIMEFRAME_IN_TEXT, "stop": "the stop's timeframe is the deal's, which the text did not state (FACT-15, UNC-2: carried unresolved, not assumed)", "markers": "timeframe_unresolved follows the unstated timeframe (UNC-2)"}},
}


# ---- the cases ----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", sorted(CASES))
def test_case(composed: Composed, case_id: str) -> None:
    """The composed pipeline yields the case's expected results: every pinned field equal, the declared
    differences aside, and the case's explicit uncertainty carried."""
    case = CASES[case_id]
    actual = actual_records(composed, case_id)
    known = KNOWN.get(case_id, {})
    lines = readable_diff(case_id, case["expected"], actual, known)
    lines += uncertainty_gaps(case_id, actual)
    assert not lines, f"{case_id} — {case['scenario']}\n  " + "\n  ".join(lines)
    # A declared difference that no longer exists is a stale declaration: it fails as loudly.
    for index, fields in known.items():
        if index >= len(actual) or index >= len(case["expected"]):
            continue
        wanted, got = compared(case["expected"][index], actual[index])
        present = set(differences(wanted, got))
        stale = sorted(set(fields) - present)
        assert not stale, f"{case_id}[{index}] declares {stale} but the composed run now agrees on them: drop the declaration"


def test_the_corpus_is_the_whole_set_and_every_case_ran() -> None:
    """Every case of the corpus is compared here, the five synthetic cases included (four tombstones and the edit),
    and the harness's declarations name cases and records the corpus holds."""
    assert len(CASES) == 100 and SYNTHETIC_CASES <= set(CASES)
    for case_id, records in KNOWN.items():
        assert case_id in CASES, case_id
        for index, fields in records.items():
            assert 0 <= index < len(CASES[case_id]["expected"]), (case_id, index)
            assert fields, (case_id, index)


def test_the_composed_run_reads_the_whole_export(composed: Composed) -> None:
    """The run behind the cases: every observation of the export folded, charts read off the photos, no
    profile exception turned into an unhandled fact, and the ledger's tallies as the CLI summary reports them."""
    state = composed.pipeline.state
    assert state is not None and state.observations == 576 and state.context_observations == 0
    charts = composed.pipeline.charts
    assert charts is not None and charts.images >= 400, "the chart provider read the export's charts"
    assert not any(record["action"] == "unhandled" and any(note.startswith("not read") for note in record["notes"]) for records in composed.by_message.values() for record in records)
    assert sum(1 for deal in state.deals.values() if deal.extends_deal is None) == 184 and sum(1 for deal in state.deals.values() if deal.extends_deal is not None) == 1


# ---- Phase 8: the run is reproducible, and the acceptance report is this run's --------------------------------


def test_the_same_input_gives_an_identical_output_on_a_bounded_slice(composed: Composed) -> None:
    """Reproducibility (Phase 8, scope item 1) on the composed path, charts on: the same bounded slice read
    by two fresh pipelines gives the same JSON lines, and those are the lines the whole export gives for the
    same messages — the engine never looks ahead (O26), so a prefix of the stream is the stream's prefix."""
    pipeline = compose_replaying()
    assert pipeline.source is not None
    head: list[SourceObservation] = []
    for observation in pipeline.source.observations():
        head.append(observation)
        if len(head) == 13:
            break
    first = [json_line(result) for result in compose_replaying().run(head)]
    second = [json_line(result) for result in compose_replaying().run(head)]
    whole = [json_line(result) for result in composed.results]
    assert first and first == second
    assert whole[: len(first)] == first


# ---- the facts the report's prose states, held to the run (the review of Phase 8 found three misstated) --------


def test_bnb_l_19_is_three_unborn_records_and_one_commentary(composed: Composed) -> None:
    """The report's lifecycle reading says ``bnb_l_19`` is not led at all: four records name the tag — three
    ``unborn_deal`` (8779, and two at 9227: the take and «Без БУ») and one commentary (9190)."""
    records = [record for records in composed.by_message.values() for record in records if record.get("deal") == "bnb_l_19"]
    assert Counter((record["message_id"], record["action"]) for record in records) == Counter(
        {(8779, "unborn_deal"): 1, (9190, "commentary"): 1, (9227, "unborn_deal"): 2}
    )


def test_charts_off_differs_from_charts_on_by_one_record_the_bulk_exit_of_link_l_11_at_9277(composed: Composed) -> None:
    """The report says the charts-off run holds one result more than the charts-on run and says where it
    falls: at 9277, the bulk exit that closes ``link_l_11`` — a deal 9175 left open when its «второй тейк»
    found no second take without the chart. 9175 yields one record either way; no other message differs.
    9277's own count is 21 on and 22 off since O38 (MUSA-15): ``chr_l_5`` no longer reaches the bulk exit —
    8947 leaves its last take standing and 8951 closes it — where before it was one of the exits."""
    pipeline = compose(AnalystSettings(export_path=EXPORT, charts="off"))
    assert pipeline.source is not None
    off = fold(pipeline, pipeline.source.observations())
    assert len(off.results) == len(composed.results) + 1
    on_counts = Counter(record["message_id"] for records in composed.by_message.values() for record in records)
    off_counts = Counter(record["message_id"] for records in off.by_message.values() for record in records)
    assert {message: (on_counts[message], off_counts[message]) for message in sorted(set(on_counts) | set(off_counts)) if on_counts[message] != off_counts[message]} == {9277: (21, 22)}
    (extra,) = [record for record in off.by_message[9277] if record.get("deal") == "link_l_11"]
    assert (extra["action"], extra["closes_deal"]) == ("exit", True)
    assert not any(record.get("deal") == "link_l_11" for record in composed.by_message[9277])
    assert [(record["action"], record.get("closes_deal")) for record in composed.by_message[9175]] == [("take", True)]
    assert [(record["action"], record.get("closes_deal")) for record in off.by_message[9175]] == [("take", False)]


def test_8951_closes_the_deal_at_the_last_take_and_no_record_carries_level_count_never_pick_since_8981_resolved(composed: Composed) -> None:
    """O37 and O38 (MUSA-15) close acceptance defect 3, where 8951's record carried ``candidates_not_picked`` and
    closed nothing: «Закрыл еще половину остатка по текущей цене» (8947) is a hand close naming no take, so the plan's
    take 8931 raised stands (O38), and «закрыл последний тейк прямо у цели» (8951) takes it — at market, at the current
    price (O37) — and closes the deal. ``level_count_never_pick`` (UNC-4) was carried by 8981 alone until MUSA-14,
    item 5: the chart arbitrates the count of the levels in force, and the green the message's own take closed is no
    candidate — its plan change is two takes (acceptance defect 5, O24)."""
    (take_8947,) = [record for record in composed.by_message[8947] if record["action"] == "take"]
    assert take_8947["execution"] == "market" and take_8947["levels"] == [{"role": "take", "price": 0.02335, "share": 0.166667, "origin": "chart"}], "O37: at market, at the current price of the message's chart, no plan level cancelled (O38)"
    assert take_8947["share"]["basis"] == "remainder" and take_8947["share"]["of_free_remaining"] == 0.5 and take_8947["closes_deal"] is False
    (record_8951,) = [record for record in composed.by_message[8951] if record["action"] == "take"]
    assert record_8951["markers"] == ["ignored_extra_text"] and "candidates_not_picked" not in record_8951["markers"]
    assert record_8951["execution"] == "market" and record_8951["levels"] == [{"role": "take", "price": 0.02452, "share": 0.166667, "origin": "chart"}]
    share: dict[str, Any] = record_8951["share"]
    assert share["of_original"] == 0.166667 and share["of_free_remaining"] == 1.0, "all that remains of the take 8947 left standing"
    assert record_8951.get("closes_deal") is True and record_8951["position_size_sp"] == 0
    assert sorted(record["message_id"] for records in composed.by_message.values() for record in records if "level_count_never_pick" in record["markers"]) == []
    (plan_8981,) = [record for record in composed.by_message[8981] if record["action"] == "take_plan_change"]
    assert plan_8981["plan_change"] == "equal" and sorted(level["price"] for level in plan_8981["levels"]) == [4.844, 5.83, 6.49]
    assert [(level["price"], level.get("status")) for level in plan_8981["levels"] if level.get("status") != "cancelled"] == [(4.844, None), (6.49, None)], "two takes in force; 5.83 is the line the message's own take closed, listed cancelled"
    assert "level_count_never_pick" not in plan_8981["markers"] and plan_8981["support"] == "unsupported", "two takes in one price slot: the record stays unsupported (multi_level_single_price_slot), as the split records do"
    assert any("set aside as levels the ledger holds as gone" in note and "5.83" in note for note in plan_8981["notes"]), plan_8981["notes"]
    for message_id in (8916, 8948, 9007):
        raised = [record for record in composed.by_message[message_id] if record["action"] == "take_plan_change"]
        assert len(raised) == 1 and "candidates_not_picked" in raised[0]["markers"], (message_id, "both greens are live in the ledger: a never-pick stands (re-read)")


def test_the_acceptance_report_s_tables_are_rendered_from_this_run(composed: Composed) -> None:
    """``docs/acceptance.md`` is versioned with the build (Phase 8, scope item 2): the region between its two
    markers is what ``tests/acceptance_report.py`` renders from the composed run — every count and every
    message list of the report's tables — so a change in the run or in the corpus fails here until the
    report is rendered again."""
    text = (ROOT / "docs" / "acceptance.md").read_text(encoding="utf-8")
    assert text.count(BEGIN) == 1 and text.count(END) == 1
    committed = text.split(BEGIN)[1].split(END)[0]
    rendered = render([project(result) for result in composed.results], known=KNOWN)
    assert committed.strip("\n") == rendered.strip("\n")


def test_the_acceptance_report_s_summary_is_this_run_s_summary(composed: Composed) -> None:
    """The summary ``docs/acceptance.md`` quotes from the measured run is the summary of the composed run —
    every tally — the measured seconds and the chart timing aside: those alone depend on the machine."""
    text = (ROOT / "docs" / "acceptance.md").read_text(encoding="utf-8")
    marker = "<!-- acceptance:summary -->\n```json\n"
    assert text.count(marker) == 1
    reported: dict[str, Any] = json.loads(text.split(marker)[1].split("```")[0])
    state = composed.pipeline.state
    assert state is not None
    summary: dict[str, Any] = summarize([project(result) for result in composed.results], state, charts=composed.pipeline.charts, seconds=0.0)
    for block in (reported, summary):
        block.pop("seconds")
        charts: dict[str, Any] = block["charts"]
        assert charts is not None
        charts.pop("seconds")
        charts.pop("per_image_seconds")
    assert reported == summary
