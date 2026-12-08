"""Every case file's messages through the composition, compared with their cases."""

from collections.abc import Callable, Iterable
from pathlib import Path

import pytest
from chart_gaps import CHART_GAPS
from printed_oracle import (
    CaseFile,
    compare_printed,
    is_unchecked,
    parse_lines,
    read_case_files,
)

from analyst.adapters.ocr import RapidOcrChartReader
from analyst.adapters.telegram import SavedExportReader
from analyst.app import TRADERS_TEAM_IDENTITY, compose, default_registry
from analyst.domain.channel import MessageObservation, Observation

pytestmark = pytest.mark.slow

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)

# The messages whose printed result differs from the case, and only in the listed
# fields. 8936 differs in its `market` execution kind and in the uncertainty that
# follows from it.
DECLARED_FIELDS: dict[int, frozenset[str]] = {
    8763: frozenset({"levels", "uncertainty"}),
    8768: frozenset({"levels", "uncertainty", "wire_support"}),
    8774: frozenset({"levels", "wire_support"}),
    8833: frozenset({"levels", "stop", "uncertainty", "wire_support"}),
    8936: frozenset({"execution_kind", "uncertainty"}),
}
assert DECLARED_FIELDS.keys() == CHART_GAPS.keys()


class CaseFeeder:
    """Yields the sample export's observations for one case file's ids, in order."""

    def __init__(
        self, sample: dict[int, MessageObservation], case_file: CaseFile
    ) -> None:
        missing = [mid for mid, _ in case_file.messages if mid not in sample]
        if missing:
            raise LookupError(
                f"case file {case_file.name} names ids absent from the export: {missing}"
            )
        self._observations: tuple[Observation, ...] = tuple(
            sample[mid] for mid, _ in case_file.messages
        )

    def observations(self) -> Iterable[Observation]:
        return self._observations


CASE_FILES = read_case_files()
BY_NAME = {case_file.name: case_file for case_file in CASE_FILES}

CHECKED = [
    pytest.param(case_file.name, message_id, expected, id=f"{case_file.name}:{message_id}")
    for case_file in CASE_FILES
    for message_id, expected in case_file.messages
    if not is_unchecked(expected)
]
UNCHECKED = [
    pytest.param(case_file.name, message_id, id=f"{case_file.name}:{message_id}")
    for case_file in CASE_FILES
    for message_id, expected in case_file.messages
    if is_unchecked(expected)
]


@pytest.fixture(scope="module")
def reader() -> RapidOcrChartReader:
    return RapidOcrChartReader(SAMPLE)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


@pytest.fixture(scope="module")
def printed(
    sample: dict[int, MessageObservation], reader: RapidOcrChartReader
) -> Callable[[str], dict[int, list[dict[str, object]]]]:
    cache: dict[str, dict[int, list[dict[str, object]]]] = {}

    def lines_of(name: str) -> dict[int, list[dict[str, object]]]:
        if name not in cache:
            feeder = CaseFeeder(sample, BY_NAME[name])
            cache[name] = parse_lines(
                compose(feeder, TRADERS_TEAM_IDENTITY, reader, default_registry())
            )
        return cache[name]

    return lines_of


@pytest.fixture(scope="module")
def export_printed(reader: RapidOcrChartReader) -> dict[int, list[dict[str, object]]]:
    return parse_lines(
        compose(
            SavedExportReader(SAMPLE), TRADERS_TEAM_IDENTITY, reader, default_registry()
        )
    )


def _assert_matches_case(
    case_name: str,
    message_id: int,
    expected: dict[str, object],
    lines: list[dict[str, object]],
) -> None:
    differences = compare_printed(expected, lines)
    if message_id in DECLARED_FIELDS:
        rule = CHART_GAPS[message_id]
        assert differences, (
            f"message {message_id} matches its case, "
            f"but the rule leaves it differing: {rule}"
        )
        stray = sorted(set(differences) - DECLARED_FIELDS[message_id])
        assert not stray, (
            f"message {message_id} differs outside its declared fields ({rule}): "
            + "; ".join(f"{field}: {differences[field]}" for field in stray)
        )
    else:
        assert not differences, f"message {message_id} of {case_name} differs: " + "; ".join(
            f"{field}: {detail}" for field, detail in differences.items()
        )


@pytest.mark.parametrize(("case_name", "message_id", "expected"), CHECKED)
def test_case_message_matches(
    printed: Callable[[str], dict[int, list[dict[str, object]]]],
    case_name: str,
    message_id: int,
    expected: dict[str, object],
) -> None:
    _assert_matches_case(
        case_name, message_id, expected, printed(case_name).get(message_id, [])
    )


@pytest.mark.parametrize(("case_name", "message_id"), UNCHECKED)
def test_unchecked_message_is_reported(case_name: str, message_id: int) -> None:
    pytest.skip(f"message {message_id} of {case_name} is unchecked")


@pytest.mark.export
@pytest.mark.parametrize(("case_name", "message_id", "expected"), CHECKED)
def test_export_case_message_matches(
    export_printed: dict[int, list[dict[str, object]]],
    case_name: str,
    message_id: int,
    expected: dict[str, object],
) -> None:
    assert message_id in export_printed, (
        f"message {message_id} of {case_name} printed no line in the whole export"
    )
    _assert_matches_case(case_name, message_id, expected, export_printed[message_id])


@pytest.mark.export
@pytest.mark.parametrize(("case_name", "message_id"), UNCHECKED)
def test_export_unchecked_message_is_reported(case_name: str, message_id: int) -> None:
    pytest.skip(
        f"message {message_id} of {case_name} is unchecked in the whole-export mode"
    )
