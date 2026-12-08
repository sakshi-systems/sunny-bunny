# pyright: reportMissingTypeStubs=false
from collections.abc import Sequence
from datetime import datetime

from telethon.tl import types

from analyst.domain.channel import (
    AbsentMedia,
    Content,
    DeleteObservation,
    EditObservation,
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
    if isinstance(media, types.MessageMediaWebPage):
        return Content(text, None)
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


def is_revision(message: types.Message) -> bool:
    """Whether the message is a revision.

    A message is a revision when it carries an edit date that Telegram has not
    hidden from readers.
    """
    return message.edit_date is not None and not message.edit_hide


def edit_observation(
    message: types.Message, source: str, photo_path: str | None
) -> EditObservation:
    """Convert a native edited message into the observation of that edit.

    The edit's time is the message's edit date.
    """
    time = message.edit_date
    if time is None:
        raise ValueError("the edit carries no edit date")
    return EditObservation(
        source=source,
        message_id=message.id,
        time=time,
        content=_content(message, photo_path),
    )


def delete_observations(
    deleted_ids: Sequence[int], source: str, received: datetime
) -> tuple[DeleteObservation, ...]:
    """Convert a native deletion into one observation per id, ascending."""
    return tuple(
        DeleteObservation(source, message_id, received)
        for message_id in sorted(deleted_ids)
    )
