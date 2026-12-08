# pyright: reportMissingTypeStubs=false
import asyncio
import threading
from collections.abc import Awaitable, Callable, Generator
from datetime import datetime, timezone
from pathlib import Path
from typing import cast

import pytest
from native_messages import geo_media, native_message, photo_media
from telethon import events
from telethon.tl import types

from analyst.adapters.telegram import client as client_module
from analyst.adapters.telegram.client import NewMessageEventProtocol
from analyst.adapters.telegram.relay import TelegramRelay
from analyst.domain.channel import (
    AbsentMedia,
    MessageObservation,
    Observation,
    Photo,
)
from analyst.ports import SourceFailedError

CHANNEL_ID = -1001234567890
DATE = datetime(2026, 1, 5, 14, 21, 32, tzinfo=timezone.utc)
BOUND = 10.0


class Event:
    def __init__(self, message: types.Message) -> None:
        self.message = message


class FakeClient:
    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        messages: tuple[types.Message, ...],
        authorized: bool,
        connect_error: Exception | None,
        download_delay: float,
        download_none: bool,
        disconnection: Exception | None,
    ) -> None:
        self.loop = loop
        self.messages = messages
        self.authorized = authorized
        self.connect_error = connect_error
        self.download_delay = download_delay
        self.download_none = download_none
        self.disconnection = disconnection
        self.builder: events.NewMessage | None = None
        self.disconnect_calls = 0
        self.disconnect_loop: asyncio.AbstractEventLoop | None = None
        self._disconnected: asyncio.Future[None] | None = None
        self._delivery: asyncio.Task[None] | None = None

    def add_event_handler(
        self,
        callback: Callable[[NewMessageEventProtocol], Awaitable[None]],
        event: events.NewMessage,
    ) -> None:
        self.builder = event
        self._delivery = self.loop.create_task(self._deliver(callback))

    async def _deliver(
        self, callback: Callable[[NewMessageEventProtocol], Awaitable[None]]
    ) -> None:
        for message in self.messages:
            await callback(Event(message))
        if self.disconnection is not None:
            self.disconnected.set_exception(self.disconnection)

    async def connect(self) -> None:
        self._disconnected = self.loop.create_future()
        if self.connect_error is not None:
            raise self.connect_error

    async def is_user_authorized(self) -> bool:
        return self.authorized

    async def download_media(
        self, message: types.Message, file: str
    ) -> str | bytes | None:
        await asyncio.sleep(self.download_delay)
        if self.download_none:
            return None
        path = file + ".jpg"
        Path(path).write_bytes(b"photo")
        return path

    def disconnect(self) -> Awaitable[None]:
        loop = asyncio.get_running_loop()
        self.disconnect_calls += 1
        self.disconnect_loop = loop
        done: asyncio.Future[None] = loop.create_future()
        done.set_result(None)
        return done

    @property
    def disconnected(self) -> asyncio.Future[None]:
        assert self._disconnected is not None
        return self._disconnected


class Installed:
    def __init__(self) -> None:
        self.sessions: list[str] = []
        self.clients: list[FakeClient] = []

    @property
    def fake(self) -> FakeClient:
        assert len(self.clients) == 1
        return self.clients[0]

    def assert_disconnected_and_closed(self) -> None:
        fake = self.fake
        assert fake.disconnect_calls == 1
        assert fake.disconnect_loop is fake.loop
        assert fake.loop.is_closed()


def install(
    monkeypatch: pytest.MonkeyPatch,
    messages: tuple[types.Message, ...] = (),
    authorized: bool = True,
    connect_error: Exception | None = None,
    download_delay: float = 0.0,
    download_none: bool = False,
    disconnection: Exception | None = None,
) -> Installed:
    installed = Installed()

    def factory(session: str, api_id: int, api_hash: str) -> FakeClient:
        fake = FakeClient(
            asyncio.get_running_loop(),
            messages,
            authorized,
            connect_error,
            download_delay,
            download_none,
            disconnection,
        )
        installed.sessions.append(session)
        installed.clients.append(fake)
        return fake

    monkeypatch.setattr(client_module, "new_client", factory)
    return installed


def relay(tmp_path: Path) -> TelegramRelay:
    return TelegramRelay(
        api_id=1,
        api_hash="hash",
        session=tmp_path / "session",
        media_root=tmp_path / "media",
        channel_id=CHANNEL_ID,
    )


def stream(source: TelegramRelay) -> Generator[Observation, None, None]:
    iterator = source.observations()
    assert isinstance(iterator, Generator)
    return cast(Generator[Observation, None, None], iterator)


def text_message(message_id: int, text: str) -> types.Message:
    return native_message(message_id, DATE, text, None, None)


def message_of(item: Observation) -> MessageObservation:
    assert isinstance(item, MessageObservation)
    return item


def next_bounded(iterator: Generator[Observation, None, None]) -> BaseException:
    """Run ``next`` on a worker thread; a hang fails the test and never stalls it."""
    box: list[BaseException] = []

    def run() -> None:
        try:
            next(iterator)
        except BaseException as exc:
            box.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout=BOUND)
    assert not thread.is_alive()
    assert len(box) == 1
    return box[0]


def test_text_messages_come_out_in_arrival_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(
        monkeypatch, messages=(text_message(1, "first"), text_message(2, "second"))
    )
    iterator = stream(relay(tmp_path))
    first = message_of(next(iterator))
    second = message_of(next(iterator))
    iterator.close()
    assert (first.message_id, first.content.text, first.source) == (
        1,
        "first",
        str(CHANNEL_ID),
    )
    assert (second.message_id, second.content.text) == (2, "second")
    assert installed.sessions == [str(tmp_path / "session")]
    installed.assert_disconnected_and_closed()


def test_slow_photo_download_finishes_before_the_next_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    photo = native_message(10, DATE, "chart", photo_media(), None)
    install(
        monkeypatch,
        messages=(photo, text_message(11, "after")),
        download_delay=0.2,
    )
    iterator = stream(relay(tmp_path))
    first = message_of(next(iterator))
    assert first.message_id == 10
    assert first.content.media == Photo("10.jpg")
    assert (tmp_path / "media" / "10.jpg").is_file()
    second = message_of(next(iterator))
    iterator.close()
    assert second.message_id == 11


def test_handler_is_registered_for_the_channel_id_as_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(monkeypatch, messages=(text_message(1, "a"),))
    iterator = stream(relay(tmp_path))
    next(iterator)
    iterator.close()
    builder = installed.fake.builder
    assert builder is not None
    chats: object = getattr(builder, "chats")
    assert chats == CHANNEL_ID


def test_disconnection_raises_with_its_error_as_cause(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    error = ConnectionError("lost for good")
    installed = install(monkeypatch, disconnection=error)
    raised = next_bounded(stream(relay(tmp_path)))
    assert isinstance(raised, SourceFailedError)
    assert raised.__cause__ is error
    installed.assert_disconnected_and_closed()


def test_messages_taken_before_a_disconnection_are_not_dropped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    error = ConnectionError("lost for good")
    install(monkeypatch, messages=(text_message(1, "last"),), disconnection=error)
    iterator = stream(relay(tmp_path))
    assert message_of(next(iterator)).message_id == 1
    raised = next_bounded(iterator)
    assert isinstance(raised, SourceFailedError)
    assert raised.__cause__ is error


def test_download_returning_none_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    photo = native_message(10, DATE, "chart", photo_media(), None)
    installed = install(monkeypatch, messages=(photo,), download_none=True)
    raised = next_bounded(stream(relay(tmp_path)))
    assert isinstance(raised, SourceFailedError)
    installed.assert_disconnected_and_closed()


def test_connect_failure_raises_with_the_error_as_cause(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    error = OSError("no route")
    installed = install(monkeypatch, connect_error=error)
    with pytest.raises(SourceFailedError) as info:
        next(stream(relay(tmp_path)))
    assert info.value.__cause__ is error
    installed.assert_disconnected_and_closed()


def test_unauthorized_session_names_the_session_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(monkeypatch, authorized=False)
    with pytest.raises(SourceFailedError, match="session") as info:
        next(stream(relay(tmp_path)))
    assert str(tmp_path / "session") in str(info.value)
    installed.assert_disconnected_and_closed()


def test_close_at_a_yield_disconnects_and_closes_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(monkeypatch, messages=(text_message(1, "a"),))
    iterator = stream(relay(tmp_path))
    next(iterator)
    iterator.close()
    installed.assert_disconnected_and_closed()


def test_interrupt_at_a_yield_disconnects_and_closes_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(monkeypatch, messages=(text_message(1, "a"),))
    iterator = stream(relay(tmp_path))
    next(iterator)
    with pytest.raises(KeyboardInterrupt):
        iterator.throw(KeyboardInterrupt)
    installed.assert_disconnected_and_closed()


def test_unknown_media_kind_yields_a_file_observation_and_the_stream_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    located = native_message(1, DATE, "here", geo_media(), None)
    install(monkeypatch, messages=(located, text_message(2, "next")))
    iterator = stream(relay(tmp_path))
    first = message_of(next(iterator))
    second = message_of(next(iterator))
    iterator.close()
    assert first.content.media == AbsentMedia("file")
    assert second.message_id == 2
