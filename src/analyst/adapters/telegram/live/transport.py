"""Live Telegram transport: the port a live source polls, and the Bot API client behind it.

A :class:`TelegramTransport` moves two things and understands nothing of the channel: the
updates ``getUpdates`` has queued (:class:`Update`), and a file's bytes by its ``file_id``. The
live source (:mod:`analyst.adapters.telegram.live.source`) turns updates into observations;
nothing here knows a channel, a deal or an observation.

:class:`BotApiTransport` is the Bot API implementation over the standard library: form-encoded
``POST`` calls to ``https://api.telegram.org/bot<token>/<method>`` with long polling, a bounded
retry on the failures that pass (network errors, ``429`` with its ``retry_after``, the ``5xx``)
and a :class:`TelegramTransportError` on everything else. The token is a ``SecretStr`` that
reaches only the request URL: no error message, no ``repr`` and no log line ever carries it,
and an exception's chain is cut so a ``HTTPError``'s ``url`` never prints either.

Deletes are not a Bot API concept: long polling never reports one. :class:`Update` carries a
:class:`DeletedMessage` so a relay (an MTProto client, a test feeder) can report deletions
through the same port; the Bot API client never fills it.
"""

from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol, cast, runtime_checkable

from pydantic import SecretStr

from analyst.ports.source import SourceReadError

__all__ = [
    "ALLOWED_UPDATES",
    "DEFAULT_API_BASE",
    "BotApiTransport",
    "DeletedMessage",
    "TelegramTransport",
    "TelegramTransportError",
    "Update",
    "parse_update",
]

DEFAULT_API_BASE = "https://api.telegram.org"
ALLOWED_UPDATES: tuple[str, ...] = ("channel_post", "message", "edited_message", "edited_channel_post")
"""The update types the live source polls for: channel posts, messages forwarded to the bot, and their edits."""
_UPDATES_BATCH = 100
"""How many updates one ``getUpdates`` asks for at most."""
HTTP_MARGIN = 10.0
"""Seconds added to a long poll's timeout for the HTTP call that carries it."""
RETRIES = 3
"""How many times a failing call is tried again before the transport gives up."""
BACKOFF = 1.0
"""Seconds before the first retry; each further retry waits twice the previous one."""
CALL_TIMEOUT = 30.0
"""Seconds for a call that does not long poll (``getFile``)."""


class TelegramTransportError(SourceReadError):
    """The Bot API refused the call, or could not be reached after bounded retries; the message never carries the token."""


@dataclass(frozen=True, slots=True)
class DeletedMessage:
    """A deletion a relay reports: the chat, the message and when the relay saw it (Bot API unix time).

    Long polling never delivers one; the field exists so that a relay can, and the live source
    yields a ``deleted`` observation from it.
    """

    chat_id: int
    message_id: int
    date: int


@dataclass(frozen=True, slots=True)
class Update:
    """One update as the transport hands it to the source.

    ``message`` is the Bot API ``Message`` object of a ``channel_post`` or ``message`` update, or
    of an ``edited_channel_post`` / ``edited_message`` one with ``edited`` set; ``deleted`` is a
    relay's deletion report. An update carries one of them.
    """

    update_id: int
    message: Mapping[str, Any] | None = None
    edited: bool = False
    deleted: DeletedMessage | None = None


@runtime_checkable
class TelegramTransport(Protocol):
    """What a live source needs from Telegram: the queued updates, and a file's bytes."""

    def get_updates(self, offset: int, timeout: int) -> list[Update]:
        """The next updates from ``offset`` on, long-polling up to ``timeout`` seconds for the first."""
        ...

    def get_file(self, file_id: str) -> bytes:
        """The bytes behind a ``file_id`` (``getFile`` then the download)."""
        ...


def parse_update(raw: object) -> Update | None:
    """One Bot API update as :class:`Update`; ``None`` for an update of a type the source does not poll for."""
    fields = _mapping(raw)
    if fields is None:
        return None
    update_id = _int(fields.get("update_id"))
    if update_id is None:
        return None
    for field in ("channel_post", "message"):
        message = _mapping(fields.get(field))
        if message is not None:
            return Update(update_id=update_id, message=message)
    for field in ("edited_channel_post", "edited_message"):
        message = _mapping(fields.get(field))
        if message is not None:
            return Update(update_id=update_id, message=message, edited=True)
    return None


# -- the Bot API client ---------------------------------------------------------------------------------


class _Response(Protocol):
    status: int

    def read(self, n: int = -1) -> bytes: ...

    def __enter__(self) -> _Response: ...

    def __exit__(self, *exc: object) -> None: ...


class Opener(Protocol):
    """``urllib.request.urlopen``'s shape, so a test can stand in for the network."""

    def __call__(self, request: urllib.request.Request, *, timeout: float) -> _Response: ...


def _urlopen(request: urllib.request.Request, *, timeout: float) -> _Response:
    return cast(_Response, urllib.request.urlopen(request, timeout=timeout))


class _ApiError(Exception):
    """A call the Bot API refused: its status, Telegram's description, and the ``retry_after`` of a ``429``."""

    def __init__(self, status: int, description: str, retry_after: int | None = None) -> None:
        super().__init__(description)
        self.status = status
        self.description = description
        self.retry_after = retry_after

    @property
    def retryable(self) -> bool:
        return self.status == 429 or self.status >= 500


class BotApiTransport:
    """:class:`TelegramTransport` over the Bot API with the standard library.

    ``retries`` bounds how often a failure that passes is tried again (``RETRIES`` by default),
    waiting ``BACKOFF`` seconds first and double each time, or the ``retry_after`` a ``429`` names;
    a refusal that stays (``401``, ``409``, a malformed call) raises at once. ``opener`` and
    ``sleep`` are the network and the clock, injectable for tests.
    """

    def __init__(
        self,
        token: SecretStr,
        *,
        api_base: str = DEFAULT_API_BASE,
        retries: int = RETRIES,
        backoff: float = BACKOFF,
        opener: Opener = _urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._token = token
        self._api_base = api_base.rstrip("/")
        self._retries = retries
        self._backoff = backoff
        self._opener = opener
        self._sleep = sleep

    def __repr__(self) -> str:
        return f"BotApiTransport(api_base={self._api_base!r})"

    def get_updates(self, offset: int, timeout: int) -> list[Update]:
        payload = {
            "offset": offset,
            "limit": _UPDATES_BATCH,
            "timeout": timeout,
            "allowed_updates": json.dumps(ALLOWED_UPDATES),
        }
        result: Any = self._call("getUpdates", payload, timeout=timeout + HTTP_MARGIN)
        if not isinstance(result, list):
            raise TelegramTransportError("getUpdates: result is not a list of updates")
        updates: list[Update] = []
        for raw in cast(list[Any], result):
            update = parse_update(raw)
            if update is not None:
                updates.append(update)
        return updates

    def get_file(self, file_id: str) -> bytes:
        result: Any = self._call("getFile", {"file_id": file_id})
        file_path = _str(_mapping_of(result).get("file_path"))
        if file_path is None:
            raise TelegramTransportError("getFile: the Bot API returned no file_path")
        url = f"{self._api_base}/file/bot{self._token.get_secret_value()}/{file_path}"

        def attempt() -> bytes:
            status, body = self._fetch(url, None, 60.0)
            if status != 200:
                raise _ApiError(status=status, description=f"HTTP {status}")
            return body

        return self._with_retries("file download", attempt)

    # -- calls ---------------------------------------------------------------------------------------

    def _call(self, method: str, payload: Mapping[str, object], *, timeout: float = CALL_TIMEOUT) -> Any:
        url = f"{self._api_base}/bot{self._token.get_secret_value()}/{method}"
        body = urllib.parse.urlencode(payload).encode()
        request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})

        def attempt() -> Any:
            return self._result(method, *self._fetch(url, request, timeout))

        return self._with_retries(method, attempt)

    def _fetch(self, url: str, request: urllib.request.Request | None, timeout: float) -> tuple[int, bytes]:
        """One HTTP call: its status and body. A non-2xx comes back as its status, never as an exception carrying the URL."""
        try:
            with self._opener(request if request is not None else urllib.request.Request(url), timeout=timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            body = b""
            if getattr(exc, "fp", None) is not None:
                try:
                    body = exc.read()
                except (OSError, ValueError):  # the error body could not be read: the status alone names the refusal
                    pass
            return exc.code, body

    def _result(self, method: str, status: int, body: bytes) -> Any:
        """The Bot API's ``result`` for a call that succeeded; an :class:`_ApiError` for a refusal.

        A ``200`` must be Bot API JSON: anything else is not Telegram answering and is not asked
        again. Any other status is a refusal whether or not its body is Telegram's JSON: a
        proxy's ``502`` page is retried as a ``502``, with the status as its description.
        """
        try:
            data = _mapping(json.loads(body)) if body else None
        except ValueError:  # not JSON
            data = None
        if status == 200:
            if data is None or "ok" not in data:
                raise TelegramTransportError(f"{method}: the response is not Bot API JSON")
            if data["ok"] is True:
                return data.get("result")
        code = _int(data.get("error_code")) if data is not None else None
        description = _str(data.get("description")) if data is not None else None
        parameters = _mapping(data.get("parameters")) if data is not None else None
        retry_after = _int(parameters.get("retry_after")) if parameters is not None else None
        raise _ApiError(status=code if code is not None else status, description=description or f"HTTP {status}", retry_after=retry_after)

    def _with_retries(self, method: str, attempt: Callable[[], Any]) -> Any:
        failures = 0
        while True:
            try:
                return attempt()
            except _ApiError as exc:
                if not exc.retryable or failures >= self._retries:
                    # the chain is cut: a HTTPError's url carries the token, and the cause's traceback would print it
                    raise TelegramTransportError(self._describe(method, exc.description, failures)) from None
                failures += 1
                self._sleep(exc.retry_after if exc.retry_after is not None else self._backoff * 2 ** (failures - 1))
            except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
                if failures >= self._retries:
                    raise TelegramTransportError(self._describe(method, _reason(exc), failures)) from None
                failures += 1
                self._sleep(self._backoff * 2 ** (failures - 1))

    def _describe(self, method: str, what: str, failures: int) -> str:
        retried = f" after {failures} retr{'y' if failures == 1 else 'ies'}" if failures else ""
        return f"{method}: {what}{retried}"


def _mapping(value: object) -> Mapping[str, Any] | None:
    """A JSON object; JSON keys are strings, so the cast only names what ``json`` guarantees."""
    return cast(Mapping[str, Any], value) if isinstance(value, Mapping) else None


def _mapping_of(value: object) -> Mapping[str, Any]:
    return _mapping(value) or {}


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _reason(exc: BaseException) -> str:
    """A network failure as one line without the URL: ``urlopen error …``, a timeout, a reset connection."""
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    return str(exc) or type(exc).__name__
