"""The acceptance corpus of the first channel: load it, type it, and tie it to the export and the contract.

The corpus (``reference/telegram-signals/expectations/``) is test input, never an engine dependency.
These checks fail on an unknown message id (a synthetic tombstone's included), an unknown action class,
an unknown rule or ruling, and on a ``cases.json`` that drifts from ``schema.json`` or from the contract
document. Every expected result carries its provenance — ``read`` off the message, or ``derived`` from
named rulings, rules, the ledger, defaults, contested readings, bulk traces or synthetic observations —
and the cases that pin the delete semantics (O29) are checked for what they close and what they only log.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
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
NO_SIGNAL_ACTIONS = ("commentary", "unhandled", "voice_not_signal", "duplicate_announcement", "message_deleted", "unborn_deal")
ACTION = Literal[
    "entry_market", "entry_deferred", "entry_change", "entry_cancel", "entry_filled",
    "add", "take", "take_plan_change", "stop_set", "stop_suppress", "exit", "stop_out",
    "commentary", "unhandled", "voice_not_signal", "duplicate_announcement", "message_deleted",
    "unborn_deal",
    "retraction",
]
MARKER = Literal[
    "context_before_window", "never_announced_deal", "ledger_no_open_position",
    "ledger_redundant_close", "late_report", "auto_bu_suppressed", "no_stop_in_channel",
    "share_above_free_remaining", "tag_of_closed_deal", "withdrawn", "reactivated",
    "timeframe_changed", "stop_price_unresolved", "level_unresolved_chart",
    "timeframe_unresolved", "candidates_not_picked", "level_count_never_pick", "chart_doubt",
    "chart_gives_no_level", "message_not_processed", "ignored_extra_text", "size_note",
    "reconciliation_note", "reference_price_approximate", "bulk_targets_outside_ledger",
    "manual_activation", "reading_contested", "panel_mapping_unsettled",
    "panel_mapping_by_order", "price_from_text_overrides_chart", "time_interpolated",
    "edit_time_unknown", "photo_file_missing", "source_message_deleted", "forward_origin_hidden",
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
RULINGS = tuple(f"O{n}" for n in range(1, 45)) + ("O46", "O13a", "N1", "N2", "N3", "N4", "N5")
"""Every ruling the contract's §7 index carries. O45 is not used: the board numbered the owner gate's answer O46 (owner-answers.md)."""
RULING_ID = r"(?:O(?:[1-9]|[1-3][0-9]|4[0-4]|46)|O13a|N[1-5]|PIN-[1-8])"
"""The same rulings as a pattern, for a provenance source ``ruling:<id>``: O46 admitted and the unused O45 refused,
as in the corpus schema's two ruling patterns (``test_the_corpus_admits_o46_and_refuses_the_unused_o45``)."""
DELETE_CASES = ("delete-open-8704", "delete-no-open-8716", "delete-multi-8833", "delete-pendings-8700")
EDIT_CASES = ("edit-take-8713",)
# The records re-derived or re-marked under the owner's answers of 2026-12-09, by the ruling each names in its
# provenance (O30–O36): the case id, the ruling, and the indices of its expected records (every one when omitted);
# the README's section of the same name lists what changed case by case.
REDERIVED_UNDER: tuple[tuple[str, str, tuple[int, ...]], ...] = (
    ("take-plan-stop-8702-8703", "O32", ()),
    ("exit-remainder-8741", "O32", ()),
    ("cancel-8706", "O32", ()),
    ("entry-change-8774", "O32", ()),
    ("add-8779", "O32", ()),
    ("exit-8794", "O32", ()),
    ("add-8804", "O32", ()),
    ("exit-8936", "O32", ()),
    ("delete-no-open-8716", "O32", ()),
    ("fill-manual-8755", "O30", (0,)),
    ("take-manual-8776", "O31", (0,)),
    ("take-9068", "O31", (0, 1)),
    ("fill-take-no-bu-9113", "O31", (1,)),
    ("stop-out-9274", "O31", (0,)),
    ("late-report-9056", "O34", (0, 1)),
    ("bulk-cancel-9001", "O33", (0,)),
    ("bulk-cancel-9046", "O33", (0,)),
    ("bulk-exit-8712", "O33", (0,)),
    # Added on 2026-12-10 (MUSA-14): the stop of 8713's take is completed under O31, and the two «Оставил
    # только …» records rest on O33 — a bulk instruction whose targets stay unclear is logged as important.
    ("take-8713", "O31", (0,)),
    ("keep-only-8940", "O33", (0,)),
    ("keep-only-9025", "O33", (0,)),
)
# The records re-derived, re-marked or added under the owner's answers to the closing card of 2026-12-10, by the
# ruling each names in its provenance (O37–O44): the case id, the ruling, and the indices of its expected records
# (every one when omitted); the README's section of the same name lists what changed case by case.
REDERIVED_UNDER_2026_12_10: tuple[tuple[str, str, tuple[int, ...]], ...] = (
    # O37: an unpriced take is a market close at the current price of the message's chart.
    ("take-8713", "O37", (0,)),
    ("take-manual-8776", "O37", (0,)),
    ("take-no-bu-8925", "O37", (0,)),
    ("take-no-bu-8991", "O37", (0,)),
    ("take-no-bu-9032", "O37", (0,)),
    ("take-9067", "O37", (0,)),
    ("take-9068", "O37", (0,)),
    ("fill-take-no-bu-9113", "O37", (1,)),
    ("take-9175", "O37", (0,)),
    ("take-8915", "O37", (0,)),
    ("take-9255", "O37", (0,)),
    ("late-report-9056", "O37", (1,)),
    ("fill-take-8843", "O37", (1,)),
    ("take-9077", "O37", (0,)),
    # O44: a deal that began outside the visible messages is a warning, and ignored — logged as important.
    ("take-plan-stop-8702-8703", "O44", ()),
    ("exit-remainder-8741", "O44", ()),
    ("cancel-8706", "O44", ()),
    ("entry-change-8774", "O44", ()),
    ("add-8779", "O44", ()),
    ("exit-8794", "O44", ()),
    # O40: a delete withdraws the blueprint.
    ("delete-no-open-8716", "O40", (0,)),
    ("delete-pendings-8700", "O40", (0,)),
    # O38: a manual close leaves the plan standing.
    ("take-8947", "O38", (0,)),
    ("take-8951", "O38", (0,)),
    # O39: an edit acts on the corrected text, with a warning.
    ("edit-take-8713", "O39", (0,)),
    # O43: a chart of an unknown grammar is a warning.
    ("announce-s-lines-8795", "O43", (0,)),
)
REDERIVED_2026_12_10 = {case_id for case_id, _, _ in REDERIVED_UNDER_2026_12_10} | {"retraction-8920"}
WARNING_LOG_CASES = ("bulk-exit-8712", "keep-only-8940", "keep-only-9025", "announce-s-lines-8795", "edit-take-8713")
"""The cases beside the unborn ones whose record is logged as important (RES-8): the bulk instructions of O33, the
unknown chart of O43 and the edit's revision of O39."""
UNBORN_CASES = ("take-plan-stop-8702-8703", "exit-remainder-8741", "cancel-8706", "entry-change-8774", "add-8779", "exit-8794")

# The provenance vocabulary: where a derived value comes from (the corpus README defines each kind).
PROVENANCE_SOURCE_KIND = ("ledger_state", "default", "contested_reading", "bulk_trace", "synthetic")
PROVENANCE_SOURCE = re.compile(rf"^(?:ruling:{RULING_ID}|rule:{RULE_PREFIX}-[0-9]+|{'|'.join(PROVENANCE_SOURCE_KIND)})$")


class Provenance(BaseModel):
    """``read``: every value is in the message's own text or chart, so nothing is named.

    ``derived``: at least one value is not, and ``derived_from`` names every source — a ruling, a rule,
    the ledger's record of the deal, a default, a contested reading, a bulk trace or a synthetic
    observation. The two lists cannot drift: a read result names nothing, a derived one names something.
    """

    kind: Literal["read", "derived"]
    derived_from: list[str] = []

    @model_validator(mode="after")
    def sources_match_the_kind(self) -> Self:
        if self.kind == "read" and self.derived_from:
            raise ValueError(f"a read result names derivation sources {self.derived_from}")
        if self.kind == "derived" and not self.derived_from:
            raise ValueError("a derived result names no derivation source")
        for source in self.derived_from:
            if not PROVENANCE_SOURCE.fullmatch(source):
                raise ValueError(f"{source!r} is not a provenance source of the closed vocabulary")
        if len(set(self.derived_from)) != len(self.derived_from):
            raise ValueError(f"derivation sources repeat: {self.derived_from}")
        return self


class SyntheticObservation(BaseModel):
    kind: Literal["delete", "edit"]
    message_id: int
    observed_at: datetime
    text: str | None = None

    @model_validator(mode="after")
    def observed_in_utc(self) -> Self:
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() != timedelta(0):
            raise ValueError(f"the synthetic observation of message {self.message_id} is not observed in UTC")
        if (self.kind == "edit") != (self.text is not None):
            raise ValueError(f"the {self.kind} of message {self.message_id} {'carries no corrected text' if self.kind == 'edit' else 'carries a text'}")
        return self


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
    basis: Literal["breakeven", "guaranteed_profit", "price"] | None
    price: float | None
    timeframe: str | None
    origin: Literal["text", "chart"]


class Scope(BaseModel):
    model_config = {"populate_by_name": True}

    kind: Literal["all_open_pendings", "all_open_longs", "all_open_shorts", "listed_tags", "unclear"]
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
    importance: Literal["important"] | None = None
    plan_change: Literal["set", "split", "equal", "raise", "cancel"] | None = None
    notes: list[str] | None = None
    provenance: Provenance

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
        if self.action == "unborn_deal":
            # NOSIG-8: the record names the tag, the message and the cause, carries no position value, and the
            # ledger holds no state for the tag.
            if self.deal is None or self.ledger_state != "unknown":
                raise ValueError(f"unborn-deal record of message {self.message_id} names no deal or a ledger state")
            if not {"context_before_window", "never_announced_deal"} & set(self.markers):
                raise ValueError(f"unborn-deal record of message {self.message_id} names no cause")
            if self.levels or self.support is not None or self.wire_notes:
                raise ValueError(f"unborn-deal record of message {self.message_id} carries signal fields")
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
    withdraws_deal: str | None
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
    after: str | None = None
    synthetic_observations: list[SyntheticObservation] = []
    provenance: Provenance | None = None
    status: Literal["proposed", "accepted"]

    @model_validator(mode="after")
    def synthetic_observations_are_anchored(self) -> Self:
        if self.synthetic_observations:
            if self.after is None:
                raise ValueError(f"case {self.id} feeds synthetic observations without the case it starts after")
            if self.provenance is None or self.provenance.kind != "derived" or "synthetic" not in self.provenance.derived_from:
                raise ValueError(f"case {self.id} feeds synthetic observations but is not derived from synthetic")
            tombstones = [observation.message_id for observation in self.synthetic_observations]
            if self.message_ids[-len(tombstones):] != tombstones:
                raise ValueError(f"case {self.id}: its message ids do not end with the synthetic tombstones, in order")
        return self


class Corpus(BaseModel):
    version: Literal[1]
    export: str
    cases: list[Case]

    @model_validator(mode="after")
    def every_case_starts_after_an_earlier_case(self) -> Self:
        seen: set[str] = set()
        for case in self.cases:
            if case.after is not None and case.after not in seen:
                raise ValueError(f"case {case.id} starts after {case.after!r}, which is not an earlier case")
            seen.add(case.id)
        return self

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
        cited |= {observation.message_id for observation in case.synthetic_observations}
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


def test_the_corpus_admits_o46_and_refuses_the_unused_o45(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    """MUSA-20, item 5: the corpus admits O46 — the owner's answer to the owner gate of 2026-12-10 — in a case's
    ``rulings`` and in a provenance source ``ruling:O46``. The schema's two ruling patterns and the typed model's
    ``RULING_ID`` admit every ruling the contract's §7 index carries and refuse O45, which the board left unused,
    and a record naming O46 passes both validators of the corpus. No corpus record names it yet: O46 settles no
    expected result of its own."""
    defs = schema["$defs"]
    (cited, named) = (defs["ruling"]["pattern"], next(own["pattern"] for own in defs["provenanceSource"]["anyOf"] if "pattern" in own and own["pattern"].startswith("^ruling:")))
    indexed = contract_rulings_index()
    assert "O46" in indexed and "O45" not in indexed
    for ruling in sorted(indexed):
        assert re.fullmatch(cited, ruling) and re.fullmatch(named, f"ruling:{ruling}") and PROVENANCE_SOURCE.fullmatch(f"ruling:{ruling}"), ruling
    for refused in ("O45", "O0", "O47"):
        assert re.fullmatch(cited, refused) is None and re.fullmatch(named, f"ruling:{refused}") is None and PROVENANCE_SOURCE.fullmatch(f"ruling:{refused}") is None, refused
    citing = json.loads(json.dumps(corpus_document))
    record = citing["cases"][0]["expected"][0]
    record["provenance"] = {"kind": "derived", "derived_from": [*record["provenance"].get("derived_from", []), "ruling:O46"]}
    citing["cases"][0]["rulings"] = [*citing["cases"][0]["rulings"], "O46"]
    assert not schema_errors(schema, citing)
    assert "O46" in Corpus.model_validate(citing).cases[0].rulings
    unused = json.loads(json.dumps(citing))
    unused["cases"][0]["rulings"][-1] = "O45"
    unused["cases"][0]["expected"][0]["provenance"]["derived_from"][-1] = "ruling:O45"
    assert schema_errors(schema, unused) and re.fullmatch(RULING_ID, "O45") is None


def test_every_rule_and_ruling_reference_is_governed(corpus: Corpus) -> None:
    rules = contract_rules()
    rulings = contract_rulings_index()
    assert rulings == set(RULINGS) | {f"PIN-{n}" for n in (2, 4, 5, 6, 7, 8)}, "the rulings index is incomplete"
    for case in corpus.cases:
        unknown_rules = set(case.rules) - rules
        unknown_rulings = set(case.rulings) - rulings
        assert not unknown_rules, f"case {case.id} cites undefined rules {sorted(unknown_rules)}"
        assert not unknown_rulings, f"case {case.id} cites unindexed rulings {sorted(unknown_rulings)}"


def test_every_result_carries_its_provenance(corpus: Corpus) -> None:
    rules = contract_rules()
    rulings = contract_rulings_index()
    for case in corpus.cases:
        for result in Corpus.walk(case.expected):
            provenance = result.provenance
            assert provenance.kind in {"read", "derived"}
            for source in provenance.derived_from:
                if source.startswith("rule:"):
                    assert source[5:] in rules, f"case {case.id} derives from an undefined {source}"
                if source.startswith("ruling:"):
                    assert source[7:] in rulings, f"case {case.id} derives from an unindexed {source}"


def test_a_provenance_that_breaks_the_rule_is_caught(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    # The rule: read names nothing, derived names something, and every source is of the closed vocabulary.
    broken_provenances: tuple[tuple[dict[str, Any], str], ...] = (
        ({"kind": "read", "derived_from": ["default"]}, "read"),
        ({"kind": "derived", "derived_from": []}, "derived"),
        ({"kind": "derived", "derived_from": ["guess"]}, "guess"),
    )
    for broken_provenance, expected in broken_provenances:
        broken = json.loads(json.dumps(corpus_document))
        broken["cases"][0]["expected"][0]["provenance"] = broken_provenance
        with pytest.raises(ValidationError, match=expected):
            Corpus.model_validate(broken)
        assert schema_errors(schema, broken), f"the schema accepts {broken_provenance}"


def test_a_derived_source_must_be_governed(corpus: Corpus) -> None:
    broken = corpus.model_copy(deep=True)
    broken.cases[0].expected[0].provenance.derived_from.append("ruling:O99")
    with pytest.raises(AssertionError, match="O99"):
        test_every_result_carries_its_provenance(broken)


def test_every_case_is_accepted_by_the_owner(corpus: Corpus) -> None:
    """N2: the owner accepted the corpus as it stands. A case may not silently regress to `proposed`; the only
    cases not yet put to him are the five the closing pass added on 2026-12-10 (MUSA-14) and the five added under
    his answers to the closing card the same day (MUSA-15), named here."""
    proposed = sorted(case.id for case in corpus.cases if case.status != "accepted")
    assert proposed == sorted(
        ["take-9050", "take-9077", "split-take-8763", "keep-only-8940", "keep-only-9025", "take-8947", "take-8951", "announce-s-lines-8795", "edit-take-8713", "delete-pendings-8700"]
    ), f"cases not accepted: {proposed}"


def delete_cases(corpus: Corpus) -> list[Case]:
    return [case for case in corpus.cases if any(observation.kind == "delete" for observation in case.synthetic_observations)]


def test_every_delete_case_pins_the_delete_ruling(corpus: Corpus) -> None:
    tombstone_cases = delete_cases(corpus)
    assert tuple(case.id for case in tombstone_cases) == DELETE_CASES
    for case in tombstone_cases:
        assert "O29" in case.rulings, f"case {case.id} does not cite the delete ruling"
        assert {"OBS-3", "LEDGER-14"} <= set(case.rules), f"case {case.id} does not cite the contract's delete rule"
        assert case.provenance is not None and case.provenance.kind == "derived"
        assert {"ruling:O29", "synthetic"} <= set(case.provenance.derived_from)
        tombstones = {observation.message_id for observation in case.synthetic_observations}
        for result in Corpus.walk(case.expected):
            assert result.message_id in tombstones, f"case {case.id}: a result of a message that is not the tombstone"
            assert "ruling:O29" in result.provenance.derived_from
            assert "synthetic" in result.provenance.derived_from
    by_id = {case.id: case for case in tombstone_cases}
    assert all(by_id[case_id].status == "accepted" for case_id in DELETE_CASES[:3]), "the three tombstone cases of 2026-01 were accepted; delete-pendings-8700 is proposed (2026-12-10)"

    open_case = by_id["delete-open-8704"]
    assert open_case.after == "announce-market-8704"
    (close,) = open_case.expected
    assert close.action == "exit" and close.deal == "zen_l_1"
    assert close.markers == ["source_message_deleted"]
    assert close.closes_deal and close.position_size_sp == 0
    assert close.levels == [] and close.representative_price is None, "a deleted source gives no price"
    assert close.execution == "unsettled" and close.wire_notes == ["execution_type_unsettled"]
    assert close.share is not None and close.share.of_free_remaining == 1.0, "the share is all that remains"
    assert close.ledger_state == "open", "the close is emitted while the deal is open; the ledger shows it closed after"

    no_open = by_id["delete-no-open-8716"]
    assert no_open.after == "cancel-8716"
    (logged,) = no_open.expected
    assert logged.action == "message_deleted" and logged.deal == "dusk_l_4"
    assert logged.ledger_state == "withdrawn", "the tombstone finds a withdrawn deal: logged, nothing closed"
    assert "ruling:O40" in logged.provenance.derived_from and "O40" in no_open.rulings, "re-read under O40 (2026-12-10): no pending is left to withdraw — the cancel itself withdrew it"

    pendings = by_id["delete-pendings-8700"]
    assert pendings.after == "entry-change-8701" and pendings.status == "proposed"
    assert {"O29", "O30", "O40"} <= set(pendings.rulings) and {"OBS-3", "LEDGER-14", "RES-3"} <= set(pendings.rules)
    (withdrawal,) = pendings.expected
    assert withdrawal.action == "entry_cancel" and withdrawal.deal == "1000pepe_l_25" and withdrawal.message_id == 8700
    assert {"withdrawn", "source_message_deleted"} <= set(withdrawal.markers), "O40: the blueprint is withdrawn and the delete is logged on the withdrawal — no message_deleted no-signal"
    assert withdrawal.ledger_state == "announced" and not withdrawal.closes_deal and len(pendings.expected) == 1
    assert [(level.role, level.price, level.status) for level in withdrawal.levels] == [("entry", None, "cancelled")], "the pending re-placed at 8701 is withdrawn, carried at no price (O30, RES-3)"
    assert {"ruling:O40", "synthetic"} <= set(withdrawal.provenance.derived_from)

    multi = by_id["delete-multi-8833"]
    assert multi.after == "shorts-8833"
    assert [result.deal for result in multi.expected] == ["btc_s_6", "eth_s_5", "xrp_s_2"]
    assert all(result.closes_deal and "source_message_deleted" in result.markers for result in multi.expected)
    assert [result.size_sp for result in multi.expected] == [3, 3, 1]


def test_the_records_rederived_under_the_rulings_of_2026_12_09_name_their_ruling(corpus: Corpus) -> None:
    """O30–O36: every expected result the team re-derived or re-marked under the owner's answers names the
    ruling in its provenance, so a later correction finds it (N2); the unborn-deal records are exactly the
    six cases whose tag was never born in the engine, one record per fact of the message."""
    by_id = {case.id: case for case in corpus.cases}
    for case_id, ruling, indices in REDERIVED_UNDER:
        records = list(Corpus.walk(by_id[case_id].expected)) if not indices else [by_id[case_id].expected[index] for index in indices]
        assert records, case_id
        for result in records:
            assert f"ruling:{ruling}" in result.provenance.derived_from, (case_id, result.message_id)
        assert ruling in by_id[case_id].rulings, f"case {case_id} does not cite {ruling}"
    # 9056's two records also carry O31 (the take's stop) and O34 (the timeframe); 8920's re-marked record is its nested replacement take.
    assert "ruling:O31" in by_id["late-report-9056"].expected[1].provenance.derived_from
    replacement = by_id["retraction-8920"].expected[0].retraction
    assert replacement is not None and "ruling:O31" in replacement.replacement_results[0].provenance.derived_from and "O31" in by_id["retraction-8920"].rulings
    unborn_cases = [case.id for case in corpus.cases if any(result.action == "unborn_deal" for result in case.expected)]
    assert set(unborn_cases) == set(UNBORN_CASES)
    for case_id in UNBORN_CASES:
        case = by_id[case_id]
        assert all(result.action == "unborn_deal" for result in case.expected), case_id
        assert all(result.message_id in case.message_ids and result.deal in case.deals for result in case.expected)
    rulings_of_the_day = {f"O{n}" for n in range(30, 37)}
    claimed_elsewhere = [
        (case.id, source)
        for case in corpus.cases
        if case.id not in {case_id for case_id, _, _ in REDERIVED_UNDER} | {"retraction-8920"} | REDERIVED_2026_12_10
        for result in case.expected
        for source in result.provenance.derived_from
        if source.startswith("ruling:") and source[7:] in rulings_of_the_day
    ]
    assert claimed_elsewhere == [], "no other record claims a ruling of 2026-12-09"
    counts = {case_id: len(by_id[case_id].expected) for case_id in UNBORN_CASES}
    assert counts == {
        "take-plan-stop-8702-8703": 4, "exit-remainder-8741": 1, "cancel-8706": 1,
        "entry-change-8774": 1, "add-8779": 1, "exit-8794": 1,
    }
    # 8755's cancel half and the three bulk records: corrected values under O30 and O33, not unborn records.
    assert by_id["fill-manual-8755"].expected[0].levels[0].price is None
    assert all(by_id[case_id].expected[0].quote == "USDT" for case_id in ("bulk-cancel-9001", "bulk-cancel-9046", "bulk-exit-8712"))
    assert by_id["bulk-exit-8712"].expected[0].importance == "important"
    assert all(by_id[case_id].expected[0].importance is None for case_id in ("bulk-cancel-9001", "bulk-cancel-9046"))


def test_the_records_rederived_under_the_rulings_of_2026_12_10_name_their_ruling(corpus: Corpus) -> None:
    """O37–O44: every expected result the team re-derived, re-marked or added under the owner's answers to the
    closing card names the ruling in its provenance (N2). O37: a take without a text price is a market close whose
    price is read off a photo the case cites. O44: the unborn-deal records are logged as important, and the warning
    log holds them and the five other records of its cases alone. No other record claims a ruling of that day."""
    by_id = {case.id: case for case in corpus.cases}
    for case_id, ruling, indices in REDERIVED_UNDER_2026_12_10:
        records = list(Corpus.walk(by_id[case_id].expected)) if not indices else [by_id[case_id].expected[index] for index in indices]
        assert records, case_id
        for result in records:
            assert f"ruling:{ruling}" in result.provenance.derived_from, (case_id, result.message_id)
        assert ruling in by_id[case_id].rulings, f"case {case_id} does not cite {ruling}"
    # 8920's re-derived record is its nested replacement take.
    replacement = by_id["retraction-8920"].expected[0].retraction
    assert replacement is not None and "ruling:O37" in replacement.replacement_results[0].provenance.derived_from and "O37" in by_id["retraction-8920"].rulings
    for case in corpus.cases:
        for result in Corpus.walk(case.expected):
            if result.action == "take" and not any(level.origin == "text" for level in result.levels):
                closed = [level for level in result.levels if level.status != "cancelled"]
                assert result.execution == "market" and closed and all(level.color is None and level.price is not None for level in closed), (case.id, result.message_id)
                cited = {str(level.price) for evidence in case.chart_evidence for level in closed if str(level.price) in evidence.lines}
                assert {str(level.price) for level in closed} <= cited, (case.id, result.message_id, "the market price is read off a photo the case cites")
    important = sorted((case.id, result.message_id) for case in corpus.cases for result in Corpus.walk(case.expected) if result.importance == "important")
    assert len(important) == 9 + len(WARNING_LOG_CASES)
    assert all(result.importance == "important" for case_id in UNBORN_CASES for result in by_id[case_id].expected), "O44: every unborn-deal record is logged as important"
    assert important == sorted([*((case_id, result.message_id) for case_id in UNBORN_CASES for result in by_id[case_id].expected), *((case_id, by_id[case_id].expected[0].message_id) for case_id in WARNING_LOG_CASES)]), "the warning log: the unborn records and the bulk, unknown-chart and edit records, nothing else"
    rulings_of_the_day = {f"O{n}" for n in range(37, 45)}
    claimed_elsewhere = [
        (case.id, source)
        for case in corpus.cases
        if case.id not in REDERIVED_2026_12_10
        for result in Corpus.walk(case.expected)
        for source in result.provenance.derived_from
        if source.startswith("ruling:") and source[7:] in rulings_of_the_day
    ]
    assert claimed_elsewhere == [], "no other record claims a ruling of 2026-12-10"


def test_the_edit_case_pins_the_edit_ruling(corpus: Corpus) -> None:
    """O39: the corpus's one edit case is synthetic, anchored after the case whose end state it revises, and pins
    a retraction of the edited message's own id — logged as important — that carries the corrected text's result."""
    edits = [case for case in corpus.cases if any(observation.kind == "edit" for observation in case.synthetic_observations)]
    assert [case.id for case in edits] == list(EDIT_CASES)
    case = edits[0]
    assert case.after == "take-8713" and case.status == "proposed" and case.message_ids == [8713, 8713]
    assert case.provenance is not None and {"ruling:O39", "synthetic"} <= set(case.provenance.derived_from)
    (edit,) = case.synthetic_observations
    assert edit.message_id == 8713 and edit.text == "#xmr_l_2 - закрыл половину"
    (revision,) = case.expected
    assert revision.action == "retraction" and revision.importance == "important" and revision.deal == "xmr_l_2" and revision.message_id == 8713
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8713, "xmr_l_2"), "the revision withdraws its own message"
    (replacement,) = revision.retraction.replacement_results
    assert replacement.action == "take" and replacement.execution == "market" and replacement.share is not None and replacement.share.of_original == 0.5
    assert all({"ruling:O39", "synthetic"} <= set(result.provenance.derived_from) for result in (revision, replacement))


def test_a_synthetic_observation_of_the_wrong_shape_is_caught(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    """An edit without its corrected text and a tombstone with one are refused by the model and the schema alike."""
    for drop in ("text", "kind"):
        broken = json.loads(json.dumps(corpus_document))
        case = next(case for case in broken["cases"] if case["id"] == EDIT_CASES[0])
        if drop == "text":
            del case["synthetic_observations"][0]["text"]
            with pytest.raises(ValidationError, match="carries no corrected text"):
                Corpus.model_validate(broken)
        else:
            case["synthetic_observations"][0]["kind"] = "delete"
            with pytest.raises(ValidationError, match="carries a text"):
                Corpus.model_validate(broken)
        assert schema_errors(schema, broken), "the schema refuses it too"


def test_an_unborn_record_without_a_cause_or_with_signal_fields_is_caught(corpus_document: dict[str, Any]) -> None:
    broken = json.loads(json.dumps(corpus_document))
    case = next(case for case in broken["cases"] if case["id"] == UNBORN_CASES[1])
    case["expected"][0]["markers"] = []
    with pytest.raises(ValidationError, match="no cause"):
        Corpus.model_validate(broken)
    broken = json.loads(json.dumps(corpus_document))
    case = next(case for case in broken["cases"] if case["id"] == UNBORN_CASES[1])
    case["expected"][0]["support"] = "supported"
    with pytest.raises(ValidationError, match="signal fields"):
        Corpus.model_validate(broken)
    broken = json.loads(json.dumps(corpus_document))
    case = next(case for case in broken["cases"] if case["id"] == UNBORN_CASES[1])
    case["expected"][0]["size"] = 1
    assert schema_errors(json.loads((EXPECTATIONS / "schema.json").read_text(encoding="utf-8")), broken), "an unknown field is the schema's to refuse"


def test_a_tombstone_for_an_unknown_message_is_caught(corpus: Corpus) -> None:
    broken = corpus.model_copy(deep=True)
    case = next(case for case in broken.cases if case.id == DELETE_CASES[0])
    case.synthetic_observations[0].message_id = 999999
    case.message_ids[-1] = 999999
    case.expected[0].message_id = 999999
    assert unknown_message_ids(broken, export_message_ids(), export_photo_ids()) == {
        f"case {DELETE_CASES[0]}: message 999999"
    }


def test_a_delete_case_without_its_anchor_is_caught(corpus_document: dict[str, Any], schema: dict[str, Any]) -> None:
    broken = json.loads(json.dumps(corpus_document))
    case = next(case for case in broken["cases"] if case["id"] == DELETE_CASES[0])
    del case["after"]
    with pytest.raises(ValidationError, match="starts after"):
        Corpus.model_validate(broken)
    assert schema_errors(schema, broken)
    late = json.loads(json.dumps(corpus_document))
    late["cases"].append({**next(case for case in late["cases"] if case["id"] == DELETE_CASES[1]), "id": "delete-late-copy", "after": "delete-late-copy"})
    with pytest.raises(ValidationError, match="not an earlier case"):
        Corpus.model_validate(late)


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


def ordering_problems(corpus: Corpus) -> list[str]:
    """What is out of order or inconsistent in the corpus; empty when everything holds.

    A message id may repeat only as the tombstone of a synthetic observation, closing the list: the engine
    observes the subject message, then — the export holds no delete — the case feeds its tombstone.
    """
    problems: list[str] = []
    ids = [case.id for case in corpus.cases]
    if len(ids) != len(set(ids)):
        problems.append("case ids repeat")
    for case in corpus.cases:
        tombstones = [observation.message_id for observation in case.synthetic_observations]
        tail = case.message_ids[len(case.message_ids) - len(tombstones):] if tombstones else []
        observed = case.message_ids[: len(case.message_ids) - len(tombstones)]
        if tail != tombstones:
            problems.append(f"case {case.id}: the synthetic tombstones do not close the message ids, in order")
        if observed != sorted(set(observed)):
            problems.append(f"case {case.id}: message ids out of order")
        cited_deals = {result.deal for result in Corpus.walk(case.expected)} - {None}
        if not cited_deals <= set(case.deals):
            problems.append(f"case {case.id}: a result names a deal the case does not list")
        for result in Corpus.walk(case.expected):
            if result.message_id not in case.message_ids:
                problems.append(f"case {case.id}: result of an uncited message")
            if result.action in SIGNAL_ACTIONS:
                if result.ledger_state is None:
                    problems.append(f"case {case.id}: a signal without its ledger state")
                elif result.deal is None and result.scope is None:
                    problems.append(f"case {case.id}: a deal-less signal must carry its scope")
    return problems


def test_cases_are_ordered_and_consistent(corpus: Corpus) -> None:
    assert ordering_problems(corpus) == []


def test_a_repeated_message_id_is_accepted_only_for_a_synthetic_tombstone(corpus: Corpus) -> None:
    broken = corpus.model_copy(deep=True)
    broken.cases[0].message_ids.append(8700)  # announce-deferred-8700 repeats its id with no tombstone
    assert ordering_problems(broken) == ["case announce-deferred-8700: message ids out of order"]
    misplaced = corpus.model_copy(deep=True)
    delete_case = next(case for case in misplaced.cases if case.id == DELETE_CASES[0])
    # a second tombstone (8705 is in the export) that the message ids do not end with
    delete_case.synthetic_observations.append(SyntheticObservation(kind="delete", message_id=8705, observed_at=datetime(2026, 1, 14, 20, 55, 3, tzinfo=timezone.utc)))
    assert ordering_problems(misplaced) == [
        f"case {DELETE_CASES[0]}: the synthetic tombstones do not close the message ids, in order"
    ]
