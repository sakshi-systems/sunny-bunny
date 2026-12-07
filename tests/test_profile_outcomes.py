from datetime import datetime, timezone
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    Photo,
    Poll,
)
from analyst.domain.signals import Outcome
from analyst.ports import ChannelProfileProtocol
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.profiles.traders_team.table import Row, compile_wording

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def hand_built(
    text: str | None, media: AbsentMedia | Poll | Photo | None = None
) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, media),
        reply_to=None,
    )


def test_voice_messages_are_no_signal_with_observation_identity(
    sample: dict[int, MessageObservation],
) -> None:
    # O11 — Voice messages
    for message_id in (8787, 9284):
        obs = sample[message_id]
        assert PROFILE.interpret(obs) == Outcome(
            "no signal", "voice message", obs.source, obs.message_id, obs.time
        )


def test_companion_label(sample: dict[int, MessageObservation]) -> None:
    # O10 — «среднесрочные лонги»
    outcome = PROFILE.interpret(sample[9280])
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("no signal", "companion label")


@pytest.mark.parametrize("message_id", [8806, 8941])
def test_commentary(sample: dict[int, MessageObservation], message_id: int) -> None:
    # O5 — Hedge semantics
    outcome = PROFILE.interpret(sample[message_id])
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("no signal", "commentary")


@pytest.mark.parametrize("message_id", [9015, 9118, 9165])
def test_absent_vocabulary_is_not_processed(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    # O4 — Vocabulary absent from the sample
    outcome = PROFILE.interpret(sample[message_id])
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("not processed", "outside the vocabulary")


@pytest.mark.parametrize(
    "media",
    [AbsentMedia("video"), AbsentMedia("file"), Poll("q", ("a",)), Photo("p.jpg")],
)
def test_text_less_message_other_than_voice_is_not_processed(
    media: AbsentMedia | Poll | Photo,
) -> None:
    # O11 — Voice messages: only the voice message is a no-signal outcome
    obs = hand_built(None, media)
    assert PROFILE.interpret(obs) == Outcome(
        "not processed", "outside the vocabulary", obs.source, obs.message_id, obs.time
    )


def test_text_less_message_without_media_is_not_processed() -> None:
    # O4 — Vocabulary absent from the sample
    outcome = PROFILE.interpret(hand_built(None))
    assert isinstance(outcome, Outcome)
    assert outcome.kind == "not processed"


def test_wording_matches_whole_words_only() -> None:
    # O10 — «среднесрочные лонги»: the row names the genitive plural only
    outcome = PROFILE.interpret(hand_built("среднесрочные"))
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("not processed", "outside the vocabulary")


def test_wording_ignores_letter_case() -> None:
    # O5 — Hedge semantics
    outcome = PROFILE.interpret(hand_built("Можно было и ПОДОЖДАТЬ"))
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("no signal", "commentary")


def test_profile_satisfies_port_and_is_stateless(
    sample: dict[int, MessageObservation],
) -> None:
    profile: ChannelProfileProtocol = TradersTeamProfile()
    obs = sample[8806]
    assert profile.interpret(obs) == profile.interpret(obs)


def test_wording_treats_yo_and_ye_alike() -> None:
    assert compile_wording("средняя ТВХ").search("срёдняя твх") is not None


def test_wording_capital_ye_matches_yo() -> None:
    assert compile_wording("ВСЕ").search("всё") is not None


@pytest.mark.parametrize(
    ("text", "expected"), [("по 2.5", "2.5"), ("по 2,5", "2,5"), ("по 82837$", "82837")]
)
def test_price_slot_is_one_number(text: str, expected: str) -> None:
    match = compile_wording("по ⟨price⟩").search(text)
    assert match is not None
    assert match.group("price") == expected


def test_unknown_slot_raises() -> None:
    with pytest.raises(ValueError, match="⟨n⟩"):
        compile_wording("по ⟨n⟩")


def test_outcome_row_requires_a_reason() -> None:
    with pytest.raises(ValueError, match="reason"):
        Row("среднесрочных", role="outcome", reference="none")


def test_non_outcome_row_rejects_a_reason() -> None:
    with pytest.raises(ValueError, match="reason"):
        Row("закрыл", role="action", reference="tag", reason="commentary")
