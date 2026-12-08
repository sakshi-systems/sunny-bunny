import re
from pathlib import Path

import pytest
from profile_expectations import EXPECTED
from profile_oracle import DOCS, assert_matches, read_cases, read_table

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    AbsentMedia,
    MessageObservation,
    MissedMessage,
    Poll,
    TagReference,
)
from analyst.domain.signals import Outcome
from analyst.profiles.traders_team.profile import TradersTeamProfile
from analyst.profiles.traders_team.rows.announcements import ANNOUNCEMENT_ROWS
from analyst.profiles.traders_team.rows.exits import EXIT_ROWS
from analyst.profiles.traders_team.rows.outcomes import OUTCOME_ROWS
from analyst.profiles.traders_team.rows.pendings import PENDING_ROWS
from analyst.profiles.traders_team.rows.remarks import REMARK_ROWS
from analyst.profiles.traders_team.rows.stops import STOP_ROWS
from analyst.profiles.traders_team.rows.takes import TAKE_ROWS

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)

PROFILE = TradersTeamProfile()
CASES = read_cases()


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def outcome_of(observation: MessageObservation) -> Outcome:
    result = PROFILE.interpret(observation)
    outcome = result.outcome if isinstance(result, MissedMessage) else result
    assert isinstance(outcome, Outcome)
    return outcome


def assert_outside_the_vocabulary(observation: MessageObservation) -> None:
    outcome = outcome_of(observation)
    assert outcome.kind == "not processed"
    assert outcome.reason == "outside the vocabulary"


def listed_remarks() -> tuple[str, ...]:
    lines = [
        line
        for line in DOCS.read_text(encoding="utf-8").splitlines()
        if line.startswith("- **Listed remarks.**")
    ]
    if len(lines) != 1:
        raise AssertionError(
            f"expected one '- **Listed remarks.**' line in the docs, found {len(lines)}"
        )
    return tuple(re.findall(r"«([^«»]*)»", lines[0]))


@pytest.mark.parametrize("message_id", sorted(CASES))
def test_every_case_message_matches_the_oracle(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # The case set's compared fields; Result contract (Marks)
    case = CASES[message_id]
    result = PROFILE.interpret(sample[message_id])
    if case.outcome != "signal":
        outcome = result.outcome if isinstance(result, MissedMessage) else result
        assert isinstance(outcome, Outcome)
        assert outcome.kind == case.outcome
        assert outcome.reason == case.reason
    else:
        # The oracle's pairing catches extra facts, not missing ones.
        assert isinstance(result, tuple)
        assert len(result) == len(case.results)
    assert_matches(sample[message_id], result, case)


def test_row_wordings_equal_the_docs_table() -> None:
    # First channel text grammar: "a closed set of wordings"
    action_rows = (
        *ANNOUNCEMENT_ROWS,
        *PENDING_ROWS,
        *TAKE_ROWS,
        *STOP_ROWS,
        *EXIT_ROWS,
        *OUTCOME_ROWS,
    )
    assert all(row.role in ("action", "qualifier", "outcome") for row in action_rows)
    assert all(row.role == "remark" for row in REMARK_ROWS)
    assert sorted(row.wording for row in action_rows) == sorted(
        row.wording for row in read_table()
    )


def test_remark_wordings_equal_the_listed_remarks() -> None:
    # First channel text grammar: the listed remarks, "and nothing else"
    assert sorted(row.wording for row in REMARK_ROWS) == sorted(listed_remarks())


def test_expected_literals_equal_the_export_citing_rows() -> None:
    # First channel text grammar: every row citing an export message has its literal
    cited = {row.wording for row in read_table() if row.export_ids}
    keys = set(EXPECTED)
    assert keys == cited, (
        f"missing from EXPECTED: {sorted(cited - keys)}; "
        f"extra in EXPECTED: {sorted(keys - cited)}"
    )


@pytest.mark.parametrize(
    "message_id", [8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143, 8971]
)
def test_removed_pending_wording_is_outside_the_vocabulary(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # The docs' «убрал отложку» decision; O4 — Vocabulary absent from the sample
    assert_outside_the_vocabulary(sample[message_id])


def _folded(text: str) -> str:
    return text.casefold().replace("ё", "е")


@pytest.mark.parametrize(
    ("message_id", "wording"),
    [
        (9085, "у финального тейка"),
        (9238, "у финального тейка"),
        (8856, "готово"),
        (8885, "готово"),
        (8891, "готово"),
        (8951, "готово"),
    ],
)
def test_decided_wording_is_outside_the_vocabulary(
    sample: dict[int, MessageObservation], message_id: int, wording: str
) -> None:
    # The docs' decisions on «у финального тейка» and «готово»; O4 — Vocabulary
    # absent from the sample
    observation = sample[message_id]
    text = observation.content.text
    assert text is not None
    assert _folded(wording) in _folded(text)
    assert_outside_the_vocabulary(observation)


@pytest.mark.parametrize("message_id", [8712, 9202])
def test_multi_tag_layout_is_outside_the_vocabulary(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # O4 — Vocabulary absent from the sample; O7 — Bulk exits: a message whose
    # text no row accounts for is not processed
    assert_outside_the_vocabulary(sample[message_id])


def test_two_tag_pending_cancel_message_yields_two_facts(
    sample: dict[int, MessageObservation],
) -> None:
    # First channel text grammar: «А вот эти ⟨N⟩ лимитки снял:» reads the listed
    # tags, one `pending cancel` per tag
    result = PROFILE.interpret(sample[8803])
    assert isinstance(result, tuple)
    assert len(result) == 2
    assert [fact.action_class for fact in result] == ["pending cancel"] * 2
    references = [fact.reference for fact in result]
    assert all(isinstance(reference, TagReference) for reference in references)
    assert [
        reference.tag for reference in references if isinstance(reference, TagReference)
    ] == ["zec_l_10", "trx_l_9"]
    assert_matches(sample[8803], result, read_cases()[8803])


@pytest.mark.parametrize("message_id", [9281, 9282, 9285])
def test_file_video_and_poll_messages_are_outside_the_vocabulary(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # O4 — Vocabulary absent from the sample; O7 — Bulk exits: a message whose
    # text no row accounts for is not processed, whatever media it carries
    observation = sample[message_id]
    media = observation.content.media
    if message_id == 9281:
        assert media == AbsentMedia(kind="file")
    elif message_id == 9282:
        assert media == AbsentMedia(kind="video")
    else:
        assert isinstance(media, Poll)
    assert_outside_the_vocabulary(observation)
