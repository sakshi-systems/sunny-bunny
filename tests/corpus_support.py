"""Comparison of the engine's output with the acceptance corpus (``reference/telegram-signals/expectations/cases.json``).

The corpus is test input, never an engine dependency: these helpers live under ``tests/`` and read it
only here. A case's expected results are compared field by field on the fields the corpus pins; the
fields it leaves out (``position_size_sp`` where it omitted it, ``event_id``, the source reference,
notes and provenance) are the engine's own. Where the engine reads a rule differently from the
corpus, the test names the field on the exact result so the difference is declared, not hidden — and
a declared difference that no longer exists fails the test too.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from analyst.adapters.output.json import project
from analyst.domain.signals.results import Result

ROOT = Path(__file__).resolve().parents[1]
CASES: dict[str, dict[str, Any]] = {
    case["id"]: case
    for case in json.loads((ROOT / "reference" / "telegram-signals" / "expectations" / "cases.json").read_text(encoding="utf-8"))["cases"]
}

PINNED = (
    "action",
    "message_id",
    "deal",
    "extends_deal",
    "side",
    "symbol",
    "quote",
    "timeframe",
    "size_sp",
    "position_size_sp",
    "flags",
    "commodity",
    "take_deferred",
    "levels",
    "representative_price",
    "execution",
    "share",
    "closes_deal",
    "stop",
    "scope",
    "support",
    "ledger_state",
    "importance",
    "plan_change",
)
UNORDERED = ("markers", "wire_notes")
SCOPED_RECORD_ONLY = {"bulk-cancel-9001", "bulk-cancel-9046", "keep-only-8940", "keep-only-9025"}
"""Cases whose expectation pins the bulk rule's scoped record alone; the per-deal expansion is the ledger's
(RES-12). The bulk cancels for that reason, and the two «Оставил только …» cases (MUSA-14) besides because their
scope's note is the profile's wording, which a hand-built fact does not carry."""


def _level(level: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "role": level["role"],
        "price": level["price"],
        "share": None if level.get("share") is None else round(float(level["share"]), 6),
        "origin": level["origin"],
    }
    if level.get("color") is not None:
        out["color"] = level["color"]
    if level.get("status", "active") != "active":
        out["status"] = level["status"]
    return out


def _normalize(key: str, value: Any) -> Any:  # noqa: ANN401 — corpus JSON and projected dicts are plain JSON values
    if key in UNORDERED or key == "flags":
        return sorted(value or [])
    if key == "divergences":
        return sorted(entry["marker"] for entry in value)
    if key == "levels":
        return [_level(level) for level in value]
    if key == "share" and value is not None:
        return {
            "basis": value["basis"],
            "of_original": None if value["of_original"] is None else round(float(value["of_original"]), 6),
            "of_free_remaining": None if value["of_free_remaining"] is None else round(float(value["of_free_remaining"]), 6),
        }
    if key == "position_size_sp" and value is not None:
        return round(float(value), 6)
    return value


def differences(expected: dict[str, Any], mine: dict[str, Any]) -> dict[str, tuple[Any, Any]]:
    """The pinned fields on which the engine's record departs from the corpus's."""
    out: dict[str, tuple[Any, Any]] = {}
    for key in (*PINNED, "markers", "wire_notes", "divergences"):
        # A field the corpus omits is not compared — except ``flags``: the corpus writes them only when
        # there are some, so an omitted field means none, and an engine flag would be a real difference.
        if key not in expected and key != "flags":
            continue
        wanted = _normalize(key, expected.get(key))
        got = _normalize(key, mine.get(key))
        if wanted != got:
            out[key] = (expected[key], mine.get(key))
    if "retraction" in expected:
        wanted_replacement = expected["retraction"]["replacement_results"]
        mine_retraction: dict[str, Any] | None = mine.get("retraction")
        mine_replacement: list[dict[str, Any]] = list(mine_retraction["replacement_results"]) if mine_retraction else []
        for n, (wanted_record, mine_record) in enumerate(zip(wanted_replacement, mine_replacement, strict=False)):
            for key, pair in differences(wanted_record, mine_record).items():
                out[f"retraction.replacement_results[{n}].{key}"] = pair
    return out


def assert_matches(case_id: str, results: Sequence[Result], *, known: dict[int, set[str]] | None = None, only: Sequence[int] | None = None) -> None:
    """The engine's results equal the corpus's expected results on every pinned field, except the
    fields the case declares. ``only`` selects which of the case's expected records to compare (a
    case fed with context the expectation does not cover); ``known`` maps a record's index to the
    fields that differ on purpose, with the reading recorded in ``tests/test_corpus_cases.py``."""
    case = CASES[case_id]
    expected = case["expected"]
    projected = [project(result) for result in results]
    if case_id in SCOPED_RECORD_ONLY:
        projected = projected[:1]
    if only is not None:
        projected = [projected[index] for index in only]
    assert len(projected) == len(expected), f"{case_id}: {len(projected)} results, the corpus expects {len(expected)}"
    for index, (wanted_record, mine_record) in enumerate(zip(expected, projected, strict=True)):
        diffs = differences(wanted_record, mine_record)
        declared = (known or {}).get(index, set())
        assert set(diffs) == declared, (
            f"{case_id}[{index}] {wanted_record['action']} {wanted_record.get('deal')}: "
            f"undeclared {json.dumps({k: diffs[k] for k in sorted(set(diffs) - declared)}, default=str, ensure_ascii=False)}; "
            f"declared but equal {sorted(declared - set(diffs))}"
        )


def tombstone_time(case_id: str) -> Any:  # noqa: ANN401 — a datetime from the corpus's synthetic observation
    from datetime import datetime

    (observation,) = CASES[case_id]["synthetic_observations"]
    return datetime.fromisoformat(observation["observed_at"].replace("Z", "+00:00"))


CaseFacts = Callable[[], Sequence[Result]]
