"""The real chart reader over every case image a curator chart reading cites."""

from pathlib import Path

import pytest
from profile_oracle import (
    CaseMessage,
    fill_mismatches,
    filled_by_result,
    mismatches,
    read_cases,
)

from analyst.adapters.ocr import RapidOcrChartReader
from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import MessageObservation, Photo
from analyst.domain.signals import ChartEvidence, Outcome, UncertaintyElement
from analyst.profiles.traders_team import TradersTeamProfile

pytestmark = pytest.mark.slow

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()

# The messages whose chart the grammar leaves unfilled, each with the rule that
# leaves it so. The table records a rule, never what the reader outputs.
CHART_GAPS: dict[int, str] = {
    8763: "its axis reads 3 ticks and one is misread, so the fit has too few inliers",
    8768: "the text names no colour, so the fact reads purple, and the chart holds cyan tags only",
    8774: "the text names no colour, so the fact reads purple, and the chart holds cyan tags only",
    8833: "the image holds several charts, one panel per hedge-short",
    8936: (
        "the text states the take and the stop, and the fill drawn on the chart "
        "that settles the close's execution kind has no grammar rule"
    ),
}

# The selection is a rule: every case message with a result that cites a chart
# element.
SELECTED = sorted(
    message_id
    for message_id, case in read_cases().items()
    if any(result.chart_elements for result in case.results)
)


class CachedReader:
    """One OCR reader whose evidence is read once for each photo path."""

    def __init__(self, root: Path) -> None:
        self._reader = RapidOcrChartReader(root)
        self._evidence: dict[str, ChartEvidence | None] = {}

    def read(self, photo: Photo) -> ChartEvidence | None:
        if photo.path not in self._evidence:
            self._evidence[photo.path] = self._reader.read(photo)
        return self._evidence[photo.path]


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


@pytest.fixture(scope="module")
def cases() -> dict[int, CaseMessage]:
    return read_cases()


@pytest.fixture(scope="module")
def reader() -> CachedReader:
    return CachedReader(SAMPLE)


@pytest.mark.parametrize("message_id", SELECTED)
def test_chart_fills_what_the_case_cites(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    reader: CachedReader,
    message_id: int,
) -> None:
    obs = sample[message_id]
    case = cases[message_id]
    assert isinstance(obs.content.media, Photo)
    evidence = reader.read(obs.content.media)
    text_only = PROFILE.interpret(obs)
    filled = PROFILE.interpret(obs, evidence)
    assert fill_mismatches(obs, text_only, filled, case) == ()
    assert mismatches(obs, filled, case) == ()
    assert not isinstance(text_only, Outcome)
    assert not isinstance(filled, Outcome)
    # Every result's cited elements, filled where a fact pair reaches the result;
    # a result no fact reaches leaves all its cited elements unfilled.
    filled_on = filled_by_result(text_only, filled, case)
    unfilled: list[str] = []
    for index, result in enumerate(case.results):
        reached: frozenset[UncertaintyElement] = filled_on.get(index, frozenset())
        for element in sorted(result.chart_elements - reached):
            unfilled.append(f"result {index} ({result.action_class}): {element}")
    if message_id in CHART_GAPS:
        assert unfilled, (
            f"message {message_id} fills every cited element, "
            f"but the rule leaves it unfilled: {CHART_GAPS[message_id]}"
        )
    else:
        assert not unfilled, f"message {message_id} leaves unfilled: " + "; ".join(unfilled)
