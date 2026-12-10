"""The channel-independent observation type: the §1 invariants that hold whatever the source."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from analyst.domain.channel import (
    EDIT_TIME_UNKNOWN,
    FORWARD_ORIGIN_HIDDEN,
    PHOTO_FILE_MISSING,
    TIME_INTERPOLATED,
    MediaKind,
    MediaReference,
    SourceObservation,
)

SENT = datetime(2026, 1, 5, 14, 21, 32, tzinfo=UTC)


def observation(**overrides: object) -> SourceObservation:
    fields: dict[str, object] = {"source": "export", "id": 8700, "sent_at": SENT, "observed_at": SENT}
    fields.update(overrides)
    return SourceObservation.model_validate(fields)


def test_defaults_carry_the_contract_shape() -> None:
    base = observation()
    assert base.kind == "message"
    assert base.reply_to is None and base.text == "" and base.media == ()
    assert not base.forwarded and not base.edited and base.edited_at is None and not base.joined
    assert not base.context_only and base.markers == ()
    assert base.voice is False and base.photos == ()


def test_times_are_carried_in_aware_utc_whatever_the_source_zone() -> None:
    shown = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
    base = observation(sent_at=shown, observed_at=shown, edited_at=shown)
    assert base.sent_at == SENT and base.observed_at == SENT and base.edited_at == SENT
    assert base.sent_at.tzinfo == UTC


def test_naive_times_are_rejected() -> None:
    with pytest.raises(ValidationError, match="timezone-aware"):
        observation(sent_at=datetime(2026, 1, 5, 14, 21, 32))
    with pytest.raises(ValidationError, match="timezone-aware"):
        observation(edited_at=datetime(2026, 1, 6, 14, 21, 32))


def test_an_edit_whose_time_is_unknown_must_say_so() -> None:
    with pytest.raises(ValidationError, match=EDIT_TIME_UNKNOWN):
        observation(edited=True)
    marked = observation(edited=True, markers=(EDIT_TIME_UNKNOWN,))
    assert marked.edited is True and marked.edited_at is None
    timed = observation(edited=True, edited_at=SENT + timedelta(minutes=5))
    assert timed.edited_at == SENT + timedelta(minutes=5) and timed.markers == ()


def test_a_tombstone_carries_no_content() -> None:
    with pytest.raises(ValidationError, match="tombstone"):
        observation(kind="delete", text="left over")
    with pytest.raises(ValidationError, match="tombstone"):
        observation(kind="delete", media=(MediaReference(kind="photo", path="photos/x.jpg"),))
    tombstone = observation(kind="delete", observed_at=SENT + timedelta(hours=1))
    assert tombstone.kind == "delete" and tombstone.text == "" and tombstone.media == ()
    assert tombstone.sent_at == SENT and tombstone.observed_at == SENT + timedelta(hours=1)


def test_voice_and_photos_are_read_from_the_media_references() -> None:
    media = (
        MediaReference(kind="photo", path="photos/a.jpg"),
        MediaReference(kind="voice", path=None),
        MediaReference(kind="photo", path="photos/b.jpg"),
    )
    base = observation(media=media)
    assert base.voice is True
    assert base.photos == (media[0], media[2])
    assert observation().voice is False


@pytest.mark.parametrize("kind", ["photo", "voice", "file", "video", "poll", "other"])
def test_media_kinds_are_the_closed_vocabulary(kind: MediaKind) -> None:
    assert MediaReference(kind=kind).path is None
    with pytest.raises(ValidationError):
        MediaReference(kind="level")  # type: ignore[arg-type]


def test_observations_are_frozen_and_context_flagging_is_a_copy() -> None:
    base = observation()
    with pytest.raises(ValidationError):
        base.context_only = True  # type: ignore[misc]
    flagged = base.model_copy(update={"context_only": True})
    assert flagged.context_only is True and flagged.id == base.id
    assert base.context_only is False


def test_marker_names_are_module_constants() -> None:
    assert (EDIT_TIME_UNKNOWN, PHOTO_FILE_MISSING, TIME_INTERPOLATED, FORWARD_ORIGIN_HIDDEN) == (
        "edit_time_unknown",
        "photo_file_missing",
        "time_interpolated",
        "forward_origin_hidden",
    )
