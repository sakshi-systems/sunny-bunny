from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import Content, MessageObservation, TagReference
from analyst.profiles.traders_team.reading import read

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def hand_built(text: str) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, None),
        reply_to=None,
    )


def test_half_of_the_remainder_below_a_tagged_line_takes_its_tag(
    sample: dict[int, MessageObservation],
) -> None:
    # O2 — Shares: «половину остатка» is half of the remainder, for the tag the line above opens with
    facts = read(sample[8947])
    assert len(facts) == 1
    fact = facts[0]
    assert fact.action_class == "partial take"
    assert isinstance(fact.reference, TagReference)
    assert fact.reference.tag == "chr_l_5"
    assert len(fact.levels) == 1
    assert fact.levels[0].share == Fraction(1, 2)
    assert fact.levels[0].share_base == "remainder"


def test_third_of_the_position_below_a_tagged_line_takes_its_tag(
    sample: dict[int, MessageObservation],
) -> None:
    # O2 — Shares: «1/3 позы» is a third of the position, for the tag the line above opens with
    facts = [fact for fact in read(sample[9113]) if fact.action_class == "partial take"]
    assert len(facts) == 1
    fact = facts[0]
    assert isinstance(fact.reference, TagReference)
    assert fact.reference.tag == "xag_l_3"
    assert len(fact.levels) == 1
    assert fact.levels[0].share == Fraction(1, 3)
    assert fact.levels[0].share_base == "position"


def test_cancel_of_listed_pendings_adds_nothing_under_the_carried_tag(
    sample: dict[int, MessageObservation],
) -> None:
    # O22 — a cancel of a pending that never activated: the two listed tags are cancelled, and
    # no tag row on the lines below «#link_l_11 - …» adds a cancel for link_l_11
    facts = read(sample[8803])
    assert [fact.action_class for fact in facts] == ["pending cancel", "pending cancel"]
    assert [
        fact.reference.tag for fact in facts if isinstance(fact.reference, TagReference)
    ] == ["zec_l_10", "trx_l_9"]
    assert not any(
        isinstance(fact.reference, TagReference) and fact.reference.tag == "link_l_11"
        for fact in facts
    )


def test_wording_above_a_tagged_line_takes_no_tag() -> None:
    # O2 — Shares: a take wording on the first line has no tag above it, and a tag below it is not carried upward
    assert read(hand_built("закрыл половину\n#btc_l_1 - смотрю дальше")) == ()


def test_wording_above_a_lone_tag_line_takes_no_tag() -> None:
    # O2 — Shares: a lone tag line below a wording does not give the wording its tag
    assert read(hand_built("закрыл половину\n#btc_l_1")) == ()


def test_message_of_lone_tag_lines_with_a_closing_paragraph_reads_nothing(
    sample: dict[int, MessageObservation],
) -> None:
    # O2 — Shares: lone tag lines set no carried tag, so the paragraph below them has none
    assert read(sample[9119]) == ()


def test_wording_below_three_lone_tag_lines_takes_no_tag() -> None:
    # O2 — Shares: lone tag lines set no carried tag, so the wording below them has none
    assert read(hand_built("#btc_l_1\n#eth_l_1\n#sol_l_1\nзакрыл половину")) == ()


def test_blank_line_between_the_tagged_line_and_the_wording_keeps_the_tag() -> None:
    # O2 — Shares: blank lines do not touch the carried tag
    facts = read(hand_built("#btc_l_1 - смотрю\n\n\nзакрыл половину остатка"))
    assert len(facts) == 1
    assert isinstance(facts[0].reference, TagReference)
    assert facts[0].reference.tag == "btc_l_1"
    assert facts[0].action_class == "partial take"
