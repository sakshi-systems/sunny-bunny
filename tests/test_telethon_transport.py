"""Telethon transport tests: fake client, zero network, zero telethon.

The fake is injected through ``client_factory`` and mirrors the client
surface the wrapper uses — event registration, start/authorized
state, message fetch, media download, disconnect — plus a way to FIRE
the registered handlers with fake wire objects ON the transport's own
event loop (where the real dispatcher would run them), so every
conversion and the cross-thread bridge is pinned without a wire. No
test opens a socket and no test imports telethon (the first group
proves it stayed out of ``sys.modules`` through the whole exercise).
"""

from __future__ import annotations

import asyncio
import builtins
import sys
import threading
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from typing import cast

import pytest

from analyst.adapters.telegram.mtproto import (
    MtprotoDeletedMessages,
    MtprotoEditedMessage,
    MtprotoNewMessage,
    MtprotoTransport,
    MtprotoTransportError,
)
from analyst.adapters.telegram.telethon_transport import (
    TelethonMtprotoTransport,
)

CHANNEL_ID = -1001234567890
API_ID = 777888
SENTINEL_API_HASH = "planted-api-hash-DO-NOT-LEAK"
SENTINEL_SESSION = "planted-session-DO-NOT-LEAK"
PHOTO_BYTES = b"\xff\xd8planted-telethon-jpeg-bytes"
UTC_DATE = datetime(2026, 1, 5, 20, 21, 32, 789123, tzinfo=timezone.utc)

# The fake's own event spec markers: the transport registers its
# handlers with whatever triple the client's mtproto_event_builders
# carries, in positional (new, edited, deleted) order.
NEW_MESSAGE_SPEC = "fake-new-message"
EDITED_MESSAGE_SPEC = "fake-edited-message"
DELETED_MESSAGES_SPEC = "fake-deleted-messages"


class FakeSender:
    """The telethon User surface the from_name chain reads."""

    def __init__(self, *, username: str | None, first_name: str | None) -> None:
        self.username = username
        self.first_name = first_name


class FakeReplyHeader:
    """The telethon MessageReplyHeader surface."""

    def __init__(self, reply_to_msg_id: int | None) -> None:
        self.reply_to_msg_id = reply_to_msg_id


class FakeWireMessage:
    """The telethon Message surface the conversion reads + the download."""

    def __init__(
        self,
        message_id: int,
        *,
        text: str = "",
        date: datetime = UTC_DATE,
        post_author: str | None = None,
        has_photo: bool = False,
        reply_to_msg_id: int | None = None,
        photo_bytes: bytes | None = None,
        download_error: Exception | None = None,
    ) -> None:
        self.id = message_id
        self.message = text
        self.date = date
        self.post_author = post_author
        self.photo: object | None = object() if has_photo else None
        self.reply_to: FakeReplyHeader | None = (
            FakeReplyHeader(reply_to_msg_id) if reply_to_msg_id is not None else None
        )
        self.photo_bytes = photo_bytes
        self.download_error = download_error
        self.download_calls: list[dict[str, object]] = []

    async def download_media(self, file: object = None) -> bytes:
        self.download_calls.append({"file": file})
        if self.download_error is not None:
            raise self.download_error
        assert self.photo_bytes is not None
        return self.photo_bytes


class FakeMessageEvent:
    """The events.NewMessage / MessageEdited wire event duck."""

    def __init__(
        self,
        message: FakeWireMessage,
        *,
        chat_id: int,
        sender: FakeSender | None = None,
        fetched_sender: FakeSender | None = None,
        get_sender_error: Exception | None = None,
    ) -> None:
        self.message = message
        self.chat_id = chat_id
        self.sender = sender
        self._fetched_sender = fetched_sender
        self._get_sender_error = get_sender_error

    async def get_sender(self) -> FakeSender | None:
        if self._get_sender_error is not None:
            raise self._get_sender_error
        return self._fetched_sender


class FakeDeletedEvent:
    """The events.MessageDeleted wire event duck."""

    def __init__(self, chat_id: int | None, deleted_ids: list[int]) -> None:
        self.chat_id = chat_id
        self.deleted_ids = deleted_ids


class FakeTelethonClient:
    """The telethon client surface the wrapper uses — zero network.

    Built ON the transport's event loop (the factory is called there),
    so it captures that loop and fires registered handlers on it,
    exactly where the real dispatcher would run them.
    """

    mtproto_event_builders = (
        NEW_MESSAGE_SPEC,
        EDITED_MESSAGE_SPEC,
        DELETED_MESSAGES_SPEC,
    )

    def __init__(self, *, authorized: bool = True) -> None:
        self._loop = asyncio.get_running_loop()
        # Constructed ON the transport's loop, inside its connect
        # coroutine: the current thread IS the bridge's loop thread.
        self.loop_thread = threading.current_thread()
        self.authorized = authorized
        self.handlers: list[tuple[object, Callable[[object], Awaitable[None]]]] = []
        self.start_kwargs: dict[str, object] | None = None
        self.login_code: str | None = None
        self.get_messages_calls: list[tuple[int, int]] = []
        self.messages: dict[int, FakeWireMessage] = {}
        self.disconnect_calls = 0
        self.dispatch_threads: list[int] = []
        self.connected = False
        self.connect_calls = 0

    def add_event_handler(
        self, callback: Callable[[object], Awaitable[None]], event: object = None
    ) -> None:
        self.handlers.append((event, callback))

    async def start(self, **kwargs: object) -> None:
        self.start_kwargs = dict(kwargs)
        code_callback = kwargs.get("code_callback")
        if code_callback is not None:
            # The login path: the callback the transport passed through
            # is invoked and its return value recorded.
            self.login_code = cast("Callable[[], str]", code_callback)()

    async def connect(self) -> None:
        self.connect_calls += 1
        self.connected = True

    async def is_user_authorized(self) -> bool:
        # Real Telethon performs an API call here: a client that was
        # never connect()ed raises ConnectionError (the 2026-12-03
        # production incident) — the fake pins that contract, so a
        # transport ordering regression fails loudly in every test.
        if not self.connected:
            raise ConnectionError("is_user_authorized() before connect()")
        return self.authorized

    async def disconnect(self) -> None:
        self.disconnect_calls += 1

    async def get_messages(self, entity: int, ids: int) -> FakeWireMessage | None:
        self.get_messages_calls.append((entity, ids))
        return self.messages.get(ids)

    def fire(self, spec: object, event: object) -> None:
        """Run the handlers registered for ``spec`` with ``event``.

        The dispatch runs ON the transport's loop, so the push into
        the batch queue crosses the same thread boundary as in
        production.
        """
        callbacks = [callback for (registered, callback) in self.handlers
                     if registered == spec]
        assert callbacks, f"no handler registered for {spec!r}"

        async def _dispatch() -> None:
            self.dispatch_threads.append(threading.get_ident())
            for callback in callbacks:
                await callback(event)

        asyncio.run_coroutine_threadsafe(_dispatch(), self._loop).result(10.0)


class _ClientFactory:
    """Builds the fake client on the transport's loop; keeps the handle."""

    def __init__(self, *, authorized: bool = True) -> None:
        self._authorized = authorized
        self.client: FakeTelethonClient | None = None
        self.call_kwargs: dict[str, object] | None = None

    def __call__(
        self, *, session: str, api_id: int, api_hash: str
    ) -> FakeTelethonClient:
        self.call_kwargs = {"session": session, "api_id": api_id, "api_hash": api_hash}
        self.client = FakeTelethonClient(authorized=self._authorized)
        return self.client


def _make_transport(
    *, authorized: bool = True
) -> tuple[TelethonMtprotoTransport, FakeTelethonClient]:
    """A connected transport over a fresh fake client."""
    factory = _ClientFactory(authorized=authorized)
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    transport.connect()
    assert factory.client is not None
    return transport, factory.client


def test_fake_exercise_never_imports_telethon() -> None:
    transport, fake = _make_transport()
    try:
        # The Protocol pin, checked statically: 024's MtprotoTransport
        # accepts this transport (pyright verifies the assignment).
        protocol: MtprotoTransport = transport
        assert protocol is transport

        message = FakeWireMessage(
            100,
            has_photo=True,
            photo_bytes=PHOTO_BYTES,
        )
        fake.messages[100] = message
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(
                message,
                chat_id=CHANNEL_ID,
                fetched_sender=FakeSender(username="mozart", first_name="Mozart"),
            ),
        )
        events = transport.poll_events(0.5)
        assert len(events) == 1
        assert transport.download_photo("100") == PHOTO_BYTES
        transport.ack()
        # The three handlers registered, one per kind, in order; an
        # authorized session starts with NO login kwargs.
        assert [
            spec for spec, _ in fake.handlers
        ] == [NEW_MESSAGE_SPEC, EDITED_MESSAGE_SPEC, DELETED_MESSAGES_SPEC]
        assert fake.start_kwargs == {}
    finally:
        transport.close()

    assert "telethon" not in sys.modules


def test_new_message_conversion_field_by_field() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(
            100,
            text="Сигнал по 1000PEPE\nОтложка",
            post_author="Mozart",
            has_photo=True,
            reply_to_msg_id=99,
        )
        fake.fire(NEW_MESSAGE_SPEC, FakeMessageEvent(message, chat_id=CHANNEL_ID))
        events = transport.poll_events(0.5)
        transport.ack()

        assert len(events) == 1
        record = events[0]
        assert isinstance(record, MtprotoNewMessage)
        assert record.chat_id == CHANNEL_ID
        assert record.message_id == 100
        # The wire date verbatim: the very object, never converted.
        assert record.date is UTC_DATE
        assert record.date.utcoffset() == timedelta(0)
        assert record.from_name == "Mozart"
        assert record.text == "Сигнал по 1000PEPE\nОтложка"
        assert record.photo_handle == "100"
        assert record.reply_to_message_id == 99
    finally:
        transport.close()


def test_edited_message_conversion_field_by_field() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(
            101,
            text="Исправил цену",
            post_author="Mozart",
            reply_to_msg_id=None,
        )
        fake.fire(EDITED_MESSAGE_SPEC, FakeMessageEvent(message, chat_id=CHANNEL_ID))
        events = transport.poll_events(0.5)
        transport.ack()

        assert len(events) == 1
        record = events[0]
        assert isinstance(record, MtprotoEditedMessage)
        assert not isinstance(record, MtprotoNewMessage)
        assert record.chat_id == CHANNEL_ID
        assert record.message_id == 101
        assert record.date is UTC_DATE
        assert record.from_name == "Mozart"
        assert record.text == "Исправил цену"
        assert record.photo_handle is None
        assert record.reply_to_message_id is None
    finally:
        transport.close()


def test_deleted_messages_verbatim_and_none_chat_pushed() -> None:
    transport, fake = _make_transport()
    try:
        # A private-box delete (chat_id None) is PUSHED verbatim: the
        # unattributable-delete drop lives in 024's source above.
        fake.fire(DELETED_MESSAGES_SPEC, FakeDeletedEvent(None, [9]))
        fake.fire(DELETED_MESSAGES_SPEC, FakeDeletedEvent(CHANNEL_ID, [50, 7, 12]))
        events = transport.poll_events(0.5)
        transport.ack()

        assert events == [
            MtprotoDeletedMessages(None, (9,)),
            MtprotoDeletedMessages(CHANNEL_ID, (50, 7, 12)),
        ]
    finally:
        transport.close()


def test_from_name_post_author_wins() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(
            100, post_author="Mozart", text="Вход"
        )
        event = FakeMessageEvent(
            message,
            chat_id=CHANNEL_ID,
            # A resolvable sender exists but must NOT win.
            fetched_sender=FakeSender(username="underling", first_name="Underling"),
        )
        fake.fire(NEW_MESSAGE_SPEC, event)
        events = transport.poll_events(0.5)
        transport.ack()

        records = [e for e in events if isinstance(e, MtprotoNewMessage)]
        assert [record.from_name for record in records] == ["Mozart"]
    finally:
        transport.close()


def test_from_name_username() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(100, text="Вход")
        event = FakeMessageEvent(
            message,
            chat_id=CHANNEL_ID,
            fetched_sender=FakeSender(username="mozart_user", first_name="Mozart"),
        )
        fake.fire(NEW_MESSAGE_SPEC, event)
        events = transport.poll_events(0.5)
        transport.ack()

        records = [e for e in events if isinstance(e, MtprotoNewMessage)]
        assert [record.from_name for record in records] == ["mozart_user"]
    finally:
        transport.close()


def test_from_name_first_name() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(100, text="Вход")
        event = FakeMessageEvent(
            message,
            chat_id=CHANNEL_ID,
            fetched_sender=FakeSender(username=None, first_name="Mozart"),
        )
        fake.fire(NEW_MESSAGE_SPEC, event)
        events = transport.poll_events(0.5)
        transport.ack()

        records = [e for e in events if isinstance(e, MtprotoNewMessage)]
        assert [record.from_name for record in records] == ["Mozart"]
    finally:
        transport.close()


def test_from_name_none_and_fetch_failure() -> None:
    transport, fake = _make_transport()
    try:
        # Nothing to resolve: no post_author, get_sender yields None.
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(101), chat_id=CHANNEL_ID),
        )
        # A fetch failure means no name — the message still lands.
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(
                FakeWireMessage(102),
                chat_id=CHANNEL_ID,
                get_sender_error=RuntimeError("sender fetch failed"),
            ),
        )
        events = transport.poll_events(0.5)
        transport.ack()

        records = [e for e in events if isinstance(e, MtprotoNewMessage)]
        assert [record.from_name for record in records] == [None, None]
        assert [record.message_id for record in records] == [101, 102]
    finally:
        transport.close()


def test_photo_handle_rules() -> None:
    transport, fake = _make_transport()
    try:
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(100, has_photo=True), chat_id=CHANNEL_ID),
        )
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(101), chat_id=CHANNEL_ID),
        )
        events = transport.poll_events(0.5)
        transport.ack()

        records = [e for e in events if isinstance(e, MtprotoNewMessage)]
        # A photo message: the handle is str of the message id; a text
        # message: no handle at all.
        assert [record.photo_handle for record in records] == ["100", None]
    finally:
        transport.close()


def test_handler_runs_on_loop_thread_served_from_main() -> None:
    transport, fake = _make_transport()
    loop_thread = fake.loop_thread
    try:
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(100), chat_id=CHANNEL_ID),
        )

        # The handler ran on the transport's loop thread — the wire
        # half's own thread — and a poll on the MAIN thread serves it.
        assert fake.dispatch_threads == [loop_thread.ident]
        assert threading.get_ident() not in fake.dispatch_threads
        events = transport.poll_events(5.0)
        transport.ack()

        assert len(events) == 1
    finally:
        transport.close()


def test_poll_events_timeout_returns_empty_list() -> None:
    transport, _fake = _make_transport()
    try:
        assert transport.poll_events(0.05) == []
    finally:
        transport.close()


def test_download_photo_returns_bytes_resolved_by_handle() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(100, has_photo=True, photo_bytes=PHOTO_BYTES)
        fake.messages[100] = message

        assert transport.download_photo("100") == PHOTO_BYTES
        # Resolved by id on the WATCHED channel; downloaded as bytes.
        assert fake.get_messages_calls == [(CHANNEL_ID, 100)]
        assert message.download_calls == [{"file": bytes}]
    finally:
        transport.close()


def test_download_photo_failure_credential_free() -> None:
    transport, fake = _make_transport()
    try:
        message = FakeWireMessage(
            100,
            has_photo=True,
            download_error=RuntimeError(
                f"wire failed for {SENTINEL_API_HASH} and {SENTINEL_SESSION}"
            ),
        )
        fake.messages[100] = message

        with pytest.raises(MtprotoTransportError) as exc_info:
            transport.download_photo("100")

        # The operation is named; the reason is the exception class
        # only — the planted credential strings never leak.
        text = str(exc_info.value)
        assert "download_photo" in text
        assert "RuntimeError" in text
        assert SENTINEL_API_HASH not in text
        assert SENTINEL_SESSION not in text
    finally:
        transport.close()


def test_download_photo_message_not_found() -> None:
    transport, fake = _make_transport()
    try:
        assert fake.messages == {}
        with pytest.raises(MtprotoTransportError) as exc_info:
            transport.download_photo("100")

        assert "message not found" in str(exc_info.value)
    finally:
        transport.close()


def test_unacked_batch_reserved_until_ack() -> None:
    transport, fake = _make_transport()
    try:
        fake.fire(
            NEW_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(100), chat_id=CHANNEL_ID),
        )
        fake.fire(
            EDITED_MESSAGE_SPEC,
            FakeMessageEvent(FakeWireMessage(101), chat_id=CHANNEL_ID),
        )
        first = transport.poll_events(0.5)
        assert len(first) == 2

        # Un-acked: the SAME batch re-serves verbatim (same records).
        second = transport.poll_events(0.5)
        assert second == first
        assert second[0] is first[0]

        # Acked: the next poll waits for new events and gets nothing.
        transport.ack()
        assert transport.poll_events(0.05) == []
    finally:
        transport.close()


def test_close_disconnects_and_stops_loop_idempotent() -> None:
    transport, fake = _make_transport()
    loop_thread = fake.loop_thread

    transport.close()
    assert fake.disconnect_calls == 1
    loop_thread.join(2.0)
    assert not loop_thread.is_alive()

    # A second close is a no-op: no further disconnect, no error.
    transport.close()
    assert fake.disconnect_calls == 1


def test_connect_unauthorized_without_callback_fails_fast(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _explode(*args: object) -> str:
        raise AssertionError("connect read stdin")

    monkeypatch.setattr(builtins, "input", _explode)
    factory = _ClientFactory(authorized=False)
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    try:
        with pytest.raises(MtprotoTransportError) as exc_info:
            transport.connect()
    finally:
        transport.close()

    text = str(exc_info.value)
    assert "connect" in text
    assert "login required" in text
    # Failed BEFORE the start sequence — nothing was prompted.
    assert factory.client is not None
    assert factory.client.start_kwargs is None
    assert SENTINEL_API_HASH not in text
    assert SENTINEL_SESSION not in text


def test_connect_authorizes_only_after_connect() -> None:
    """The 2026-12-03 production incident: Telethon's is_user_authorized()
    performs an API call and raises ConnectionError on a client that was
    never connect()ed — the transport must connect FIRST (the fake pins
    the contract by raising exactly like real Telethon)."""

    factory = _ClientFactory()
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    try:
        transport.connect()  # must NOT raise
    finally:
        transport.close()

    assert factory.client is not None
    assert factory.client.connected
    assert factory.client.connect_calls == 1


def test_connect_passes_code_callback_through() -> None:
    def code_callback() -> str:
        return "42424"

    factory = _ClientFactory(authorized=False)
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
        code_callback=code_callback,
    )
    try:
        transport.connect()

        assert factory.client is not None
        assert factory.client.start_kwargs is not None
        assert factory.client.start_kwargs.get("code_callback") is code_callback
        # The callback's return value reached the login path.
        assert factory.client.login_code == "42424"
    finally:
        transport.close()


def test_repr_carries_no_credentials() -> None:
    factory = _ClientFactory()
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    try:
        text = repr(transport)
        assert SENTINEL_API_HASH not in text
        assert SENTINEL_SESSION not in text
        assert str(API_ID) not in text

        transport.connect()
        assert str(CHANNEL_ID) in repr(transport)
        assert SENTINEL_API_HASH not in repr(transport)
        assert SENTINEL_SESSION not in repr(transport)
    finally:
        transport.close()


def test_dead_loop_surfaces_mtproto_transport_error() -> None:
    transport, _fake = _make_transport()
    transport.close()

    with pytest.raises(MtprotoTransportError) as download_info:
        transport.download_photo("100")
    assert "download_photo" in str(download_info.value)
    assert "event loop is not running" in str(download_info.value)

    with pytest.raises(MtprotoTransportError) as connect_info:
        transport.connect()
    assert "transport is closed" in str(connect_info.value)


# -- 12: backfill (026 Part C: the history snapshot) -----------------------


class FakeHistoryClient:
    """The ``get_messages(limit)`` surface backfill reads, newest→oldest.

    A standalone duck of the client surface (the 025 fake's shape plus
    the history call), built ON the transport's loop by its factory —
    zero network, zero telethon.
    """

    mtproto_event_builders = (
        NEW_MESSAGE_SPEC,
        EDITED_MESSAGE_SPEC,
        DELETED_MESSAGES_SPEC,
    )

    def __init__(self, history: list[FakeWireMessage]) -> None:
        self.history = list(history)
        self.get_history_calls: list[dict[str, object]] = []
        self.get_messages_error: Exception | None = None
        self.disconnect_calls = 0
        self.handlers: list[tuple[object, Callable[[object], Awaitable[None]]]] = []
        self.connected = False

    def add_event_handler(
        self, callback: Callable[[object], Awaitable[None]], event: object = None
    ) -> None:
        self.handlers.append((event, callback))

    async def start(self, **kwargs: object) -> None:
        pass

    async def connect(self) -> None:
        self.connected = True

    async def is_user_authorized(self) -> bool:
        # The 2026-12-03 production contract: an API call on a
        # never-connected client raises ConnectionError.
        if not self.connected:
            raise ConnectionError("is_user_authorized() before connect()")
        return True

    async def disconnect(self) -> None:
        self.disconnect_calls += 1

    async def get_messages(
        self, entity: int, ids: int | None = None, limit: int | None = None
    ) -> list[FakeWireMessage]:
        self.get_history_calls.append(
            {"entity": entity, "ids": ids, "limit": limit}
        )
        if self.get_messages_error is not None:
            raise self.get_messages_error
        return list(self.history)


class _HistoryClientFactory:
    """Builds the history fake on the transport's loop; keeps the handle."""

    def __init__(self, history: list[FakeWireMessage]) -> None:
        self._history = history
        self.client: FakeHistoryClient | None = None

    def __call__(
        self, *, session: str, api_id: int, api_hash: str
    ) -> FakeHistoryClient:
        self.client = FakeHistoryClient(self._history)
        return self.client


def _make_history_transport(
    history: list[FakeWireMessage],
) -> tuple[TelethonMtprotoTransport, FakeHistoryClient]:
    """A connected transport over a fresh history fake."""
    factory = _HistoryClientFactory(history)
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    transport.connect()
    assert factory.client is not None
    return transport, factory.client


def test_backfill_reverses_newest_first_and_converts_field_by_field() -> None:
    # telethon's get_messages returns NEWEST→OLDEST (1.46.0); the
    # transport reverses to ASCENDING and converts through the same
    # field table as the live path, minus the sender fetch.
    oldest = FakeWireMessage(
        100,
        text="Отложка",
        post_author="Mozart",
        has_photo=True,
        reply_to_msg_id=99,
    )
    middle = FakeWireMessage(101, text="Правка")
    newest = FakeWireMessage(102, text="Выход", post_author="Mozart")
    transport, fake = _make_history_transport([newest, middle, oldest])
    try:
        records = transport.backfill(3)

        # The channel asked, the limit passed through.
        assert fake.get_history_calls == [
            {"entity": CHANNEL_ID, "ids": None, "limit": 3}
        ]
        assert [record.message_id for record in records] == [100, 101, 102]
        assert all(isinstance(record, MtprotoNewMessage) for record in records)
        first, second, third = records
        # chat_id is the channel we asked; the date verbatim.
        assert [record.chat_id for record in records] == [CHANNEL_ID] * 3
        assert first.date is UTC_DATE
        assert first.text == "Отложка"
        assert first.from_name == "Mozart"
        assert first.photo_handle == "100"
        assert first.reply_to_message_id == 99
        # post_author-or-None: no sender fetch, no fallback chain.
        assert second.from_name is None
        assert second.photo_handle is None
        assert second.reply_to_message_id is None
        assert third.from_name == "Mozart"
    finally:
        transport.close()


def test_backfill_not_connected() -> None:
    factory = _HistoryClientFactory([])
    transport = TelethonMtprotoTransport(
        API_ID,
        SENTINEL_API_HASH,
        SENTINEL_SESSION,
        CHANNEL_ID,
        client_factory=factory,
    )
    try:
        with pytest.raises(MtprotoTransportError) as exc_info:
            transport.backfill(5)

        text = str(exc_info.value)
        assert "backfill" in text
        assert "not connected" in text
        # No client was ever built or started.
        assert factory.client is None
    finally:
        transport.close()


def test_backfill_get_messages_error_class_name_only() -> None:
    transport, fake = _make_history_transport([])
    try:
        fake.get_messages_error = RuntimeError(
            f"wire failed for {SENTINEL_API_HASH} and {SENTINEL_SESSION}"
        )
        with pytest.raises(MtprotoTransportError) as exc_info:
            transport.backfill(5)

        # The operation is named; the reason is the exception CLASS
        # only — the planted credential strings never leak.
        text = str(exc_info.value)
        assert "backfill" in text
        assert "RuntimeError" in text
        assert SENTINEL_API_HASH not in text
        assert SENTINEL_SESSION not in text
    finally:
        transport.close()


def test_backfill_leaves_the_queue_empty() -> None:
    transport, _fake = _make_history_transport(
        [FakeWireMessage(102), FakeWireMessage(101), FakeWireMessage(100)]
    )
    try:
        records = transport.backfill(3)

        # Direct-return: the records came back, NOTHING was pushed
        # into the batch queue.
        assert len(records) == 3
        assert transport.poll_events(0.05) == []
    finally:
        transport.close()
