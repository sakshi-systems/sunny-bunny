"""Telegram Bot API transport and the live update → observation mapping.

Live receipt as an input adapter over the same observation contract the
saved-export reader serves: ``TelegramTransport`` is the Bot API seam
(ports: ``getUpdates``, ``getFile``, the file download), the stdlib
``BotApiTransport`` implements it, and ``TelegramLiveSource`` maps the
applicable updates of one poll to ``SourceObservation`` records. Only
update kinds are filtered, never content: every channel post of the
watched channel maps to exactly one observation, whatever its media.

Wire-honesty notes (recorded, not papered over):

- Deletes: the Bot API sends NO event when a channel post is deleted,
  so a delete is invisible to live polling. The HTML export reader
  cannot see deletes either; no behavior is invented to compensate.
- ``thumb_paths`` is always ``()``: the export's thumbnails are an
  artifact of the export format, not a signal of their own.
- ``time`` is ``datetime.fromtimestamp(date, tz=timezone.utc)`` — the
  epoch IS the original time and is never converted. Export
  observations keep their exported UTC offset instead: each source
  keeps its own original timestamps, so streams from different
  sources must not be mixed in one buffer.

Decisions where the Bot API leaves room (each pinned by tests):

- ``from_name`` is taken verbatim from ``author_signature`` /
  ``from.username`` / ``from.first_name`` (first non-empty wins). The
  export reader normalizes whitespace out of its HTML text nodes; Bot
  API fields are already plain strings, so the mapping stays literal.
- A Bot API post carries at most one logical photo (albums arrive as
  one post per photo, sharing ``media_group_id``): the last (largest)
  size is downloaded once per file_id per poll and saved as
  ``media_dir / f"{channel_id}_{message_id}_{index}.jpg"`` where
  ``index`` counts the saved photos of the post — 0 today, and it
  already disambiguates names should a post ever carry several.
- ``poll`` long-polls with the module constant ``LONG_POLL_TIMEOUT``
  seconds; the transport holds the connection for at most that plus
  ``LONG_POLL_READ_GRACE``. Retries, cadence and error recovery are
  the session loop's business (not built here): this module raises on
  the first failure.
- The urllib names are module-private aliases (``_urlopen`` & co.):
  tests patch that seam and raise stand-in OSErrors, so the suite
  runs zero real HTTP.

The bot token reaches the transport only through its constructor and
never appears in a log line, an exception message, a ``repr`` or a
filename.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, cast
from urllib.parse import quote as _quote
from urllib.parse import urlencode as _urlencode
from urllib.request import Request as _Request
from urllib.request import urlopen as _urlopen

from analyst.adapters.telegram.export_html import normalize_text
from analyst.domain.channel.observation import SourceObservation

SOURCE_PAGE = "telegram_live"
LONG_POLL_TIMEOUT = 25
LONG_POLL_READ_GRACE = 30
_METHOD_TIMEOUT = 30
_FILE_TIMEOUT = 60


def _as_object(value: Any) -> dict[str, Any] | None:
    """The Bot API value as a JSON object, or ``None`` when it is not one."""
    if isinstance(value, dict):
        return cast(dict[str, Any], value)
    return None


def _parse_object(body: bytes) -> dict[str, Any] | None:
    """The response body as a JSON object, or ``None`` when it is not one."""
    try:
        parsed = json.loads(body)
    except ValueError:
        return None
    return _as_object(parsed)


class TelegramTransportError(RuntimeError):
    """A Bot API call failed.

    Attributes:
        method: the Bot API method (or ``download_file``) that failed.
        status: the HTTP status code when there was one; ``None`` for
            network-level failures.
        description: the API's ``description`` field when the error
            body carried one, else a short local reason. Never the
            bot token.
    """

    def __init__(
        self, method: str, status: int | None, description: str | None
    ) -> None:
        self.method = method
        self.status = status
        self.description = description
        detail = f"http {status}" if status is not None else "network failure"
        message = f"telegram bot api {method} failed: {detail}"
        if description is not None:
            message = f"{message}: {description}"
        super().__init__(message)


class TelegramTransport(Protocol):
    """The Bot API seam: one long poll, file resolution, file download."""

    def get_updates(self, offset: int | None, timeout: int) -> list[dict[str, Any]]:
        """The raw parsed ``result`` list of ``getUpdates``, in update order.

        ``offset=None`` means no update has been confirmed yet.
        """
        ...

    def get_file(self, file_id: str) -> str:
        """The ``file_path`` from ``getFile`` for ``file_id``."""
        ...

    def download_file(self, file_path: str) -> bytes:
        """The raw file bytes for a ``getFile`` file path."""
        ...


class BotApiTransport:
    """stdlib-urllib ``TelegramTransport``; stateless, no retries.

    Error taxonomy: every non-2xx reply and every unparsable body
    raises :class:`TelegramTransportError` (carrying the status and
    the API ``description`` when present); network-level failures
    raise it with no status. The token stays in URL construction only.
    """

    def __init__(
        self, token: str, base_url: str = "https://api.telegram.org"
    ) -> None:
        self._token = token
        self._base_url = base_url.rstrip("/")

    def __repr__(self) -> str:
        return f"BotApiTransport(token=***, base_url={self._base_url!r})"

    def get_updates(self, offset: int | None, timeout: int) -> list[dict[str, Any]]:
        params: dict[str, int] = {"timeout": timeout}
        if offset is not None:
            params["offset"] = offset
        payload = self._call_json(
            "getUpdates", params, timeout + LONG_POLL_READ_GRACE
        )
        result = payload.get("result")
        if not isinstance(result, list):
            raise TelegramTransportError("getUpdates", None, "no result list")
        items = cast(list[Any], result)
        if not all(isinstance(item, dict) for item in items):
            raise TelegramTransportError(
                "getUpdates", None, "malformed result list"
            )
        return cast(list[dict[str, Any]], items)

    def get_file(self, file_id: str) -> str:
        payload = self._call_json("getFile", {"file_id": file_id}, _METHOD_TIMEOUT)
        result = _as_object(payload.get("result"))
        if result is None:
            raise TelegramTransportError("getFile", None, "no result object")
        file_path = result.get("file_path")
        if not isinstance(file_path, str) or not file_path:
            raise TelegramTransportError("getFile", None, "no file_path")
        return file_path

    def download_file(self, file_path: str) -> bytes:
        url = f"{self._base_url}/file/bot{self._token}/{_quote(file_path, safe='/')}"
        _status, body = self._fetch(url, "download_file", _FILE_TIMEOUT)
        return body

    def _call_json(
        self, method: str, params: Mapping[str, str | int], read_timeout: int
    ) -> dict[str, Any]:
        url = f"{self._base_url}/bot{self._token}/{method}?{_urlencode(params)}"
        status, body = self._fetch(url, method, read_timeout)
        payload = _parse_object(body)
        if payload is None:
            raise TelegramTransportError(method, status, "malformed JSON body")
        return payload

    def _fetch(self, url: str, method: str, read_timeout: int) -> tuple[int, bytes]:
        """GET ``url``; non-200 replies and network failures raise."""
        request = _Request(url, method="GET")
        try:
            with _urlopen(request, timeout=read_timeout) as response:
                status = response.getcode()
                body = response.read()
        except OSError as error:
            # urllib raises HTTPError (an OSError with int ``code`` and a
            # readable body) for every non-2xx reply; URLError, connection
            # and timeout errors carry a ``reason`` instead.
            code = getattr(error, "code", None)
            if isinstance(code, int):
                raise TelegramTransportError(
                    method, code, self._json_description(self._error_body(error))
                ) from None
            reason = getattr(error, "reason", None)
            description = str(reason) if reason is not None else None
            raise TelegramTransportError(method, None, description) from None
        assert status is not None
        if status != 200:
            raise TelegramTransportError(
                method, status, self._json_description(body)
            )
        return status, body

    def _error_body(self, error: OSError) -> bytes:
        """The error's body, when it is readable (HTTPError carries one)."""
        reader: Any = getattr(error, "read", None)
        if reader is None:
            return b""
        try:
            body = reader()
        except (OSError, ValueError):
            return b""
        return body if isinstance(body, bytes) else b""

    def _json_description(self, body: bytes) -> str | None:
        """The API's ``description`` field, when the body carries one."""
        payload = _parse_object(body)
        if payload is None:
            return None
        description = payload.get("description")
        return description if isinstance(description, str) else None


def _extract_post(update: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    """The update's channel post, if it is one, with its ``edited`` flag."""
    post = _as_object(update.get("channel_post"))
    if post is not None:
        return post, False
    post = _as_object(update.get("edited_channel_post"))
    if post is not None:
        return post, True
    return None, False


def _post_from_name(post: dict[str, Any]) -> str | None:
    """``author_signature``, else ``from.username``, else ``from.first_name``."""
    signature = post.get("author_signature")
    if isinstance(signature, str) and signature:
        return signature
    sender = _as_object(post.get("from"))
    if sender is None:
        return None
    for key in ("username", "first_name"):
        value = sender.get(key)
        if isinstance(value, str) and value:
            return value
    return None


class TelegramLiveSource:
    """Live input adapter: one poll of Bot API updates → observations.

    ``poll`` fetches the pending updates, returns the observations of
    the watched channel's posts and the next offset
    (``last update_id + 1``; ``None`` when the poll returned no
    updates). Foreign update kinds and other channels' posts are
    skipped silently, but every consumed update still advances the
    offset — it was delivered, even if nothing is derived from it.
    """

    def __init__(
        self, transport: TelegramTransport, channel_id: int, media_dir: Path
    ) -> None:
        self._transport = transport
        self._channel_id = channel_id
        self._media_dir = media_dir

    def poll(self, offset: int | None) -> tuple[list[SourceObservation], int | None]:
        updates = self._transport.get_updates(offset, LONG_POLL_TIMEOUT)
        observations: list[SourceObservation] = []
        next_offset: int | None = None
        downloads: dict[str, str] = {}
        for update in updates:
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                next_offset = update_id + 1
            post, edited = _extract_post(update)
            if post is None:
                continue
            chat = _as_object(post.get("chat"))
            if chat is None or chat.get("id") != self._channel_id:
                continue
            observations.append(self._to_observation(post, edited, downloads))
        return observations, next_offset

    def _to_observation(
        self, post: dict[str, Any], edited: bool, downloads: dict[str, str]
    ) -> SourceObservation:
        message_id = post["message_id"]
        reply_to = _as_object(post.get("reply_to_message"))
        return SourceObservation(
            message_id=message_id,
            time=datetime.fromtimestamp(post["date"], tz=timezone.utc),
            from_name=_post_from_name(post),
            text=normalize_text(post.get("text") or post.get("caption") or ""),
            photo_paths=self._photo_paths(post, message_id, downloads),
            thumb_paths=(),
            edited=edited,
            reply_to_message_id=(
                reply_to["message_id"] if reply_to is not None else None
            ),
            source_page=SOURCE_PAGE,
        )

    def _photo_paths(
        self, post: dict[str, Any], message_id: int, downloads: dict[str, str]
    ) -> tuple[str, ...]:
        sizes = post.get("photo")
        if not isinstance(sizes, list) or not sizes:
            return ()
        largest = _as_object(cast(list[Any], sizes)[-1])
        if largest is None:
            return ()
        file_id = largest.get("file_id")
        if not isinstance(file_id, str) or not file_id:
            return ()
        path = downloads.get(file_id)
        if path is None:
            path = self._save_photo(file_id, message_id)
            downloads[file_id] = path
        return (path,)

    def _save_photo(self, file_id: str, message_id: int) -> str:
        """Download the photo, save it under ``media_dir``, return its path."""
        file_path = self._transport.get_file(file_id)
        data = self._transport.download_file(file_path)
        self._media_dir.mkdir(parents=True, exist_ok=True)
        target = self._media_dir / f"{self._channel_id}_{message_id}_0.jpg"
        target.write_bytes(data)
        return str(target.resolve())
