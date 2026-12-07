from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from profile_oracle import CaseMessage, assert_matches, read_cases

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    BulkReference,
    Content,
    Fact,
    MessageObservation,
    TagReference,
)
from analyst.profiles.traders_team.profile import TradersTeamProfile

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)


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


def only_exit(facts: tuple[Fact, ...]) -> Fact:
    exits = of_class(facts, "final exit")
    assert len(exits) == 1
    return exits[0]


@pytest.mark.parametrize("message_id", [9014, 9020, 8967, 8766, 8807, 8863])
def test_exit_at_the_market_closes_the_position(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: the trader's «вышел» closes by hand
    # at the market; O15 — «вышла в ноль»: the reading «в ноль» is a break-even exit
    obs = sample[message_id]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert fact.size is None
    assert fact.stop is None
    assert len(fact.levels) == 1
    level = fact.levels[0]
    assert level.role == "exit"
    assert level.price is None
    assert level.share == Fraction(1)
    assert level.share_base == "position"
    assert_matches(obs, facts, cases[message_id])


def test_price_and_zero_qualifiers_complete_a_bare_exit(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «около ноля» makes the close market
    obs = sample[8794]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert not any(gap.element == "execution kind" for gap in fact.gaps)
    assert fact.levels[0].price == Decimal(2375)
    assert fact.levels[0].share_base == "position"
    assert_matches(obs, facts, cases[8794])


def test_zero_judgement_makes_the_close_market(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «считаю что в ноль» is «около ноля»
    obs = sample[9104]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert_matches(obs, facts, cases[9104])


def test_current_price_qualifier_sets_the_exit_price(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: a close at the current price is market
    obs = sample[8741]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert len(fact.levels) == 1
    assert fact.levels[0].price == Decimal(87900)
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "remainder"
    assert_matches(obs, facts, cases[8741])


def test_second_half_closed_at_zero_exits_the_remainder(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «закрыл в ноль» is the trader's market close
    obs = sample[9045]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "remainder"
    assert_matches(obs, facts, cases[9045])


def test_qualifier_only_line_reaches_the_exit_of_the_line_above(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: the qualifier line makes the exit market
    obs = sample[9103]
    facts = interpreted_facts(obs)
    fact = only_exit(facts)
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "remainder"
    assert_matches(obs, facts, cases[9103])


def test_bare_exit_keeps_the_gap_on_execution_kind() -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «вышел» alone does not state the kind
    fact = only_exit(interpreted_facts(hand_built("#x_l_1 - здесь вышел")))
    assert fact.execution_kind == "not stated"
    assert [gap.element for gap in fact.gaps] == ["execution kind"]
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "position"


def test_remainder_exit_keeps_the_gap_on_execution_kind() -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «закрыл остаток» alone does not state the kind
    fact = only_exit(interpreted_facts(hand_built("#x_l_1 - закрыл остаток")))
    assert fact.execution_kind == "not stated"
    assert [gap.element for gap in fact.gaps] == ["execution kind"]
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "remainder"


def test_longer_remainder_wording_wins_over_its_prefix() -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: «по текущим» states the market
    facts = interpreted_facts(hand_built("#x_l_1 - закрыл остаток по текущим"))
    fact = only_exit(facts)
    assert len(facts) == 1
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert fact.levels[0].share == Fraction(1)
    assert fact.levels[0].share_base == "remainder"


def test_closed_by_hand_is_a_market_exit_of_the_remainder() -> None:
    # O9 — «первый тейк закрыл вручную»: by hand is at the market
    fact = only_exit(interpreted_facts(hand_built("#x_l_1 - закрыл его руками")))
    assert fact.execution_kind == "market"
    assert fact.gaps == ()
    assert fact.levels[0].share_base == "remainder"


def test_listed_tags_closed_near_zero_give_a_market_exit_each(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O21 — «вышла в ноль» and «я вышел в ноль»: each listed deal closes at the market
    obs = sample[8870]
    facts = interpreted_facts(obs)
    exits = of_class(facts, "final exit")
    assert len(facts) == len(exits) == 3
    assert [fact.reference for fact in exits] == [
        TagReference("zro_l_2", "ZRO", "long"),
        TagReference("super_l_7", "SUPER", "long"),
        TagReference("theta_l_4", "THETA", "long"),
    ]
    for fact in exits:
        assert fact.execution_kind == "market"
        assert fact.gaps == ()
        assert fact.size is None
        assert fact.stop is None
        assert len(fact.levels) == 1
        level = fact.levels[0]
        assert level.role == "exit"
        assert level.price is None
        assert level.share == Fraction(1)
        assert level.share_base == "position"
    assert_matches(obs, facts, cases[8870])


def test_listed_longs_closed_at_a_loss_exit_the_remainder_of_each(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O16 — redundant closes (2026-11-30, point 4): the listed deals close, kind not stated
    obs = sample[9164]
    facts = interpreted_facts(obs)
    exits = of_class(facts, "final exit")
    assert len(facts) == len(exits) == 12
    assert [
        fact.reference.tag for fact in exits if isinstance(fact.reference, TagReference)
    ] == [
        "icp_l_4",
        "fil_l_4",
        "op_l_5",
        "atom_l_5",
        "dusk_l_8",
        "zec_l_14",
        "dash_l_9",
        "aero_l_4",
        "tia_l_5",
        "comp_l_4",
        "ondo_l_11",
        "sei_l_14",
    ]
    for fact in exits:
        assert fact.execution_kind == "not stated"
        assert [gap.element for gap in fact.gaps] == ["execution kind"]
        assert len(fact.levels) == 1
        assert fact.levels[0].share == Fraction(1)
        assert fact.levels[0].share_base == "remainder"
    assert_matches(obs, facts, cases[9164])


def only_bulk_exit(facts: tuple[Fact, ...]) -> Fact:
    assert len(facts) == 1
    fact = facts[0]
    assert fact.action_class == "bulk exit"
    assert fact.levels == ()
    assert fact.execution_kind == "not stated"
    assert [gap.element for gap in fact.gaps] == ["execution kind"]
    return fact


def test_longs_closed_except_the_listed_tickers_are_one_bulk_exit(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O7 — Bulk exits: the selector, tickers and side are asserted here, as the oracle skips them
    obs = sample[9277]
    facts = interpreted_facts(obs)
    fact = only_bulk_exit(facts)
    assert fact.reference == BulkReference(
        "tickers by exception",
        ("BTC", "ETH", "BNB", "XMR", "SOL", "ADA", "TRX", "AVAX"),
        "long",
    )
    assert_matches(obs, facts, cases[9277])


def test_longs_kept_only_for_one_ticker_are_one_bulk_exit(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O7 — Bulk exits: «оставил только» excepts the one ticker from the longs
    obs = sample[9025]
    facts = interpreted_facts(obs)
    fact = only_bulk_exit(facts)
    assert fact.reference == BulkReference("tickers by exception", ("ICP",), "long")
    assert_matches(obs, facts, cases[9025])


@pytest.mark.parametrize(
    "text",
    [
        "Закрыл все оставшиеся лонги, КРОМЕ: btc и eth",
        "Закрыл все оставшиеся лонги, КРОМЕ: btc И eth",
    ],
)
def test_excepted_tickers_split_on_and_in_either_case(text: str) -> None:
    # O7 — Bulk exits: the tickers follow the wording, uppercase, in the order written
    fact = only_bulk_exit(interpreted_facts(hand_built(text)))
    assert fact.reference == BulkReference(
        "tickers by exception", ("BTC", "ETH"), "long"
    )
