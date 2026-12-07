from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from profile_oracle import CaseMessage, assert_matches, read_cases

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    Content,
    Fact,
    MessageObservation,
    TagReference,
)
from analyst.domain.signals import Outcome, Uncertainty
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.profiles.traders_team.gaps import LEVELS_ON_CHART

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()
LEVELS_GAP = (Uncertainty("levels", LEVELS_ON_CHART),)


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


def only_fact(result: tuple[Fact, ...] | Outcome) -> Fact:
    assert not isinstance(result, Outcome)
    assert len(result) == 1
    return result[0]


def test_add_on_by_colour_is_a_limit_add_on(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O18 — the blue zone of 8779; O17 — the colour qualifier makes the add-on a limit
    obs = sample[8779]
    result = PROFILE.interpret(obs)
    fact = only_fact(result)
    assert fact.reference == TagReference("bnb_l_19", "BNB", "long")
    assert fact.action_class == "add-on"
    assert fact.execution_kind == "limit"
    assert fact.size == Decimal(2)
    assert fact.levels == ()
    assert fact.stop is None
    assert fact.timeframe is None
    assert fact.gaps == LEVELS_GAP
    assert (fact.source, fact.message_id, fact.time) == (
        obs.source,
        obs.message_id,
        obs.time,
    )
    assert_matches(obs, result, cases[8779])


def test_add_on_of_another_ticker_wording_accounts_for_the_remark_lines(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O18 — the yellow zone of 8804; O17 — on an add-on the colour qualifier gives kind limit
    obs = sample[8804]
    result = PROFILE.interpret(obs)
    assert isinstance(result, tuple)
    fact = only_fact(result)
    assert fact.reference == TagReference("btc_l_22", "BTC", "long")
    assert fact.action_class == "add-on"
    assert fact.execution_kind == "limit"
    assert fact.size == Decimal(3)
    assert_matches(obs, result, cases[8804])


@pytest.mark.parametrize(
    ("message_id", "tag", "ticker"),
    [(8701, "1000pepe_l_25", "1000PEPE"), (8768, "btc_l_23", "BTC")],
)
def test_pending_change_states_no_stop(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
    tag: str,
    ticker: str,
) -> None:
    # O17 — a changed pending is a limit; O24 — the chart arbitrates the level count
    obs = sample[message_id]
    result = PROFILE.interpret(obs)
    fact = only_fact(result)
    assert fact.reference == TagReference(tag, ticker, "long")
    assert fact.action_class == "pending change"
    assert fact.execution_kind == "limit"
    assert fact.stop is None
    assert fact.size is None
    assert fact.levels == ()
    assert fact.gaps == LEVELS_GAP
    assert_matches(obs, result, cases[message_id])


def test_pending_change_with_a_new_size(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O17 — a changed pending is a limit; O24 — the chart arbitrates the level count
    obs = sample[8774]
    result = PROFILE.interpret(obs)
    fact = only_fact(result)
    assert fact.reference == TagReference("eth_l_19", "ETH", "long")
    assert fact.action_class == "pending change"
    assert fact.execution_kind == "limit"
    assert fact.size == Decimal(3)
    assert fact.stop is None
    assert fact.gaps == LEVELS_GAP
    assert_matches(obs, result, cases[8774])


def test_add_on_ticker_slot_does_not_rename_the_deal() -> None:
    # The tag reference of the add-on row names the deal, whatever ticker the wording
    # carries; without a colour qualifier the add-on's kind stays unset
    fact = only_fact(PROFILE.interpret(hand_built("#btc_l_22 - доберу ETH еще")))
    assert fact.action_class == "add-on"
    assert fact.reference == TagReference("btc_l_22", "BTC", "long")
    assert fact.execution_kind is None
