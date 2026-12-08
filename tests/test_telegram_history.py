# pyright: reportMissingTypeStubs=false
import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from pathlib import Path

import pytest
from native_messages import native_message, photo_media, photo_media_sized
from telethon.tl import types

from analyst.adapters.telegram import client as client_module
from analyst.adapters.telegram.history import fetch_history
from analyst.domain.channel import Photo
from analyst.ports import SourceFailedError

CHANNEL_ID = -1001234567890
DATE = datetime(2026, 1, 5, 14, 21, 32, tzinfo=timezone.utc)
EDIT_DATE = datetime(2026, 1, 5, 15, 0, 0, tzinfo=timezone.utc)
SESSION = Path("session")


class FakeClient:
    def __init__(
        self, items: tuple[types.TypeMessage, ...], fail_at: str | None
    ) -> None:
        self.items = items
        self.fail_at = fail_at
        self.calls: list[str] = []
        self.iter_arguments: dict[str, object] = {}
        self.download_calls = 0
        self.record: list[str] = []
        self._lingering: asyncio.Task[None] | None = None

    async def _linger(self) -> None:
        try:
            await asyncio.get_running_loop().create_future()
        except asyncio.CancelledError:
            self.record.append("cancelled")
            raise

    def _maybe_fail(self, call: str) -> None:
        if self.fail_at == call:
            raise RuntimeError(f"{call} failed")

    async def start(self) -> object:
        self.calls.append("start")
        self._lingering = asyncio.get_running_loop().create_task(self._linger())
        self._maybe_fail("start")
        return None

    async def get_dialogs(self) -> object:
        self.calls.append("get_dialogs")
        self._maybe_fail("get_dialogs")
        return []

    async def iter_messages(
        self, entity: int, *, min_id: int, max_id: int, reverse: bool
    ) -> AsyncIterator[types.TypeMessage]:
        self.calls.append("iter_messages")
        self.iter_arguments = {
            "entity": entity,
            "min_id": min_id,
            "max_id": max_id,
            "reverse": reverse,
        }
        for index, item in enumerate(self.items):
            if self.fail_at == "iteration" and index == 1:
                raise RuntimeError("iteration failed")
            yield item

    async def download_media(
        self, message: types.Message, file: str
    ) -> str | bytes | None:
        self.download_calls += 1
        return None

    async def disconnect(self) -> None:
        self.calls.append("disconnect")
        self.record.append("disconnect")


def install(
    monkeypatch: pytest.MonkeyPatch,
    items: tuple[types.TypeMessage, ...] = (),
    fail_at: str | None = None,
) -> FakeClient:
    fake = FakeClient(items, fail_at)

    def factory(session: str, api_id: int, api_hash: str) -> FakeClient:
        return fake

    monkeypatch.setattr(client_module, "new_client", factory)
    return fake


def fetch(first_id: int = 1, last_id: int = 10):
    return fetch_history(1, "hash", SESSION, CHANNEL_ID, first_id, last_id)


def text_message(
    message_id: int, edit_date: datetime | None = None, edit_hide: bool = False
) -> types.Message:
    return native_message(
        message_id, DATE, f"m{message_id}", None, None, edit_date, edit_hide
    )


def test_start_runs_before_dialogs_before_iteration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = install(monkeypatch, (text_message(1),))
    fetch()
    assert fake.calls == ["start", "get_dialogs", "iter_messages", "disconnect"]


def test_the_end_disconnects_before_it_cancels_what_remains(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = install(monkeypatch, (text_message(1),))
    fetch()
    assert fake.record == ["disconnect", "cancelled"]


def test_the_bounds_reach_the_library_exclusive_and_ascending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = install(monkeypatch)
    fetch(first_id=5, last_id=9)
    assert fake.iter_arguments == {
        "entity": CHANNEL_ID,
        "min_id": 4,
        "max_id": 10,
        "reverse": True,
    }


def test_a_service_message_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    service = types.MessageService(
        id=2,
        peer_id=types.PeerChannel(1234567890),
        date=DATE,
        action=types.MessageActionPinMessage(),
    )
    install(monkeypatch, (text_message(1), service, text_message(3)))
    result = fetch()
    assert [seen.observation.message_id for seen in result] == [1, 3]


def test_a_photo_takes_the_largest_area_and_downloads_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media = photo_media_sized(
        [
            types.PhotoStrippedSize(type="i", bytes=b"x"),
            types.PhotoSize(type="m", w=320, h=180, size=1),
            types.PhotoSize(type="s", w=100, h=1000, size=1),
            types.PhotoSize(type="x", w=800, h=600, size=1),
            types.PhotoCachedSize(type="c", w=1200, h=100, bytes=b""),
            types.PhotoSizeProgressive(type="y", w=700, h=900, sizes=[1]),  # largest area
        ]
    )
    fake = install(monkeypatch, (native_message(1, DATE, "chart", media, None),))
    (seen,) = fetch()
    assert seen.photo_size == (700, 900)
    assert seen.observation.content.media == Photo("photo")
    assert fake.download_calls == 0


def test_a_photo_without_sized_entries_has_no_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media = photo_media_sized([types.PhotoStrippedSize(type="i", bytes=b"x")])
    install(monkeypatch, (native_message(1, DATE, "chart", media, None),))
    (seen,) = fetch()
    assert seen.photo_size is None
    assert seen.observation.content.media == Photo("photo")


def test_a_message_without_a_photo_has_no_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install(monkeypatch, (text_message(1),))
    (seen,) = fetch()
    assert seen.photo_size is None


def test_a_photo_message_keeps_its_default_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install(monkeypatch, (native_message(1, DATE, "chart", photo_media(), None),))
    (seen,) = fetch()
    assert seen.photo_size == (100, 100)


def test_an_edit_date_sets_edited(monkeypatch: pytest.MonkeyPatch) -> None:
    install(monkeypatch, (text_message(1, EDIT_DATE), text_message(2)))
    edited, plain = fetch()
    assert edited.edited is True
    assert plain.edited is False


def test_a_hidden_edit_counts_as_unedited(monkeypatch: pytest.MonkeyPatch) -> None:
    install(
        monkeypatch,
        (
            text_message(1, EDIT_DATE, edit_hide=True),
            text_message(2, EDIT_DATE),
            text_message(3),
        ),
    )
    result = fetch()
    assert [seen.edited for seen in result] == [False, True, False]


def test_the_client_is_disconnected_once_on_return(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = install(monkeypatch, (text_message(1),))
    fetch()
    assert fake.calls.count("disconnect") == 1


@pytest.mark.parametrize("stage", ["start", "get_dialogs", "iteration"])
def test_a_failing_call_raises_source_failed_and_disconnects(
    monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    fake = install(monkeypatch, (text_message(1), text_message(2)), fail_at=stage)
    with pytest.raises(SourceFailedError) as raised:
        fetch()
    assert isinstance(raised.value.__cause__, RuntimeError)
    assert fake.calls.count("disconnect") == 1


def test_a_failing_new_client_raises_source_failed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def factory(session: str, api_id: int, api_hash: str) -> FakeClient:
        raise RuntimeError("no client")

    monkeypatch.setattr(client_module, "new_client", factory)
    with pytest.raises(SourceFailedError) as raised:
        fetch()
    assert isinstance(raised.value.__cause__, RuntimeError)
