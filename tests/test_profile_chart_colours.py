from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    Content,
    Fact,
    FactStop,
    MessageObservation,
    MissedMessage,
)
from analyst.domain.signals import (
    ChartEvidence,
    Colour,
    Level,
    Outcome,
    PriceTag,
    Uncertainty,
)
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.profiles.traders_team.gaps import CHART_NOT_SETTLED

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()

PURPLE = (242, 2, 251)
GREEN = (13, 252, 4)
RED = (251, 18, 3)
CYAN = (3, 187, 211)
YELLOW = (253, 235, 62)

LEVELS_GAP = Uncertainty("levels", CHART_NOT_SETTLED)
STOP_GAP = Uncertainty("stop", CHART_NOT_SETTLED)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def hand_built(text: str | None) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, None),
        reply_to=None,
    )


def only_fact(result: tuple[Fact, ...] | Outcome | MissedMessage) -> Fact:
    assert isinstance(result, tuple)
    assert len(result) == 1
    return result[0]


def pinned(body: str, tag: str = "#vet_l_5", pin: str = "📌 VET / USDT - 4H") -> str:
    return f"{pin}\n\n{body}\n\n{tag}"


def tag(
    rgb: tuple[int, int, int],
    text: str,
    confirmed: bool = True,
    axis: int = 0,
    y: float = 0.0,
) -> PriceTag:
    return PriceTag(Colour(*rgb), text, y, axis, confirmed)


def chart(*tags: PriceTag) -> ChartEvidence:
    return ChartEvidence(tags)


def entry(price: str) -> Level:
    return Level("entry", Decimal(price), None, None)


def test_a_deferred_entry_names_cyan_and_states_entry_levels_only(
    sample: dict[int, MessageObservation],
) -> None:
    # O18 — the blue zone of message 8779: the colour named replaces purple
    evidence = chart(tag(CYAN, "84090.0"), tag(CYAN, "71560.0"))
    fact = only_fact(PROFILE.interpret(sample[8742], evidence))
    assert fact.levels == (entry("84090.0"), entry("71560.0"))
    assert fact.stop is None
    assert fact.gaps == (STOP_GAP,)


def test_a_cyan_add_on_reads_only_its_entry_levels(
    sample: dict[int, MessageObservation],
) -> None:
    # O18 — the blue zone of message 8779; O17 — entry resends and execution_type
    evidence = chart(
        tag(CYAN, "706.70"),
        tag(CYAN, "510.80"),
        tag(PURPLE, "950.80"),
        tag(RED, "715.10"),
    )
    fact = only_fact(PROFILE.interpret(sample[8779], evidence))
    assert fact.levels == (entry("706.70"), entry("510.80"))
    assert fact.stop is None
    assert fact.gaps == ()
    assert fact.execution_kind == "limit"


def test_an_unconfirmed_purple_tag_blocks_nothing_beside_the_named_colour(
    sample: dict[int, MessageObservation],
) -> None:
    # O18 — the blue zone of message 8779: the stale purple tags are not read
    evidence = chart(
        tag(CYAN, "706.70"),
        tag(CYAN, "510.80"),
        tag(PURPLE, "950.80"),
        tag(PURPLE, "940.00", confirmed=False),
        tag(RED, "715.10", confirmed=False),
    )
    fact = only_fact(PROFILE.interpret(sample[8779], evidence))
    assert fact.levels == (entry("706.70"), entry("510.80"))
    assert fact.stop is None
    assert fact.gaps == ()


def test_a_yellow_add_on_reads_the_yellow_tags(
    sample: dict[int, MessageObservation],
) -> None:
    # O18 — the blue zone of message 8779: «по желтым линиям» reads the yellow tags the same way
    # O17 — entry resends and execution_type
    evidence = chart(
        tag(YELLOW, "64330.0"),
        tag(YELLOW, "50890.0"),
        tag(CYAN, "70000.0"),
        tag(CYAN, "69000.0"),
    )
    fact = only_fact(PROFILE.interpret(sample[8804], evidence))
    assert fact.levels == (entry("64330.0"), entry("50890.0"))
    assert fact.gaps == ()


def test_without_take_and_no_colour_reads_purple_and_skips_the_green_tags(
    sample: dict[int, MessageObservation],
) -> None:
    # O17 — entry resends and execution_type: «без тейка» states entry levels only
    evidence = chart(
        tag(PURPLE, "106.80"),
        tag(RED, "72.80"),
        tag(GREEN, "130.0", confirmed=False),
    )
    fact = only_fact(PROFILE.interpret(sample[8769], evidence))
    assert fact.levels == (entry("106.80"),)
    assert fact.stop == FactStop("triggered", Decimal("72.80"))
    assert fact.gaps == ()


def test_a_text_naming_no_colour_does_not_read_cyan_tags() -> None:
    # O18 — the blue zone of message 8779: cyan tags are entry levels only when named
    evidence = chart(
        tag(CYAN, "6.0"), tag(CYAN, "5.0"), tag(GREEN, "9.0"), tag(RED, "4.0")
    )
    obs = hand_built(pinned("Отложка"))
    fact = only_fact(PROFILE.interpret(obs, evidence))
    assert fact.levels == ()
    assert fact.stop is None
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


def test_an_unconfirmed_tag_of_the_named_colour_leaves_the_levels_gap() -> None:
    # O18 — the blue zone of message 8779: a doubtful tag of the colour read unsettles it
    evidence = chart(
        tag(CYAN, "6.0"),
        tag(CYAN, "5.0", confirmed=False),
        tag(PURPLE, "7.0"),
    )
    obs = hand_built(pinned("Отложка по голубым линиям, без тейка"))
    fact = only_fact(PROFILE.interpret(obs, evidence))
    assert fact.levels == ()
    assert LEVELS_GAP in fact.gaps
