"""Source observations: what every intake adapter hands to the channel profile.

An observation is one source message exactly as the source shows it, with its original time
and relationships. It carries no interpretation: hashtags, prices or deal vocabulary stay in
``text`` for the channel profile to read.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Source = Literal["export", "telegram"]
"""Where the observation came from: a saved Telegram export or live Telegram receipt."""

Media = Literal["photo", "voice", "none"]
"""The message's media kind as the source marks it."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SourceObservation:
    """One message of a source, immutable, in the source's own terms.

    ``time`` is the original message time with its original UTC offset and is never converted
    to another zone. ``text`` is plain text: line breaks are newlines, hashtags stay ``#tag``
    and every other markup is unescaped; it is ``None`` when the message carries no text.
    ``photo`` is the export-relative path of the message's photo, if any. ``reply_to`` is the
    id of the message this one replies to, if any. ``joined`` is the export's ``joined`` class:
    the source grouped this message with the previous one from the same author.

    ``edited`` and ``deleted`` are revision markers: an edited message is observed again as a
    new revision with ``edited=True``; a deleted message is observed as ``deleted=True`` with
    no ``text``, ``photo`` or media at all.
    """

    source: Source
    message_id: int
    time: datetime
    text: str | None = None
    photo: str | None = None
    reply_to: int | None = None
    joined: bool = False
    edited: bool = False
    deleted: bool = False
    media: Media = "none"

    def __post_init__(self) -> None:
        if self.message_id <= 0:
            raise ValueError(f"observation {self.message_id}: message_id must be positive")
        if self.time.tzinfo is None or self.time.utcoffset() is None:
            raise ValueError(f"observation {self.message_id}: time must carry a UTC offset")
        if self.deleted and (self.text is not None or self.photo is not None or self.media != "none"):
            raise ValueError(f"observation {self.message_id}: a deleted observation carries no content")
