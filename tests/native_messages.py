# pyright: reportMissingTypeStubs=false
from datetime import datetime, timezone

from telethon.tl import types

from analyst.domain.channel import AbsentMedia, MessageObservation, Photo, Poll

_CHANNEL = 1234567890


def native_message(
    message_id: int,
    date: datetime | None,
    text: str,
    media: types.TypeMessageMedia | None,
    reply_to_id: int | None,
    edit_date: datetime | None = None,
    edit_hide: bool = False,
) -> types.Message:
    reply_to = (
        types.MessageReplyHeader(reply_to_msg_id=reply_to_id)
        if reply_to_id is not None
        else None
    )
    return types.Message(
        id=message_id,
        peer_id=types.PeerChannel(_CHANNEL),
        date=date,
        message=text,
        reply_to=reply_to,
        media=media,
        edit_date=edit_date,
        edit_hide=edit_hide,
    )


def photo_media_sized(
    sizes: list[types.TypePhotoSize],
) -> types.MessageMediaPhoto:
    photo = types.Photo(
        id=1,
        access_hash=1,
        file_reference=b"",
        date=datetime(2026, 1, 1, tzinfo=timezone.utc),
        sizes=sizes,
        dc_id=2,
    )
    return types.MessageMediaPhoto(photo=photo)


def photo_media() -> types.MessageMediaPhoto:
    return photo_media_sized([types.PhotoSize(type="x", w=100, h=100, size=1000)])


def document_media(
    attributes: list[types.TypeDocumentAttribute],
) -> types.MessageMediaDocument:
    document = types.Document(
        id=2,
        access_hash=2,
        file_reference=b"",
        date=datetime(2026, 1, 1, tzinfo=timezone.utc),
        mime_type="application/octet-stream",
        size=1000,
        dc_id=2,
        attributes=attributes,
    )
    return types.MessageMediaDocument(document=document)


def audio_media(voice: bool) -> types.MessageMediaDocument:
    return document_media([types.DocumentAttributeAudio(duration=3, voice=voice)])


def voice_media() -> types.MessageMediaDocument:
    return audio_media(True)


def video_media() -> types.MessageMediaDocument:
    return document_media([types.DocumentAttributeVideo(duration=3.0, w=640, h=480)])


def file_media() -> types.MessageMediaDocument:
    return document_media([])


def voice_video_media() -> types.MessageMediaDocument:
    return document_media(
        [
            types.DocumentAttributeAudio(duration=3, voice=True),
            types.DocumentAttributeVideo(duration=3.0, w=640, h=480),
        ]
    )


def documentless_media() -> types.MessageMediaDocument:
    return types.MessageMediaDocument(document=None)


def poll_media(question: str, answers: tuple[str, ...]) -> types.MessageMediaPoll:
    poll = types.Poll(
        id=3,
        question=types.TextWithEntities(text=question, entities=[]),
        answers=[
            types.PollAnswer(
                text=types.TextWithEntities(text=answer, entities=[]),
                option=bytes([index]),
            )
            for index, answer in enumerate(answers)
        ],
        hash=0,
    )
    return types.MessageMediaPoll(poll=poll, results=types.PollResults())


def geo_media() -> types.MessageMediaGeo:
    return types.MessageMediaGeo(types.GeoPoint(long=1.0, lat=2.0, access_hash=3))


def native_from(observation: MessageObservation) -> types.Message:
    """The native message an observation came from, at the same instant in UTC."""
    media: types.TypeMessageMedia | None
    match observation.content.media:
        case Photo():
            media = photo_media()
        case AbsentMedia(kind="voice message"):
            media = voice_media()
        case AbsentMedia(kind="video"):
            media = video_media()
        case AbsentMedia(kind="file"):
            media = file_media()
        case Poll(question=question, answers=answers):
            media = poll_media(question, answers)
        case None:
            media = None
        case _:
            raise ValueError(f"no native form for {observation.content.media!r}")
    return native_message(
        observation.message_id,
        observation.time.astimezone(timezone.utc),
        observation.content.text or "",
        media,
        observation.reply_to,
    )
