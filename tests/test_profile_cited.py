from pathlib import Path

import pytest
from profile_expectations import EXPECTED, Expectation, ExpectedFact
from profile_oracle import TableRow, read_table

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import Fact, MessageObservation
from analyst.profiles.traders_team.reading import read

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def table_row(wording: str) -> TableRow:
    for row in read_table():
        if row.wording == wording:
            return row
    raise AssertionError(f"the wording «{wording}» is no row of the docs table")


def agrees(fact: Fact, expected: ExpectedFact) -> bool:
    stop = None if fact.stop is None else (fact.stop.kind, fact.stop.level)
    expected_stop = (
        None if expected.stop is None else (expected.stop.kind, expected.stop.level)
    )
    return (
        fact.action_class == expected.action_class
        and fact.execution_kind == expected.execution_kind
        and fact.size == expected.size
        and [(v.role, v.price, v.share, v.share_base) for v in fact.levels]
        == [(v.role, v.price, v.share, v.share_base) for v in expected.levels]
        and stop == expected_stop
        and {gap.element for gap in fact.gaps} == set(expected.gaps)
    )


def cited_cases() -> list[tuple[str, int]]:
    return [
        (wording, message_id)
        for wording in EXPECTED
        for message_id in (
            *table_row(wording).case_ids,
            *table_row(wording).export_ids,
        )
    ]


@pytest.mark.parametrize(("wording", "message_id"), cited_cases())
def test_cited_message_holds_the_expected_fact(
    sample: dict[int, MessageObservation], wording: str, message_id: int
) -> None:
    expectation: Expectation = EXPECTED[wording]
    facts = read(sample[message_id])
    expected = dict(expectation.at).get(message_id, expectation.fact)
    holds = any(agrees(fact, expected) for fact in facts)
    if message_id in expectation.no_fact_at:
        assert not holds, f"«{wording}» gives a fact at {message_id}"
    else:
        assert holds, f"«{wording}» gives no agreeing fact at {message_id}"
