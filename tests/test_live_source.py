"""Live Bot API source tests: fake transport, zero real HTTP.

The transport's urllib seam (``bot_api._urlopen``) is patched with
stand-ins, so no test opens a socket; the fake transport serves the
mapping tests from an in-memory update queue.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from analyst.adapters.telegram import bot_api
from analyst.adapters.telegram.bot_api import (
    LONG_POLL_TIMEOUT,
    BotApiTransport,
    TelegramLiveSource,
    TelegramTransportError,
)
from analyst.adapters.telegram.export_html import read_export

CHANNEL_ID = -1001234567890
PLANTED_TOKEN = "planted-test-token"
PHOTO_BYTES = b"\xff\xd8planted-jpeg-bytes"
EXPORT_DATE = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
UTC_DATE = EXPORT_DATE.astimezone(timezone.utc)


class FakeTransport:
    """In-memory TelegramTransport: a drained update queue + canned files."""

    def __init__(self, updates: list[dict[str, Any]] | None = None) -> None:
        self._updates = list(updates or [])
        self.updates_calls: list[tuple[int | None, int]] = []
        self.get_file_calls: list[str] = []
        self.download_calls: list[str] = []
        self.file_paths: dict[str, str] = {}
        self.file_contents: dict[str, bytes] = {}

    def get_updates(self, offset: int | None, timeout: int) -> list[dict[str, Any]]:
        self.updates_calls.append((offset, timeout))
        updates, self._updates = self._updates, []
        return updates

    def get_file(self, file_id: str) -> str:
        self.get_file_calls.append(file_id)
        return self.file_paths[file_id]

    def download_file(self, file_path: str) -> bytes:
        self.download_calls.append(file_path)
        return self.file_contents[file_path]


def _post(
    message_id: int,
    *,
    chat_id: int = CHANNEL_ID,
    sender: dict[str, Any] | None = None,
    **fields: Any,
) -> dict[str, Any]:
    post: dict[str, Any] = {
        "message_id": message_id,
        "date": int(UTC_DATE.timestamp()),
        "chat": {"id": chat_id, "title": "Traders team"},
    }
    if sender is not None:
        post["from"] = sender
    post.update(fields)
    return post


def _update(
    update_id: int, post: dict[str, Any], *, edited: bool = False
) -> dict[str, Any]:
    key = "edited_channel_post" if edited else "channel_post"
    return {"update_id": update_id, key: post}


def _wrap_export_page(blocks: str) -> str:
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/></head>"
        "<body><div class='page_wrap'><div class='history'>"
        + blocks
        + "</div></div></body></html>"
    )


def test_text_post_full_field_mapping(tmp_path: Path) -> None:
    post = _post(100, sender={"username": "mozart"}, text="Сигнал по 1000PEPE\nОтложка")
    transport = FakeTransport([_update(10, post)])
    source = TelegramLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, next_offset = source.poll(None)

    assert next_offset == 11
    assert transport.updates_calls == [(None, LONG_POLL_TIMEOUT)]
    assert len(observations) == 1
    obs = observations[0]
    assert obs.message_id == 100
    observed_time = obs.time
    assert observed_time is not None
    assert observed_time == UTC_DATE
    assert observed_time.utcoffset() == timedelta(0)
    assert obs.from_name == "mozart"
    assert obs.text == "Сигнал по 1000PEPE\nОтложка"
    assert obs.photo_paths == ()
    assert obs.thumb_paths == ()
    assert obs.edited is False
    assert obs.reply_to_message_id is None
    assert obs.source_page == "telegram_live"


def test_edited_channel_post_is_flagged(tmp_path: Path) -> None:
    post = _post(100, text="Исправил цену")
    transport = FakeTransport([_update(10, post), _update(11, post, edited=True)])

    observations, next_offset = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)

    assert [obs.edited for obs in observations] == [False, True]
    assert [obs.message_id for obs in observations] == [100, 100]
    assert next_offset == 12


def test_photo_post_caption_text_and_largest_size_once(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    post = _post(
        100,
        caption="Вход по графику",
        photo=[
            {"file_id": "photo-small", "width": 80, "height": 60},
            {"file_id": "photo-large", "width": 1280, "height": 800},
        ],
    )
    transport = FakeTransport([_update(10, post)])
    transport.file_paths["photo-large"] = "photos/file_1.jpg"
    transport.file_contents["photos/file_1.jpg"] = PHOTO_BYTES

    observations, _ = TelegramLiveSource(transport, CHANNEL_ID, media_dir).poll(None)

    obs = observations[0]
    assert obs.text == "Вход по графику"
    assert transport.get_file_calls == ["photo-large"]
    assert transport.download_calls == ["photos/file_1.jpg"]
    assert (media_dir / f"{CHANNEL_ID}_100_0.jpg").read_bytes() == PHOTO_BYTES
    assert len(obs.photo_paths) == 1
    assert Path(obs.photo_paths[0]).is_absolute()
    assert obs.photo_paths[0] != "photos/file_1.jpg"
    assert Path(obs.photo_paths[0]).read_bytes() == PHOTO_BYTES
    assert obs.thumb_paths == ()


def test_voice_post_has_no_text_and_no_photo_paths(tmp_path: Path) -> None:
    post = _post(101, voice={"file_id": "voice-1", "duration": 21})
    transport = FakeTransport([_update(10, post)])

    observations, _ = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)

    obs = observations[0]
    assert obs.text is None
    assert obs.photo_paths == ()
    assert transport.get_file_calls == []
    assert transport.download_calls == []
    assert not (tmp_path / "media").exists()


def test_from_name_falls_through_signature_username_first_name(
    tmp_path: Path,
) -> None:
    posts = [
        _update(10, _post(100, author_signature="Mozart", text="a")),
        _update(
            11, _post(101, sender={"username": "traders_team", "first_name": "Team"}, text="b")
        ),
        _update(12, _post(102, sender={"first_name": "Max"}, text="c")),
        _update(13, _post(103, text="d")),
    ]
    transport = FakeTransport(posts)

    observations, _ = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)

    assert [obs.from_name for obs in observations] == [
        "Mozart",
        "traders_team",
        "Max",
        None,
    ]


def test_reply_to_message_id_present_and_absent(tmp_path: Path) -> None:
    posts = [
        _update(
            10,
            _post(
                100,
                reply_to_message={"message_id": 99, "chat": {"id": CHANNEL_ID}},
                text="ответ",
            ),
        ),
        _update(11, _post(101, text="без ответа")),
    ]
    transport = FakeTransport(posts)

    observations, _ = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)

    assert observations[0].reply_to_message_id == 99
    assert observations[1].reply_to_message_id is None


def test_foreign_updates_skipped_offset_advances(tmp_path: Path) -> None:
    updates = [
        {
            "update_id": 10,
            "message": {
                "message_id": 1,
                "date": 0,
                "chat": {"id": CHANNEL_ID},
                "text": "личное сообщение",
            },
        },
        {"update_id": 11, "callback_query": {"id": "cb1", "data": "x"}},
        {"update_id": 12, "my_chat_member": {"chat": {"id": CHANNEL_ID}}},
        _update(13, _post(500, chat_id=CHANNEL_ID + 1, text="чужой канал")),
        _update(14, _post(100, text="наш")),
    ]
    transport = FakeTransport(updates)
    source = TelegramLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, next_offset = source.poll(None)
    assert [obs.message_id for obs in observations] == [100]
    assert next_offset == 15

    observations, next_offset = source.poll(15)
    assert observations == []
    assert next_offset is None
    assert transport.updates_calls[1][0] == 15


def test_text_normalization_matches_export_contract(tmp_path: Path) -> None:
    posts = [
        _update(10, _post(100, text="Лонг   по\tтекущим\nцена   0.9")),
        _update(11, _post(101, text="первая строка\n\nвторая   строка")),
        _update(12, _post(102, caption="   ")),
    ]
    transport = FakeTransport(posts)

    observations, _ = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)

    assert [obs.text for obs in observations] == [
        "Лонг по текущим\nцена 0.9",
        "первая строка\n\nвторая строка",
        None,
    ]


def test_live_post_matches_export_reading_field_by_field(tmp_path: Path) -> None:
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    photo_href = "photos/photo_1.jpg"
    block = (
        "<div class='message default clearfix' id='message100'>"
        "<div class='body'>"
        "<div class='pull_right date details' "
        "title='05.01.2026 20:21:32 UTC+06:00'>20:21</div>"
        "<div class='from_name'>Traders team by Mozart</div>"
        "<div class='media_wrap clearfix'>"
        f"<a class='photo_wrap pull_left' href='{photo_href}'></a>"
        "</div>"
        "<div class='text'>1000PEPE / USDT - 1D<br><br>Отложка</div>"
        "</div></div>"
    )
    (export_dir / "messages.html").write_text(_wrap_export_page(block), encoding="utf-8")
    export_obs = next(iter(read_export(export_dir)))

    transport = FakeTransport(
        [
            _update(
                10,
                _post(
                    100,
                    sender={"first_name": "Traders team by Mozart"},
                    caption="1000PEPE / USDT - 1D\n\nОтложка",
                    photo=[{"file_id": "photo-1", "width": 1280, "height": 800}],
                ),
            )
        ]
    )
    transport.file_paths["photo-1"] = "photos/file_1.jpg"
    transport.file_contents["photos/file_1.jpg"] = PHOTO_BYTES

    live_obs = TelegramLiveSource(
        transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)[0][0]

    assert live_obs == replace(
        export_obs,
        source_page="telegram_live",
        photo_paths=live_obs.photo_paths,
    )
    assert export_obs.source_page == "messages.html"
    assert live_obs.source_page == "telegram_live"
    assert export_obs.photo_paths == (photo_href,)
    assert len(live_obs.photo_paths) == 1
    assert Path(live_obs.photo_paths[0]).is_absolute()


class _FakeResponse:
    """Response stand-in: the surface ``urlopen`` returns (getcode, read)."""

    def __init__(self, status: int, body: bytes) -> None:
        self._status = status
        self._body = body

    def getcode(self) -> int:
        return self._status

    def read(self) -> bytes:
        return self._body

    def close(self) -> None:
        return None

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None


class _FakeApiError(OSError):
    """Non-2xx stand-in: int ``code`` plus a readable JSON body."""

    def __init__(self, status: int, body: bytes) -> None:
        super().__init__(f"HTTP {status}")
        self.code = status
        self._body = body

    def read(self) -> bytes:
        return self._body


def test_transport_http_error_carries_status_and_description(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_urlopen(request: Any, timeout: int) -> Any:
        raise _FakeApiError(
            401, b'{"ok": false, "error_code": 401, "description": "Unauthorized"}'
        )

    monkeypatch.setattr(bot_api, "_urlopen", fake_urlopen)
    transport = BotApiTransport(PLANTED_TOKEN, base_url="https://bot-api.test")

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(None, LONG_POLL_TIMEOUT)

    error = exc_info.value
    assert error.status == 401
    assert "401" in str(error)
    assert "Unauthorized" in str(error)
    assert PLANTED_TOKEN not in str(error)


def test_transport_malformed_json_raises_the_same_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_urlopen(request: Any, timeout: int) -> Any:
        return _FakeResponse(200, b"not-json{")

    monkeypatch.setattr(bot_api, "_urlopen", fake_urlopen)
    transport = BotApiTransport(PLANTED_TOKEN, base_url="https://bot-api.test")

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(None, LONG_POLL_TIMEOUT)

    assert PLANTED_TOKEN not in str(exc_info.value)


def test_transport_get_updates_url_and_read_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, int]] = []

    def fake_urlopen(request: Any, timeout: int) -> Any:
        calls.append((request.full_url, timeout))
        return _FakeResponse(200, b'{"ok": true, "result": [{"update_id": 5}]}')

    monkeypatch.setattr(bot_api, "_urlopen", fake_urlopen)
    transport = BotApiTransport(PLANTED_TOKEN, base_url="https://bot-api.test")

    assert transport.get_updates(7, 25) == [{"update_id": 5}]
    assert calls == [
        (
            f"https://bot-api.test/bot{PLANTED_TOKEN}"
            "/getUpdates?timeout=25&offset=7",
            25 + bot_api.LONG_POLL_READ_GRACE,
        )
    ]


def test_transport_get_file_and_download_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fake_urlopen(request: Any, timeout: int) -> Any:
        url = request.full_url
        calls.append(url)
        if url.endswith("getFile?file_id=photo-1"):
            return _FakeResponse(
                200,
                b'{"ok": true, "result":'
                b' {"file_id": "photo-1", "file_path": "photos/file_1.jpg"}}',
            )
        return _FakeResponse(200, b"raw-photo-bytes")

    monkeypatch.setattr(bot_api, "_urlopen", fake_urlopen)
    transport = BotApiTransport(PLANTED_TOKEN, base_url="https://bot-api.test")

    file_path = transport.get_file("photo-1")
    assert file_path == "photos/file_1.jpg"
    assert transport.download_file(file_path) == b"raw-photo-bytes"
    assert calls == [
        f"https://bot-api.test/bot{PLANTED_TOKEN}/getFile?file_id=photo-1",
        f"https://bot-api.test/file/bot{PLANTED_TOKEN}/photos/file_1.jpg",
    ]


def test_transport_repr_redacts_the_token() -> None:
    transport = BotApiTransport(PLANTED_TOKEN, base_url="https://bot-api.test")
    assert PLANTED_TOKEN not in repr(transport)
    assert "bot-api.test" in repr(transport)
