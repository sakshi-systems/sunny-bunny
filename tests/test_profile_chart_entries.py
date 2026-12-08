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
from analyst.profiles.traders_team.gaps import (
    ACTION_CLASS_NOT_STATED,
    CHART_NOT_SETTLED,
    EXECUTION_KIND_NOT_STATED,
)

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()

PURPLE = (242, 2, 251)
GREEN = (13, 252, 4)
RED = (251, 18, 3)
SALMON = (223, 102, 101)
MUTED_GREEN = (105, 168, 79)
WHITE = (255, 255, 255)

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


def take(price: str) -> Level:
    return Level("take", Decimal(price), None, None)


LONG_CHART = (
    tag(PURPLE, "0.006244"),
    tag(GREEN, "0.008815"),
    tag(RED, "0.003720"),
)


def long_fact(evidence: ChartEvidence | None) -> Fact:
    return only_fact(PROFILE.interpret(hand_built(pinned("Отложка")), evidence))


def short_fact(evidence: ChartEvidence | None) -> Fact:
    obs = hand_built(pinned("Отложка", tag="#vet_s_5"))
    return only_fact(PROFILE.interpret(obs, evidence))


def test_deferred_entry_takes_levels_and_stop_from_the_chart(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices
    fact = only_fact(PROFILE.interpret(sample[8700], chart(*LONG_CHART)))
    assert fact.action_class == "deferred entry"
    assert fact.levels == (entry("0.006244"), take("0.008815"))
    assert fact.stop == FactStop("triggered", Decimal("0.003720"))
    assert fact.gaps == ()
    assert fact.execution_kind == "limit"
    assert (fact.size, fact.timeframe) == (None, "1D")


def test_stop_on_the_wrong_side_keeps_the_stop_gap(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices: a red tag above a long's entry is no stop
    evidence = chart(tag(PURPLE, "0.006244"), tag(GREEN, "0.008815"), tag(RED, "0.007"))
    fact = only_fact(PROFILE.interpret(sample[8700], evidence))
    assert fact.levels == (entry("0.006244"), take("0.008815"))
    assert fact.stop is None
    assert fact.gaps == (STOP_GAP,)


def test_hedge_short_fills_downward_and_keeps_its_other_gaps(
    sample: dict[int, MessageObservation],
) -> None:
    # O5 — Hedge semantics; O8 — Prices
    evidence = chart(
        tag(PURPLE, "26.420"),
        tag(GREEN, "21.170"),
        tag(GREEN, "16.611"),
        tag(RED, "36.210"),
    )
    fact = only_fact(PROFILE.interpret(sample[8808], evidence))
    assert fact.action_class == "entry"
    assert fact.levels == (entry("26.420"), take("21.170"), take("16.611"))
    assert fact.stop == FactStop("triggered", Decimal("36.210"))
    assert fact.gaps == (
        Uncertainty("action class", ACTION_CLASS_NOT_STATED),
        Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),
    )
    assert fact.execution_kind == "not stated"


def test_market_entry_fills_like_a_deferred_entry(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices
    fact = only_fact(PROFILE.interpret(sample[8720], chart(*LONG_CHART)))
    assert fact.action_class == "market entry"
    assert fact.levels == (entry("0.006244"), take("0.008815"))
    assert fact.stop == FactStop("triggered", Decimal("0.003720"))
    assert fact.gaps == ()
    assert fact.execution_kind == "market"


def test_long_orders_entries_down_and_takes_up() -> None:
    # O8 — Prices: entries run from the current price outward, takes from the entry outward
    evidence = chart(
        tag(PURPLE, "5.0"),
        tag(PURPLE, "6.0"),
        tag(GREEN, "9.0"),
        tag(GREEN, "8.0"),
        tag(RED, "4.0"),
    )
    fact = long_fact(evidence)
    assert fact.levels == (entry("6.0"), entry("5.0"), take("8.0"), take("9.0"))
    assert fact.stop == FactStop("triggered", Decimal("4.0"))


def test_short_orders_entries_up_and_takes_down() -> None:
    # O8 — Prices
    evidence = chart(
        tag(PURPLE, "6.0"),
        tag(PURPLE, "5.0"),
        tag(GREEN, "3.0"),
        tag(GREEN, "4.0"),
        tag(RED, "7.0"),
    )
    fact = short_fact(evidence)
    assert fact.levels == (entry("5.0"), entry("6.0"), take("4.0"), take("3.0"))
    assert fact.stop == FactStop("triggered", Decimal("7.0"))


def test_stop_must_lie_beyond_every_entry_of_a_long() -> None:
    # O8 — Prices: the loss side is measured against the lowest entry
    evidence = chart(
        tag(PURPLE, "5.0"), tag(PURPLE, "6.0"), tag(GREEN, "9.0"), tag(RED, "5.5")
    )
    fact = long_fact(evidence)
    assert fact.stop is None
    assert fact.gaps == (STOP_GAP,)


def test_stop_must_lie_beyond_every_entry_of_a_short() -> None:
    # O8 — Prices: the loss side is measured against the highest entry
    evidence = chart(
        tag(PURPLE, "5.0"), tag(PURPLE, "6.0"), tag(GREEN, "3.0"), tag(RED, "5.5")
    )
    fact = short_fact(evidence)
    assert fact.stop is None
    assert fact.gaps == (STOP_GAP,)


@pytest.mark.parametrize(
    "reds",
    [
        (tag(RED, "0.003720"), tag(RED, "0.003")),
        (tag(RED, "0.003720", confirmed=False),),
        (),
    ],
    ids=["two red tags", "unconfirmed red tag", "no red tag"],
)
def test_a_red_group_that_is_not_one_confirmed_tag_leaves_the_stop_gap(
    reds: tuple[PriceTag, ...],
) -> None:
    # O8 — Prices
    fact = long_fact(chart(tag(PURPLE, "0.006244"), tag(GREEN, "0.008815"), *reds))
    assert fact.levels == (entry("0.006244"), take("0.008815"))
    assert fact.stop is None
    assert fact.gaps == (STOP_GAP,)


@pytest.mark.parametrize(
    "greens",
    [(), (tag(GREEN, "0.008815", confirmed=False),)],
    ids=["no green tag", "unconfirmed green tag"],
)
def test_an_unsettled_green_group_leaves_both_gaps(
    greens: tuple[PriceTag, ...],
) -> None:
    # O8 — Prices: the stop waits for the levels
    fact = long_fact(chart(tag(PURPLE, "0.006244"), *greens, tag(RED, "0.003720")))
    assert fact.levels == ()
    assert fact.stop is None
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


def test_an_unconfirmed_tag_unsettles_the_whole_group() -> None:
    # O8 — Prices: one doubtful tag beside confirmed ones
    evidence = chart(
        tag(PURPLE, "0.006244"),
        tag(GREEN, "0.008815"),
        tag(GREEN, "0.009", confirmed=False),
        tag(RED, "0.003720"),
    )
    fact = long_fact(evidence)
    assert (fact.levels, fact.stop) == ((), None)
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


def test_a_purple_tag_whose_text_does_not_parse_leaves_both_gaps() -> None:
    # O8 — Prices: text that is not a price settles nothing, even marked confirmed
    evidence = chart(
        tag(PURPLE, "0.006244"),
        tag(PURPLE, "8.2a"),
        tag(GREEN, "0.008815"),
        tag(RED, "0.003720"),
    )
    fact = long_fact(evidence)
    assert (fact.levels, fact.stop) == ((), None)
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


@pytest.mark.parametrize(
    "extra",
    [tag(SALMON, "0.0061"), tag(MUTED_GREEN, "0.0062"), tag(WHITE, "0.0063")],
    ids=["salmon", "muted green", "no class"],
)
def test_tags_of_no_read_class_change_nothing(extra: PriceTag) -> None:
    # O18 — the blue zone of message 8779: only the five classes are tags of a level
    assert long_fact(chart(*LONG_CHART, extra)) == long_fact(chart(*LONG_CHART))


@pytest.mark.parametrize(
    "extra",
    [tag(SALMON, "0.0061"), tag(MUTED_GREEN, "0.0062"), tag(WHITE, "0.0063")],
    ids=["salmon", "muted green", "no class"],
)
def test_a_tag_of_no_read_class_settles_no_group(extra: PriceTag) -> None:
    # O18 — the blue zone of message 8779
    fact = long_fact(chart(tag(PURPLE, "0.006244"), extra, tag(RED, "0.003720")))
    assert (fact.levels, fact.stop) == ((), None)
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


def test_two_axes_hold_several_charts_and_settle_nothing() -> None:
    # O8 — Prices: every chart element stays a gap
    evidence = chart(
        tag(PURPLE, "0.006244"),
        tag(GREEN, "0.008815", axis=1),
        tag(RED, "0.003720"),
    )
    fact = long_fact(evidence)
    assert (fact.levels, fact.stop) == ((), None)
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


@pytest.mark.parametrize("evidence", [ChartEvidence(()), None], ids=["empty", "none"])
def test_no_usable_evidence_leaves_every_gap(evidence: ChartEvidence | None) -> None:
    # O8 — Prices
    fact = long_fact(evidence)
    assert (fact.levels, fact.stop) == ((), None)
    assert fact.gaps == (LEVELS_GAP, STOP_GAP)


def test_evidence_that_settles_no_group_leaves_the_reading_as_it_is(
    sample: dict[int, MessageObservation],
) -> None:
    # O8 — Prices
    obs = sample[8700]
    plain = PROFILE.interpret(obs)
    assert isinstance(plain, tuple)
    assert plain
    evidence = chart(
        tag(PURPLE, "0.006244", confirmed=False),
        tag(GREEN, "0.008815", confirmed=False),
        tag(RED, "0.003720", confirmed=False),
    )
    assert PROFILE.interpret(obs, evidence) == plain
