from datetime import datetime, timezone
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    MissedMessage,
    Photo,
    Poll,
    ReplyReference,
    TagReference,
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
    text: str | None,
    media: AbsentMedia | Poll | Photo | None = None,
    reply_to: int | None = None,
) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, media),
        reply_to=reply_to,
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
    reading = PROFILE.interpret(sample[message_id])
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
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


OUTSIDE = "outside the vocabulary"
VET = TagReference("vet_l_5", "VET", "long")


def missed(
    obs: MessageObservation, *references: TagReference | ReplyReference
) -> MissedMessage:
    return MissedMessage(
        Outcome("not processed", OUTSIDE, obs.source, obs.message_id, obs.time),
        references,
    )


def test_tag_opening_a_message_outside_the_vocabulary_is_its_reference() -> None:
    obs = hand_built("#vet_l_5 посмотрим что будет")
    assert PROFILE.interpret(obs) == missed(obs, VET)


def test_pinned_message_outside_the_vocabulary_yields_its_tag_once() -> None:
    obs = hand_built("📌 VET / USDT - 4H\n\nПосмотрим что будет дальше\n\n#vet_l_5")
    assert PROFILE.interpret(obs) == missed(obs, VET)


def test_opening_tag_is_carried_once_and_later_tags_follow_in_order() -> None:
    other = TagReference("ada_s_2", "ADA", "short")
    obs = hand_built(
        "#vet_l_5 посмотрим\nещё посмотрим\n#ada_s_2 тоже посмотрим\n"
        "#vet_l_5 снова\n\n#vet_l_5 #ada_s_2"
    )
    assert PROFILE.interpret(obs) == missed(obs, VET, other)


def test_lone_tag_line_under_no_row_adds_no_tag() -> None:
    obs = hand_built("#vet_l_5 посмотрим\n\n#ada_s_2")
    assert PROFILE.interpret(obs) == missed(obs, VET)


def test_tag_inside_a_line_is_not_a_reference() -> None:
    obs = hand_built("по #btc_l_1 посмотрим")
    assert PROFILE.interpret(obs) == Outcome(
        "not processed", OUTSIDE, obs.source, obs.message_id, obs.time
    )


def test_tag_inside_a_line_leaves_the_reply_as_the_reference() -> None:
    obs = hand_built("по #btc_l_1 посмотрим", reply_to=42)
    assert PROFILE.interpret(obs) == missed(obs, ReplyReference(42))


def test_sample_reply_without_a_tag_yields_the_reply(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[8920]
    assert PROFILE.interpret(obs) == missed(obs, ReplyReference(8915))


def test_sample_tag_inside_a_line_is_not_read_beside_the_opening_one(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[9202]
    assert PROFILE.interpret(obs) == missed(obs, TagReference("ltc_l_8", "LTC", "long"))


def test_tagless_reply_yields_the_reply() -> None:
    obs = hand_built("посмотрим что будет", reply_to=42)
    assert PROFILE.interpret(obs) == missed(obs, ReplyReference(42))


def test_opening_tag_wins_over_the_reply() -> None:
    obs = hand_built("#vet_l_5 посмотрим", reply_to=42)
    assert PROFILE.interpret(obs) == missed(obs, VET)


def test_message_naming_nothing_stays_a_bare_outcome() -> None:
    obs = hand_built("посмотрим что будет")
    assert PROFILE.interpret(obs) == Outcome(
        "not processed", OUTSIDE, obs.source, obs.message_id, obs.time
    )


@pytest.mark.parametrize("message_id", [8712, 9173, 8957, 8811])
def test_list_of_tags_under_no_row_leaves_a_bare_outcome(
    sample: dict[int, MessageObservation], message_id: int
) -> None:
    obs = sample[message_id]
    assert PROFILE.interpret(obs) == Outcome(
        "not processed", OUTSIDE, obs.source, obs.message_id, obs.time
    )


def test_listed_tags_row_names_each_listed_deal_in_order(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[8734]
    assert PROFILE.interpret(obs) == missed(
        obs,
        TagReference("zen_l_1", "ZEN", "long"),
        TagReference("dash_l_5", "DASH", "long"),
        TagReference("h_l_1", "H", "long"),
        TagReference("at_l_1", "AT", "long"),
    )


def test_pin_ending_tag_is_named_through_the_fact_it_yields(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[8984]
    assert PROFILE.interpret(obs) == missed(obs, TagReference("flow_l_3", "FLOW", "long"))


def test_closing_list_under_no_row_leaves_the_reply_as_the_reference(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[9171]
    assert PROFILE.interpret(obs) == missed(obs, ReplyReference(9164))


def test_voice_and_commentary_stay_bare_outcomes_when_tagged(
    sample: dict[int, MessageObservation],
) -> None:
    assert isinstance(PROFILE.interpret(sample[8806]), Outcome)
    obs = hand_built("#vet_l_5 можно было и подождать", reply_to=42)
    assert PROFILE.interpret(obs) == Outcome(
        "no signal", "commentary", obs.source, obs.message_id, obs.time
    )
    voice = hand_built(None, AbsentMedia("voice message"), reply_to=42)
    assert PROFILE.interpret(voice) == Outcome(
        "no signal", "voice message", voice.source, voice.message_id, voice.time
    )


@pytest.mark.parametrize(
    ("message_id", "reference"),
    [
        (8918, TagReference("aero_l_1", "AERO", "long")),
        (9077, TagReference("dusk_l_7", "DUSK", "long")),
    ],
)
def test_sample_missed_message_yields_its_tag(
    sample: dict[int, MessageObservation],
    message_id: int,
    reference: TagReference,
) -> None:
    obs = sample[message_id]
    assert PROFILE.interpret(obs) == missed(obs, reference)


def test_interpreting_twice_gives_equal_results(
    sample: dict[int, MessageObservation],
) -> None:
    obs = sample[8920]
    assert PROFILE.interpret(obs) == PROFILE.interpret(obs)
