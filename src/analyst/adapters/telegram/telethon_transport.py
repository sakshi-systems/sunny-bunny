"""Telethon MTProto transport: the wire half of the O28 relay (025 Part A).

The production intake is a self-hosted MTProto userbot relay (ORACLE
O28): this module is its TELETHON HALF —
:class:`TelethonMtprotoTransport` owns a real Telethon client,
converts wire events into 024's neutral ``MtprotoEvent`` records and
implements the 024 :class:`MtprotoTransport` Protocol. The batch/ack
delivery contract carries over UNCHANGED and UNREIMPLEMENTED: the
records are pushed into 024's own tested ``MtprotoBatchQueue`` and
``poll_events``/``ack`` delegate to it.

The asyncio bridge: Telethon is async; the engine's poll is sync. The
transport owns ONE daemon thread running ONE private event loop; the
client is built, started and called on that loop; every client call
from the sync surface crosses via ``run_coroutine_threadsafe(...)``
followed by ``.result()``. A dead or stopped loop surfaces as
:class:`MtprotoTransportError` with the operation named and a short
reason.

The lazy-import seam (the only telethon import in ``src/``): importing
THIS module never imports telethon. The constructor's
``client_factory`` default (:func:`_default_client_factory`) imports
telethon INSIDE the function body (the cli/events.py pattern) and
builds ``TelegramClient(session, api_id, api_hash)``; tests inject a
factory returning a fake client, so the real import path is never
exercised there. The client a factory returns must expose the
attribute ``mtproto_event_builders``: the (new message, message
edited, message deleted) event spec triple the transport registers
its handlers with, in that positional order — telethon's
``events.NewMessage``, ``events.MessageEdited`` and
``events.MessageDeleted`` under the default factory, a fake's own
markers otherwise. The attribute exists because the transport must
never name telethon's classes: the event specs cross the same factory
seam as the client.

The conversion table (wire object → neutral record; pinned
field-by-field by the tests):

- new/edited message → ``MtprotoNewMessage`` /
  ``MtprotoEditedMessage`` with ``chat_id`` = the event's chat id,
  ``message_id`` = ``message.id``, ``date`` = ``message.date``
  verbatim (tz-aware UTC, never converted), ``from_name`` = the
  post_author → username → first_name chain (``message.post_author``
  first; else the sender's ``username``; else its ``first_name``;
  else ``None`` — the sender is the event's already-resolved one, or
  an async ``event.get_sender()`` on the loop; a fetch failure means
  no name, never a dropped message), ``text`` = ``message.message or
  ""``, ``photo_handle`` = ``str(message.id)`` when the message
  carries a photo else ``None`` (the handle is opaque and
  transport-scoped — this transport resolves it back to the message
  by id on the watched channel), ``reply_to_message_id`` =
  ``message.reply_to.reply_to_msg_id`` or ``None``.
- message deleted → ``MtprotoDeletedMessages`` with the event's
  ``chat_id`` (may be ``None`` — a private-box delete is pushed
  VERBATIM; the watched-channel filter and the unattributable-delete
  drop live in 024's source ABOVE this transport) and the deleted
  ids in wire order.

The handlers are registered for ALL chats — unfiltered, by design:
the 024 source does the filtering above, so pre-filtering here would
only duplicate it.

Login policy: ``connect()`` passes the ``code_callback`` through to
the client's start sequence when one is provided; with NO callback an
unauthorized session fails FAST (``"login required"``) — an
unattended relay process must never block on interactive stdin. An
existing authorized session needs no login (the client's own
behavior). The one-time interactive login (phone and code, owner's
side) is task 026's owner-gated runbook, not this module's business;
this module itself never reads stdin.

Credential hygiene (the 012/024 rule): api_id, api_hash and the
session name reach the transport only through its constructor and
never appear in a ``repr``, an exception message or a log line. The
reason strings inside :class:`MtprotoTransportError` are fixed
phrases or the failing exception's CLASS NAME only — library
exception texts are never stringified into a reason, because a wire
error message is not trusted to be credential-free (the sentinel
tests pin this).

``close()`` is idempotent: the client is disconnected on the loop,
the loop thread is stopped and joined, and a second call is a no-op.

Pyright-strict strategy (025 Part C; telethon==1.46.0 ships no type
stubs — verified by the resolution probe): the public surface of this
module is fully typed (``MtprotoEvent``, ``bytes``, ``float``,
``None``); the untyped seam values (the client, the event specs, the
wire objects crossing the handlers) are held as ``Any`` at the
boundary and nothing above the seam is inferred from them. The
NARROWEST pragmas sit at the lazy import line inside
:func:`_default_client_factory`:

- ``reportMissingTypeStubs`` — telethon has no stubs and no
  ``py.typed`` marker; the import line cannot resolve to typed
  symbols.

That is the complete list; ``src/`` contains no other ``pyright:
ignore`` (measured at zero before this task) and nothing outside this
module imports telethon.
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from analyst.adapters.telegram.mtproto import (
    MTPROTO_POLL_TIMEOUT,
    MtprotoBatchQueue,
    MtprotoDeletedMessages,
    MtprotoEditedMessage,
    MtprotoEvent,
    MtprotoNewMessage,
    MtprotoTransportError,
)

_T = TypeVar("_T")

#: The client attribute carrying the (new, edited, deleted) event spec
#: triple. Documented in the module docstring: the default factory
#: attaches telethon's event classes, an injected fake its own markers
#: — the transport itself never names telethon's classes.
_EVENT_BUILDERS_ATTR = "mtproto_event_builders"

_LOOP_START_TIMEOUT = 5.0
_CLOSE_JOIN_TIMEOUT = 5.0


def _default_client_factory(session: str, api_id: int, api_hash: str) -> Any:
    """Build the real TelegramClient; the ONLY telethon import site.

    Imported at CALL time (the cli/events.py pattern): importing this
    module must never import telethon, so the heavy dependency loads
    only when the default factory is actually used. The event classes
    are attached to the client here (they cannot be named anywhere
    else without importing telethon at module scope).
    """
    from telethon import TelegramClient, events  # pyright: ignore[reportMissingTypeStubs]

    client: Any = TelegramClient(session, api_id, api_hash)
    setattr(
        client,
        _EVENT_BUILDERS_ATTR,
        (events.NewMessage, events.MessageEdited, events.MessageDeleted),
    )
    return client


class TelethonMtprotoTransport:
    """The real Telethon ``MtprotoTransport`` (the O28 wire half).

    The client lives on a private daemon-thread event loop; see the
    module docstring for the bridge, the lazy-import seam, the
    conversion table and the pyright strategy.
    """

    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session: str,
        channel_id: int,
        *,
        client_factory: Callable[..., Any] | None = None,
        code_callback: Callable[[], str] | None = None,
        poll_timeout: float = MTPROTO_POLL_TIMEOUT,
    ) -> None:
        self._api_id = api_id
        self._api_hash = api_hash
        self._session = session
        self._channel_id = channel_id
        self._client_factory = client_factory
        self._code_callback = code_callback
        self._poll_timeout = poll_timeout
        self._queue = MtprotoBatchQueue()
        self._client: Any = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._loop_thread: threading.Thread | None = None
        self._closed = False

    def __repr__(self) -> str:
        return (
            f"TelethonMtprotoTransport(channel_id={self._channel_id!r},"
            f" connected={self._client is not None})"
        )

    # -- lifecycle ------------------------------------------------------

    def connect(self) -> None:
        """Start the loop, build and start the client, register handlers.

        With a ``code_callback`` the callback is passed through to the
        client's start sequence; without one an unauthorized session
        fails fast (``"login required"``) — never interactive stdin.
        """
        if self._closed:
            raise MtprotoTransportError("connect", "transport is closed")
        if self._client is not None:
            raise MtprotoTransportError("connect", "already connected")
        self._ensure_loop()
        self._run_on_loop("connect", self._connect_on_loop())

    def close(self) -> None:
        """Disconnect the client and stop the loop; idempotent."""
        if self._closed:
            return
        self._closed = True
        client = self._client
        loop = self._loop
        thread = self._loop_thread
        if loop is not None and loop.is_running():
            if client is not None:
                try:
                    self._run_on_loop("close", self._disconnect_on_loop())
                except MtprotoTransportError:
                    # Teardown is best-effort: the disconnect failure is
                    # reported nowhere, but the loop stop below is the
                    # guarantee close() always keeps.
                    pass
            loop.call_soon_threadsafe(loop.stop)
        if thread is not None:
            thread.join(_CLOSE_JOIN_TIMEOUT)
        self._client = None

    # -- the 024 MtprotoTransport Protocol surface ----------------------

    def poll_events(self, timeout: float | None = None) -> list[MtprotoEvent]:
        """Serve the queued batch; an un-acked batch re-serves verbatim.

        ``timeout=None`` falls back to the constructor's
        ``poll_timeout`` (the transport's own poll budget).
        """
        if timeout is None:
            timeout = self._poll_timeout
        return self._queue.serve(timeout)

    def download_photo(self, handle: str) -> bytes:
        """Download the photo for an opaque transport-scoped handle."""
        return self._run_on_loop("download_photo", self._download_on_loop(handle))

    def ack(self) -> None:
        """Mark the served batch delivered (delegates to the queue)."""
        self._queue.ack()

    # -- the 026 MtprotoBackfill surface ----------------------------------

    def backfill(self, limit: int) -> list[MtprotoNewMessage]:
        """The ``limit`` most recent channel messages, ASCENDING.

        A history snapshot: each record is the message's CURRENT
        revision — edits that happened before the relay started are
        already folded into the snapshot; edits after start arrive
        live. Telethon's ``get_messages(channel, limit=...)`` returns
        NEWEST→OLDEST (verified in the installed 1.46.0); the records
        are reversed to ASCENDING message order. Not connected →
        :class:`MtprotoTransportError` ``("backfill", "not
        connected")``.

        The records are RETURNED directly, never pushed into
        :class:`MtprotoBatchQueue`: the relay applies backfill
        BEFORE its poll loop, so any live event that queued during
        the fetch applies AFTER the snapshot — the buffer always
        ends at the newest revision (the queue-push alternative
        could apply an older snapshot revision over a live edit;
        direct-return + apply-first avoids that race).

        ``from_name`` is ``message.post_author`` or ``None`` — NO
        sender fetch here: resolving N historical senders is N API
        calls for a decorative field, and the live chain
        (post_author → username → first_name) is the live wire's
        business (:meth:`_convert_message`).
        """
        if self._client is None:
            raise MtprotoTransportError("backfill", "not connected")
        return self._run_on_loop("backfill", self._backfill_on_loop(limit))

    async def _backfill_on_loop(self, limit: int) -> list[MtprotoNewMessage]:
        """Fetch the history slice on the loop and convert it."""
        client = self._client
        if client is None:
            # The race guard: close() may have run since the sync
            # check in backfill().
            raise MtprotoTransportError("backfill", "not connected")
        messages = await client.get_messages(self._channel_id, limit=limit)
        records: list[MtprotoNewMessage] = []
        for message in reversed(messages):
            # The same reply-header extraction as _convert_message.
            reply_to_message_id: int | None = None
            reply_header = message.reply_to
            if reply_header is not None:
                reply_id = getattr(reply_header, "reply_to_msg_id", None)
                if isinstance(reply_id, int):
                    reply_to_message_id = reply_id
            post_author = getattr(message, "post_author", None)
            records.append(
                MtprotoNewMessage(
                    chat_id=self._channel_id,
                    message_id=message.id,
                    date=message.date,
                    from_name=(
                        post_author
                        if isinstance(post_author, str) and post_author
                        else None
                    ),
                    text=message.message or "",
                    photo_handle=str(message.id)
                    if message.photo is not None
                    else None,
                    reply_to_message_id=reply_to_message_id,
                )
            )
        return records

    # -- the asyncio bridge ----------------------------------------------

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        """The private loop, started on its own daemon thread."""
        if self._loop is not None:
            return self._loop
        loop = asyncio.new_event_loop()
        started = threading.Event()
        thread = threading.Thread(
            target=self._run_loop, args=(loop, started),
            name="telethon-mtproto-transport", daemon=True,
        )
        self._loop = loop
        self._loop_thread = thread
        thread.start()
        # The event is set by a callback scheduled ON the loop, so a
        # return here means run_forever is already dispatching.
        if not started.wait(_LOOP_START_TIMEOUT):
            raise MtprotoTransportError("connect", "event loop did not start")
        return loop

    def _run_loop(
        self, loop: asyncio.AbstractEventLoop, started: threading.Event
    ) -> None:
        """The daemon thread body: run the loop until it is stopped."""
        loop.call_soon_threadsafe(started.set)
        try:
            loop.run_forever()
        finally:
            loop.close()

    def _run_on_loop(self, operation: str, coro: Coroutine[Any, Any, _T]) -> _T:
        """Run ``coro`` on the loop; a dead loop is an operation error."""
        loop = self._loop
        if loop is None or not loop.is_running():
            # The coroutine never started: close it instead of
            # leaving it to the garbage collector (an un-awaited
            # coroutine warns at collection time).
            coro.close()
            raise MtprotoTransportError(operation, "event loop is not running")
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        try:
            return future.result()
        except MtprotoTransportError:
            raise
        except BaseException as error:
            # BaseException on purpose: a stopped loop leaves the
            # future cancelled (CancelledError is a BaseException).
            # The reason is the exception CLASS NAME only — library
            # texts are never stringified into a reason.
            raise MtprotoTransportError(
                operation, type(error).__name__
            ) from None

    # -- connect/close coroutines (on the loop) --------------------------

    async def _connect_on_loop(self) -> None:
        """Build and start the client, then register the handlers."""
        factory = self._client_factory or _default_client_factory
        client = factory(
            session=self._session, api_id=self._api_id, api_hash=self._api_hash
        )
        if self._code_callback is not None:
            await client.start(code_callback=self._code_callback)
        else:
            # Telethon's is_user_authorized() performs an API call and
            # RAISES ConnectionError on a client that was never
            # connect()ed (the 2026-12-03 production incident): connect
            # FIRST, check authorization, then start (start() on an
            # already-connected authorized client is a no-op wrapper).
            await client.connect()
            if not await client.is_user_authorized():
                # Fail FAST: an unattended relay must never prompt.
                await client.disconnect()
                raise MtprotoTransportError("connect", "login required")
            await client.start()
        builders = getattr(client, _EVENT_BUILDERS_ATTR, None)
        if builders is None:
            raise MtprotoTransportError(
                "connect", "client factory did not provide event builders"
            )
        new_builder, edited_builder, deleted_builder = builders
        client.add_event_handler(self._on_new_message, new_builder)
        client.add_event_handler(self._on_edited_message, edited_builder)
        client.add_event_handler(self._on_deleted_messages, deleted_builder)
        self._client = client

    async def _disconnect_on_loop(self) -> None:
        client = self._client
        if client is not None:
            await client.disconnect()

    async def _download_on_loop(self, handle: str) -> bytes:
        """Resolve the message by id on the watched channel, download."""
        client = self._client
        if client is None:
            raise MtprotoTransportError("download_photo", "not connected")
        try:
            message_id = int(handle)
        except ValueError:
            raise MtprotoTransportError("download_photo", "unknown handle") from None
        message = await client.get_messages(self._channel_id, ids=message_id)
        if message is None:
            raise MtprotoTransportError("download_photo", "message not found")
        data = await message.download_media(file=bytes)
        if data is None:
            raise MtprotoTransportError("download_photo", "message has no photo")
        return data

    # -- wire event handlers (registered for ALL chats) ------------------

    async def _on_new_message(self, event: Any) -> None:
        record = await self._convert_message(event, MtprotoNewMessage)
        self._queue.push(record)

    async def _on_edited_message(self, event: Any) -> None:
        record = await self._convert_message(event, MtprotoEditedMessage)
        self._queue.push(record)

    async def _on_deleted_messages(self, event: Any) -> None:
        chat_id = getattr(event, "chat_id", None)
        deleted_ids = getattr(event, "deleted_ids", None) or ()
        # Pushed VERBATIM, including a chat_id of None (a private-box
        # delete): the unattributable-delete drop lives in 024's
        # source above this transport.
        self._queue.push(
            MtprotoDeletedMessages(chat_id=chat_id, message_ids=tuple(deleted_ids))
        )

    async def _convert_message(
        self,
        event: Any,
        record_class: type[MtprotoNewMessage] | type[MtprotoEditedMessage],
    ) -> MtprotoNewMessage | MtprotoEditedMessage:
        """The conversion table's message half (see the module docstring)."""
        message = event.message
        reply_to_message_id: int | None = None
        reply_header = message.reply_to
        if reply_header is not None:
            reply_id = getattr(reply_header, "reply_to_msg_id", None)
            if isinstance(reply_id, int):
                reply_to_message_id = reply_id
        record = record_class(
            chat_id=event.chat_id,
            message_id=message.id,
            date=message.date,
            from_name=await self._from_name(event, message),
            text=message.message or "",
            photo_handle=str(message.id) if message.photo is not None else None,
            reply_to_message_id=reply_to_message_id,
        )
        return record

    async def _from_name(self, event: Any, message: Any) -> str | None:
        """post_author → username → first_name → None (the pinned chain)."""
        post_author = getattr(message, "post_author", None)
        if isinstance(post_author, str) and post_author:
            return post_author
        sender = getattr(event, "sender", None)
        if sender is None:
            try:
                sender = await event.get_sender()
            except Exception:
                # The name is decorative, the message is the signal: a
                # sender-resolution failure means no name, never a
                # dropped wire event.
                sender = None
        username = getattr(sender, "username", None)
        if isinstance(username, str) and username:
            return username
        first_name = getattr(sender, "first_name", None)
        if isinstance(first_name, str) and first_name:
            return first_name
        return None
