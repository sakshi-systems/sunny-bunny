"""Helpers of the live Telegram tests (Phase 7): the fake client the source reads through, posts as the
Bot API delivers them, and the real client over the real library with only its HTTP transport scripted —
no network anywhere.

The Bot API payloads are the library's own: a ``StubTransport`` answers ``telegram.Bot`` with the JSON the
Bot API would return, so the real client is exercised on what the library really hands it.
"""

from __future__ import annotations

import copy
import os
import signal
import threading
from datetime import UTC, datetime, timedelta
from typing import Any

import telegram
from telegram.request import RequestData

from analyst.adapters.telegram.live import (
    DEFAULT_POLL_SECONDS,
    BotApiTelegramClient,
    ForwardOrigin,
    TelegramClientError,
    TelegramMedia,
    TelegramPost,
)

T0 = datetime(2026, 1, 14, 18, 55, 3, tzinfo=UTC)
"""The send time of the export's message 8704 — the first probe of the live smoke."""
TEST_CHAT = -1001234567890
"""The numeric id of the test channel in these tests."""
TEST_USERNAME = "mozart_analyst_test"
REAL_CHAT = -1001987654321
"""The numeric id of the channel the probes are forwarded from."""
TOKEN = "123456789:AAH-test-token-not-a-real-one"
"""A Bot API token's shape — the id, a colon, the secret — and nothing real."""
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def stamp(moment: datetime) -> int:
    return int((moment - EPOCH).total_seconds())


def chat(chat_id: int = TEST_CHAT, username: str | None = TEST_USERNAME, kind: str = "channel") -> dict[str, Any]:
    """A Bot API chat object."""
    return {"id": chat_id, "title": "Mozart Analyst Test", "type": kind, "username": username} if username else {"id": chat_id, "title": "A Channel", "type": kind}


def photo(file_id: str = "AgACAgIAAxkBAAIB-file-photo", unique_id: str = "AQAD-file-photo-1") -> dict[str, Any]:
    return {"file_id": file_id, "file_unique_id": unique_id, "width": 1280, "height": 720, "file_size": 84213}


def api_message(
    message_id: int,
    *,
    date: datetime = T0,
    text: str | None = None,
    caption: str | None = None,
    edit_date: datetime | None = None,
    chat_id: int = TEST_CHAT,
    username: str | None = TEST_USERNAME,
    reply_to: dict[str, Any] | None = None,
    forward_origin: dict[str, Any] | None = None,
    photos: tuple[dict[str, Any], ...] = (),
    **extra: Any,
) -> dict[str, Any]:
    """A Bot API message object, as a channel post or a message arrives in it."""
    message: dict[str, Any] = {
        "message_id": message_id,
        "date": stamp(date),
        "chat": chat(chat_id, username),
    }
    if text is not None:
        message["text"] = text
    if caption is not None:
        message["caption"] = caption
    if edit_date is not None:
        message["edit_date"] = stamp(edit_date)
    if reply_to is not None:
        message["reply_to_message"] = reply_to
    if forward_origin is not None:
        message["forward_origin"] = forward_origin
    if photos:
        message["photo"] = list(photos)
    message.update(extra)
    return message


def channel_origin(channel_id: int = REAL_CHAT, message_id: int = 8704, date: datetime = T0) -> dict[str, Any]:
    """The forward origin of a post forwarded from a channel: the origin channel, its message, the date."""
    return {"type": "channel", "date": stamp(date), "chat": chat(channel_id, "traders_team_by_mozart"), "message_id": message_id}


def hidden_origin(date: datetime = T0) -> dict[str, Any]:
    """The forward origin the Bot API shows for a sender it does not name: a display name and the date."""
    return {"type": "hidden_user", "date": stamp(date), "sender_user_name": "Mozart"}


def api_update(update_id: int, message: dict[str, Any], *, kind: str = "channel_post") -> dict[str, Any]:
    """A Bot API update: a channel post, an edited one (``kind="edited_channel_post"``), a message in a chat."""
    return {"update_id": update_id, kind: message}


def me() -> dict[str, Any]:
    """The Bot API's answer to ``getMe``."""
    return {"id": 123456789, "is_bot": True, "first_name": "Mozart Analyst 2", "username": "mozart_analyst_2_bot"}


def post(
    message_id: int,
    *,
    update_id: int | None = None,
    at: datetime | None = None,
    text: str = "",
    chat_id: int = TEST_CHAT,
    username: str | None = TEST_USERNAME,
    media: tuple[TelegramMedia, ...] = (),
    reply_to: int | None = None,
    reply_origin: ForwardOrigin | None = None,
    forward: ForwardOrigin | None = None,
    edited_at: datetime | None = None,
) -> TelegramPost:
    """A delivered post in the source's terms: in the test channel at ``T0`` unless placed elsewhere."""
    date = T0 if at is None else at
    return TelegramPost(
        update_id=message_id if update_id is None else update_id,
        chat_id=chat_id,
        message_id=message_id,
        date=date,
        chat_username=username,
        text=text,
        media=media,
        reply_to=reply_to,
        reply_to_origin=reply_origin,
        forward_origin=forward,
        edit_date=edited_at,
    )


def origin(channel_id: int | None, message_id: int | None, date: datetime) -> ForwardOrigin:
    return ForwardOrigin(channel_id=channel_id, message_id=message_id, date=date)


class ScriptExhausted(TelegramClientError):
    """The fake's script ran dry, or the fake was closed: the end of what it has to deliver, raised where a
    real client raises its final error — the read ends there."""


class FakeTelegramClient:
    """``TelegramClient`` over a script: each ``updates`` call returns the next batch queued for it. When
    the script runs dry the call raises ``ScriptExhausted`` — the end of the stream — or, with
    ``block_when_idle``, waits as a real idle long poll does until the client is closed, which ends the
    stream the same way; with ``stop_when_dry`` it first sends the stop signal a live loop takes (use it
    only inside a live loop). ``photo`` answers from ``photos`` by file id. No network, no thread."""

    def __init__(
        self,
        *batches: tuple[TelegramPost, ...] | TelegramPost,
        photos: dict[str, bytes] | None = None,
        block_when_idle: bool = False,
        stop_when_dry: bool = False,
    ) -> None:
        self.batches: list[tuple[TelegramPost, ...]] = [
            batch if isinstance(batch, tuple) else (batch,) for batch in batches
        ]
        self.photos = dict(photos or {})
        self.block_when_idle = block_when_idle
        self.stop_when_dry = stop_when_dry
        self.calls: list[tuple[int | None, float]] = []
        self.fetched: list[str] = []
        self.closed = False
        self._release = threading.Event()

    def updates(self, offset: int | None, timeout: float) -> tuple[TelegramPost, ...]:
        self.calls.append((offset, timeout))
        if self.batches:
            return self.batches.pop(0)
        if self.closed:
            raise ScriptExhausted("the scripted client is closed")
        if self.stop_when_dry:
            # A script run dry ends the session the way an operator would: the stop signal, taken by the
            # live loop where it waits. Only a test inside a live loop may ask for it.
            signal.raise_signal(signal.SIGINT)
        if self.block_when_idle:
            self._release.wait()
        raise ScriptExhausted("the script ran dry")

    def photo(self, file_id: str) -> bytes | None:
        self.fetched.append(file_id)
        return self.photos.get(file_id)

    def close(self) -> None:
        self.closed = True
        self._release.set()

    @property
    def offsets(self) -> list[int | None]:
        """The offset each poll was asked for, in order: what the source confirmed so far."""
        return [offset for offset, _ in self.calls]


class StubTransport:
    """What ``telegram.Bot`` asks of its HTTP transport, answered from a script. A call to an endpoint
    returns the next reply queued for it — parsed JSON, as the library's own transport hands it — or
    raises it; a file download returns the bytes held under its path. Every call is recorded."""

    def __init__(self) -> None:
        self.replies: dict[str, list[Any]] = {}
        self.files: dict[str, bytes] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.downloads: list[str] = []
        self.initialized = 0
        self.shut_down = 0

    def queue(self, endpoint: str, *replies: Any) -> None:
        self.replies.setdefault(endpoint, []).extend(replies)

    def hold(self, path: str, data: bytes) -> None:
        self.files[path] = data

    def asked(self, endpoint: str) -> list[dict[str, Any]]:
        return [parameters for name, parameters in self.calls if name == endpoint]

    @property
    def read_timeout(self) -> float | None:
        return None

    async def initialize(self) -> None:
        self.initialized += 1

    async def shutdown(self) -> None:
        self.shut_down += 1

    async def post(self, url: str, request_data: RequestData, **timeouts: Any) -> Any:
        endpoint = url.rsplit("/", 1)[-1]
        self.calls.append((endpoint, dict(request_data.parameters)))
        replies = self.replies.get(endpoint)
        if not replies:
            raise AssertionError(f"the script holds no reply for {endpoint}")
        reply = replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return copy.deepcopy(reply)

    async def retrieve(self, url: str, **timeouts: Any) -> bytes:
        path = url.rsplit("/", 1)[-1]
        self.downloads.append(path)
        if path not in self.files:
            raise telegram.error.NetworkError(f"httpx.ConnectError: nothing held under {path}")
        return self.files[path]


def stub_bot(transport: StubTransport) -> telegram.Bot:
    """A real ``telegram.Bot`` with the scripted transport in place of both its HTTP clients: the
    library's own objects and parsing, and no network."""
    return telegram.Bot(token=TOKEN, request=transport, get_updates_request=transport)  # type: ignore[arg-type] — the scripted transport stands in for the library's


def client(transport: StubTransport, **options: Any) -> BotApiTelegramClient:
    """The real client over the scripted transport."""
    return BotApiTelegramClient(TOKEN, bot=stub_bot(transport), **options)


def stop_after(seconds: float, signal_number: int) -> threading.Timer:
    """A timer that sends ``signal_number`` to this process from another thread — a real signal, delivered
    where the main thread stands."""
    timer = threading.Timer(seconds, lambda: os.kill(os.getpid(), signal_number))
    timer.daemon = True
    return timer


def later(minutes: float, base: datetime = T0) -> datetime:
    return base + timedelta(minutes=minutes)


__all__ = [
    "DEFAULT_POLL_SECONDS",
    "EPOCH",
    "REAL_CHAT",
    "ScriptExhausted",
    "T0",
    "TEST_CHAT",
    "TEST_USERNAME",
    "TOKEN",
    "FakeTelegramClient",
    "StubTransport",
    "api_message",
    "api_update",
    "channel_origin",
    "chat",
    "client",
    "hidden_origin",
    "later",
    "me",
    "photo",
    "post",
    "origin",
    "stamp",
    "stop_after",
    "stub_bot",
]
