"""Live Telegram receipt over the Bot API → source observations (roadmap Phase 7; N4, O28).

The adapter is thin: it turns what the Bot API delivers to a bot that administers the channel into the
observation shape of the saved-export reader (contract §1) and interprets nothing — the profile, the
engine and the result path behind it are the export's (architecture: a source choice is resolved once
at composition). It reads through a ``TelegramClient`` — a minimal interface defined here — so the tests
drive the source with a fake and never touch the network; ``BotApiTelegramClient`` is the real one over
python-telegram-bot, built by the composition in telegram mode and at no other time. The Bot API
library is imported when that client is constructed and never at import time, and nothing under
``domain/`` imports it. O28's MTProto userbot relay stays an optional production path outside this
build: it is another source behind the same intake port, and nothing here precludes it.

**What the Bot API gives.** Channel posts and their edits — an edited post arrives with the edit time
—, replies (the replied-to message), photos (as file references), and the forward origin of a forwarded
post: the origin channel, its message id and the original date.

**What it withholds.** Deletions: the Bot API reports none. The delete rule (O29) is therefore
exercised through the export and synthetic observation path and the corpus's delete cases, never
through this adapter, and nothing here simulates a delete.

**A channel post** becomes a ``message`` observation: source ``telegram``, the message id, its send
time in UTC from the message date, its text, a photo as a media reference carrying the Bot API's
``file_id``, and the replied-to id. **An edited post** becomes an ``edit`` observation under the same
id: observed at the edit time, ``edited`` set (OBS-2). **A forwarded post** is unpacked to its origin
(O28: a time-honest engine must not treat yesterday's signal as today's): the observation takes the
origin's channel and message id as its identity and the original date as its time, and a reply to it
names the origin's message id too. A post whose origin the Bot API withholds — a user, a chat without a
message id, a hidden user — keeps the forward's own identity and time and carries the marker
``forward_origin_hidden``. ``ANALYST_CHANNEL_ID`` selects the channel, by its numeric id or its
``@username``; a post in any other chat is ignored.

**Order and idempotency.** Each delivered batch is emitted in original order — by observed time, ties
by message id — because a forward carries its origin's time, which can precede the posts beside it.
What an earlier batch already delivered is never revised: a forward that arrives after later posts is
folded when it arrives, at its own time. A reconnect can deliver the same update twice; an observation
is identified by its channel, its message id and its observed time, and a delivery that shows the same
content again yields nothing (a second edit inside the same second is another revision, not a
duplicate). The update offset is kept in memory only: a restart sees what Telegram still delivers.

**Albums.** The Bot API delivers an album as one post per photo (a media group); each becomes its own
observation, where the export shows one message holding several photo references.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Coroutine, Iterator, Sequence
from concurrent.futures import CancelledError as FutureCancelledError
from concurrent.futures import Future
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Protocol, TypeVar

from analyst.domain.channel import (
    FORWARD_ORIGIN_HIDDEN,
    MediaKind,
    MediaReference,
    SourceObservation,
)

if TYPE_CHECKING:
    from telegram import File, Message, MessageOrigin, Update

DEFAULT_POLL_SECONDS = 25.0
"""How long one ``getUpdates`` call holds the connection open waiting for a post (long polling)."""

REMEMBERED_OBSERVATIONS = 4096
"""How many recent observations the source keeps to know a redelivered one: a few batches' worth, so the
memory a session holds stays bounded. A redelivery is always an unconfirmed update, so it comes within
the batches that follow the reconnect."""

ALLOWED_UPDATES: tuple[str, ...] = ("message", "edited_message", "channel_post", "edited_channel_post")
"""The update types read: posts in the channel, messages where the configured channel is a chat that
delivers them as such, and the edits of both."""

SHUTDOWN_SECONDS = 10.0
"""How long closing the client waits for the Bot API session to shut down before the process moves on."""


@dataclass(frozen=True)
class ForwardOrigin:
    """Where a forwarded post came from, as the Bot API shows it: the origin channel and its message id
    when it names them, and the original date — which it always gives."""

    channel_id: int | None
    message_id: int | None
    date: datetime

    def identified(self) -> tuple[int, int, datetime] | None:
        """The origin's channel, message and date when the source shows them — what a forwarded post's
        observation takes as its identity and time; ``None`` when it withholds them."""
        if self.channel_id is None or self.message_id is None:
            return None
        return self.channel_id, self.message_id, self.date


@dataclass(frozen=True)
class TelegramMedia:
    """Media a post carries: the kind — the observation's vocabulary — and the Bot API's ``file_id``
    where the media has a file to fetch."""

    kind: MediaKind
    file_id: str | None = None


@dataclass(frozen=True)
class TelegramPost:
    """One delivered update in the source's terms, before any reading: which chat and message, when it
    was posted and edited, what it says and carries, what it replies to and forwards."""

    update_id: int
    chat_id: int
    message_id: int
    date: datetime
    chat_username: str | None = None
    text: str = ""
    media: tuple[TelegramMedia, ...] = ()
    reply_to: int | None = None
    reply_to_origin: ForwardOrigin | None = None
    forward_origin: ForwardOrigin | None = None
    edit_date: datetime | None = None


class TelegramClient(Protocol):
    """The minimal client the live source reads through.

    ``updates`` returns the next batch of delivered posts — ``offset`` is the update id to continue
    from, ``timeout`` the seconds to hold the connection open waiting — and confirms nothing itself:
    which updates are confirmed is the caller's, through the offset it passes next. ``photo`` returns
    the bytes of a photo the Bot API holds, or ``None`` when it has none to give for that ``file_id``.
    """

    def updates(self, offset: int | None, timeout: float) -> tuple[TelegramPost, ...]: ...

    def photo(self, file_id: str) -> bytes | None: ...

    def close(self) -> None: ...


class TelegramClientError(RuntimeError):
    """The Bot API could not be read. The message names the cause with the token redacted;
    ``transient`` says a later call could succeed — a network failure, a flood wait — where a wrong
    token or a refused chat is final. ``retry_after`` is the seconds the Bot API asked to wait."""

    def __init__(self, message: str, *, transient: bool = False, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.transient = transient
        self.retry_after = retry_after


class LiveTelegramSource:
    """The live Telegram input adapter: ``SourceObservationProtocol`` over a ``TelegramClient``.

    ``channel`` is the channel whose posts are read — its numeric chat id or its ``@username``. The
    source keeps only what a session needs to relate its observations: the offset and the most recent
    observations, in memory and nowhere else. ``close`` closes the client.
    """

    def __init__(self, client: TelegramClient, channel: int | str, *, poll_seconds: float = DEFAULT_POLL_SECONDS) -> None:
        self._client = client
        self._channel = channel
        self._poll_seconds = poll_seconds
        self._seen: OrderedDict[tuple[int, SourceObservation], None] = OrderedDict()
        self._ignored = 0
        self._duplicates = 0

    def observations(self) -> Iterator[SourceObservation]:
        offset: int | None = None
        while True:
            posts = self._client.updates(offset, self._poll_seconds)
            watched: list[tuple[TelegramPost, int, int, datetime]] = []
            for post in posts:
                identity = _identity(post)
                if identity is not None and self._watches(post):
                    watched.append((post, *identity))
            self._ignored += len(posts) - len(watched)
            for post, channel_id, message_id, date in sorted(
                watched, key=lambda item: (_observed_at(item[0], item[3]), item[1], item[2])
            ):
                observation = _observation(post, channel_id=channel_id, message_id=message_id, date=date)
                key = (channel_id, observation)
                if key in self._seen:
                    self._duplicates += 1
                    continue
                self._seen[key] = None
                while len(self._seen) > REMEMBERED_OBSERVATIONS:
                    self._seen.popitem(last=False)
                yield observation
            newest = max((post.update_id for post in posts), default=None)
            # The batch is confirmed once every post in it has been offered: an interrupted one stays
            # unconfirmed, and Telegram delivers it again to the next session.
            if newest is not None:
                offset = newest + 1

    @property
    def ignored_updates(self) -> int:
        """The posts delivered in a chat other than the configured channel."""
        return self._ignored

    @property
    def duplicate_updates(self) -> int:
        """The deliveries that repeated an observation already supplied."""
        return self._duplicates

    def close(self) -> None:
        self._client.close()

    def _watches(self, post: TelegramPost) -> bool:
        if isinstance(self._channel, int):
            return post.chat_id == self._channel
        return post.chat_username is not None and post.chat_username.lower() == self._channel.removeprefix("@").lower()


class LivePhotos:
    """Resolves a live observation's photo reference to the bytes the Bot API holds — the loader the live
    composition gives the chart extractor, which resolves the reference it is handed through it. A
    reference that is no photo, or names no file, resolves to nothing.

    A photo the client could not deliver resolves to nothing too, whether the Bot API refused it for
    good or the network failed it again and again until the client's bounded retries were spent: the
    chart stays unread, the message is still read from its text — a deal is born from its announce's
    words, the chart's levels stay unresolved with their marker, as with charts off — and the session
    goes on. One photo is no reason to lose a message or to end a session. Each failure is kept in
    ``undelivered`` with its cause, and the live loop logs the message as important (``app.live``).
    """

    def __init__(self, client: TelegramClient) -> None:
        self._client = client
        self.undelivered: list[tuple[str, str]] = []
        """Every photo the client did not deliver: its file reference and the cause, in order."""

    def __call__(self, reference: MediaReference) -> bytes | None:
        if reference.kind != "photo" or reference.path is None:
            return None
        try:
            return self._client.photo(reference.path)
        except TelegramClientError as error:
            self.undelivered.append((reference.path, str(error)))
            return None


def _identity(post: TelegramPost) -> tuple[int, int, datetime] | None:
    """The channel, message id and time the post's observation takes: the origin's when the post
    forwards one the Bot API identifies, the post's own otherwise (O28)."""
    origin = post.forward_origin
    if origin is not None and (identified := origin.identified()) is not None:
        return identified
    return post.chat_id, post.message_id, post.date


def _observed_at(post: TelegramPost, date: datetime) -> datetime:
    return post.edit_date if post.edit_date is not None else date


def _observation(post: TelegramPost, *, channel_id: int, message_id: int, date: datetime) -> SourceObservation:
    origin = post.forward_origin
    markers = (FORWARD_ORIGIN_HIDDEN,) if origin is not None and origin.identified() is None else ()
    reply_to = post.reply_to
    if reply_to is not None and post.reply_to_origin is not None and (identified := post.reply_to_origin.identified()) is not None:
        reply_to = identified[1]  # a reply to a forwarded post names the origin's message, as that post's observation does
    media = tuple(MediaReference(kind=reference.kind, path=reference.file_id) for reference in post.media)
    if post.edit_date is None:
        return SourceObservation(
            source="telegram",
            id=message_id,
            sent_at=date,
            observed_at=date,
            reply_to=reply_to,
            text=post.text,
            media=media,
            forwarded=origin is not None,
            markers=markers,
        )
    return SourceObservation(
        source="telegram",
        id=message_id,
        kind="edit",
        sent_at=date,
        observed_at=post.edit_date,
        reply_to=reply_to,
        text=post.text,
        media=media,
        forwarded=origin is not None,
        edited=True,
        edited_at=post.edit_date,
        markers=markers,
    )


# ---- the real client ------------------------------------------------------------------------------------------


class _BotApi(Protocol):
    """The surface of the Bot API object the real client reads through — python-telegram-bot's ``Bot``;
    a test hands a stub that answers the same calls."""

    async def initialize(self) -> None: ...

    async def shutdown(self) -> None: ...

    def get_updates(
        self, *, offset: int | None = ..., timeout: int | None = ..., allowed_updates: Sequence[str] | None = ...
    ) -> Coroutine[Any, Any, tuple[Update, ...]]: ...

    def get_file(self, file_id: str) -> Coroutine[Any, Any, File]: ...


_T = TypeVar("_T")

_QUIET_LOGGERS = ("telegram", "httpx")
"""The loggers of the two libraries the client reads through, silenced to ``WARNING`` for as long as a real
client is open: python-telegram-bot logs the Bot API URL — the token in its path — when the bot is
built, at ``DEBUG``; httpx logs every request line, the same URL, at ``INFO``. A session's log must
never carry the token, whatever the logging configuration."""

_open_clients = 0
_saved_levels: dict[str, int] = {}
"""The open real clients, and the levels the libraries' loggers had before the first of them silenced
them: the first client to open saves them, the last to close puts them back."""


def _quiet() -> None:
    """Silence the libraries' loggers for as long as a real client is open (``_QUIET_LOGGERS``)."""
    global _open_clients, _saved_levels
    if _open_clients == 0:
        _saved_levels = {name: logging.getLogger(name).level for name in _QUIET_LOGGERS}
        for name in _QUIET_LOGGERS:
            logging.getLogger(name).setLevel(logging.WARNING)
    _open_clients += 1


def _unquiet() -> None:
    """One client fewer: when none is left, the levels the process had return."""
    global _open_clients
    _open_clients -= 1
    if _open_clients == 0:
        for name, level in _saved_levels.items():
            logging.getLogger(name).setLevel(level)
        _saved_levels.clear()


def _open_bot(token: str) -> _BotApi:
    """The one place the Bot API library is used: imported and constructed here, when the real client is
    built — in live mode, never at import time."""
    import telegram

    return telegram.Bot(token=token)


def _utc(moment: datetime) -> datetime:
    """A Bot API time in aware UTC: the library gives aware times, and one without a zone is taken as UTC."""
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)


def _origin(origin: MessageOrigin | None) -> ForwardOrigin | None:
    """A forward's origin in the source's terms: the channel and the message the Bot API names — a
    channel gives both, a chat that sent on its own behalf gives the chat alone — and the original date
    it always gives."""
    import telegram

    if origin is None:
        return None
    if isinstance(origin, telegram.MessageOriginChannel):
        return ForwardOrigin(channel_id=origin.chat.id, message_id=origin.message_id, date=_utc(origin.date))
    if isinstance(origin, telegram.MessageOriginChat):
        return ForwardOrigin(channel_id=origin.sender_chat.id, message_id=None, date=_utc(origin.date))
    return ForwardOrigin(channel_id=None, message_id=None, date=_utc(origin.date))


_FILE_MEDIA: tuple[tuple[str, MediaKind], ...] = (
    ("voice", "voice"),
    ("video_note", "video"),
    ("audio", "audio"),
    ("video", "video"),
    ("animation", "video"),
    ("document", "file"),
    ("sticker", "other"),
)
_PLAIN_MEDIA: tuple[tuple[str, MediaKind], ...] = (
    ("poll", "poll"),
    ("contact", "contact"),
    ("game", "game"),
    ("giveaway", "giveaway"),
    ("location", "location"),
    ("venue", "venue"),
)


def _media_of(message: Message) -> tuple[TelegramMedia, ...]:
    """The media a post carries, the photo first and at its largest — the one the export references."""
    media: list[TelegramMedia] = [TelegramMedia(kind="photo", file_id=message.photo[-1].file_id)] if message.photo else []
    for name, kind in _FILE_MEDIA:
        attachment: Any = getattr(message, name)
        if attachment is not None:
            media.append(TelegramMedia(kind=kind, file_id=getattr(attachment, "file_id", None)))
    media.extend(TelegramMedia(kind=kind) for name, kind in _PLAIN_MEDIA if getattr(message, name) is not None)
    if not media and message.effective_attachment is not None:
        media.append(TelegramMedia(kind="other"))
    return tuple(media)


def _post(update: Update) -> TelegramPost | None:
    """One Bot API update as the source's record: a channel post or a message, new or edited, with what
    it replies to and forwards; ``None`` for an update of any other kind."""
    if update.channel_post is not None:
        message, edit_date = update.channel_post, None
    elif update.edited_channel_post is not None:
        message, edit_date = update.edited_channel_post, update.edited_channel_post.edit_date
    elif update.message is not None:
        message, edit_date = update.message, None
    elif update.edited_message is not None:
        message, edit_date = update.edited_message, update.edited_message.edit_date
    else:
        return None
    target = message.reply_to_message
    return TelegramPost(
        update_id=update.update_id,
        chat_id=message.chat.id,
        message_id=message.message_id,
        date=_utc(message.date),
        chat_username=message.chat.username,
        text=message.text or message.caption or "",
        media=_media_of(message),
        reply_to=None if target is None else target.message_id,
        reply_to_origin=_origin(target.forward_origin) if target is not None else None,
        forward_origin=_origin(message.forward_origin),
        edit_date=None if edit_date is None else _utc(edit_date),
    )


class BotApiTelegramClient:
    """``TelegramClient`` over python-telegram-bot's long polling: the real client.

    The composition builds it in telegram mode and nothing else does; the library is imported when it is
    built and at no other time. The library is asynchronous, so the client runs its event loop on a
    thread of its own and answers synchronously — one call at a time, which is all the live loop asks.
    A transient failure — the network, a flood wait — is retried a bounded number of times before it
    surfaces; a wrong token or a refused chat surfaces at once, with the token redacted. ``bot`` is the
    Bot API object read through, built here from the token; a test hands a stub. ``close`` shuts the
    Bot API session down and stops the thread.
    """

    def __init__(
        self,
        token: str,
        *,
        retries: int = 3,
        pause: Callable[[float], None] = time.sleep,
        bot: _BotApi | None = None,
    ) -> None:
        self._token = token
        self._retries = retries
        self._pause = pause
        _quiet()
        try:
            self._bot: _BotApi = _open_bot(token) if bot is None else bot
        except BaseException:
            _unquiet()
            raise
        self._initialized = False
        self._closed = False
        self._in_flight: set[Future[Any]] = set()
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="analyst-telegram", daemon=True)
        self._thread.start()

    def updates(self, offset: int | None, timeout: float) -> tuple[TelegramPost, ...]:
        return self._retrying(lambda: self._call(self._poll(offset, timeout)))

    def photo(self, file_id: str) -> bytes | None:
        return self._retrying(lambda: self._call(self._download(file_id)))

    @property
    def closed(self) -> bool:
        """Whether the client was closed: a closed client answers nothing."""
        return self._closed

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for future in tuple(self._in_flight):
            future.cancel()
        if self._thread.is_alive():
            try:
                asyncio.run_coroutine_threadsafe(self._release(), self._loop).result(timeout=SHUTDOWN_SECONDS)
            except (Exception, asyncio.CancelledError):
                pass  # closing is best effort: the session is on its way out
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=SHUTDOWN_SECONDS)
            if not self._thread.is_alive():
                self._loop.close()
        _unquiet()

    async def _release(self) -> None:
        """On the loop's thread, in order: the calls in flight take their cancellation, the Bot API session
        is shut down — each of the bot's two request objects — and a cancelled call is given its last turn,
        so that nothing of the client is left pending when the loop stops."""
        await asyncio.sleep(0)
        await self._bot.shutdown()
        await asyncio.sleep(0)

    def _retrying(self, attempt: Callable[[], _T]) -> _T:
        failures = 0
        while True:
            try:
                return attempt()
            except TelegramClientError as error:
                if not error.transient or failures >= self._retries:
                    raise
                failures += 1
                self._pause(min(2.0**failures, 30.0) if error.retry_after is None else error.retry_after)

    def _call(self, coroutine: Coroutine[Any, Any, _T]) -> _T:
        if self._closed:
            coroutine.close()
            raise TelegramClientError("the Telegram client is closed")
        future: Future[_T] = asyncio.run_coroutine_threadsafe(coroutine, self._loop)
        self._in_flight.add(future)
        # The call is in flight until it is done — not until its caller stops waiting for it: a caller
        # interrupted by a signal goes away while the call still runs, and the close must still end it.
        future.add_done_callback(self._in_flight.discard)
        try:
            return future.result()
        except (asyncio.CancelledError, FutureCancelledError):
            raise TelegramClientError("the Telegram call was cancelled") from None

    async def _ready(self) -> _BotApi:
        if not self._initialized:
            await self._bot.initialize()
            self._initialized = True
        return self._bot

    async def _poll(self, offset: int | None, timeout: float) -> tuple[TelegramPost, ...]:
        try:
            bot = await self._ready()
            updates = await bot.get_updates(offset=offset, timeout=int(timeout), allowed_updates=list(ALLOWED_UPDATES))
        except Exception as error:
            raise self._translated(error) from None
        return tuple(post for update in updates if (post := _post(update)) is not None)

    async def _download(self, file_id: str) -> bytes | None:
        try:
            bot = await self._ready()
            try:
                file = await bot.get_file(file_id)
            except Exception as error:
                if _is_library_error(error, "BadRequest"):
                    return None  # the Bot API has no file to give for this id: too big, or not one it holds
                raise
            if file.file_path is None:
                return None
            return bytes(await file.download_as_bytearray())
        except Exception as error:
            raise self._translated(error) from None

    def _translated(self, error: Exception) -> TelegramClientError:
        """The library's error as the client's: its type and message, the token redacted, and whether a
        later call could succeed. ``BadRequest`` is a subclass of ``NetworkError`` in the library and
        is final all the same."""
        transient = _is_library_error(error, "RetryAfter") or _is_library_error(error, "TimedOut") or (
            _is_library_error(error, "NetworkError") and not _is_library_error(error, "BadRequest")
        )
        retry_after = getattr(error, "retry_after", None)
        if isinstance(retry_after, timedelta):  # the library's opt-in time type
            retry_after = retry_after.total_seconds()
        return TelegramClientError(
            self._redact(f"{type(error).__name__}: {error}"),
            transient=transient,
            retry_after=None if retry_after is None else float(retry_after),
        )

    def _redact(self, text: str) -> str:
        return text.replace(self._token, "[token]") if self._token else text


def _is_library_error(error: BaseException, name: str) -> bool:
    """Whether ``error`` is the Bot API library's error class of that name — looked up by name, so the
    library is not imported for it."""
    import telegram.error

    return isinstance(error, getattr(telegram.error, name))


__all__ = [
    "ALLOWED_UPDATES",
    "DEFAULT_POLL_SECONDS",
    "REMEMBERED_OBSERVATIONS",
    "BotApiTelegramClient",
    "ForwardOrigin",
    "LivePhotos",
    "LiveTelegramSource",
    "SHUTDOWN_SECONDS",
    "TelegramClient",
    "TelegramClientError",
    "TelegramMedia",
    "TelegramPost",
]
