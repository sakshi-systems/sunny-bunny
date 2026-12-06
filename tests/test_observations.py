from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

import pytest

from analyst.domain.channel import Media, SourceObservation

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=UTC)


def observation(**changes: Any) -> SourceObservation:
    fields: dict[str, Any] = {"source": "export", "message_id": 8700, "time": TIME, "text": "Отложка"}
    fields.update(changes)
    return SourceObservation(**fields)


def test_observation_is_immutable() -> None:
    base = observation()

    with pytest.raises(AttributeError, match="cannot assign to field 'text'"):
        setattr(base, "text", "changed")

    revised = observation(message_id=8701)
    assert base.message_id == 8700
    assert revised.message_id == 8701
    assert base != revised


def test_defaults_carry_no_media_relationships_or_revision_markers() -> None:
    base = observation()

    assert base.source == "export"
    assert base.photo is None
    assert base.reply_to is None
    assert base.joined is False
    assert base.edited is False
    assert base.deleted is False
    media: Media = base.media
    assert media == "none"


def test_time_must_carry_an_offset() -> None:
    with pytest.raises(ValueError, match="time must carry a UTC offset"):
        observation(time=datetime(2026, 1, 5, 20, 21, 32))


def test_message_id_must_be_positive() -> None:
    with pytest.raises(ValueError, match="message_id must be positive"):
        observation(message_id=0)
    with pytest.raises(ValueError, match="message_id must be positive"):
        observation(message_id=-1083)


def test_deleted_observation_carries_no_content() -> None:
    deleted = observation(deleted=True, text=None)

    assert deleted.deleted is True
    assert deleted.text is None
    assert deleted.media == "none"


@pytest.mark.parametrize(
    "changes",
    [
        {"deleted": True},
        {"deleted": True, "photo": "photos/photo_1.jpg", "media": "photo"},
        {"deleted": True, "media": "voice"},
    ],
)
def test_deleted_observation_with_content_is_rejected(changes: Mapping[str, Any]) -> None:
    with pytest.raises(ValueError, match="a deleted observation carries no content"):
        observation(**changes)


def test_edited_marker_is_kept_with_the_revision() -> None:
    edited = observation(edited=True, text="Отложка, на 2 СП")

    assert edited.edited is True
    assert edited.text == "Отложка, на 2 СП"
