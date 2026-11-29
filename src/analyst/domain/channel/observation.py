"""Domain model of a chat channel observation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SourceObservation:
    """A single message observed on an export source page.

    Attributes:
        message_id: Numeric message id from the export (``messageNNN``).
        time: Message timestamp exactly as exported: timezone-aware with
            the original UTC offset kept, never converted. ``None`` for
            joined messages, whose blocks carry no date.
        from_name: Sender display name; ``None`` for joined messages.
        text: Plain text of the message: tags stripped, ``<br>`` turned
            into newlines, entities unescaped, whitespace collapsed;
            ``None`` when the block has no ``div.text``.
        photo_paths: hrefs of ``a.photo_wrap`` links, relative to the
            source page.
        thumb_paths: srcs of ``img.photo`` thumbnails, relative to the
            source page.
        edited: Whether the message block carries an ``edited`` marker.
        reply_to_message_id: Id of the replied-to message extracted from
            a ``#go_to_messageNNN`` href, or ``None``.
        source_page: File name of the HTML page the record came from.
    """

    message_id: int
    time: datetime | None
    from_name: str | None
    text: str | None
    photo_paths: tuple[str, ...]
    thumb_paths: tuple[str, ...]
    edited: bool
    reply_to_message_id: int | None
    source_page: str
