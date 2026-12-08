# pyright: reportMissingTypeStubs=false
import asyncio
import threading
from collections.abc import Awaitable, Callable, Generator
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, cast, overload

import pytest
from native_messages import geo_media, native_message, photo_media
from telethon import events
from telethon.tl import types

from analyst.adapters.telegram import client as client_module
from analyst.adapters.telegram.client import (
    DeletedMessageEventProtocol,
    EditedMessageEventProtocol,
    NewMessageEventProtocol,
)
from analyst.adapters.telegram.relay import TelegramRelay
from analyst.domain.channel import (
    AbsentMedia,
    DeleteObservation,
    EditObservation,
    MessageObservation,
    Observation,
    Photo,
)
from analyst.ports import SourceFailedError

CHANNEL_ID = -1001234567890
DATE = datetime(2026, 1, 5, 14, 21, 32, tzinfo=timezone.utc)
EDIT_DATE = datetime(2026, 1, 5, 15, 0, 0, tzinfo=timezone.utc)
RECEIVED = datetime(2026, 1, 5, 16, 0, 0, tzinfo=timezone.utc)
BOUND = 10.0

Delivery = (
    tuple[Literal["new"], types.Message]
    | tuple[Literal["edit"], types.Message]
    | tuple[Literal["delete"], tuple[int, ...]]
)


class Event:
    def __init__(self, message: types.Message) -> None:
        self.message = message


class DeletedEvent:
    def __init__(self, deleted_ids: tuple[int, ...]) -> None:
        self.deleted_ids = list(deleted_ids)


class FakeClient:
    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        deliveries: tuple[Delivery, ...],
        authorized: bool,
        connect_error: Exception | None,
        download_delay: float,
        download_none: bool,
        disconnection: Exception | None,
    ) -> None:
        self.loop = loop
        self.deliveries = deliveries
        self.authorized = authorized
        self.connect_error = connect_error
        self.download_delay = download_delay
        self.download_none = download_none
        self.disconnection = disconnection
        self.builders: dict[type, object] = {}
        self.callbacks: dict[type, Callable[..., Awaitable[None]]] = {}
        self.disconnect_calls = 0
        self.download_calls = 0
        self.disconnect_loop: asyncio.AbstractEventLoop | None = None
        self._disconnected: asyncio.Future[None] | None = None
        self._delivery: asyncio.Task[None] | None = None
        self.record: list[str] = []
        self._lingering: asyncio.Task[None] | None = None

    @overload
    def add_event_handler(
        self,
        callback: Callable[[EditedMessageEventProtocol], Awaitable[None]],
        event: events.MessageEdited,
    ) -> None: ...

    @overload
    def add_event_handler(
        self,
        callback: Callable[[DeletedMessageEventProtocol], Awaitable[None]],
        event: events.MessageDeleted,
    ) -> None: ...

    @overload
    def add_event_handler(
        self,
        callback: Callable[[NewMessageEventProtocol], Awaitable[None]],
        event: events.NewMessage,
    ) -> None: ...

    def add_event_handler(
        self, callback: Callable[..., Awaitable[None]], event: object
    ) -> None:
        self.builders[type(event)] = event
        self.callbacks[type(event)] = callback
        if len(self.callbacks) == 3:
            self._delivery = self.loop.create_task(self._deliver())

    async def _deliver(self) -> None:
        for delivery in self.deliveries:
            match delivery:
                case ("new", message):
                    await self.callbacks[events.NewMessage](Event(message))
                case ("edit", message):
                    await self.callbacks[events.MessageEdited](Event(message))
                case ("delete", deleted_ids):
                    await self.callbacks[events.MessageDeleted](
                        DeletedEvent(deleted_ids)
                    )
        if self.disconnection is not None:
            self.disconnected.set_exception(self.disconnection)

    async def _linger(self) -> None:
        try:
            await self.loop.create_future()
        except asyncio.CancelledError:
            self.record.append("cancelled")
            raise

    async def connect(self) -> None:
        self._disconnected = self.loop.create_future()
        self._lingering = self.loop.create_task(self._linger())
        if self.connect_error is not None:
            raise self.connect_error

    async def is_user_authorized(self) -> bool:
        return self.authorized

    async def download_media(
        self, message: types.Message, file: str
    ) -> str | bytes | None:
        self.download_calls += 1
        await asyncio.sleep(self.download_delay)
        if self.download_none:
            return None
        path = file + ".jpg"
        Path(path).write_bytes(b"photo")
        return path

    def disconnect(self) -> Awaitable[None]:
        loop = asyncio.get_running_loop()
        self.disconnect_calls += 1
        self.record.append("disconnect")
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
    deliveries: tuple[Delivery, ...] = (),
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
            tuple[Delivery, ...](("new", message) for message in messages) + deliveries,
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
        clock=lambda: RECEIVED,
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
    builders = installed.fake.builders
    assert set(builders) == {
        events.NewMessage,
        events.MessageEdited,
        events.MessageDeleted,
    }
    for builder in builders.values():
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


def test_the_end_disconnects_before_it_cancels_what_remains(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = install(monkeypatch, messages=(text_message(1, "a"),))
    iterator = stream(relay(tmp_path))
    next(iterator)
    iterator.close()
    assert installed.fake.record == ["disconnect", "cancelled"]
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


def edited_message(
    message_id: int, text: str, edit_date: datetime | None
) -> types.Message:
    return native_message(message_id, DATE, text, None, None, edit_date)


def test_edit_yields_an_edit_observation_with_its_edit_date(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install(
        monkeypatch, deliveries=(("edit", edited_message(5, "revised", EDIT_DATE)),)
    )
    iterator = stream(relay(tmp_path))
    item = next(iterator)
    iterator.close()
    assert isinstance(item, EditObservation)
    assert (item.message_id, item.time, item.source) == (5, EDIT_DATE, str(CHANNEL_ID))
    assert item.content.text == "revised"


def test_edit_without_an_edit_date_yields_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install(
        monkeypatch,
        deliveries=(
            ("new", text_message(1, "first")),
            ("edit", edited_message(1, "reaction", None)),
            ("new", text_message(2, "last")),
        ),
    )
    iterator = stream(relay(tmp_path))
    first = next(iterator)
    second = next(iterator)
    iterator.close()
    assert isinstance(first, MessageObservation)
    assert isinstance(second, MessageObservation)
    assert [first.message_id, second.message_id] == [1, 2]


def test_hidden_photo_edit_yields_nothing_and_downloads_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    hidden = native_message(
        10, DATE, "chart", photo_media(), None, EDIT_DATE, edit_hide=True
    )
    installed = install(
        monkeypatch,
        deliveries=(
            ("new", text_message(1, "first")),
            ("edit", hidden),
            ("new", text_message(2, "last")),
        ),
    )
    iterator = stream(relay(tmp_path))
    first = message_of(next(iterator))
    second = message_of(next(iterator))
    iterator.close()
    assert [first.message_id, second.message_id] == [1, 2]
    assert installed.fake.download_calls == 0


def test_deletion_yields_one_observation_per_id_ascending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install(monkeypatch, deliveries=(("delete", (9, 3, 6)),))
    iterator = stream(relay(tmp_path))
    items = [next(iterator) for _ in range(3)]
    iterator.close()
    assert items == [DeleteObservation(str(CHANNEL_ID), i, RECEIVED) for i in (3, 6, 9)]


def test_photo_edit_downloads_before_its_yield(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    photo = native_message(10, DATE, "chart", photo_media(), None, EDIT_DATE)
    install(monkeypatch, deliveries=(("edit", photo),), download_delay=0.1)
    iterator = stream(relay(tmp_path))
    item = next(iterator)
    iterator.close()
    assert isinstance(item, EditObservation)
    assert item.content.media == Photo("10.jpg")
    assert (tmp_path / "media" / "10.jpg").is_file()


def test_mixed_run_yields_in_delivery_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install(
        monkeypatch,
        deliveries=(
            ("new", text_message(1, "first")),
            ("edit", edited_message(1, "revised", EDIT_DATE)),
            ("delete", (1,)),
            ("new", text_message(2, "last")),
        ),
    )
    iterator = stream(relay(tmp_path))
    items = [next(iterator) for _ in range(4)]
    iterator.close()
    assert [type(item) for item in items] == [
        MessageObservation,
        EditObservation,
        DeleteObservation,
        MessageObservation,
    ]
    assert [item.message_id for item in items] == [1, 1, 1, 2]
