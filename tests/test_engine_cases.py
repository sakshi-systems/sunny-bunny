"""The engine against the representative cases: every case's facts yield the case's results.

Each case is driven from the facts it lists, on the ledger its own note or the export places
before it, and the engine's ``to_dict()`` output is compared with the case's ``results`` field by
field. The cases are a subset check: a field the case does not name is free.
"""

import json
from typing import cast

import pytest

from analyst.domain.channel import DealEngine
from analyst.domain.signals import Result
from tests.case_expectations import EXPECTED
from tests.case_facts import CASES, Case
from tests.engine_support import assert_subset, dicts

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


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)
def test_representative_case(case: Case) -> None:
    expected = json.loads(EXPECTED[case.id])
    actual = case_results(case)

    assert len(actual) == len(expected), f"{case.id}: expected {len(expected)} results, got {len(actual)}: {actual!r}"
    assert_subset(expected, actual, unchecked=case.unchecked)


def test_every_representative_case_is_driven() -> None:
    """The copied expectations and the driven facts cover the same cases, none missing."""
    assert {case.id for case in CASES} == set(EXPECTED)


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
