from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import Content, Fact, MessageObservation, MissedMessage
from analyst.domain.signals import (
    ChartEvidence,
    Colour,
    Level,
    Outcome,
    PriceTag,
    ShareBase,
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


def take_change(result: tuple[Fact, ...] | Outcome | MissedMessage) -> Fact:
    assert isinstance(result, tuple)
    (fact,) = [item for item in result if item.action_class == "take-level change"]
    return fact


def level(price: str | None, share: Fraction, base: ShareBase) -> Level:
    return Level("take", None if price is None else Decimal(price), share, base)


HALF = Fraction(1, 2)


@pytest.mark.parametrize(
    ("message_id", "prices"),
    [(8757, ("36.685", "39.590")), (8792, ("1.7880", "1.9930"))],
)
def test_divided_take_halves_take_two_green_tags_in_order(
    sample: dict[int, MessageObservation],
    message_id: int,
    prices: tuple[str, str],
) -> None:
    # O8 — Prices: the confirmed green tags of the chart state the take prices
    # O13a — «разделил тейк пополам»: the halves keep their shares on the divided take
    evidence = chart(tag(GREEN, prices[0]), tag(GREEN, prices[1]))
    fact = take_change(PROFILE.interpret(sample[message_id], evidence))
    assert fact.levels == (
        level(prices[0], HALF, "divided take"),
        level(prices[1], HALF, "divided take"),
    )
    assert fact.gaps == ()


def test_two_equal_takes_take_two_green_tags_in_order(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: the confirmed green tags of the chart state the take prices
    evidence = chart(tag(GREEN, "121.49"), tag(GREEN, "140.30"))
    fact = take_change(PROFILE.interpret(sample[8793], evidence))
    assert fact.levels == (
        level("121.49", HALF, "position"),
        level("140.30", HALF, "position"),
    )
    assert fact.gaps == ()


def test_the_last_take_row_takes_the_farthest_green_tag(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: the last take is the farthest green tag, the other stays unread
    evidence = chart(tag(GREEN, "0.4834"), tag(GREEN, "0.4385"))
    fact = take_change(PROFILE.interpret(sample[8948], evidence))
    assert fact.levels == (level("0.4834", Fraction(1), "remainder"),)
    assert fact.gaps == ()


def test_the_remainder_row_with_one_green_tag_takes_it(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices
    fact = take_change(PROFILE.interpret(sample[9111], chart(tag(GREEN, "0.5644"))))
    assert fact.levels == (level("0.5644", Fraction(1), "remainder"),)
    assert fact.gaps == ()


@pytest.mark.parametrize(
    "greens",
    [("1.0", "2.0", "3.0"), ("1.0",)],
    ids=["three tags", "one tag"],
)
def test_a_count_that_differs_from_the_levels_keeps_the_gap(
    sample: dict[int, MessageObservation], greens: tuple[str, ...]
) -> None:
    # O8 — Prices
    # O13a — «разделил тейк пополам»: a row of two levels needs exactly two tags
    evidence = chart(*(tag(GREEN, text) for text in greens))
    fact = take_change(PROFILE.interpret(sample[8757], evidence))
    assert fact.gaps == (LEVELS_GAP,)
    assert fact.levels == (
        level(None, HALF, "divided take"),
        level(None, HALF, "divided take"),
    )


@pytest.mark.parametrize("message_id", [8757, 9111])
def test_a_green_group_with_an_unconfirmed_tag_keeps_the_gap(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # O8 — Prices: an unconfirmed tag is no price, and one doubtful tag unsettles the group
    evidence = chart(tag(GREEN, "1.0"), tag(GREEN, "2.0", confirmed=False))
    fact = take_change(PROFILE.interpret(sample[message_id], evidence))
    assert fact.gaps == (LEVELS_GAP,)
    assert all(item.price is None for item in fact.levels)


def test_a_short_takes_its_green_tags_in_descending_order() -> None:
    # O8 — Prices
    # O13a — «разделил тейк пополам»: the first half takes the tag nearest the entry
    obs = hand_built("#xrp_s_16 - разделил тейк пополам")
    evidence = chart(tag(GREEN, "1.5"), tag(GREEN, "2.5"))
    fact = take_change(PROFILE.interpret(obs, evidence))
    assert fact.levels == (
        level("2.5", HALF, "divided take"),
        level("1.5", HALF, "divided take"),
    )
    assert fact.gaps == ()


def test_a_short_last_take_takes_the_lowest_green_tag() -> None:
    # O8 — Prices
    obs = hand_built("#tia_s_4 - Последний ТП поднял повыше (см. скрин)")
    evidence = chart(tag(GREEN, "0.9"), tag(GREEN, "0.7"), tag(GREEN, "0.8"))
    fact = take_change(PROFILE.interpret(obs, evidence))
    assert fact.levels == (level("0.7", Fraction(1), "remainder"),)
    assert fact.gaps == ()


@pytest.mark.parametrize("colour", [PURPLE, RED])
def test_a_last_take_row_without_a_green_tag_keeps_the_gap(
    sample: dict[int, MessageObservation], colour: tuple[int, int, int]
) -> None:
    # O8 — Prices: only the green tags are read as takes
    fact = take_change(PROFILE.interpret(sample[9111], chart(tag(colour, "0.5"))))
    assert fact.gaps == (LEVELS_GAP,)
    assert fact.levels == (level(None, Fraction(1), "remainder"),)
