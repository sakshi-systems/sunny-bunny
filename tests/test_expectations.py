"""The acceptance corpus of the first channel: load it, type it, and tie it to the export and the contract.

The corpus (``reference/telegram-signals/expectations/``) is test input, never an engine dependency.
These checks fail on an unknown message id, an unknown action class, an unknown rule or ruling, and on
a ``cases.json`` that drifts from ``schema.json`` or from the contract document.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Literal, Self, get_args

import pytest
from jsonschema import Draft202012Validator
from pydantic import BaseModel, Field, ValidationError, model_validator

ROOT = Path(__file__).resolve().parents[1]
EXPECTATIONS = ROOT / "reference/telegram-signals/expectations"
EXPORT = ROOT / "reference/telegram-signals/ChatExport_2026-11-02_sample"
CONTRACT = ROOT / "docs/workloads/telegram-signals-contract.md"

# The contract's vocabulary, stated independently of schema.json so that the two cannot drift apart.
SIGNAL_ACTIONS = (
    "entry_market", "entry_deferred", "entry_change", "entry_cancel", "entry_filled",
    "add", "take", "take_plan_change", "stop_set", "stop_suppress", "exit", "stop_out",
)
NO_SIGNAL_ACTIONS = ("commentary", "unhandled", "voice_not_signal", "duplicate_announcement")
ACTION = Literal[
    "entry_market", "entry_deferred", "entry_change", "entry_cancel", "entry_filled",
    "add", "take", "take_plan_change", "stop_set", "stop_suppress", "exit", "stop_out",
    "commentary", "unhandled", "voice_not_signal", "duplicate_announcement", "retraction",
]
MARKER = Literal[
    "context_before_window", "never_announced_deal", "ledger_no_open_position",
    "ledger_redundant_close", "late_report", "auto_bu_suppressed", "no_stop_in_channel",
    "share_above_free_remaining", "tag_of_closed_deal", "withdrawn", "reactivated",
    "timeframe_changed", "stop_price_unresolved", "level_unresolved_chart",
    "timeframe_unresolved", "candidates_not_picked", "level_count_never_pick",
    "chart_doubt", "message_not_processed", "ignored_extra_text", "size_note",
    "reconciliation_note", "reference_price_approximate", "bulk_targets_outside_ledger",
    "manual_activation", "reading_contested", "panel_mapping_unsettled", "time_interpolated",
    "edit_time_unknown", "photo_file_missing",
]
WIRE_NOTE = Literal[
    "level_change_cancel_place", "cancel_not_carryable", "candle_close_stop_not_carryable",
    "auto_bu_suppression_not_carryable", "stop_required_by_wire_input",
    "multi_level_single_price_slot", "source_relative_size_override_not_carryable",
    "execution_type_unsettled", "share_above_free_remaining", "stop_price_unresolved",
]
DIVERGENCE = Literal["broker_requires_stop", "auto_bu_will_be_applied_by_broker"]
LEDGER_STATE = Literal["open", "announced", "withdrawn", "closed", "unknown"]
UNCERTAINTY = Literal[
    "level_unresolved_chart", "timeframe_unresolved", "candidates_not_picked",
    "level_count_never_pick", "chart_doubt", "reading_contested",
    "panel_mapping_unsettled", "entry_kind_not_stated",
]
RULE_PREFIX = r"(?:OBS|FACT|LEDGER|RES|READY|NOSIG|UNC)"
RULINGS = tuple(f"O{n}" for n in range(1, 29)) + ("O13a", "N1", "N2", "N3")


class Level(BaseModel):
    role: Literal["entry", "zone", "take", "stop"]
    price: float | None
    share: float | None
    origin: Literal["text", "chart"]
    color: Literal["purple", "green", "red", "blue", "yellow"] | None = None
    status: Literal["active", "cancelled"] | None = None
    note: str | None = None


class Share(BaseModel):
    basis: Literal["original", "remainder"]
    of_original: float | None
    of_free_remaining: float | None


class Stop(BaseModel):
    kind: Literal["fixed", "candle_close"] | None
    basis: Literal["breakeven", "price"] | None
    price: float | None
    timeframe: str | None
    origin: Literal["text", "chart"]


class Scope(BaseModel):
    model_config = {"populate_by_name": True}

    kind: Literal["all_open_pendings", "all_open_longs", "listed_tags"]
    except_: list[str] | None = Field(default=None, alias="except")
    tags: list[str] | None = None
    note: str | None = None


class Divergence(BaseModel):
    marker: DIVERGENCE
    prediction: str


class ExpectedResult(BaseModel):
    action: ACTION
    message_id: int
    deal: str | None
    quote: str | None = None
    extends_deal: str | None = None
    side: Literal["long", "short"] | None = None
    symbol: str | None = None
    timeframe: str | None = None
    size_sp: float | None = None
    position_size_sp: float | None = None
    flags: list[Literal["hedge", "risk"]] = []
    commodity: bool = False
    take_deferred: bool = False
    levels: list[Level]
    representative_price: float | None = None
    execution: Literal["market", "limit", "unsettled"] | None = None
    share: Share | None = None
    closes_deal: bool = False
    stop: Stop | None = None
    scope: Scope | None = None
    retraction: Retraction | None = None
    support: Literal["supported", "informational", "unsupported"] | None = None
    wire_notes: list[WIRE_NOTE]
    markers: list[MARKER]
    divergences: list[Divergence]
    ledger_state: LEDGER_STATE | None = None
    notes: list[str] | None = None

    @model_validator(mode="after")
    def signal_results_are_complete(self) -> Self:
        if self.action in SIGNAL_ACTIONS:
            missing = {"share", "closes_deal", "support", "stop", "ledger_state", "side", "execution"}
            missing -= self.model_fields_set
            if missing:
                raise ValueError(f"{self.action} result of message {self.message_id} lacks {sorted(missing)}")
        if self.action == "retraction":
            missing = {"retraction", "support", "ledger_state"} - self.model_fields_set
            if missing:
                raise ValueError(f"retraction result of message {self.message_id} lacks {sorted(missing)}")
        if self.support == "unsupported" and not self.wire_notes:
            raise ValueError(f"unsupported result of message {self.message_id} names no wire note")
        if self.support == "supported" and self.wire_notes:
            raise ValueError(f"supported result of message {self.message_id} carries wire notes")
        if self.closes_deal and self.share and self.share.of_free_remaining not in {None, 1.0}:
            raise ValueError(f"result of message {self.message_id} closes the deal on a partial free share")
        if "ledger_redundant_close" in self.markers and self.share and self.share.of_free_remaining is not None:
            raise ValueError(f"redundant close of message {self.message_id} claims free volume")
        if "no_stop_in_channel" in self.markers and self.stop is not None:
            raise ValueError(f"result of message {self.message_id} has no stop in the channel but carries one")
        if "auto_bu_suppressed" in self.markers and not any(
            d.marker == "auto_bu_will_be_applied_by_broker" for d in self.divergences
        ):
            raise ValueError(f"suppressed BU of message {self.message_id} predicts no divergence")
        prices = {level.price for level in self.levels}
        if self.representative_price is not None and prices and self.representative_price not in prices:
            raise ValueError(f"representative price of message {self.message_id} is not one of its levels")
        return self


class Retraction(BaseModel):
    withdraws_message_id: int
    withdraws_deal: str
    replacement_results: list[ExpectedResult]


ExpectedResult.model_rebuild()


class Uncertainty(BaseModel):
    kind: UNCERTAINTY
    detail: str


class ChartEvidence(BaseModel):
    message_id: int
    photo_id: int
    lines: str
    hand_verified: bool


class Case(BaseModel):
    id: str
    message_ids: list[int]
    deals: list[str]
    scenario: str
    expected: list[ExpectedResult]
    uncertainty: list[Uncertainty] = []
    chart_evidence: list[ChartEvidence] = []
    rulings: list[str]
    rules: list[str]
    notes: list[str] | None = None
    status: Literal["proposed"]


class Corpus(BaseModel):
    version: Literal[1]
    export: str
    cases: list[Case]

    def results(self) -> Iterator[ExpectedResult]:
        for case in self.cases:
            yield from self.walk(case.expected)

    @classmethod
    def walk(cls, results: list[ExpectedResult]) -> Iterator[ExpectedResult]:
        for result in results:
            yield result
            if result.retraction is not None:
                yield from cls.walk(result.retraction.replacement_results)


def export_message_ids() -> set[int]:
    ids: set[int] = set()
    for name in ("messages8.html", "messages9.html"):
        html = (EXPORT / name).read_text(encoding="utf-8")
        ids.update(int(m) for m in re.findall(r'class="message default[^"]*" id="message(\d+)"', html))
    return ids


def export_photo_ids() -> set[int]:
    ids: set[int] = set()
    for name in ("messages8.html", "messages9.html"):
        html = (EXPORT / name).read_text(encoding="utf-8")
        ids.update(int(m) for m in re.findall(r'href="photos/photo_(\d+)@', html))
    return ids


def schema_errors(schema: dict[str, Any], instance: Any) -> list[Any]:
    """Validate with the reference validator; the library's types are partial, hence the Any."""
    validator: Any = Draft202012Validator(schema)
    return list(validator.iter_errors(instance))


def contract_rules() -> set[str]:
    text = CONTRACT.read_text(encoding="utf-8")
    return set(re.findall(rf"^- \*\*({RULE_PREFIX}-\d+)\*\*", text, flags=re.MULTILINE))


def contract_rulings_index() -> set[str]:
    text = CONTRACT.read_text(encoding="utf-8")
    return set(re.findall(r"^\| (O\d+a?|N\d+|PIN-\d+) \|", text, flags=re.MULTILINE))


def unknown_message_ids(corpus: Corpus, message_ids: set[int], photo_ids: set[int]) -> set[str]:
    unknown: set[str] = set()
    for case in corpus.cases:
        cited = set(case.message_ids) | {evidence.message_id for evidence in case.chart_evidence}
        cited |= {result.message_id for result in Corpus.walk(case.expected)}
        unknown |= {f"case {case.id}: message {m}" for m in cited if m not in message_ids}
        unknown |= {f"case {case.id}: photo {e.photo_id}" for e in case.chart_evidence if e.photo_id not in photo_ids}
    return unknown


@pytest.fixture(scope="module")
def corpus_document() -> dict[str, Any]:
    return json.loads((EXPECTATIONS / "cases.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    return json.loads((EXPECTATIONS / "schema.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def corpus() -> Corpus:
    return Corpus.model_validate_json((EXPECTATIONS / "cases.json").read_text(encoding="utf-8"))


def test_cases_validate_against_the_json_schema(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    Draft202012Validator.check_schema(schema)
    errors = sorted(schema_errors(schema, corpus_document), key=lambda e: list(e.absolute_path))
    assert not errors, "\n".join(f"{list(e.absolute_path)}: {e.message}" for e in errors[:10])


def test_the_typed_corpus_matches_the_document(corpus: Corpus, corpus_document: dict[str, Any]) -> None:
    assert len(corpus.cases) == len(corpus_document["cases"])
    assert sum(1 for _ in corpus.results()) == sum(
        1 for case in corpus_document["cases"] for _ in case["expected"]
    ) + sum(
        1
        for case in corpus_document["cases"]
        for result in case["expected"]
        if "retraction" in result
        for _ in result["retraction"]["replacement_results"]
    )


def test_every_action_is_a_contract_action_class(schema: dict[str, Any]) -> None:
    definitions = schema["$defs"]
    assert tuple(definitions["action"]["enum"]) == SIGNAL_ACTIONS + NO_SIGNAL_ACTIONS + ("retraction",)
    assert tuple(definitions["marker"]["enum"]) == get_args(MARKER)
    assert tuple(definitions["wireNote"]["enum"]) == get_args(WIRE_NOTE)
    assert tuple(definitions["divergenceMarker"]["enum"]) == get_args(DIVERGENCE)
    assert tuple(definitions["ledgerState"]["enum"]) == get_args(LEDGER_STATE)
    assert tuple(definitions["uncertaintyKind"]["enum"]) == get_args(UNCERTAINTY)
    contract = CONTRACT.read_text(encoding="utf-8")
    for action in SIGNAL_ACTIONS + NO_SIGNAL_ACTIONS + ("retraction",):
        assert f"`{action}`" in contract, f"{action} is not governed by the contract"


def test_every_marker_is_a_contract_marker(schema: dict[str, Any]) -> None:
    """§6.3 is the whole vocabulary: its table, the schema enum and ``MARKER`` are one list, in one order.

    The observation-level markers included — a marker the reader raises that is not in the table is
    drift, whichever of the three lists it was added to first.
    """
    contract = CONTRACT.read_text(encoding="utf-8")
    table = contract.split("### 6.3 The marker vocabulary", 1)[1].split("| Wire note |", 1)[0]
    rows = re.findall(r"^\| `([a-z_]+)` \|", table, flags=re.MULTILINE)
    assert tuple(rows) == get_args(MARKER)
    assert tuple(schema["$defs"]["marker"]["enum"]) == get_args(MARKER)


def test_every_cited_message_and_photo_exists_in_the_export(corpus: Corpus) -> None:
    assert unknown_message_ids(corpus, export_message_ids(), export_photo_ids()) == set()


def test_an_unknown_message_id_is_caught(corpus: Corpus) -> None:
    message_ids = export_message_ids()
    broken = corpus.model_copy(deep=True)
    broken.cases[0].message_ids.append(999999)
    broken.cases[0].expected[0].message_id = 999999
    assert unknown_message_ids(broken, message_ids, export_photo_ids()) == {
        "case announce-deferred-8700: message 999999"
    }


def test_an_unknown_action_class_is_caught(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    broken = json.loads(json.dumps(corpus_document))
    broken["cases"][0]["expected"][0]["action"] = "entry_limit"
    with pytest.raises(ValidationError, match="entry_limit"):
        Corpus.model_validate(broken)
    assert any("entry_limit" in error.message for error in schema_errors(schema, broken))


def test_every_rule_and_ruling_reference_is_governed(corpus: Corpus) -> None:
    rules = contract_rules()
    rulings = contract_rulings_index()
    assert rulings == set(RULINGS) | {f"PIN-{n}" for n in (2, 4, 5, 6, 7, 8)}, "the rulings index is incomplete"
    for case in corpus.cases:
        unknown_rules = set(case.rules) - rules
        unknown_rulings = set(case.rulings) - rulings
        assert not unknown_rules, f"case {case.id} cites undefined rules {sorted(unknown_rules)}"
        assert not unknown_rulings, f"case {case.id} cites unindexed rulings {sorted(unknown_rulings)}"


def undocumented_vocabulary(corpus: Corpus, contract: str) -> set[str]:
    """Markers, wire notes, divergences and uncertainty kinds the corpus uses but the contract does not name."""
    used: set[str] = {marker for result in corpus.results() for marker in result.markers}
    used |= {note for result in corpus.results() for note in result.wire_notes}
    used |= {d.marker for result in corpus.results() for d in result.divergences}
    used |= {entry.kind for case in corpus.cases for entry in case.uncertainty}
    return {name for name in used if f"`{name}`" not in contract}


def test_every_marker_is_documented_by_the_contract(corpus: Corpus) -> None:
    undocumented = undocumented_vocabulary(corpus, CONTRACT.read_text(encoding="utf-8"))
    assert not undocumented, f"markers and uncertainty kinds absent from the contract: {sorted(undocumented)}"


def test_an_undocumented_uncertainty_kind_is_caught(corpus: Corpus) -> None:
    # The contract without the backticked name of one uncertainty kind: the guard must name it.
    contract = CONTRACT.read_text(encoding="utf-8").replace("`panel_mapping_unsettled`", "panel_mapping_unsettled")
    assert undocumented_vocabulary(corpus, contract) == {"panel_mapping_unsettled"}


def test_cases_are_ordered_and_consistent(corpus: Corpus) -> None:
    ids = [case.id for case in corpus.cases]
    assert len(ids) == len(set(ids)), "case ids repeat"
    for case in corpus.cases:
        assert case.message_ids == sorted(set(case.message_ids)), f"case {case.id}: message ids out of order"
        cited_deals = {result.deal for result in Corpus.walk(case.expected)} - {None}
        assert cited_deals <= set(case.deals), f"case {case.id}: a result names a deal the case does not list"
        for result in Corpus.walk(case.expected):
            assert result.message_id in case.message_ids, f"case {case.id}: result of an uncited message"
            if result.action in SIGNAL_ACTIONS:
                assert result.ledger_state is not None
                if result.deal is None:
                    assert result.scope is not None, f"case {case.id}: a deal-less signal must carry its scope"
