# pyright: reportMissingTypeStubs=false
from datetime import datetime, timedelta, timezone

import pytest
from native_messages import (
    audio_media,
    documentless_media,
    file_media,
    geo_media,
    native_message,
    photo_media,
    poll_media,
    video_media,
    voice_media,
    voice_video_media,
)
from telethon.tl import types

from analyst.adapters.telegram.conversion import (
    delete_observations,
    edit_observation,
    is_revision,
    message_observation,
)
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    DeleteObservation,
    EditObservation,
    MessageObservation,
    Photo,
    Poll,
)

UTC_DATE = datetime(2026, 1, 5, 14, 21, 32, tzinfo=timezone.utc)
SOURCE = "1234567890"
EDIT_DATE = datetime(2026, 1, 5, 15, 0, 0, tzinfo=timezone.utc)
RECEIVED = datetime(2026, 1, 5, 16, 0, 0, tzinfo=timezone.utc)


def convert(
    media: types.TypeMessageMedia | None = None,
    text: str = "hello",
    reply_to_id: int | None = None,
    photo_path: str | None = None,
) -> MessageObservation:
    message = native_message(77, UTC_DATE, text, media, reply_to_id)
    return message_observation(message, SOURCE, photo_path)


def test_id_text_reply_and_source_map_through() -> None:
    item = convert(text="a signal", reply_to_id=70)
    assert item.message_id == 77
    assert item.content == Content("a signal", None)
    assert item.reply_to == 70
    assert item.source == SOURCE


def test_utc_date_equals_the_export_style_time_of_the_same_instant() -> None:
    export_time = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
    expected = MessageObservation(SOURCE, 77, export_time, Content("hello", None), None)
    assert convert() == expected


def test_empty_text_gives_none() -> None:
    assert convert(text="").content.text is None


def test_no_reply_header_gives_none() -> None:
    assert convert().reply_to is None


def test_photo_with_a_path() -> None:
    item = convert(photo_media(), photo_path="photos/a.jpg")
    assert item.content.media == Photo("photos/a.jpg")


def test_poll_keeps_question_and_answer_order() -> None:
    item = convert(poll_media("Up?", ("yes", "no", "maybe")))
    assert item.content.media == Poll("Up?", ("yes", "no", "maybe"))


def test_voice_document_is_a_voice_message() -> None:
    assert convert(voice_media()).content.media == AbsentMedia("voice message")


def test_video_document_is_a_video() -> None:
    assert convert(video_media()).content.media == AbsentMedia("video")


def test_plain_document_is_a_file() -> None:
    assert convert(file_media()).content.media == AbsentMedia("file")


def test_voice_audio_with_a_video_attribute_is_a_voice_message() -> None:
    assert convert(voice_video_media()).content.media == AbsentMedia("voice message")


def test_non_voice_audio_is_a_file() -> None:
    assert convert(audio_media(False)).content.media == AbsentMedia("file")


def test_document_media_without_a_document_is_a_file() -> None:
    assert convert(documentless_media()).content.media == AbsentMedia("file")


def test_other_media_is_a_file() -> None:
    assert convert(geo_media()).content.media == AbsentMedia("file")


def test_no_media_gives_none() -> None:
    assert convert(None).content.media is None


def test_photo_without_a_path_raises() -> None:
    with pytest.raises(ValueError):
        convert(photo_media(), photo_path=None)


def test_message_without_a_date_raises() -> None:
    message = native_message(77, None, "hello", None, None)
    with pytest.raises(ValueError):
        message_observation(message, SOURCE, None)


def test_link_preview_is_no_media() -> None:
    preview = types.MessageMediaWebPage(webpage=types.WebPageEmpty(id=1))
    assert convert(preview).content == Content("hello", None)


def convert_edit(
    media: types.TypeMessageMedia | None = None,
    text: str = "revised",
    photo_path: str | None = None,
) -> EditObservation:
    message = native_message(77, UTC_DATE, text, media, None, EDIT_DATE)
    return edit_observation(message, SOURCE, photo_path)


def test_edit_carries_its_edit_date_as_time() -> None:
    assert convert_edit().time == EDIT_DATE


def test_edit_carries_the_message_id_source_and_text() -> None:
    item = convert_edit()
    assert item.message_id == 77
    assert item.source == SOURCE
    assert item.content == Content("revised", None)


def test_photo_edit_carries_the_photo_path() -> None:
    item = convert_edit(photo_media(), photo_path="77.jpg")
    assert item.content.media == Photo("77.jpg")


def test_edit_with_empty_text_gives_none() -> None:
    assert convert_edit(text="").content.text is None


def test_a_message_without_an_edit_date_is_not_a_revision() -> None:
    message = native_message(77, UTC_DATE, "hello", None, None, None, False)
    assert is_revision(message) is False


def test_a_hidden_edit_is_not_a_revision() -> None:
    message = native_message(77, UTC_DATE, "hello", None, None, EDIT_DATE, True)
    assert is_revision(message) is False


def test_a_visible_edit_is_a_revision() -> None:
    message = native_message(77, UTC_DATE, "hello", None, None, EDIT_DATE, False)
    assert is_revision(message) is True


def test_one_deleted_id_gives_one_observation() -> None:
    assert delete_observations([5], SOURCE, RECEIVED) == (
        DeleteObservation(SOURCE, 5, RECEIVED),
    )


def test_deleted_ids_come_back_ascending_with_the_same_time_and_source() -> None:
    items = delete_observations([9, 3, 6], SOURCE, RECEIVED)
    assert [item.message_id for item in items] == [3, 6, 9]
    assert {(item.source, item.time) for item in items} == {(SOURCE, RECEIVED)}


def test_no_deleted_ids_give_an_empty_tuple() -> None:
    assert delete_observations([], SOURCE, RECEIVED) == ()
