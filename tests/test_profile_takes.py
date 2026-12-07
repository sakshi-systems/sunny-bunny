from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from profile_oracle import CaseMessage, assert_matches, read_cases

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import Content, Fact, MessageObservation
from analyst.domain.signals import Level, Uncertainty
from analyst.profiles.traders_team.gaps import (
    CHART_NOT_SETTLED,
    EXECUTION_KIND_NOT_STATED,
)
from analyst.profiles.traders_team.profile import TradersTeamProfile
from analyst.profiles.traders_team.reading import read
from analyst.profiles.traders_team.rows.takes import TAKE_ROWS

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
KIND_GAP = (Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),)
# O8 — Prices: one reason for an element the chart does not settle
LEVELS_GAP = (Uncertainty("levels", CHART_NOT_SETTLED),)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


@pytest.fixture(scope="module")
def cases() -> dict[int, CaseMessage]:
    return read_cases()


def hand_built(text: str | None) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, None),
        reply_to=None,
    )


def partial_takes(observation: MessageObservation) -> tuple[Fact, ...]:
    return tuple(
        fact for fact in read(observation) if fact.action_class == "partial take"
    )


def take_level_changes(observation: MessageObservation) -> tuple[Fact, ...]:
    return tuple(
        fact for fact in read(observation) if fact.action_class == "take-level change"
    )


def only_take(observation: MessageObservation) -> Fact:
    facts = partial_takes(observation)
    assert len(facts) == 1
    return facts[0]


def only_level(fact: Fact) -> Level:
    assert len(fact.levels) == 1
    return fact.levels[0]


def test_take_with_a_price_and_a_fraction_of_the_position(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O14 — «закрыл 2/3 позы» is two thirds of the position, the price from «по 97000$»
    obs = sample[8702]
    facts = partial_takes(obs)
    fact = only_take(obs)
    level = only_level(fact)
    assert level.role == "take"
    assert level.price == Decimal(97000)
    assert level.share == Fraction(2, 3)
    assert level.share_base == "position"
    assert fact.execution_kind == "not stated"
    assert fact.gaps == KIND_GAP
    assert fact.size is None
    assert fact.stop is None
    assert_matches(obs, facts, cases[8702])


def test_take_of_two_thirds_of_the_position(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O14 — a fraction states a share of the position
    obs = sample[9111]
    fact = only_take(obs)
    level = only_level(fact)
    assert level.share == Fraction(2, 3)
    assert level.share_base == "position"
    assert level.price is None
    assert_matches(obs, partial_takes(obs), cases[9111])


def test_take_of_a_percent_names_no_size_for_the_purchase(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O14 — exit percent 2.4 in message 8936 (2026-11-30): «80% позы» is 4/5 of the
    # position, and the «на 3 СП» of the purchase gives the take no size
    obs = sample[8936]
    fact = only_take(obs)
    level = only_level(fact)
    assert level.share == Fraction(4, 5)
    assert level.share_base == "position"
    assert level.price is None
    assert fact.size is None
    assert_matches(obs, partial_takes(obs), cases[8936])


@pytest.mark.parametrize("message_id", [9227, 9087])
def test_take_of_a_third_is_a_third_of_the_position(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # O2 — Shares: «треть» is 1/3 of the position
    obs = sample[message_id]
    fact = only_take(obs)
    level = only_level(fact)
    assert level.share == Fraction(1, 3)
    assert level.share_base == "position"
    assert_matches(obs, partial_takes(obs), cases[message_id])


def test_take_of_half_of_the_remainder(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O2 — Shares: «половину остатка» is half of the remainder
    obs = sample[8948]
    fact = only_take(obs)
    level = only_level(fact)
    assert level.share == Fraction(1, 2)
    assert level.share_base == "remainder"
    assert_matches(obs, partial_takes(obs), cases[8948])


def test_take_closed_by_hand_is_a_market_take_with_no_levels(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O9 — «первый тейк закрыл вручную»: a take at market, with no level stated
    obs = sample[8776]
    fact = only_take(obs)
    assert fact.execution_kind == "market"
    assert fact.levels == ()
    assert fact.gaps == ()
    assert_matches(obs, partial_takes(obs), cases[8776])


def test_percent_share_is_exact() -> None:
    # O14 — the percent is kept as an exact fraction: 25% is 1/4
    level = only_level(only_take(hand_built("#x_l_1 - закрыл 25% позы")))
    assert level.share == Fraction(1, 4)
    assert level.share_base == "position"


def test_half_of_the_remainder_keeps_its_base() -> None:
    # O2 — Shares: a share keeps its stated base; «остатка» turns position into remainder
    remainder = only_level(only_take(hand_built("#x_l_1 - закрыл половину остатка")))
    position = only_level(only_take(hand_built("#x_l_1 - закрыл половину")))
    assert remainder.share == Fraction(1, 2)
    assert remainder.share_base == "remainder"
    assert position.share == Fraction(1, 2)
    assert position.share_base == "position"


def test_comma_price_reads_as_a_decimal_point() -> None:
    # The ⟨price⟩ slot takes a comma between digits; it reads as the decimal point
    level = only_level(only_take(hand_built("#x_l_1 - закрыл половину по 0,45$")))
    assert level.price == Decimal("0.45")
    assert level.share == Fraction(1, 2)


def test_zero_denominator_states_no_share() -> None:
    # A zero ⟨M⟩ states no share: the fact carries no take level and read does not raise
    fact = only_take(hand_built("#x_l_1 - закрыл 1/0"))
    assert fact.levels == ()
    assert fact.gaps == KIND_GAP


def interpreted_facts(observation: MessageObservation) -> tuple[Fact, ...]:
    outcome = TradersTeamProfile().interpret(observation)
    assert isinstance(outcome, tuple)
    return outcome


def assert_two_halves(fact: Fact, base: str) -> None:
    assert len(fact.levels) == 2
    for level in fact.levels:
        assert level.role == "take"
        assert level.price is None
        assert level.share == Fraction(1, 2)
        assert level.share_base == base
    assert fact.execution_kind is None
    assert fact.size is None
    assert fact.stop is None
    assert fact.gaps == LEVELS_GAP


@pytest.mark.parametrize("message_id, tag", [(8757, "hype_l_8"), (8792, "xrp_l_16")])
def test_dividing_a_take_gives_two_halves_of_the_divided_take(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
    tag: str,
) -> None:
    # O13a — «разделил тейк пополам»: two takes, each half of the take being divided
    obs = sample[message_id]
    facts = interpreted_facts(obs)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.action_class == "take-level change"
    assert getattr(fact.reference, "tag", None) == tag
    assert_two_halves(fact, "divided take")
    assert_matches(obs, facts, cases[message_id])


def test_splitting_into_two_takes_gives_two_halves_of_the_position(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O13 — «выставил 2 равных тейка» on a split: two takes of half the position each
    obs = sample[8763]
    facts = interpreted_facts(obs)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.action_class == "take-level change"
    assert getattr(fact.reference, "tag", None) == "rose_l_8"
    assert_two_halves(fact, "position")
    assert_matches(obs, facts, cases[8763])


def test_two_equal_takes_give_two_halves_of_the_position(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O3 — БУ and negation scope, where 8793 rests, and O13: «выставил 2 равных
    # тейка» is two takes of half the position each
    obs = sample[8793]
    facts = interpreted_facts(obs)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.action_class == "take-level change"
    assert getattr(fact.reference, "tag", None) == "sol_l_24"
    assert_two_halves(fact, "position")
    assert_matches(obs, facts, cases[8793])


def test_take_raised_on_the_chart_follows_the_partial_take(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O8 — Prices: «Последний ТП поднял повыше (см. скрин)» leaves the levels on the chart
    obs = sample[8948]
    facts = interpreted_facts(obs)
    assert [fact.action_class for fact in facts] == ["partial take", "take-level change"]
    assert [getattr(fact.reference, "tag", None) for fact in facts] == [
        "aero_l_1",
        "aero_l_1",
    ]
    change = facts[1]
    level = only_level(change)
    assert level.price is None
    assert level.share == Fraction(1)
    assert level.share_base == "remainder"
    assert change.gaps == LEVELS_GAP
    assert_matches(obs, facts, cases[8948])


@pytest.mark.parametrize(
    "message_id, expected", [(8702, Decimal(103890)), (8936, Decimal(77690))]
)
def test_take_on_the_remainder_states_its_price(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
    expected: Decimal,
) -> None:
    # O8 — Prices: the take placed on the remainder is at the stated price
    obs = sample[message_id]
    changes = take_level_changes(obs)
    assert len(changes) == 1
    level = only_level(changes[0])
    assert level.role == "take"
    assert level.price == expected
    assert level.share == Fraction(1)
    assert level.share_base == "remainder"
    assert changes[0].gaps == ()
    assert changes[0].execution_kind is None
    assert_matches(obs, partial_takes(obs) + changes, cases[message_id])


def test_take_on_the_remainder_raised_on_the_chart_has_no_price(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O8 — Prices: «поднял тейк повыше (см. скрин)» leaves the levels on the chart
    obs = sample[9111]
    changes = take_level_changes(obs)
    assert len(changes) == 1
    level = only_level(changes[0])
    assert level.price is None
    assert level.share == Fraction(1)
    assert level.share_base == "remainder"
    assert changes[0].gaps == LEVELS_GAP
    assert_matches(obs, partial_takes(obs) + changes, cases[9111])


@pytest.mark.parametrize(
    "wording",
    [
        "На остаток поднял тейк повыше (см. скрин)",
        "Последний ТП поднял повыше (см. скрин)",
    ],
)
def test_chart_wordings_span_their_bracket_and_point(wording: str) -> None:
    # The point of «см.» ends no clause, and the wording spans its bracket
    rows = [row for row in TAKE_ROWS if row.wording == wording]
    assert len(rows) == 1
    assert rows[0].pattern.fullmatch(wording) is not None
    header = "#x_l_1 - закрыл половину остатка\n\n"
    shortened = hand_built(header + wording.removesuffix(")"))
    assert take_level_changes(shortened) == ()
    full = hand_built(header + wording)
    changes = take_level_changes(full)
    assert len(changes) == 1
    assert getattr(changes[0].reference, "tag", None) == "x_l_1"
    assert isinstance(TradersTeamProfile().interpret(full), tuple)
