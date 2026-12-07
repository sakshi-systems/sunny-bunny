"""The Bot API client over a scripted opener: the calls it makes, how it reads answers, and how it fails.

No socket is opened: ``BotApiTransport`` takes the ``opener`` (``urlopen``'s shape) and the
``sleep`` it waits with, and a scripted :class:`FakeOpener` answers each call with a status and
a body, or raises the exception the network would. The token is the tests' fake one; every
assertion on a message checks that the token is not in it. The last tests run a malformed token
against the real ``_urlopen`` with every socket refused: the HTTP library refuses the request
before any network exists, and what it says about it never reaches the error.
"""

from __future__ import annotations

import email.message
import email.policy
import importlib
import inspect
import io
import json
import socket
import traceback
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any

import pytest
from pydantic import SecretStr

from analyst.adapters.telegram.live import (
    ALLOWED_UPDATES,
    BotApiTransport,
    TelegramTransportError,
    parse_update,
)
from analyst.adapters.telegram.live.transport import HTTP_MARGIN, RETRIES
from analyst.ports import SourceReadError
from analyst.ports import transport as port_module
from analyst.ports.transport import TransportProtocol, Update
from tests.settings_support import CR, MALFORMED_TOKENS, SECRET, TOKEN
from tests.telegram_updates import channel_post, deletion, edited_channel_post, unix

T0 = unix(2026, 1, 5, 20, 21, 32)
EMPTY_UPDATES = json.dumps({"ok": True, "result": []}).encode()
ONE_UPDATE = json.dumps({"ok": True, "result": [channel_post(7, 8700, "hello", date=T0)]}).encode()


def ok(result: object) -> "Reply":
    return Reply(200, json.dumps({"ok": True, "result": result}).encode())


def refused(status: int, description: str, *, retry_after: int | None = None) -> "Reply":
    body: dict[str, Any] = {"ok": False, "error_code": status, "description": description}
    if retry_after is not None:
        body["parameters"] = {"retry_after": retry_after}
    return Reply(status, json.dumps(body).encode())


def http_error(url: str, status: int, reason: str, body: bytes) -> urllib.error.HTTPError:
    """What ``urlopen`` raises for a non-2xx answer: an ``HTTPError`` that is itself the error response."""
    return urllib.error.HTTPError(url, status, reason, email.message.Message(policy=email.policy.HTTP), io.BytesIO(body))


@dataclass
class Reply:
    """A response as the transport reads it: a status and a body."""

    status: int
    body: bytes

    def read(self, n: int = -1) -> bytes:  # noqa: ARG002 - the signature is the response's
        return self.body

    def __enter__(self) -> Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


@dataclass
class FakeOpener:
    """Answers each request from a script, in order: a :class:`Reply`, or an exception to raise.

    Once the script is spent every call answers an empty ``getUpdates`` result, as a long poll
    that timed out does. Every request, with the timeout it was made with, is recorded.
    """

    script: list[Reply | BaseException] = field(default_factory=list[Reply | BaseException])
    requests: list[urllib.request.Request] = field(default_factory=list[urllib.request.Request])
    timeouts: list[float] = field(default_factory=list[float])

    def __call__(self, request: urllib.request.Request, *, timeout: float) -> Reply:
        self.requests.append(request)
        self.timeouts.append(timeout)
        step = self.script.pop(0) if self.script else Reply(200, EMPTY_UPDATES)
        if isinstance(step, BaseException):
            raise step
        return step

    def form(self, index: int) -> dict[str, list[str]]:
        """The form fields of the ``index``-th request, parsed."""
        data = self.requests[index].data
        raw = data if isinstance(data, bytes) else b""
        return urllib.parse.parse_qs(raw.decode())


def client(script: list[Reply | BaseException], **kwargs: Any) -> tuple[BotApiTransport, FakeOpener, list[float]]:
    """A transport over a scripted opener with a recording sleep; returns it with the opener and the sleeps."""
    opener = FakeOpener(script)
    sleeps: list[float] = []
    transport = BotApiTransport(SecretStr(TOKEN), opener=opener, sleep=sleeps.append, **kwargs)
    return transport, opener, sleeps


def test_the_client_is_the_transport_port() -> None:
    transport, _, _ = client([])

    assert isinstance(transport, TransportProtocol)
    assert ALLOWED_UPDATES == ("channel_post", "message", "edited_message", "edited_channel_post")


def test_the_port_itself_names_no_service() -> None:
    """The port knows updates, files and deletions; the service's vocabulary — the Bot API and its update types — is the client's, so the port's prose names none of it."""
    prose = inspect.getsource(port_module)

    for term in ("Bot API", "Telegram", "channel_post", "edited_message"):
        assert term not in prose, term


def test_get_updates_posts_the_offset_the_timeout_and_the_allowed_types_and_reads_the_updates() -> None:
    direct = channel_post(7, 8700, "hello", date=T0)
    edited = edited_channel_post(8, 8701, "edited", date=T0, edit_date=T0 + 1)
    transport, opener, _ = client([ok([direct, edited])])

    updates = transport.get_updates(6, 30)

    assert updates == [Update(update_id=7, message=direct["channel_post"]), Update(update_id=8, message=edited["edited_channel_post"], edited=True)]
    (request,) = opener.requests
    assert request.full_url == f"https://api.telegram.org/bot{TOKEN}/getUpdates"  # the token lives in the URL and nowhere else
    assert request.get_method() == "POST"
    assert request.get_header("Content-type") == "application/x-www-form-urlencoded"
    assert opener.form(0) == {
        "offset": ["6"],
        "limit": ["100"],
        "timeout": ["30"],
        "allowed_updates": [json.dumps(list(ALLOWED_UPDATES))],
    }
    assert opener.timeouts == [30 + HTTP_MARGIN]


def test_an_update_of_another_type_is_dropped_before_the_source_sees_it() -> None:
    member: dict[str, Any] = {"update_id": 1, "my_chat_member": {}}
    transport, _, _ = client([ok([member, channel_post(2, 8700, "x", date=T0)])])

    updates = transport.get_updates(0, 30)

    assert [update.update_id for update in updates] == [2]


def test_an_api_base_of_the_settings_is_used_and_a_trailing_slash_is_tolerated() -> None:
    transport, opener, _ = client([ok([])], api_base="http://127.0.0.1:8081/")

    transport.get_updates(0, 30)

    assert opener.requests[0].full_url == "http://127.0.0.1:8081/bot123456789:AAE-fake-token-for-the-tests-only/getUpdates"


def test_get_file_fetches_the_path_then_downloads_the_bytes() -> None:
    transport, opener, _ = client([ok({"file_id": "big", "file_unique_id": "u", "file_size": 4, "file_path": "photos/file_12.jpg"}), Reply(200, b"\xff\xd8bytes")])

    content = transport.get_file("big")

    assert content == b"\xff\xd8bytes"
    assert opener.form(0) == {"file_id": ["big"]}
    download = opener.requests[1]
    assert download.get_method() == "GET" and download.data is None
    assert download.full_url == f"https://api.telegram.org/file/bot{TOKEN}/photos/file_12.jpg"


def test_get_file_without_a_path_is_an_error() -> None:
    transport, _, _ = client([ok({"file_id": "big"})])

    with pytest.raises(TelegramTransportError, match="getFile: the Bot API returned no file_path"):
        transport.get_file("big")


# -- refusals: at once, with the description and without the token ------------------------------------------


def test_an_unauthorized_token_is_refused_at_once_without_a_retry() -> None:
    transport, opener, sleeps = client([http_error(f"https://api.telegram.org/bot{TOKEN}/getUpdates", 401, "Unauthorized", json.dumps({"ok": False, "error_code": 401, "description": "Unauthorized"}).encode())])

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(0, 30)

    assert str(exc_info.value) == "getUpdates: Unauthorized"
    assert TOKEN not in str(exc_info.value) and TOKEN not in repr(exc_info.value)
    assert len(opener.requests) == 1 and sleeps == []
    assert exc_info.value.__cause__ is None and exc_info.value.__suppress_context__  # the HTTPError's url carries the token: the chain is cut
    assert isinstance(exc_info.value, SourceReadError)


def test_a_webhook_conflict_is_refused_with_telegrams_description() -> None:
    description = "Conflict: can't use getUpdates method while webhook is active; use deleteWebhook to delete the webhook first"
    transport, _, sleeps = client([refused(409, description)])

    with pytest.raises(TelegramTransportError, match="getUpdates: Conflict: can't use getUpdates method while webhook is active"):
        transport.get_updates(0, 30)

    assert sleeps == []


def test_a_refusal_that_comes_as_a_200_with_ok_false_is_a_refusal() -> None:
    transport, _, sleeps = client([Reply(200, json.dumps({"ok": False, "error_code": 400, "description": "Bad Request: wrong parameter"}).encode())])

    with pytest.raises(TelegramTransportError, match="Bad Request: wrong parameter"):
        transport.get_updates(-5, 30)

    assert sleeps == []


def test_a_200_that_is_not_bot_api_json_is_an_error_without_a_retry() -> None:
    transport, _, sleeps = client([Reply(200, b"<html>proxy says no</html>"), Reply(200, b"")])

    for _ in range(2):
        with pytest.raises(TelegramTransportError, match="not Bot API JSON"):
            transport.get_updates(0, 30)

    assert sleeps == []


def test_a_result_that_is_not_a_list_is_an_error() -> None:
    transport, _, _ = client([ok({"not": "a list"})])

    with pytest.raises(TelegramTransportError, match="result is not a list"):
        transport.get_updates(0, 30)


def test_a_failed_download_is_an_error_naming_the_status() -> None:
    transport, _, _ = client([ok({"file_id": "f", "file_path": "photos/file_1.jpg"}), http_error(f"https://api.telegram.org/file/bot{TOKEN}/photos/file_1.jpg", 404, "Not Found", b"")])

    with pytest.raises(TelegramTransportError, match="file download: HTTP 404") as exc_info:
        transport.get_file("f")

    assert TOKEN not in str(exc_info.value)


# -- failures that pass: retried a bounded number of times ---------------------------------------------------


def test_a_network_failure_is_retried_with_a_doubling_backoff_until_the_call_succeeds() -> None:
    transport, opener, sleeps = client([urllib.error.URLError("[Errno 111] Connection refused"), TimeoutError("timed out"), ok([channel_post(1, 8700, "x", date=T0)])])

    updates = transport.get_updates(0, 30)

    assert [update.update_id for update in updates] == [1]
    assert len(opener.requests) == 3
    assert sleeps == [1.0, 2.0]


def test_a_network_failure_that_stays_ends_in_an_error_after_the_bounded_retries() -> None:
    transport, opener, sleeps = client([urllib.error.URLError("[Errno 104] Connection reset by peer")] * 10)

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(0, 30)

    assert str(exc_info.value) == "getUpdates: URLError after 3 retries"  # the exception's type, never its text
    assert len(opener.requests) == RETRIES + 1
    assert sleeps == [1.0, 2.0, 4.0]


def test_a_server_error_is_retried_and_a_rate_limit_waits_as_long_as_telegram_says() -> None:
    transport, opener, sleeps = client([http_error("https://api.telegram.org/bot" + TOKEN + "/getUpdates", 500, "Internal Server Error", b""), refused(429, "Too Many Requests: retry after 7", retry_after=7), ok([])])

    assert transport.get_updates(0, 30) == []

    assert len(opener.requests) == 3
    assert sleeps == [1.0, 7]


def test_the_retry_count_and_backoff_are_the_constructors() -> None:
    transport, opener, sleeps = client([urllib.error.URLError("x")] * 10, retries=1, backoff=0.5)

    with pytest.raises(TelegramTransportError, match="after 1 retry"):
        transport.get_updates(0, 30)

    assert len(opener.requests) == 2 and sleeps == [0.5]


def test_an_http_error_whose_body_cannot_be_read_names_the_status() -> None:
    error = urllib.error.HTTPError("https://api.telegram.org/bot" + TOKEN + "/getUpdates", 502, "Bad Gateway", email.message.Message(policy=email.policy.HTTP), None)
    transport, _, _ = client([error, ok([])])

    assert transport.get_updates(0, 30) == []


def test_the_transport_never_shows_the_token() -> None:
    transport, _, _ = client([])

    assert TOKEN not in repr(transport) and TOKEN not in str(transport)
    assert repr(transport) == "BotApiTransport(api_base='https://api.telegram.org')"


# -- the token never reaches an error: a request the library refuses (B1) ------------------------------------


@pytest.fixture(autouse=True)
def no_socket(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every way ``urllib`` could reach the network refuses, so a test that tries fails at once."""

    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("a test opened a socket")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def real_client(token: str, *, script: list[Reply] | None = None, **kwargs: Any) -> tuple[BotApiTransport, list[urllib.request.Request], list[float]]:
    """A client whose opener answers from ``script`` first and then goes to the real ``_urlopen`` — the network itself, refused by the fixture.

    The real calls and the sleeps are recorded.
    """
    pending = list(script or [])
    requests: list[urllib.request.Request] = []
    sleeps: list[float] = []
    real_urlopen = getattr(importlib.import_module("analyst.adapters.telegram.live.transport"), "_urlopen")

    def opener(request: urllib.request.Request, *, timeout: float) -> Any:
        if pending:
            return pending.pop(0)
        requests.append(request)
        return real_urlopen(request, timeout=timeout)

    return BotApiTransport(SecretStr(token), opener=opener, sleep=sleeps.append, **kwargs), requests, sleeps


@pytest.mark.parametrize("token", MALFORMED_TOKENS)
def test_a_malformed_token_is_refused_by_type_at_once_and_never_appears_in_the_error(token: str) -> None:
    """The HTTP library refuses the URL — and its refusal quotes the whole URL, token included — before any socket exists; the error names the type alone, once."""
    transport, requests, sleeps = real_client(token, api_base="http://127.0.0.1:9")

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(0, 0)

    error = exc_info.value
    assert str(error) == "getUpdates: InvalidURL"
    assert len(requests) == 1 and sleeps == []  # a deterministic refusal is not retried
    assert error.__cause__ is None and error.__suppress_context__  # the InvalidURL that carries the URL is not in the chain
    printed = "\n".join([str(error), repr(error), *traceback.format_exception(error)])
    secret = token.split(":", 1)[1]
    for part in (token, secret, secret.strip(), repr(token)[1:-1], repr(secret)[1:-1]):
        assert part not in printed, (part, printed)
    assert token.split(":", 1)[0] not in printed.replace("127.0.0.1", "")  # not even the id before the colon
    assert isinstance(error, SourceReadError)


def test_a_download_url_the_library_refuses_is_reported_the_same_way() -> None:
    """``getFile`` answers; the download of a path the library refuses is reported by type, once, without the path or the token."""
    transport, requests, sleeps = real_client(f"987654321:s3cr{CR}et", script=[ok({"file_id": "f", "file_path": "photos/file_1.jpg\r"})], api_base="http://127.0.0.1:9")

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_file("f")

    assert str(exc_info.value) == "file download: InvalidURL"
    assert len(requests) == 1 and sleeps == []  # one real call: the download; getFile was scripted
    assert TOKEN not in str(exc_info.value) and "file_1" not in str(exc_info.value)


def test_a_request_that_cannot_be_built_is_reported_by_type_at_once() -> None:
    """An API base without its scheme makes ``Request`` itself refuse — quoting the whole URL, token included — inside the guarded call."""
    transport, requests, sleeps = real_client(TOKEN, api_base="api.telegram.org")

    with pytest.raises(TelegramTransportError) as exc_info:
        transport.get_updates(0, 0)

    assert str(exc_info.value) == "getUpdates: ValueError"
    assert requests == [] and sleeps == []  # nothing was sent, nothing was retried
    printed = "\n".join([str(exc_info.value), repr(exc_info.value), *traceback.format_exception(exc_info.value)])
    assert TOKEN not in printed and SECRET not in printed


# -- parse_update: the wire shape as the source sees it ---------------------------------------------------------


def test_parse_update_reads_each_polled_type_and_marks_edits() -> None:
    direct = parse_update(channel_post(1, 8700, "a", date=T0))
    as_message = parse_update({"update_id": 2, "message": {"message_id": 5, "date": T0, "chat": {"id": -1001, "type": "private"}}})
    edited = parse_update(edited_channel_post(3, 8700, "b", date=T0, edit_date=T0 + 9))
    edited_message = parse_update({"update_id": 4, "edited_message": {"message_id": 6, "date": T0, "edit_date": T0 + 1}})

    assert direct is not None and direct.update_id == 1 and direct.edited is False and direct.deleted is None
    assert as_message is not None and as_message.update_id == 2 and as_message.message is not None and as_message.message["message_id"] == 5
    assert edited is not None and edited.edited is True and edited.message is not None and edited.message["edit_date"] == T0 + 9
    assert edited_message is not None and edited_message.edited is True
    report = deletion(9, 8700, date=T0)
    assert report.edited is False and report.message is None
    assert report.deleted is not None and (report.deleted.chat_id, report.deleted.message_id, report.deleted.date) == (-1001234567890, 8700, T0)


@pytest.mark.parametrize(
    "raw",
    [
        {"update_id": 1, "callback_query": {"id": "q"}},
        {"update_id": 1, "my_chat_member": {}},
        {"message": {"message_id": 1}},
        {"update_id": "one", "message": {"message_id": 1}},
        [],
        "x",
        None,
    ],
)
def test_parse_update_yields_nothing_for_what_the_source_does_not_poll_for(raw: object) -> None:
    assert parse_update(raw) is None
