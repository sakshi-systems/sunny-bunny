"""Canned Bot API updates and a fake transport for the live tests, built without any network.

The builders return what ``getUpdates`` returns — plain JSON objects in the Bot API's shape —
and :class:`FakeTransport` hands them to the source as :class:`Update` objects through the same
``parse_update`` the Bot API client uses. The messages come from :mod:`tests.profile_messages`
where the tests compare the live source with the export reader; nothing here reads ``reference/``.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from analyst.adapters.telegram.live.transport import parse_update
from analyst.ports.transport import DeletedMessage, Update
from tests.settings_support import CHANNEL

__all__ = [
    "BOT_CHAT",
    "OTHER_CHANNEL",
    "PHOTO_BYTES",
    "channel_post",
    "deletion",
    "edited_channel_post",
    "foreign_post",
    "forwarded_post",
    "photo_sizes",
    "unix",
]

BOT_CHAT = 777000111
"""The bot's private chat with the owner: where a forwarded post lands."""
OTHER_CHANNEL = -1009999999999
"""A channel the bot also administrates, which is not the configured one."""
PHOTO_BYTES = b"\xff\xd8\xff\xe0" + b"not-really-a-jpeg-but-bytes" * 64
"""What ``getFile`` returns for a photo's ``file_id``: opaque bytes the tests compare by identity."""

EXPORT_ZONE = timezone(timedelta(hours=6))
"""The saved export's own zone (``+06:00``): its titles are converted to unix times from here."""


def unix(year: int, month: int, day: int, hour: int, minute: int, second: int) -> int:
    """A wall-clock time in the export's zone as the Bot API's unix time."""
    return int(datetime(year, month, day, hour, minute, second, tzinfo=EXPORT_ZONE).timestamp())


def _chat(chat_id: int, kind: str = "channel") -> dict[str, Any]:
    return {"id": chat_id, "type": kind}


def photo_sizes(file_id: str = "AgADeXcxG3Y8gQ", unique_id: str = "AQADdXcxG3Y8gQ") -> list[dict[str, Any]]:
    """A photo post's ``photo`` array as the Bot API gives it: small first, largest last."""
    return [
        {"file_id": f"{file_id}-s", "file_unique_id": f"{unique_id}-s", "width": 90, "height": 90, "file_size": 1500},
        {"file_id": file_id, "file_unique_id": unique_id, "width": 1280, "height": 720, "file_size": 98_000},
    ]


def channel_post(
    update_id: int,
    message_id: int,
    text: str | None,
    *,
    date: int,
    caption: str | None = None,
    photo: list[dict[str, Any]] | None = None,
    voice: bool = False,
    reply_to: int | None = None,
    chat_id: int = CHANNEL,
) -> dict[str, Any]:
    """A ``channel_post`` update: the channel's own post, as a channel administrator bot receives it."""
    message: dict[str, Any] = {"message_id": message_id, "date": date, "chat": _chat(chat_id)}
    if text is not None:
        message["text"] = text
    if caption is not None:
        message["caption"] = caption
    if photo is not None:
        message["photo"] = photo
    if voice:
        message["voice"] = {"file_id": "voice-1", "file_unique_id": "voice-1", "duration": 7, "mime_type": "audio/ogg", "file_size": 12_000}
    if reply_to is not None:
        message["reply_to_message"] = {"message_id": reply_to, "date": date - 60, "chat": _chat(chat_id)}
    return {"update_id": update_id, "channel_post": message}


def edited_channel_post(update_id: int, message_id: int, text: str | None, *, date: int, edit_date: int, **rest: Any) -> dict[str, Any]:
    """An ``edited_channel_post`` update: the post's current text with its original ``date`` and the ``edit_date``."""
    raw = channel_post(update_id, message_id, text, date=date, **rest)
    raw["edited_channel_post"] = raw.pop("channel_post")
    raw["edited_channel_post"]["edit_date"] = edit_date
    return raw


def forwarded_post(
    update_id: int,
    *,
    origin_message_id: int,
    origin_date: int,
    forward_date: int,
    forward_message_id: int,
    text: str | None = None,
    caption: str | None = None,
    photo: list[dict[str, Any]] | None = None,
    origin_chat: int = CHANNEL,
    forward_chat: int = BOT_CHAT,
    origin_type: str = "channel",
) -> dict[str, Any]:
    """A ``message`` update: the channel's post forwarded into the bot's chat, carrying ``forward_origin``.

    With ``origin_type`` ``chat`` the origin is a ``MessageOriginChat`` (no original message id);
    with ``user`` a ``MessageOriginUser``.
    """
    message: dict[str, Any] = {
        "message_id": forward_message_id,
        "date": forward_date,
        "chat": _chat(forward_chat, "private"),
        "from": {"id": BOT_CHAT, "is_bot": False, "first_name": "Owner"},
    }
    if text is not None:
        message["text"] = text
    if caption is not None:
        message["caption"] = caption
    if photo is not None:
        message["photo"] = photo
    if origin_type == "channel":
        origin: dict[str, Any] = {"type": "channel", "date": origin_date, "chat": _chat(origin_chat), "message_id": origin_message_id}
    elif origin_type == "chat":
        origin = {"type": "chat", "date": origin_date, "sender_chat": _chat(origin_chat)}
    else:
        origin = {"type": "user", "date": origin_date, "sender_user": {"id": 42, "is_bot": False, "first_name": "Someone"}}
    message["forward_origin"] = origin
    return {"update_id": update_id, "message": message}


def foreign_post(update_id: int, message_id: int, text: str, *, date: int, chat_id: int = OTHER_CHANNEL) -> dict[str, Any]:
    """A post of another chat the bot sees: not the configured channel, so the source skips it."""
    return channel_post(update_id, message_id, text, date=date, chat_id=chat_id)


def deletion(update_id: int, message_id: int, *, date: int, chat_id: int = CHANNEL) -> Update:
    """A deletion a relay reports: an :class:`Update` with a :class:`DeletedMessage`, which long polling never delivers."""
    return Update(update_id=update_id, deleted=DeletedMessage(chat_id=chat_id, message_id=message_id, date=date))


class FakeTransport:
    """:class:`~analyst.ports.transport.TransportProtocol` over canned updates.

    Each ``get_updates`` call returns the next batch, as ``Update`` objects; a batch item may be a
    raw Bot API JSON object (parsed as the client parses it) or an ``Update``. After the last
    batch the transport returns empty lists, as a long poll that timed out does, unless
    ``on_exhausted`` names an exception to raise instead — a transport failure, or the
    ``KeyboardInterrupt`` the process's interrupt produces. ``get_file`` returns the bytes a
    ``file_id`` maps to in ``files``, or :data:`PHOTO_BYTES` for any photo id.

    With ``empty_backlog`` a confirmation poll (``timeout`` ``0``) is answered with an empty
    list, as a Bot API with nothing queued from before does, and the scripted batches are left
    for the long polls; without it the first batch is what a fresh start confirms.
    """

    def __init__(
        self,
        batches: Sequence[Sequence[Update | dict[str, Any]]],
        files: dict[str, bytes] | None = None,
        *,
        on_exhausted: BaseException | None = None,
        empty_backlog: bool = False,
    ) -> None:
        self._batches = [list(batch) for batch in batches]
        self._files = {} if files is None else dict(files)
        self._on_exhausted = on_exhausted
        self._empty_backlog = empty_backlog
        self.calls: list[tuple[int, int]] = []
        """Every ``(offset, timeout)`` ``get_updates`` was asked with, in order."""
        self.files_requested: list[str] = []
        """Every ``file_id`` ``get_file`` was asked for, in order."""

    MAX_CALLS = 64
    """A bound on polls: a test that polls an exhausted fake forever fails here instead of looping (and growing) without end."""

    def get_updates(self, offset: int, timeout: int) -> list[Update]:
        self.calls.append((offset, timeout))
        if len(self.calls) > self.MAX_CALLS:
            raise AssertionError(f"the fake was polled {self.MAX_CALLS} times: a live run without a limit never ends by itself")
        if timeout == 0 and self._empty_backlog:
            return []
        if not self._batches:
            if self._on_exhausted is not None:
                raise self._on_exhausted
            return []
        updates: list[Update] = []
        for item in self._batches.pop(0):
            if isinstance(item, Update):
                updates.append(item)
            else:
                update = parse_update(item)
                if update is not None:
                    # as the Bot API client does: an update of a type the source does not poll for is dropped here
                    updates.append(update)
        return updates

    def get_file(self, file_id: str) -> bytes:
        self.files_requested.append(file_id)
        if file_id.startswith("voice"):
            return b"OggS" + b"\x00" * 100
        return self._files.get(file_id, PHOTO_BYTES)
