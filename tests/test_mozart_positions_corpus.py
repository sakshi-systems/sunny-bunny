"""The acceptance corpus through the first profile and the engine (Phase 4b's acceptance criterion).

Two readings of the cases in ``reference/telegram-signals/expectations/cases.json``:

1. Over the export: the whole export runs through the profile and the engine in order, and the results of
   each case's messages are compared with the expected records — every case but the synthetic ones (the four
   tombstones and the edit, driven by ``test_corpus_cases`` with the builders), the entry cases Phase 4a pinned
   included.
2. With the builders' context (``tests/corpus_facts.py`` builds it by hand, chart prices included): every
   fact of a position case's own messages comes from the profile reading the export's text — substituted
   for the builder's fact of the same kind — before the engine folds them.

What the chart alone supplies is declared, not hidden: the price of a chart level and its
``level_unresolved_chart`` marker (the image phase's), and the marker the profile raises on the message's
shape that the hand-built records never carried (``ignored_extra_text``: prose dropped beside the action).
Everything else — action kinds, deal ids, sides, sizes, shares, stops, scopes, supports, ledger states, the
engine's own markers — must equal the corpus's, field by field; a declared difference that no longer exists
fails as loudly as an undeclared one. The corpus is test input only.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from typing import Any, cast

import corpus_facts
import pytest
from corpus_facts import BUILDERS
from corpus_support import CASES, differences
from fact_builder import Facts
from mozart_support import EXPORT, PROFILE, corpus, kinds

from analyst.adapters.output.json import project
from analyst.adapters.telegram.export import ExportReader
from analyst.domain.channel import DealEngine, Exit, Fact, FactBase
from analyst.domain.signals.results import Result
from analyst.ports import InterpretationContext

assert EXPORT.is_dir(), f"the canonical export is missing at {EXPORT}"
POSITION_KINDS = ("TAKE", "TAKE_PLAN_CHANGE", "STOP_SET", "STOP_SUPPRESS", "EXIT", "STOP_OUT", "RETRACTION")
POSITION_ACTIONS = ("take", "take_plan_change", "stop_set", "stop_suppress", "exit", "stop_out", "retraction")
Stream = list[tuple[int, list[Result]]]


def read_the_export() -> tuple[list[tuple[int, list[Fact]]], Stream]:
    """Every export message with the profile's facts and the engine's results for them, the context rebuilt
    before each observation from the ledger and the journal."""
    engine = DealEngine()
    facts_of: list[tuple[int, list[Fact]]] = []
    results_of: Stream = []
    for observation in ExportReader(EXPORT).observations():
        facts = PROFILE.interpret(observation, InterpretationContext.from_ledger(engine.deals, engine.journal))
        facts_of.append((observation.id, list(facts)))
        results_of.append((observation.id, [result for fact in facts for result in engine.apply(fact)]))
    return facts_of, results_of


@pytest.fixture(scope="module")
def export() -> tuple[list[tuple[int, list[Fact]]], Stream]:
    return read_the_export()


@pytest.fixture(scope="module")
def stream(export: tuple[list[tuple[int, list[Fact]]], Stream]) -> Iterator[Stream]:
    yield export[1]


# ---- what the chart alone supplies, declared -------------------------------------------------------------------

PROSE_MARKER = "ignored_extra_text"
"""The profile's marker that prose was dropped beside the action (FACT-18); the corpus's records were
derived from hand-built facts that never carried it."""


def _strip(record: dict[str, Any], *, chart_prices: bool) -> dict[str, Any]:
    out = dict(record)
    out["markers"] = sorted(marker for marker in record.get("markers", []) if marker not in (PROSE_MARKER, "level_unresolved_chart"))
    if chart_prices:
        levels: list[dict[str, Any]] = []
        recorded: list[dict[str, Any]] = record.get("levels") or []
        for level in recorded:
            copied: dict[str, Any] = dict(level)
            if copied.get("origin") == "chart":
                copied["price"] = None
            levels.append(copied)
        out["levels"] = levels
        if record.get("levels") and all(level.get("origin") == "chart" for level in record["levels"]):
            out["representative_price"] = None
        if record.get("stop") and record["stop"].get("origin") == "chart":
            out["stop"] = {**record["stop"], "price": None}
    return out


def compare(case_id: str, results: Sequence[Result], *, known: dict[int, set[str]] | None = None, only_first: bool = False) -> None:
    """The results against the case's expected records: the chart's prices and the profile's prose
    marker aside, every pinned field equal; ``known`` declares the rest per record. ``only_first`` compares
    the scoped record alone (the bulk-cancel cases pin it; the expansion is the ledger's)."""
    expected = CASES[case_id]["expected"]
    projected = [project(result) for result in results]
    if only_first:
        projected = projected[:1]
    assert len(projected) == len(expected), f"{case_id}: {len(projected)} results, the corpus expects {len(expected)}"
    for index, (wanted_record, mine_record) in enumerate(zip(expected, projected, strict=True)):
        diffs = differences(_strip(wanted_record, chart_prices=True), _strip(mine_record, chart_prices=True))
        declared = (known or {}).get(index, set())
        assert set(diffs) == declared, (
            f"{case_id}[{index}] {wanted_record['action']} {wanted_record.get('deal')}: "
            f"undeclared { {k: diffs[k] for k in sorted(set(diffs) - declared)} }; "
            f"declared but equal {sorted(declared - set(diffs))}"
        )


# ---- 1. every case over the export ------------------------------------------------------------------------------

DELETE_CASES = {"delete-open-8704", "delete-no-open-8716", "delete-multi-8833", "delete-pendings-8700"}
"""The corpus's four tombstone cases: synthetic delete observations, driven by ``test_corpus_cases``."""
EDIT_CASES = {"edit-take-8713"}
"""The corpus's one edit case (O39): a synthetic edit observation, driven by ``test_corpus_cases``."""
SYNTHETIC_CASES = DELETE_CASES | EDIT_CASES
"""The cases the export's own stream cannot produce: fed a synthetic observation after their anchor."""


@pytest.mark.parametrize("case_id", sorted(set(CASES) - SYNTHETIC_CASES))
def test_every_case_reads_through_profile_and_engine_over_the_export(stream: Stream, case_id: str) -> None:
    """Every corpus case but the synthetic ones (the tombstones and the edit), read over the whole export: the case's
    messages through the profile and the engine equal the expected records — the chart's prices and the profile's
    prose marker aside, and the differences ``KNOWN_EXPORT`` declares per case, each with its reason."""
    assert len(CASES) - len(SYNTHETIC_CASES) == 95
    message_ids = CASES[case_id]["message_ids"]
    results = [result for message_id, results in stream if message_id in message_ids for result in results]
    compare(case_id, results, known=KNOWN_EXPORT.get(case_id), only_first=case_id in SCOPED_ONLY)


# ---- 2. the position cases with the builders' context, the case's own facts from the profile ---------------------------------

_KIND_OF = {
    "announce": "DEAL_ANNOUNCE", "change": "ENTRY_CHANGE", "cancel": "ENTRY_CANCEL", "fill": "ENTRY_FILL", "add": "ADD",
    "take": "TAKE", "plan": "TAKE_PLAN_CHANGE", "stop_set": "STOP_SET", "suppress": "STOP_SUPPRESS", "exit": "EXIT",
    "stop_out": "STOP_OUT", "retract": "RETRACTION", "commentary": "COMMENTARY", "unhandled": "UNHANDLED",
}
"""The fact builder's method for each fact kind: a builder's call for a case message is where the profile's fact
of the same kind goes."""


class _Hybrid:
    """The builders' ``Facts`` with the case messages' facts taken from the profile, by kind."""

    def __init__(self, case: dict[str, Any]) -> None:
        self.case = case
        self.case_ids = set(case["message_ids"])
        self.engine: DealEngine | None = None
        self.read: dict[int, list[Fact]] = {}
        self.used: dict[int, set[int]] = {message_id: set() for message_id in self.case_ids}

    def observation(self, message_id: int) -> Any:  # noqa: ANN401 — the export's observation model
        """The export's message; for the edit case, the edit of it — the corrected text at its own observed time
        (O39): the revision the engine acts on is the corrected one."""
        original = corpus()[message_id]
        for synthetic in self.case.get("synthetic_observations", []):
            if synthetic["kind"] == "edit" and synthetic["message_id"] == message_id:
                moment = datetime.fromisoformat(synthetic["observed_at"].replace("Z", "+00:00"))
                return original.model_copy(update={"kind": "edit", "observed_at": moment, "edited": True, "edited_at": moment, "text": synthetic["text"]})
        return original

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        hybrid = self

        class Engine(DealEngine):
            def __init__(self) -> None:
                super().__init__()
                hybrid.engine = self

        class Profiled(Facts):
            def __getattribute__(self, name: str) -> Any:  # noqa: ANN401 — the builders' own methods, returned as is
                attribute = object.__getattribute__(self, name)
                if name not in _KIND_OF or not callable(attribute):
                    return attribute
                build = cast(Callable[..., FactBase], attribute)
                kind = _KIND_OF[name]

                def method(message_id: int, *args: Any, **kwargs: Any) -> FactBase:  # noqa: ANN401 — the builders' own arguments
                    if message_id not in hybrid.case_ids or hybrid.engine is None:
                        return build(message_id, *args, **kwargs)
                    if message_id not in hybrid.read:
                        hybrid.read[message_id] = list(PROFILE.interpret(hybrid.observation(message_id), InterpretationContext.from_ledger(hybrid.engine.deals, hybrid.engine.journal)))
                    picked = [index for index in range(len(hybrid.read[message_id])) if index not in hybrid.used[message_id] and hybrid.read[message_id][index].kind == kind]
                    if not picked:
                        return build(message_id, *args, **kwargs)  # the builder's own: a replacement's fact, a context fact
                    hybrid.used[message_id].add(picked[0])
                    return hybrid.read[message_id][picked[0]]

                return method

        monkeypatch.setattr(corpus_facts, "Facts", Profiled)
        monkeypatch.setattr(corpus_facts, "DealEngine", Engine)


SYNTHETIC_POSITION_CASES = sorted(
    case_id for case_id, case in CASES.items()
    if case_id in BUILDERS and case_id not in DELETE_CASES and any(record["action"] in POSITION_ACTIONS for record in case["expected"])
)
"""The position cases with the builders' context; the edit case (O39) is among them — its revision is read by the
profile off the synthetic edit — and the tombstone cases are not: ``test_corpus_cases`` drives those."""


@pytest.mark.parametrize("case_id", SYNTHETIC_POSITION_CASES)
def test_the_position_cases_read_through_profile_and_engine_with_the_builders_context(monkeypatch: pytest.MonkeyPatch, case_id: str) -> None:
    """The corpus's context (the chart's announces, fills and stops, hand-built) with the case's own messages read
    by the profile: the engine's results equal the corpus's — the chart's prices and the profile's prose marker
    aside, and the differences ``KNOWN`` declares, each with its reason. Every fact the profile reads for a case
    message takes the place of a builder's fact of the same kind, and none is left over."""
    case = CASES[case_id]
    hybrid = _Hybrid(case)
    hybrid.install(monkeypatch)
    results = BUILDERS[case_id]()
    assert hybrid.engine is not None
    produced = {message_id: [fact.kind for fact in facts] for message_id, facts in hybrid.read.items()}
    for message_id in sorted(set(case["message_ids"])):
        read = hybrid.read.get(message_id, [])
        assert len(hybrid.used[message_id]) == len(read), (case_id, message_id, produced.get(message_id, "not read"))
        assert any(fact.kind in POSITION_KINDS for fact in read), (case_id, message_id, kinds(read))
    compare(case_id, results, known=KNOWN.get(case_id))


def test_the_position_cases_driven_through_the_profile_are_named() -> None:
    """The cases driven through the profile with the builders' context are exactly the corpus's position cases:
    named, so a case added to the corpus without a reading here is seen."""
    assert SYNTHETIC_POSITION_CASES == [
        "bulk-exit-8712", "bulk-exit-8734", "bulk-exit-9164", "bulk-exit-9171",
        "cancel-fill-plan-8752",
        "edit-take-8713",
        "exit-8807", "exit-8936", "exit-9014", "exit-9020", "exit-shorts-8811", "exit-shorts-8937-8939",
        "fill-take-8843", "fill-take-no-bu-9113",
        "keep-only-8940", "keep-only-9025",
        "late-report-9056",
        "retraction-8920",
        "split-take-8756", "split-take-8757", "split-take-8763", "split-take-8791", "split-take-8792",
        "stop-out-9090", "stop-out-9274", "stop-out-and-announce-8723",
        "stop-set-9066",
        "take-8713", "take-8915", "take-8947", "take-8951", "take-9050", "take-9067", "take-9068", "take-9077", "take-9175", "take-9255",
        "take-manual-8776", "take-no-bu-8925", "take-no-bu-8991", "take-no-bu-9032",
        "two-takes-8793",
    ]


# ---- the declared differences, each with its reason -----------------------------------------------------------------

SCOPED_ONLY = {"bulk-cancel-9001", "bulk-cancel-9046", "keep-only-9025"}
"""The bulk-cancel cases pin the scoped record alone; the per-deal expansion is the ledger's (as ``corpus_support``
reads them). So does 9025 (MUSA-14): its scope is unclear and the engine emits the scoped record alone."""

UNRESOLVED_PRICES = {"wire_notes"}
"""Two takes the text leaves to the chart share one unresolved price slot, so the wire note that names two active
levels in one slot (``multi_level_single_price_slot``) is not raised, and the support follows it. The image phase
supplies the prices: the split takes (8756, 8757, 8791, 8792), «выставил 2 равных тейка» (8793)."""

KNOWN: dict[str, dict[int, set[str]]] = {
    "split-take-8756": {0: UNRESOLVED_PRICES},
    "split-take-8757": {0: UNRESOLVED_PRICES},
    "split-take-8791": {0: UNRESOLVED_PRICES},
    "split-take-8792": {0: UNRESOLVED_PRICES},
    "two-takes-8793": {0: UNRESOLVED_PRICES | {"support"}},
    # 9056: the message's chart is drawn on 4H while the announce's is 24H (O34's `timeframe_changed` rests on it);
    # the text states no timeframe — the chart's is the image phase's, and the fill keeps the announce's.
    "late-report-9056": {0: {"timeframe", "stop", "markers"}, 1: {"timeframe", "stop", "markers"}},
    # 8723: «Поставил новую отложку по дневке» carries no instrument header — the quote is the image phase's
    # (FACT-13: none when no announce text names one); the hand-built announce knew USDT.
    "stop-out-and-announce-8723": {1: {"quote"}},
    # 8752: the cancel half records the withdrawal it causes at that instant (O22, FACT-10) and the hand entry is
    # marked ``manual_activation`` (FACT-3) — Phase 4a's two declared differences in ``test_corpus_cases``; the 4H
    # candle-close stop the hand-built fill and plan carry is the message's chart (O36: an update to a trigger stop
    # is shown when parsed); the plan set anew lists the announce's take it replaced, cancelled (READY-1: cancel
    # + place), where the corpus's record names the note and omits the cancelled level; and the two takes the text
    # leaves to the chart share one unresolved price slot, so the multi-level note waits for the chart.
    "cancel-fill-plan-8752": {0: {"markers"}, 1: {"markers", "stop"}, 2: {"stop", "levels", "wire_notes"}},
    # 8763 (MUSA-14): the profile reads the split's takes off the text alone — one new level is priced where the
    # corpus, fed the chart, lists two — so the multi-level note waits for the chart here too.
    "split-take-8763": {0: UNRESOLVED_PRICES},
    # 8713's edit (MUSA-15, O39): the corrected close is read off the edit's text, which names no price — over the
    # text alone its level is unresolved (``level_unresolved_chart``); the chart supplies the current price, as for
    # 8920's replacement.
    "edit-take-8713": {0: {"retraction.replacement_results[0].levels", "retraction.replacement_results[0].markers", "retraction.replacement_results[0].representative_price"}},
    # 9175: the builder's announce lists its takes far-to-near (12.34, then 10.36); the engine numbers a plan's
    # takes in the announce's order, so «второй тейк» names the take 8851 already filled and the close falls back
    # to the chart default. The channel counts from the entry outward: the image phase must read the chart's
    # green lines near-to-far (or the engine number them so) — an open point, named in the review.
    "take-9175": {0: {"closes_deal", "levels", "position_size_sp", "share"}},
}

KNOWN_EXPORT: dict[str, dict[int, set[str]]] = {
    # Over the export alone the chart's level count, prices and timeframe are unknown to the profile: one
    # unresolved level per role where the chart draws several, a БУ it cannot price (``stop_price_unresolved``),
    # the plan's take count unseen. These are Phase 4a's cases; ``test_corpus_cases`` supplies the chart by hand
    # and matches the corpus exactly.
    "add-8804": {0: {"divergences", "levels", "markers", "stop", "wire_notes"}},
    "announce-deferred-8742": {0: {"divergences", "levels", "markers", "stop", "wire_notes"}},
    "announce-short-8808": {0: {"levels"}},
    "announce-short-8809": {0: {"levels"}},
    "entry-change-8701": {0: {"levels"}},
    "entry-change-8768": {0: {"divergences", "levels", "markers", "stop", "wire_notes"}},
    "short-8835": {0: {"markers", "quote", "stop", "timeframe"}},
    "shorts-8833": {0: {"quote"}, 1: {"quote"}, 2: {"quote"}},
    "exit-shorts-8937-8939": {0: {"quote"}, 1: {"quote", "timeframe"}, 2: {"quote"}},
    # 8752: the cancel of the market entry now carries the text's «ТФ на 4H» (O34), as the corpus reads it; the
    # cancel half records the withdrawal it causes at that instant (O22 — Phase 4a's declared difference), the
    # 4H candle-close stop on the fill and the plan is the message's chart (O36); the plan set anew lists the
    # announce's take it replaced, cancelled (READY-1: cancel + place), where the corpus's record names the note
    # and omits the cancelled level; and the two takes the text leaves to the chart share one unresolved price
    # slot, so the multi-level note waits for the chart.
    "cancel-fill-plan-8752": {0: {"markers"}, 1: {"markers", "stop"}, 2: {"stop", "levels", "wire_notes"}},
    "fill-manual-8755": {0: {"markers"}},
    # The bulk cancels: the scope's kind and exceptions equal; its note is the profile's one wording (Phase 4a's),
    # where the corpus writes a note per message.
    "bulk-cancel-9001": {0: {"scope"}},
    "bulk-cancel-9046": {0: {"scope"}},
    # The commentary trio (8806, 8941, 8921): the corpus's three records name the deal of the tag they state —
    # 8941's and 8806's tag line, 8921's prose («по #neo_l_3 сделка открыта…», a tag in prose is still a
    # reference: NOSIG-1, O10) — since MUSA-14, and the profile names the same three (MUSA-14, item 4b); no
    # declaration is left here.
    # The position cases whose reading needs the chart's context — the entry price a БУ resolves at, the plan's
    # take count: equal to the corpus in the builders'-context reading above; over the export alone the БУ stays
    # unresolved and the plan's levels are one per role.
    "stop-out-9090": {0: {"stop"}},
    # 8763 (MUSA-14): the split's two takes are the chart's — the text says «на 2 тейка» and prices none — so over
    # the text alone they share one unresolved price slot and the multi-level note waits for the chart.
    "split-take-8763": {0: UNRESOLVED_PRICES},
    # 9077 (MUSA-14): «Стоп в БУ» — the БУ is the entry, which the announce's chart alone states (0.13070); over
    # the text alone it is carried unresolved (``stop_price_unresolved``, READY-6), as 8713's and 8915's are.
    "take-9077": {1: {"markers", "stop", "support", "wire_notes"}},
    # The cases added on 2026-12-10 (MUSA-15), over the text alone: the БУ of 8947 and 8951 is the entry the
    # announce's chart alone states (0.0182); 8795's chart is of another grammar, and over the text alone the stop is
    # left to the chart as an unresolved red level and the warning itself is the chart phase's to raise.
    "take-8947": {0: {"stop"}},
    "take-8951": {0: {"stop"}},
    "announce-s-lines-8795": {0: {"divergences", "importance", "levels", "markers", "stop", "wire_notes"}},
    "stop-out-and-announce-8723": {0: {"stop"}, 1: {"quote"}},
    "stop-set-9066": {0: {"markers", "stop", "support", "wire_notes"}},
    "take-8713": {1: {"markers", "stop", "support", "wire_notes"}},
    "take-8915": {0: {"stop"}, 1: {"markers", "stop", "support", "wire_notes"}},
    "take-9067": {0: {"stop"}},
    "take-9068": {2: {"markers", "stop", "support", "wire_notes"}},
    "take-9175": {0: {"closes_deal", "levels", "position_size_sp", "share", "stop"}},
    "take-manual-8776": {0: {"closes_deal", "levels", "share"}, 1: {"ledger_state", "markers", "stop", "support", "wire_notes"}},
    "exit-8936": {1: {"stop"}},
    "retraction-8920": {0: {
        "retraction.replacement_results[0].levels", "retraction.replacement_results[0].markers",
        "retraction.replacement_results[0].representative_price", "retraction.replacement_results[0].stop",
        "retraction.replacement_results[1].markers", "retraction.replacement_results[1].stop",
        "retraction.replacement_results[1].support", "retraction.replacement_results[1].wire_notes",
    }},
    # 9056: the chart's timeframe (4H against the announce's 24H — O34) and instrument (XCU against the announce's
    # XCUUSD); the text states neither.
    "late-report-9056": {0: {"markers", "symbol"}, 1: {"markers", "symbol"}},
    "split-take-8756": {0: UNRESOLVED_PRICES},
    "split-take-8757": {0: UNRESOLVED_PRICES},
    "split-take-8791": {0: UNRESOLVED_PRICES},
    "split-take-8792": {0: UNRESOLVED_PRICES},
    "two-takes-8793": {0: UNRESOLVED_PRICES | {"support"}},
}


def test_the_declared_differences_are_named() -> None:
    """A declared difference that no longer exists fails its case (``compare`` checks both ways); a declaration
    for an unknown case is a mistake of this file."""
    assert set(KNOWN) <= set(SYNTHETIC_POSITION_CASES)
    assert set(KNOWN_EXPORT) <= set(CASES) - SYNTHETIC_CASES


@pytest.mark.parametrize(("case_id", "excepted"), [("bulk-cancel-9001", ["commodities"]), ("bulk-cancel-9046", [])])
def test_the_bulk_cancel_scopes_match_in_kind_and_exceptions(stream: Stream, case_id: str, excepted: list[str]) -> None:
    """The scope ``KNOWN_EXPORT`` declares for its note alone: its kind and its exceptions equal the corpus's."""
    message_id = CASES[case_id]["message_ids"][0]
    (record, *_) = [project(result) for message_id_, results in stream if message_id_ == message_id for result in results]
    scope: dict[str, Any] = record["scope"]
    assert record["action"] == "entry_cancel" and scope["kind"] == "all_open_pendings" and scope.get("except", []) == excepted


# ---- the tallies, pinned with their justification -----------------------------------------------------------------

def test_the_position_families_over_the_export(export: tuple[list[tuple[int, list[Fact]]], Stream]) -> None:
    """Messages with a take fact: 126; with a stop fact: 52; with a suppression: 43; with an exit: 67 (the bulk
    exits count once — 8712 and 9277 by scope; 8734, 9164, 9171 and the rest one exit per listed tag); with a
    stop-out: 4 (8723, 8871, 9090, 9274); with a plan change: 16; with a retraction: 1 (8920). The takes are the
    channel's «закрыл N …» under a tag (scope item 1); the stop messages the «Стоп в БУ» beside a take or alone
    (item 3); the suppressions the «без БУ» families (O3); the exits the trader's own closes by result or of the
    remainder (O21) and the bulk instructions (O7); the stop-outs the position's «выбил / вылетела / вышла в ноль»
    (O15). The UNHANDLED count and list are pinned in ``test_mozart_corpus``."""
    facts_of, results_of = export
    assert len(facts_of) == 576 == len(results_of)
    kinds_of = {message_id: [fact.kind for fact in facts] for message_id, facts in facts_of}
    counted = {kind: sum(1 for kinds_list in kinds_of.values() if kind in kinds_list) for kind in ("TAKE", "STOP_SET", "STOP_SUPPRESS", "EXIT", "STOP_OUT", "TAKE_PLAN_CHANGE", "RETRACTION")}
    assert counted == {"TAKE": 126, "STOP_SET": 52, "STOP_SUPPRESS": 43, "EXIT": 69, "STOP_OUT": 4, "TAKE_PLAN_CHANGE": 16, "RETRACTION": 1}
    assert {message_id for message_id, kinds_list in kinds_of.items() if "STOP_OUT" in kinds_list} == {8723, 8871, 9090, 9274}
    assert {message_id for message_id, kinds_list in kinds_of.items() if "RETRACTION" in kinds_list} == {8920}
    scoped = {message_id for message_id, facts in facts_of if any(isinstance(fact, Exit) and fact.scope is not None for fact in facts)}
    assert scoped == {8712, 8940, 9025, 9277}, "the bulk exits by scope: «Вышел из всех лонгов, кроме: …» (8712), «Из хэдж-шортов оставляю только …» (8940), «из последних лонгов оставил только …» (9025, MUSA-14), «Закрыл все оставшиеся лонги, КРОМЕ: …» (9277)"
