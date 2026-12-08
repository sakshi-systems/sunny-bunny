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


def take(price: str) -> Level:
    return Level("take", Decimal(price), None, None)


def test_a_pending_change_takes_its_levels_and_its_triggered_stop(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: the confirmed tags of the chart state the prices of 8701
    # O24 — how far the chart arbitrates level counts: the chart gives the levels
    evidence = chart(
        tag(PURPLE, "0.005999"), tag(GREEN, "0.008570"), tag(RED, "0.003475")
    )
    fact = only_fact(PROFILE.interpret(sample[8701], evidence))
    assert fact.levels == (entry("0.005999"), take("0.008570"))
    assert fact.stop == FactStop("triggered", Decimal("0.003475"))
    assert fact.gaps == ()


def test_a_pending_change_with_an_unconfirmed_green_tag_keeps_its_gap(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: an unconfirmed tag is no price
    # O24 — how far the chart arbitrates level counts: one unsettled group fills nothing
    evidence = chart(
        tag(PURPLE, "0.005999"),
        tag(GREEN, "0.008570", confirmed=False),
        tag(RED, "0.003475"),
    )
    fact = only_fact(PROFILE.interpret(sample[8701], evidence))
    assert fact.gaps == (LEVELS_GAP,)
    assert fact.levels == ()
    assert fact.stop is None


def test_a_cyan_pending_change_takes_the_cyan_tags_as_its_entries() -> None:
    # O24 — how far the chart arbitrates level counts: «по голубым линиям» names the
    # cyan tags, and the purple tag of an earlier deal is not read
    # O8 — Prices
    evidence = chart(
        tag(CYAN, "1.20"),
        tag(CYAN, "1.10"),
        tag(PURPLE, "1.50"),
        tag(GREEN, "1.80"),
        tag(GREEN, "2.00"),
        tag(RED, "1.00"),
    )
    obs = hand_built(pinned("поменял отложку по голубым линиям"))
    fact = only_fact(PROFILE.interpret(obs, evidence))
    assert fact.levels == (
        entry("1.20"),
        entry("1.10"),
        take("1.80"),
        take("2.00"),
    )
    assert fact.stop == FactStop("triggered", Decimal("1.00"))
    assert fact.gaps == ()


@pytest.mark.parametrize(
    ("red", "stop"),
    [
        ("1.30", FactStop("triggered", Decimal("1.30"))),
        ("1.00", None),
    ],
)
def test_a_short_pending_change_takes_a_stop_only_above_its_entries(
    red: str, stop: FactStop | None
) -> None:
    # O8 — Prices; O24 — how far the chart arbitrates level counts: the levels fill
    # whole, and a red tag on the wrong side states no stop and lists no gap
    evidence = chart(
        tag(PURPLE, "1.10"),
        tag(PURPLE, "1.20"),
        tag(GREEN, "0.90"),
        tag(GREEN, "0.80"),
        tag(RED, red),
    )
    obs = hand_built(pinned("поменял отложку", tag="#vet_s_5"))
    fact = only_fact(PROFILE.interpret(obs, evidence))
    assert fact.levels == (
        entry("1.10"),
        entry("1.20"),
        take("0.90"),
        take("0.80"),
    )
    assert fact.stop == stop
    assert fact.gaps == ()


def _suppression(result: tuple[Fact, ...] | Outcome | MissedMessage) -> Fact:
    assert isinstance(result, tuple)
    (fact,) = [item for item in result if item.action_class == "breakeven suppression"]
    return fact


@pytest.mark.parametrize(
    ("tags", "stop"),
    [
        ((tag(RED, "715.10"),), FactStop("triggered", Decimal("715.10"))),
        ((tag(RED, "715.10"), tag(RED, "700.00")), None),
        ((tag(GREEN, "800.00"),), None),
    ],
)
def test_a_breakeven_suppression_takes_the_one_confirmed_red_tag(
    sample: dict[int, MessageObservation],
    tags: tuple[PriceTag, ...],
    stop: FactStop | None,
) -> None:
    # O8 — Prices: the one confirmed red tag of 9227 is the stop price
    result = PROFILE.interpret(sample[9227], chart(*tags))
    suppression = _suppression(result)
    assert suppression.stop == stop
    assert suppression.gaps == ()


def test_a_partial_take_beside_a_suppression_is_not_filled(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: only the suppression reads the red tag of 9227
    result = PROFILE.interpret(sample[9227], chart(tag(RED, "715.10")))
    bare = PROFILE.interpret(sample[9227])
    assert isinstance(result, tuple)
    assert isinstance(bare, tuple)
    (taken,) = [item for item in result if item.action_class == "partial take"]
    (taken_bare,) = [item for item in bare if item.action_class == "partial take"]
    assert taken == taken_bare


@pytest.mark.parametrize("message_id", [8768, 8774])
def test_a_pending_change_naming_no_colour_does_not_read_cyan_tags(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # O24 — how far the chart arbitrates level counts: cyan tags are entries only when named
    evidence = chart(tag(CYAN, "6.0"), tag(CYAN, "5.0"))
    fact = only_fact(PROFILE.interpret(sample[message_id], evidence))
    assert fact.gaps == (LEVELS_GAP,)
    assert fact.levels == ()
    assert fact.stop is None
