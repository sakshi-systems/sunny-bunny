# pyright: reportMissingTypeStubs=false
from telethon.tl import types

from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    Photo,
    Poll,
)


def _document_media(document: types.Document) -> AbsentMedia:
    attributes: list[types.TypeDocumentAttribute] = list(document.attributes)
    if any(
        isinstance(attribute, types.DocumentAttributeAudio) and attribute.voice
        for attribute in attributes
    ):
        return AbsentMedia("voice message")
    if any(
        isinstance(attribute, types.DocumentAttributeVideo) for attribute in attributes
    ):
        return AbsentMedia("video")
    return AbsentMedia("file")


def _content(message: types.Message, photo_path: str | None) -> Content:
    """The content of a native message: its text and the first matching media."""
    text: str | None = message.message or None
    media: types.TypeMessageMedia | None = message.media
    if media is None:
        return Content(text, None)
    if isinstance(media, types.MessageMediaPhoto):
        if photo_path is None:
            raise ValueError("a photo message needs the path of its saved photo")
        return Content(text, Photo(photo_path))
    if isinstance(media, types.MessageMediaPoll):
        answers: list[types.TypePollAnswer] = list(media.poll.answers)
        return Content(
            text,
            Poll(
                media.poll.question.text,
                tuple(answer.text.text for answer in answers),
            ),
        )
    if isinstance(media, types.MessageMediaDocument) and isinstance(
        media.document, types.Document
    ):
        return Content(text, _document_media(media.document))
    return Content(text, AbsentMedia("file"))


def message_observation(
    message: types.Message, source: str, photo_path: str | None
) -> MessageObservation:
    """Convert a native Telegram message into the observation of that message."""
    time = message.date
    if time is None:
        raise ValueError("the message carries no date")
    reply_to: int | None = None
    if isinstance(message.reply_to, types.MessageReplyHeader):
        reply_to = message.reply_to.reply_to_msg_id
    return MessageObservation(
        source=source,
        message_id=message.id,
        time=time,
        content=_content(message, photo_path),
        reply_to=reply_to,
    )
