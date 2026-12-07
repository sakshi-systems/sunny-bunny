"""Live Telegram receipt: the Bot API's updates read into source observations.

:class:`TelegramLiveSource` implements :class:`~analyst.ports.source.SourceObservationProtocol`
over a :class:`~analyst.adapters.telegram.live.transport.TelegramTransport`: it long-polls
``getUpdates`` for the configured channel and yields one observation per post of that channel, in
the order the updates arrive. Everything else the bot may see — posts of other chats, a user's
own messages, service messages (a title changed, a pin, a boost), updates of other types — is
skipped silently.

Identity is the channel's own. A post the bot receives as a channel administrator carries it
directly (``chat.id`` is the channel). A post forwarded into the bot's chat carries it in
``forward_origin``: for a channel origin the observation takes the original channel's message id
and date, never the forward's (O28), so a yesterday's signal forwarded today is read as
yesterday's and the same post forwarded twice is one message to the engine. A forward whose
origin is a user, a hidden user or a chat (``MessageOriginChat`` names no original message id)
cannot be given its original identity and is skipped.

Edits arrive as their own updates: the observation keeps the message's id, carries ``edit_date``
as its time and ``edited`` set; the flow applies it as an amendment of the message's earlier
facts. A deletion never arrives over long polling — the Bot API has no such update — but a relay
can report one through the transport, and the source yields a ``deleted`` observation with no
content for it, at the relay's time.

Photos are downloaded through ``getFile`` into a run-scoped temporary directory the source owns
and removes on :meth:`TelegramLiveSource.close`; the observation's ``photo`` is the file's name
under it, which the composition joins to :attr:`TelegramLiveSource.photo_dir` as it joins an
export-relative path to the export directory. Text is the Bot API's plain ``text`` or ``caption``:
hashtags already read ``#tag`` and line breaks are newlines, since the Bot API keeps entities as
metadata beside the text rather than markup inside it.
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, cast

from analyst.adapters.telegram.live.transport import TelegramTransport, Update
from analyst.domain.channel.observations import Media, SourceObservation

__all__ = ["POLL_TIMEOUT", "TelegramLiveSource"]

POLL_TIMEOUT = 30
"""Seconds one ``getUpdates`` call long-polls for an update before it returns an empty list."""


class TelegramLiveSource:
    """Polls the Bot API for the configured channel's posts and yields them as observations.

    One instance reads once: ``observe`` blocks on the transport and yields until the transport
    fails or, with ``limit``, until that many updates were processed — posts of other chats
    included, since each is one update. The offset the next poll asks from is one past the last
    update received (:attr:`offset`); a process that stops before confirming an update sees it
    again when it resumes, which is the Bot API's at-least-once delivery and not a second signal.
    """

    def __init__(
        self,
        transport: TelegramTransport,
        channel_id: int,
        *,
        limit: int | None = None,
        photo_dir: Path | None = None,
        poll_timeout: int = POLL_TIMEOUT,
    ) -> None:
        if limit is not None and limit < 1:
            raise ValueError("limit must be at least 1")
        if poll_timeout < 0 or poll_timeout > 50:
            raise ValueError("poll_timeout must be between 0 and 50 seconds")
        self._transport = transport
        self._channel_id = channel_id
        self._limit = limit
        self._poll_timeout = poll_timeout
        self._offset = 0
        self._processed = 0
        self._iterated = False
        self._own_dir = photo_dir is None
        self._photo_dir = Path(tempfile.mkdtemp(prefix="analyst-live-")) if photo_dir is None else photo_dir

    @property
    def channel_id(self) -> int:
        return self._channel_id

    @property
    def photo_dir(self) -> Path:
        """The run-scoped directory the source writes downloaded photos into."""
        return self._photo_dir

    @property
    def offset(self) -> int:
        """The offset the next poll asks from: one past the last update received."""
        return self._offset

    def observe(self) -> Iterator[SourceObservation]:
        """Yields the channel's posts as they arrive, until the transport fails or the limit is reached."""
        if self._iterated:
            raise RuntimeError("a live source is iterated once: its offset has moved past what it received")
        self._iterated = True
        return self._poll()

    def close(self) -> None:
        """Removes the photo directory when the source created it; a given one is the caller's to keep."""
        if self._own_dir:
            shutil.rmtree(self._photo_dir, ignore_errors=True)

    def _poll(self) -> Iterator[SourceObservation]:
        while self._limit is None or self._processed < self._limit:
            for update in self._transport.get_updates(self._offset, self._poll_timeout):
                self._offset = update.update_id + 1
                self._processed += 1
                observation = self._observation_of(update)
                if observation is not None:
                    yield observation
                if self._limit is not None and self._processed >= self._limit:
                    return

    def _observation_of(self, update: Update) -> SourceObservation | None:
        if update.deleted is not None:
            report = update.deleted
            if report.chat_id != self._channel_id:
                return None
            return SourceObservation(source="telegram", message_id=report.message_id, time=_time(report.date), deleted=True)
        message = update.message
        if message is None or _is_service(message):
            return None
        identity = _identity(message, self._channel_id)
        if identity is None:
            return None
        message_id, date = identity
        edited_at = _int(message.get("edit_date")) if update.edited else None
        photo = self._photo_of(message, message_id)
        media: Media = "photo" if photo is not None else "voice" if message.get("voice") is not None else "none"
        return SourceObservation(
            source="telegram",
            message_id=message_id,
            time=_time(edited_at if edited_at is not None else date),
            text=_text_of(message),
            photo=photo,
            reply_to=_reply_to(message, self._channel_id),
            edited=update.edited,
            media=media,
        )

    def _photo_of(self, message: Mapping[str, Any], message_id: int) -> str | None:
        """The largest photo of the post, downloaded into the photo directory; ``None`` when the post has none."""
        sizes = message.get("photo")
        if not isinstance(sizes, list):
            return None
        candidates: list[tuple[tuple[int, int], Mapping[str, Any]]] = []
        for size in cast(list[Any], sizes):
            photo = _mapping(size)
            if photo is not None and _str(photo.get("file_id")) is not None:
                candidates.append((_area(photo), photo))
        if not candidates:
            return None
        largest = max(candidates, key=lambda candidate: candidate[0])[1]
        file_id = _str(largest.get("file_id"))
        unique_id = _str(largest.get("file_unique_id")) or file_id or ""
        content = self._transport.get_file(file_id if file_id is not None else "")
        path = self._photo_dir / f"{message_id}_{unique_id}.jpg"
        path.write_bytes(content)
        return path.name


def _identity(message: Mapping[str, Any], channel_id: int, *, forwarded: bool = True) -> tuple[int, int] | None:
    """The channel's message id and date behind a Bot API message, or ``None`` when it is not the channel's.

    A post in the channel itself (``chat.id``) keeps its own id and date. A message forwarded
    elsewhere is unpacked to its origin (O28): a channel origin gives the original channel, id
    and date, and the original identity wins over the forward's; any other origin is not the
    channel's post and yields nothing. ``forwarded`` off reads a direct post only.
    """
    chat = _mapping(message.get("chat"))
    message_id = _int(message.get("message_id"))
    date = _int(message.get("date"))
    if chat is not None and _int(chat.get("id")) == channel_id and message_id is not None and date is not None:
        return message_id, date
    if not forwarded:
        return None
    origin = _mapping(message.get("forward_origin"))
    if origin is None or _str(origin.get("type")) != "channel":
        return None
    origin_chat = _mapping(origin.get("chat"))
    origin_id = _int(origin.get("message_id"))
    origin_date = _int(origin.get("date"))
    if origin_chat is None or _int(origin_chat.get("id")) != channel_id or origin_id is None or origin_date is None:
        return None
    return origin_id, origin_date


def _reply_to(message: Mapping[str, Any], channel_id: int) -> int | None:
    """The channel's message a post replies to, when the replied message is the channel's own (directly or as a forward)."""
    replied = _mapping(message.get("reply_to_message"))
    if replied is None:
        return None
    identity = _identity(replied, channel_id)
    return identity[0] if identity is not None else None


def _text_of(message: Mapping[str, Any]) -> str | None:
    """The post's text, or its caption when the post is a photo: plain, as the Bot API gives it."""
    for field in ("text", "caption"):
        value = _str(message.get(field))
        if value is not None and value.strip():
            return value.strip()
    return None


_SERVICE_FIELDS: frozenset[str] = frozenset(
    {
        "new_chat_members",
        "left_chat_member",
        "new_chat_title",
        "new_chat_photo",
        "delete_chat_photo",
        "group_chat_created",
        "supergroup_chat_created",
        "channel_chat_created",
        "message_auto_delete_timer_changed",
        "migrate_to_chat_id",
        "migrate_from_chat_id",
        "pinned_message",
        "invoice",
        "successful_payment",
        "users_shared",
        "chat_shared",
        "connected_website",
        "write_access_allowed",
        "forum_topic_created",
        "forum_topic_edited",
        "forum_topic_closed",
        "forum_topic_reopened",
        "general_forum_topic_hidden",
        "general_forum_topic_unhidden",
        "giveaway_created",
        "giveaway_completed",
        "giveaway_winners",
        "video_chat_scheduled",
        "video_chat_started",
        "video_chat_ended",
        "video_chat_participants_invited",
        "web_app_data",
        "chat_boost",
        "removed_chat_boost",
        "refunded_payment",
        "paid_message_price_changed",
    }
)
"""The Bot API's service-message fields: a message carrying one is the chat's bookkeeping, not a post."""


def _is_service(message: Mapping[str, Any]) -> bool:
    """Whether the message is a service message — a title changed, a pin, a boost — which carries nothing to read."""
    return any(field in message for field in _SERVICE_FIELDS)


def _area(size: Mapping[str, Any]) -> tuple[int, int]:
    """A photo size's rank: its pixels, then its bytes, so the largest is chosen even without a ``file_size``."""
    return (
        (_int(size.get("width")) or 0) * (_int(size.get("height")) or 0),
        _int(size.get("file_size")) or 0,
    )


def _time(seconds: int) -> datetime:
    """A Bot API unix time as an offset-aware UTC time."""
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def _mapping(value: object) -> Mapping[str, Any] | None:
    """A JSON object; JSON keys are strings, so the cast only names what ``json`` guarantees."""
    return cast(Mapping[str, Any], value) if isinstance(value, Mapping) else None


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _str(value: object) -> str | None:
    return value if isinstance(value, str) else None
