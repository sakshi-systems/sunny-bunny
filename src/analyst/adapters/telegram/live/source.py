"""Live Telegram receipt: the Bot API's updates read into source observations.

:class:`TelegramLiveSource` implements :class:`~analyst.ports.source.SourceObservationProtocol`
over a :class:`~analyst.ports.transport.TransportProtocol`: it long-polls ``getUpdates`` for the
configured channel and yields one observation per post of that channel, in the order the updates
arrive. Everything else the bot may see — posts of other chats, a user's own messages, service
messages (a title changed, a pin, a boost), updates of other types — is skipped silently.

Identity is the channel's own. A post the bot receives as a channel administrator carries it
directly (``chat.id`` is the channel). A post forwarded into the bot's chat carries it in
``forward_origin``: for a channel origin the observation takes the original channel's message id
and date, never the forward's (O28), so a yesterday's signal forwarded today is read as
yesterday's, and the same post delivered again — forwarded twice, or posted and then forwarded —
carries the same message id, which the flow recognises as one message.

Edits arrive as their own updates: the observation keeps the message's id and carries ``edited``
set; the flow applies it as an amendment of the message's earlier facts. Its time is the edit's
when this source saw the original (the profile then keeps the original time on the facts), and
the message's own ``date`` when nothing was seen before — the edit is then the message's first
sighting, at the time it was posted. The same edit delivered again reads the same whichever
delivery carries it, so the flow can tell a revision from its re-delivery by message id, edit
time and text — and two genuine edits with the same edit time and the same text are one by that
key's definition. A deletion never arrives over long polling — the Bot API has no such update — but
a relay can report one through the transport, and the source yields a ``deleted`` observation
with no content for it, at the relay's time. The report is informational: the source records
nothing for it, so a later edit of the message is yielded as any edit is.

Where a run starts is the offset. A fresh start (no saved offset) confirms the Bot API's backlog
first — every queued update is confirmed without being yielded, so nothing already old is emitted
as new — unless ``from_backlog`` is given, which polls from the beginning and yields what is
queued. With a state file the offset the next poll asks from is written after every update the
consumer finished with, and nothing else is ever written to it; a restart with it resumes from
there, so what was emitted is not emitted again. ``from_backlog`` ignores a saved offset.

Photos are downloaded through ``getFile`` into a run-scoped temporary directory the source owns
and removes on :meth:`TelegramLiveSource.close`; the observation's ``photo`` is the file's name
under it, which the composition joins to :attr:`TelegramLiveSource.photo_dir` as it joins an
export-relative path to the export directory. A photo is known by its identity — the largest
size's ``file_unique_id``, the same for every ``file_id`` the Bot API hands out for the file. A
message delivered again — the same update, an edit, a forward — carrying the same photo carries
the photo's name as its first delivery did: the first delivery alone downloads, so a duplicate
costs no ``getFile``. A delivery carrying another photo — an edit that replaced the chart, or
added one to a text post — downloads that one, so a revision is read from what the message now
carries. Text is the Bot API's plain ``text`` or ``caption``: hashtags already read ``#tag`` and
line breaks are newlines, since the Bot API keeps entities as metadata beside the text rather
than markup inside it. An album arrives as one update per photo: the caption-bearing one is the
signal, each other is read as a post without text.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, cast

from analyst.domain.channel.observations import Media, SourceObservation
from analyst.ports.source import SourceReadError, SourceUnavailableError
from analyst.ports.transport import TransportProtocol, Update

__all__ = ["POLL_TIMEOUT", "TelegramLiveSource"]

POLL_TIMEOUT = 30
"""Seconds one ``getUpdates`` call long-polls for an update before it returns an empty list."""


class _OffsetFile:
    """The state file: one line holding the offset the next poll asks from, and nothing else.

    Written atomically (a sibling temporary file replaced over it), so a stop mid-write leaves
    the previous offset, never a half-written one. A file that holds anything but a non-negative
    integer is refused by name: it is not the file this source wrote.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> int | None:
        """The saved offset, or ``None`` when no state file exists yet."""
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise SourceUnavailableError(f"the state file {self._path} could not be read: {type(exc).__name__}") from None
        stripped = text.strip()
        if not (stripped.isascii() and stripped.isdigit()):
            raise SourceUnavailableError(f"the state file {self._path} does not hold an update offset: remove it or name another")
        return int(stripped)

    def write(self, offset: int) -> None:
        try:
            temporary = self._path.with_name(f"{self._path.name}.{os.getpid()}.tmp")
            temporary.write_text(f"{offset}\n", encoding="utf-8")
            os.replace(temporary, self._path)
        except OSError as exc:
            raise SourceReadError(f"the state file {self._path} could not be written: {type(exc).__name__}") from None


class TelegramLiveSource:
    """Polls the Bot API for the configured channel's posts and yields them as observations.

    One instance reads once: ``observe`` blocks on the transport and yields until the transport
    fails or, with ``limit``, until that many updates were processed — posts of other chats
    included, since each is one update; the updates a fresh start confirms are not counted. The
    offset the next poll asks from is one past the last update received (:attr:`offset`). With a
    ``state_file`` it is written there after every update the consumer finished with, so a process
    that stops before the next poll resumes from it; the Bot API's at-least-once delivery then
    hands over what was not finished, which is not a second signal.
    """

    def __init__(
        self,
        transport: TransportProtocol,
        channel_id: int,
        *,
        limit: int | None = None,
        photo_dir: Path | None = None,
        poll_timeout: int = POLL_TIMEOUT,
        from_backlog: bool = False,
        state_file: Path | None = None,
    ) -> None:
        if limit is not None and limit < 1:
            raise ValueError("limit must be at least 1")
        if poll_timeout < 0 or poll_timeout > 50:
            raise ValueError("poll_timeout must be between 0 and 50 seconds")
        self._transport = transport
        self._channel_id = channel_id
        self._limit = limit
        self._poll_timeout = poll_timeout
        self._from_backlog = from_backlog
        if state_file is not None and not state_file.parent.is_dir():
            # refused before anything is polled: the first offset could not be written there
            raise SourceUnavailableError(f"the directory of the state file {state_file.parent} does not exist")
        self._state = _OffsetFile(state_file) if state_file is not None else None
        saved = self._state.read() if self._state is not None else None
        self._offset = 0 if saved is None or from_backlog else saved
        self._resumed = saved is not None and not from_backlog
        self._processed = 0
        self._iterated = False
        self._received: set[int] = set()
        """Every message id this source yielded an observation for."""
        self._first_edit: dict[int, int | None] = {}
        """The messages first sighted through an edit, by that edit's ``edit_date``: the same edit delivered again is the same sighting."""
        self._photos: dict[tuple[int, str | None], str | None] = {}
        """The photo downloaded for a message, by the message's id and the identity of the photo it carried (``None`` for none).

        A later delivery with the same identity reuses the name; one carrying another photo — another identity, or a photo where there was none — downloads.
        """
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
        """The offset the next poll asks from: one past the last update the consumer finished with, or the saved one."""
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
        if not self._from_backlog and not self._resumed:
            # a fresh start: what the Bot API queued from before is confirmed, not emitted
            self._confirm_backlog()
        while self._limit is None or self._processed < self._limit:
            for update in self._transport.get_updates(self._offset, self._poll_timeout):
                self._processed += 1
                observation = self._observation_of(update)
                if observation is not None:
                    yield observation
                # past the yield: the consumer has finished with the observation, so the update is confirmed
                self._advance(update.update_id + 1)
                if self._limit is not None and self._processed >= self._limit:
                    return

    def _confirm_backlog(self) -> None:
        """Confirms every queued update without yielding it: one quick poll after another until none is left."""
        while True:
            updates = self._transport.get_updates(self._offset, 0)
            if not updates:
                return
            offset = max(update.update_id for update in updates) + 1
            if offset <= self._offset:
                raise SourceReadError("the transport returned no update past the offset while the backlog was confirmed")
            self._advance(offset)

    def _advance(self, offset: int) -> None:
        self._offset = offset
        if self._state is not None:
            self._state.write(offset)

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
        edit_date = _int(message.get("edit_date")) if update.edited else None
        if not update.edited:
            edited_at = None
        elif message_id not in self._received or self._first_edit.get(message_id) == edit_date:
            # an edit of a post this source never yielded is the post's first sighting: it keeps the time it was posted,
            # and so does the same edit delivered again, so a revision reads the same whichever delivery carries it
            edited_at = None
            self._first_edit[message_id] = edit_date
        else:
            edited_at = edit_date
        largest = _largest(message)
        photo_key = (message_id, _photo_identity(largest))
        if photo_key in self._photos:
            # delivered again with the same photo: it was downloaded with its first delivery and is still under the run's directory
            photo = self._photos[photo_key]
        else:
            # a first delivery, or one carrying another photo (a replaced chart, a chart where there was none): what the message now carries is downloaded
            photo = self._download(message_id, largest)
            self._photos[photo_key] = photo
        media: Media = "photo" if photo is not None else "voice" if message.get("voice") is not None else "none"
        self._received.add(message_id)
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

    def _download(self, message_id: int, largest: Mapping[str, Any] | None) -> str | None:
        """The photo ``getFile`` returns for the post's largest size, written into the photo directory under its identity; ``None`` when the post has none."""
        if largest is None:
            return None
        file_id = _str(largest.get("file_id"))
        content = self._transport.get_file(file_id if file_id is not None else "")
        path = self._photo_dir / f"{message_id}_{_photo_identity(largest)}.jpg"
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


def _largest(message: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The post's largest photo size, by :func:`_area`; ``None`` when the post carries no photo."""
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
    return max(candidates, key=lambda candidate: candidate[0])[1]


def _photo_identity(largest: Mapping[str, Any] | None) -> str | None:
    """A photo's identity: its ``file_unique_id``, the same over time and for every ``file_id`` the Bot API hands out for the file.

    ``None`` when there is no photo; the ``file_id`` stands in when a size carries no ``file_unique_id``, so the name under the directory stays unique.
    """
    if largest is None:
        return None
    return _str(largest.get("file_unique_id")) or _str(largest.get("file_id")) or ""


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
