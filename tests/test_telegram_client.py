"""The real client over the real Bot API library, with only its HTTP transport scripted (Phase 7): what a
delivered update becomes, the offset carried on, a photo fetched, a refused token and a lost network — the
token never shown — a clean close, and the library imported when the client is built and at no other time.

No network: ``StubTransport`` answers ``telegram.Bot`` with the JSON the Bot API would return, and the
library's own objects and parsing stand between it and the client.
"""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest
import telegram
from telegram_support import (
    REAL_CHAT,
    T0,
    TEST_CHAT,
    TEST_USERNAME,
    TOKEN,
    StubTransport,
    api_message,
    api_update,
    channel_origin,
    chat,
    client,
    hidden_origin,
    later,
    me,
    photo,
    stamp,
)

from analyst.adapters.telegram.live import ALLOWED_UPDATES, TelegramClientError

ROOT = Path(__file__).resolve().parents[1]
ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
PHOTO_ID = "AgACAgIAAxkBAAIB-file-photo"


def ready(transport: StubTransport) -> None:
    """Script the check the library makes of the token when a bot is initialized."""
    transport.queue("getMe", me())


# ---- what a delivered update becomes ------------------------------------------------------------------------------


def test_a_channel_post_is_read_as_the_source_s_record_and_the_offset_is_carried_on() -> None:
    transport = StubTransport()
    ready(transport)
    edit_at = later(30)
    transport.queue(
        "getUpdates",
        [
            api_update(90, api_message(500, date=later(24 * 60), text=ANNOUNCE, forward_origin=channel_origin(REAL_CHAT, 8704, T0))),
            api_update(
                91,
                api_message(
                    501,
                    date=later(24 * 60 + 1),
                    text="#xmr_l_2 - закрыл 75% позы",
                    edit_date=edit_at,
                    reply_to=api_message(8707, date=T0, text="#xmr_l_2 - …", forward_origin=channel_origin(REAL_CHAT, 8707, T0)),
                    photos=(photo(PHOTO_ID, "unique-small"), photo("AgACAgIAAxkBAAIB-file-photo-large", "unique-large")),
                ),
                kind="edited_channel_post",
            ),
        ],
    )
    transport.queue("getUpdates", [])
    bot_client = client(transport)
    try:
        posts = bot_client.updates(None, 25.0)
        assert bot_client.updates(92, 10) == ()
    finally:
        bot_client.close()

    assert [(post.update_id, post.chat_id, post.chat_username, post.message_id) for post in posts] == [
        (90, TEST_CHAT, TEST_USERNAME, 500),
        (91, TEST_CHAT, TEST_USERNAME, 501),
    ]
    forwarded, edited = posts
    assert forwarded.forward_origin is not None
    assert forwarded.date == later(24 * 60) and forwarded.edit_date is None
    assert (forwarded.forward_origin.channel_id, forwarded.forward_origin.message_id, forwarded.forward_origin.date) == (REAL_CHAT, 8704, T0)
    assert forwarded.reply_to is None and forwarded.reply_to_origin is None and forwarded.text == ANNOUNCE
    assert forwarded.media == ()
    assert edited.edit_date == edit_at and edited.text == "#xmr_l_2 - закрыл 75% позы"
    assert (edited.reply_to, edited.reply_to_origin.message_id if edited.reply_to_origin else None) == (8707, 8707)
    assert edited.forward_origin is None, "no origin on the post itself: not a forward"
    assert [reference.file_id for reference in edited.media] == ["AgACAgIAAxkBAAIB-file-photo-large"], "the largest photo, as the export references the full-size one"
    assert [transport.asked("getMe"), transport.asked("getUpdates")] == [
        [{}],
        [
            {"timeout": 25, "allowed_updates": list(ALLOWED_UPDATES)},
            {"offset": 92, "timeout": 10, "allowed_updates": list(ALLOWED_UPDATES)},
        ],
    ], "the token is checked once; a first poll names no offset — Telegram answers with what is still unconfirmed — and each poll after it asks for what follows the one it was given"
    assert forwarded.date.tzinfo is not None and forwarded.date.utcoffset() == edit_at.utcoffset()


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        pytest.param({"type": "user", "date": stamp(T0), "sender_user": {"id": 1, "is_bot": False, "first_name": "Mozart"}}, (None, None), id="a user"),
        pytest.param(hidden_origin(), (None, None), id="a hidden user"),
        pytest.param({"type": "chat", "date": stamp(T0), "sender_chat": chat(REAL_CHAT, None, "private")}, (REAL_CHAT, None), id="a chat without a message"),
        pytest.param(channel_origin(), (REAL_CHAT, 8704), id="a channel"),
    ],
)
def test_a_forward_origin_is_read_as_far_as_the_bot_api_names_it(origin: dict[str, Any], expected: tuple[int | None, int | None]) -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getUpdates", [api_update(90, api_message(500, date=T0, text=ANNOUNCE, forward_origin=origin))])
    bot_client = client(transport)
    try:
        (post, *rest) = bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert rest == []
    assert post.forward_origin is not None
    assert (post.forward_origin.channel_id, post.forward_origin.message_id) == expected
    assert post.forward_origin.identified() == (None if None in expected else (*expected, T0))
    assert post.forward_origin.date == T0


def test_a_photo_s_caption_is_its_text_and_the_other_media_keep_their_kind() -> None:
    transport = StubTransport()
    ready(transport)
    voice = {"file_id": "voice-file", "file_unique_id": "voice-unique", "duration": 9, "mime_type": "audio/ogg"}
    document = {"file_id": "doc-file", "file_unique_id": "doc-unique", "file_name": "plan.pdf"}
    poll = {
        "id": "poll-1",
        "question": "?",
        "options": [{"text": "a", "voter_count": 0, "persistent_id": "opt-a"}],
        "total_voter_count": 0,
        "is_closed": False,
        "is_anonymous": True,
        "type": "regular",
        "allows_multiple_answers": False,
        "allows_revoting": False,
        "members_only": False,
    }
    transport.queue(
        "getUpdates",
        [
            api_update(90, api_message(500, date=T0, caption="#zen_l_1 - отложка", photos=(photo(PHOTO_ID),))),
            api_update(91, api_message(501, date=T0, text="", voice=voice, poll=poll, document=document)),
            {"update_id": 92, "callback_query": {"id": "cb", "from": {"id": 1, "is_bot": False, "first_name": "x"}, "chat_instance": "i", "data": "d"}},
        ],
    )
    bot_client = client(transport)
    try:
        posts = bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert [post.update_id for post in posts] == [90, 91], "an update of another kind is not a post"
    captioned, mixed = posts
    assert captioned.text == "#zen_l_1 - отложка" and [reference.kind for reference in captioned.media] == ["photo"]
    assert [(reference.kind, reference.file_id) for reference in mixed.media] == [("voice", "voice-file"), ("file", "doc-file"), ("poll", None)]


def test_a_message_in_a_chat_is_read_like_a_channel_post() -> None:
    """A channel configured as the chat that receives its linked posts reads them as ``message`` updates."""
    transport = StubTransport()
    ready(transport)
    transport.queue("getUpdates", [api_update(90, api_message(500, date=T0, text=ANNOUNCE), kind="message")])
    bot_client = client(transport)
    try:
        (post, *rest) = bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert rest == [] and post.message_id == 500 and post.text == ANNOUNCE


# ---- photos -------------------------------------------------------------------------------------------------------


def test_a_photo_is_fetched_from_the_file_the_bot_api_names() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getFile", {"file_id": PHOTO_ID, "file_unique_id": "unique", "file_size": 84213, "file_path": "photo/file_1.jpg"})
    transport.hold("file_1.jpg", b"\xff\xd8the photo bytes")
    bot_client = client(transport)
    try:
        data = bot_client.photo(PHOTO_ID)
    finally:
        bot_client.close()

    assert data == b"\xff\xd8the photo bytes"
    assert transport.asked("getFile") == [{"file_id": PHOTO_ID}] and transport.downloads == ["file_1.jpg"]
    assert transport.asked("getMe") == [{}]


@pytest.mark.parametrize(
    "reply",
    [
        telegram.error.BadRequest("file is too big"),
        telegram.error.BadRequest("wrong file identifier"),
        {"file_id": PHOTO_ID, "file_unique_id": "unique"},
    ],
    ids=["too big", "not a file the bot holds", "no path to download from"],
)
def test_a_photo_the_bot_api_cannot_give_is_nothing_not_an_error(reply: Any) -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getFile", reply)
    bot_client = client(transport)
    try:
        assert bot_client.photo(PHOTO_ID) is None
    finally:
        bot_client.close()

    assert transport.downloads == []


# ---- failures: the token never shown, a transient one retried, a final one not -----------------------------------


def test_a_refused_token_surfaces_at_once_with_the_token_redacted() -> None:
    """The library itself puts the token into the error it raises when the server refuses it; the client's
    error names the cause with the token replaced, is final, and is not retried."""
    transport = StubTransport()
    transport.queue("getMe", telegram.error.InvalidToken("Unauthorized"))
    pauses: list[float] = []
    bot_client = client(transport, pause=pauses.append)
    try:
        with pytest.raises(TelegramClientError) as raised:
            bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    message = str(raised.value)
    assert "InvalidToken" in message and "[token]" in message
    assert TOKEN not in message and TOKEN.split(":")[1] not in message
    assert raised.value.transient is False and pauses == []
    assert transport.asked("getMe") == [{}] and transport.asked("getUpdates") == []


def test_a_transient_failure_is_retried_with_a_pause_and_then_the_poll_succeeds() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue(
        "getUpdates",
        telegram.error.NetworkError("httpx.ConnectError: connection refused"),
        telegram.error.TimedOut(),
        telegram.error.RetryAfter(7),
        [api_update(90, api_message(500, date=T0, text=ANNOUNCE))],
    )
    pauses: list[float] = []
    bot_client = client(transport, pause=pauses.append)
    try:
        posts = bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert [post.message_id for post in posts] == [500]
    assert pauses == [2.0, 4.0, 7.0], "the pause grows with each failure, and a flood wait is the one the Bot API asked for"
    assert len(transport.asked("getUpdates")) == 4


def test_a_transient_failure_that_persists_surfaces_after_the_retries() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getUpdates", *(telegram.error.NetworkError("httpx.ReadError: reset") for _ in range(4)))
    pauses: list[float] = []
    bot_client = client(transport, retries=3, pause=pauses.append)
    try:
        with pytest.raises(TelegramClientError) as raised:
            bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert raised.value.transient is True and "NetworkError" in str(raised.value)
    assert pauses == [2.0, 4.0, 8.0] and len(transport.asked("getUpdates")) == 4


def test_a_final_failure_of_the_poll_is_not_retried() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getUpdates", telegram.error.BadRequest("something the request got wrong"))
    pauses: list[float] = []
    bot_client = client(transport, pause=pauses.append)
    try:
        with pytest.raises(TelegramClientError) as raised:
            bot_client.updates(None, 25.0)
    finally:
        bot_client.close()

    assert raised.value.transient is False and pauses == [] and len(transport.asked("getUpdates")) == 1


def test_a_network_failure_while_fetching_a_photo_is_retried_then_surfaces() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getFile", *({"file_id": PHOTO_ID, "file_unique_id": "unique", "file_path": "photo/file_1.jpg"} for _ in range(4)))
    pauses: list[float] = []
    bot_client = client(transport, pause=pauses.append)
    try:
        with pytest.raises(TelegramClientError) as raised:
            bot_client.photo(PHOTO_ID)
    finally:
        bot_client.close()

    assert raised.value.transient is True and "NetworkError" in str(raised.value)
    assert pauses == [2.0, 4.0, 8.0], "the download is a transport call: retried as a poll is"
    assert len(transport.downloads) == 4 and len(transport.asked("getFile")) == 4, "each retry fetches the file afresh"


# ---- the log and the close ----------------------------------------------------------------------------------------


def threads() -> list[str]:
    return [thread.name for thread in threading.enumerate() if thread.name == "analyst-telegram"]


def test_the_token_stays_out_of_what_the_libraries_log() -> None:
    """The library logs the Bot API URL — the token in its path — when a bot is built, and httpx logs every
    request line: for as long as the client is open both libraries are silenced past those levels, whatever
    the logging configuration, and the levels the process had return when it closes."""
    captured: list[str] = []

    class Collect(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(record.getMessage())

    handler = Collect()
    root = logging.getLogger()
    root.addHandler(handler)
    telegram_logger, httpx_logger = logging.getLogger("telegram"), logging.getLogger("httpx")
    before = (root.level, telegram_logger.level, httpx_logger.level)
    try:
        root.setLevel(logging.DEBUG)
        telegram_logger.setLevel(logging.DEBUG)
        httpx_logger.setLevel(logging.DEBUG)
        telegram.Bot(token=TOKEN)  # what the library does when a bot is built — logged, token included
        assert any(TOKEN in line for line in captured), "the library logs the token at DEBUG: the guard below is not for nothing"

        transport = StubTransport()
        ready(transport)
        transport.queue("getUpdates", [])
        bot_client = client(transport)  # the test builds the stub bot itself, before the client's life begins
        captured.clear()
        try:
            bot_client.updates(None, 25.0)
            telegram.Bot(token=TOKEN)  # built while the client is open: its URL lines are dropped
            httpx_logger.info("HTTP Request: POST https://api.telegram.org/bot%s/getUpdates", TOKEN)
            assert telegram_logger.level == logging.WARNING and httpx_logger.level == logging.WARNING
        finally:
            bot_client.close()
        assert TOKEN not in "".join(captured)
        assert (telegram_logger.level, httpx_logger.level) == (logging.DEBUG, logging.DEBUG), "the levels the process had return"
    finally:
        root.removeHandler(handler)
        root.setLevel(before[0])
        telegram_logger.setLevel(before[1])
        httpx_logger.setLevel(before[2])


def test_close_shuts_the_bot_api_session_down_stops_the_thread_and_restores_the_log_levels() -> None:
    transport = StubTransport()
    ready(transport)
    transport.queue("getUpdates", [])
    httpx_logger = logging.getLogger("httpx")
    httpx_before = httpx_logger.level
    bot_client = client(transport)
    bot_client.updates(None, 25.0)
    assert threads() == ["analyst-telegram"] and httpx_logger.level == logging.WARNING and bot_client.closed is False

    bot_client.close()
    bot_client.close()

    assert transport.shut_down == 2 and transport.initialized == 2, "both of the bot's HTTP clients, once"
    assert threads() == [] and httpx_logger.level == httpx_before and bot_client.closed is True
    with pytest.raises(TelegramClientError, match="closed"):
        bot_client.updates(None, 25.0)


def test_two_clients_open_at_once_silence_the_libraries_until_the_last_closes() -> None:
    """The log guard is the process's while any real client is open: a second client changes nothing, and
    the levels the process had return only when the last one closes."""
    httpx_logger = logging.getLogger("httpx")
    before = httpx_logger.level
    httpx_logger.setLevel(logging.INFO)
    first, second = client(StubTransport()), client(StubTransport())
    try:
        first.close()
        assert httpx_logger.level == logging.WARNING, "one client is still open"
    finally:
        second.close()
        restored = httpx_logger.level
        httpx_logger.setLevel(before)
    assert restored == logging.INFO


def test_close_ends_a_poll_that_is_in_flight() -> None:
    """A poll holding the connection open is cancelled by the close instead of outliving it."""

    class Hanging(StubTransport):
        def __init__(self) -> None:
            super().__init__()
            self.hang = asyncio.Event()

        async def post(self, url: str, request_data: Any, **timeouts: Any) -> Any:
            if url.endswith("/getUpdates"):
                await self.hang.wait()
            return await super().post(url, request_data, **timeouts)

    transport = Hanging()
    ready(transport)
    bot_client = client(transport)
    closer = threading.Timer(0.3, bot_client.close)
    closer.start()
    try:
        with pytest.raises(TelegramClientError, match="cancelled"):
            bot_client.updates(None, 25.0)
    finally:
        closer.join()
        bot_client.close()

    assert transport.shut_down >= 1 and threads() == []


# ---- the library is used when the client is built, and at no other time ---------------------------------------------

EXPORT = "reference/telegram-signals/ChatExport_2026-11-02_sample"

FRESH = """
import importlib, json, pkgutil, socket, sys
BLOCK = sys.argv[1] == "block"
if BLOCK:
    sys.modules["telegram"] = None  # any import of the Bot API library raises ImportError

def no_network(*args, **kwargs):
    raise AssertionError("the network was used")

import analyst
for module in pkgutil.walk_packages(analyst.__path__, "analyst."):
    importlib.import_module(module.name)
from analyst.app.composition import compose
from analyst.config import AnalystSettings
compose(AnalystSettings(export_path=sys.argv[2], charts="off"))
imported_before = sys.modules.get("telegram") is not None
error = None
built = False
socket.getaddrinfo = no_network  # every request to the Bot API resolves api.telegram.org first
try:
    from analyst.adapters.telegram.live import BotApiTelegramClient
    real = BotApiTelegramClient("1:abc")
    built = True
    real.close()
except ImportError as failure:
    error = isinstance(failure, ImportError)
print(json.dumps({"imported_before": imported_before, "imported_after": sys.modules.get("telegram") is not None, "built": built, "error": error}))
"""


def test_the_bot_api_library_is_imported_when_the_real_client_is_built_and_never_at_import_time() -> None:
    """Importing every module of the package and composing the export never touches the Bot API library:
    with its import blocked, everything but the real client's construction still works; without the
    block, the library is imported by that construction and by nothing before it — and constructing and
    closing the client opens no connection."""
    for block in ("block", "allow"):
        completed = subprocess.run(
            [sys.executable, "-c", FRESH, block, EXPORT],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
        assert completed.returncode == 0, completed.stderr[-2000:]
        report = json.loads(completed.stdout.strip().splitlines()[-1])
        assert report["imported_before"] is False
        if block == "block":
            assert (report["built"], report["error"]) == (False, True), "the real client is where the library is needed"
        else:
            assert (report["built"], report["error"], report["imported_after"]) == (True, None, True)
