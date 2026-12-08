from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from profile_oracle import CaseMessage, assert_matches, read_cases

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    Content,
    Fact,
    FactStop,
    MessageObservation,
    ReplyReference,
    TagReference,
)
from analyst.profiles.traders_team.profile import TradersTeamProfile
from analyst.profiles.traders_team.reading import read

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
CITED = (8702, 8703, 8776, 8936, 9087, 9090, 9111, 9227, 9274)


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


def interpreted_facts(observation: MessageObservation) -> tuple[Fact, ...]:
    outcome = TradersTeamProfile().interpret(observation)
    assert isinstance(outcome, tuple)
    return outcome


def of_class(facts: tuple[Fact, ...], action_class: str) -> tuple[Fact, ...]:
    return tuple(fact for fact in facts if fact.action_class == action_class)


@pytest.mark.parametrize("message_id", [8702, 8776, 9111])
def test_stop_wording_moves_the_stop_to_breakeven(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # O3 — БУ and negation scope: «Стоп в БУ» moves the stop to the entry
    obs = sample[message_id]
    facts = interpreted_facts(obs)
    assert facts[-1].action_class == "stop move to breakeven"
    assert len(of_class(facts, "stop move to breakeven")) == 1
    fact = facts[-1]
    assert isinstance(fact.reference, TagReference)
    assert fact.reference == facts[0].reference
    assert fact.stop == FactStop("breakeven", None)
    assert fact.levels == ()
    assert_matches(obs, facts, cases[message_id])


@pytest.mark.parametrize("message_id", [9087, 9227])
def test_without_breakeven_suppresses_the_move(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # O3 — БУ and negation scope: the take is made and the stop does not move
    obs = sample[message_id]
    facts = interpreted_facts(obs)
    assert facts[0].action_class == "partial take"
    suppressions = of_class(facts, "breakeven suppression")
    assert len(suppressions) == 1
    assert facts.index(suppressions[0]) > 0
    assert suppressions[0].stop is None
    assert suppressions[0].levels == ()
    assert_matches(obs, facts, cases[message_id])


def test_stop_with_a_price_is_one_clause(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O3 — БУ and negation scope: «Стоп в БУ, на 64330$» states the level
    obs = sample[8936]
    facts = interpreted_facts(obs)
    moves = of_class(facts, "stop move to breakeven")
    assert len(moves) == 1
    assert moves[0].stop == FactStop("breakeven", Decimal(64330))
    assert_matches(obs, facts, cases[8936])


def test_breakeven_price_on_a_reply_sets_the_stop(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O3 — БУ and negation scope: «БУ на 86230 имеется ввиду» answers a message
    obs = sample[8703]
    facts = interpreted_facts(obs)
    assert len(facts) == 1
    assert facts[0].action_class == "stop set"
    assert facts[0].reference == ReplyReference(8702)
    assert facts[0].stop == FactStop("breakeven", Decimal(86230))
    assert facts[0].levels == ()
    assert_matches(obs, facts, cases[8703])


@pytest.mark.parametrize("message_id", [9090, 9274])
def test_stop_out_exits_the_remainder(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # O15 — «вышла в ноль» (2026-11-30, point 2): a position stopped out at БУ
    obs = sample[message_id]
    facts = interpreted_facts(obs)
    stop_outs = of_class(facts, "stop-out")
    assert len(stop_outs) == 1
    fact = stop_outs[0]
    assert fact.stop == FactStop("breakeven", None)
    assert len(fact.levels) == 1
    level = fact.levels[0]
    assert level.role == "exit"
    assert level.price is None
    assert level.share == Fraction(1)
    assert level.share_base == "remainder"
    assert_matches(obs, facts, cases[message_id])


@pytest.mark.parametrize("wording", ["#x_l_1 - СЛ в БУ", "#x_l_1 - Стоп в ГП"])
def test_owner_terms_read_as_stop_and_breakeven(wording: str) -> None:
    # O4 — Vocabulary absent from the sample: «СЛ» is a stop and «ГП» is БУ
    facts = interpreted_facts(hand_built(wording))
    assert len(facts) == 1
    assert facts[0].action_class == "stop move to breakeven"
    assert facts[0].stop == FactStop("breakeven", None)


def test_owner_phrase_for_a_held_stop_is_a_suppression() -> None:
    # O3 — БУ and negation scope: «Стоп в БУ пока что НЕ» is «Без БУ»
    facts = interpreted_facts(hand_built("#x_l_1 - Стоп в БУ пока что НЕ"))
    assert [fact.action_class for fact in facts] == ["breakeven suppression"]


def test_longer_suppression_wording_wins_over_its_prefix() -> None:
    # O3 — БУ and negation scope: «пока что» adds nothing to «Без БУ»
    facts = interpreted_facts(hand_built("#x_l_1 - Без БУ пока что"))
    assert [fact.action_class for fact in facts] == ["breakeven suppression"]


def test_no_fact_carries_a_stop_of_kind_none(
    sample: dict[int, MessageObservation],
) -> None:
    # O3 — БУ and negation scope: no wording states «no stop» as a stop
    for message_id in CITED:
        for fact in read(sample[message_id]):
            assert fact.stop is None or fact.stop.kind != "none"
