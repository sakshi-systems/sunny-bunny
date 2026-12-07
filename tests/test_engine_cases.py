"""The engine against the representative cases: every case's facts yield the case's results.

Each case is driven from the facts of its own messages on the ledger the export builds before
them (:mod:`tests.export_history`), and the engine's ``to_dict()`` output is compared with the
case's ``results`` field by field. The cases are a subset check: a field the case does not name is
free, and no field is exempt. A case the export-built ledger disagrees with fails here, visibly.
"""

import json
from typing import cast

import pytest

from analyst.domain.channel import DealEngine
from analyst.domain.signals import Result
from tests.case_expectations import EXPECTED
from tests.case_facts import CASES, Case
from tests.engine_support import Message, assert_subset, dicts, facts_of
from tests.export_history import EXPORT, HISTORY
from tests.export_times import TIMES

DEAL_BOUND = frozenset(
    {
        "entry",
        "entry_resend",
        "entry_cancel",
        "add_on",
        "exit",
        "stop_change",
        "take_change",
        "correction",
        "position_reported",
    }
)


def case_results(case: Case) -> list[dict[str, object]]:
    """The engine's results for the case's own messages after the ledger it presupposes."""
    engine = DealEngine()
    for observation in case.seed_observations:
        engine.apply(list(observation))
    results: list[Result] = []
    for observation in case.fact_observations:
        results.extend(engine.apply(list(observation)))
    return dicts(results)


CONTRADICTS_EXPORT: dict[str, str] = {
    "B09": "8774: the case lists the wire notes CANCEL, SIZE-SOURCE-RELATIVE, MULTI-LEVEL; the vocabulary's "
    "readiness-table order (WIRE_NOTES, as A04 and B10 carry it) is CANCEL, MULTI-LEVEL, SIZE-SOURCE-RELATIVE",
    "K05": "8937–8939 close the hedge shorts of 8833 and 8835, which T5 (A06/A07) opens at market: an exit of an open "
    "position infers no fill, so U-ACTIVATION-INFERRED does not apply; the case still expects it",
}
"""Cases the rulings left contradicting the export: reported on the task, left failing visibly, never amended here."""


def _driven(case: Case) -> object:
    reason = CONTRADICTS_EXPORT.get(case.id)
    return pytest.param(case, marks=pytest.mark.xfail(strict=True, reason=reason)) if reason else case


@pytest.mark.parametrize("case", [_driven(case) for case in CASES], ids=lambda case: case.id)
def test_representative_case(case: Case) -> None:
    expected = json.loads(EXPECTED[case.id])
    actual = case_results(case)

    assert len(actual) == len(expected), (
        f"{case.id}: expected {len(expected)} results, got {len(actual)}: "
        f"{[result['deal'] for result in actual]!r}\n{case.note}"
    )
    assert_subset(expected, actual)
    assert "see the task comment" not in case.note, (
        f"{case.id}: the engine now agrees with the case; its note still reports a contradiction"
    )


def test_every_representative_case_is_driven() -> None:
    """The copied expectations and the driven facts cover the same cases, none missing."""
    assert {case.id for case in CASES} == set(EXPECTED)
    assert len(CASES) == 96


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)
def test_every_result_traces_to_its_message_and_shows_the_deal_state(
    case: Case,
) -> None:
    """Every result names the message it was read from; a deal-bound one shows the deal after it."""
    for result in case_results(case):
        source = cast(dict[str, object], result["source"])
        assert {"message_id", "time", "reply_to", "photo"} <= set(source)
        assert isinstance(source["message_id"], int) and source["message_id"] > 0
        assert isinstance(source["time"], str) and source["time"].endswith("+06:00")
        if result["deal"] is not None and result["kind"] in DEAL_BOUND:
            after = cast(dict[str, object], result["after"])
            assert {
                "status",
                "remaining",
                "accumulated_size",
                "open_levels",
                "takes",
            } <= set(after), case.id


def _message_ids(message: Message) -> list[int]:
    """The message ids a message's facts were read from."""
    return [fact.source.message_id for fact in facts_of(message)]


def test_the_seed_audit_every_case_message_is_a_real_export_message() -> None:
    """Every seed and fact message of every case is a message of the export, at the export's own time; none precedes the case."""
    for case in CASES:
        own = {mid for message in case.facts for mid in _message_ids(message)}
        assert own <= set(TIMES), f"{case.id}: its own messages are not all export messages: {own - set(TIMES)}"
        first = min(own)
        for message in case.seed:
            for mid in _message_ids(message):
                assert mid in TIMES, f"{case.id}: seed message {mid} is not an export message"
                assert mid < first, f"{case.id}: seed message {mid} does not precede the case's message {first}"
        for mid in own:
            if mid in EXPORT:
                assert EXPORT[mid] in case.facts, f"{case.id}: message {mid} is read differently from the history"


def test_the_history_is_the_export_in_order_with_real_times() -> None:
    """The history runs in export order, one entry per message, and each fact carries its message's time."""
    ids = [mid for mid, _ in HISTORY]
    assert ids == sorted(ids) and len(ids) == len(set(ids))
    for mid, message in HISTORY:
        assert mid in TIMES
        for fact in facts_of(message):
            assert fact.source.message_id == mid
            assert fact.source.time.strftime("%d.%m.%Y %H:%M:%S") == TIMES[mid]
