"""Saved Telegram Desktop HTML export → source observations (contract §1, OBS-1…OBS-7).

Standard library only (``html.parser``). Every ``messages*.html`` page of the export directory is read
in page order (``messages.html`` is page 1) and each page in document order — the order Telegram wrote
the messages, which is chronological. The reader neither re-sorts nor looks ahead: the engine orders by
observed time itself (OBS-4).

Per channel message (``div.message.default``) the reader supplies: the id; the send time parsed from
the date title (``DD.MM.YYYY HH:MM:SS UTC+06:00`` → aware UTC, OBS-5); the replied-to id, including
cross-page links such as ``messages8.html#go_to_message8898`` (OBS-7); photo references — the
full-size ``photos/...jpg`` hrefs of ``a.photo_wrap``, never the ``_thumb`` files or the UI images under
``images/`` (OBS-6); the text with its line breaks and hashtags reduced to plain ``#tag``; the
``joined`` flag; forwarded, voice and edited markers when present; and the media kind of a file, a video
or a poll (OBS-6). Service blocks — date separators, pin notices — never become observations (OBS-6).

What the export cannot show is left explicit rather than invented. It shows one revision of a message,
so an edit is carried as ``edited`` with the edit time unset and the marker ``edit_time_unknown``
(OBS-2); it carries no deletes (OBS-3). A photo whose file the export does not hold is referenced as
the source shows it and marked ``photo_file_missing``. The official exporter (Telegram Desktop,
``export_output_html.cpp``) writes no edit marker at all; the reader recognises one where a source does
show it — an ``edited`` element, or the word in the date block.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from analyst.domain.channel import (
    EDIT_TIME_UNKNOWN,
    PHOTO_FILE_MISSING,
    MediaKind,
    MediaReference,
    SourceObservation,
)


class ExportFormatError(ValueError):
    """The directory is not a saved Telegram HTML export, or a page cannot be read as one."""


_DATE_TITLE = re.compile(
    r"^(?P<day>\d{2})\.(?P<month>\d{2})\.(?P<year>\d{4})"
    r" (?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})"
    r" UTC(?P<sign>[+-])(?P<offset_hours>\d{2}):(?P<offset_minutes>\d{2})(?P<rest>.*)$"
)
_PAGE_NAME = re.compile(r"^messages(\d*)\.html$")
_MESSAGE_ID = re.compile(r"^message(\d+)$")
_REPLY_TARGET = re.compile(r"go_to_message(\d+)")
_THUMB_FILE = re.compile(r"_thumb\.[^/]+$")
_TRAILING_INDENT = re.compile(r"\n *$")
_VOID_ELEMENTS = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
)

# The exporter's generic media blocks: ``media_<kind>`` beside the ``media`` class (``media_poll`` stands alone).
_MEDIA_KINDS: dict[str, MediaKind] = {
    "photo": "photo",
    "voice_message": "voice",
    "file": "file",
    "video": "video",
    "poll": "poll",
    "audio_file": "audio",
    "call": "call",
    "contact": "contact",
    "game": "game",
    "invoice": "invoice",
    "giveaway": "giveaway",
    "location": "location",
    "venue": "venue",
    "live_location": "live_location",
}


def parse_date_title(title: str) -> datetime:
    """``05.01.2026 20:21:32 UTC+06:00`` → ``2026-01-05T14:21:32Z`` (OBS-5: shown in the export zone, carried in UTC)."""
    match = _DATE_TITLE.match(title.strip())
    if match is None:
        raise ExportFormatError(f"date title {title!r} is not DD.MM.YYYY HH:MM:SS UTC±HH:MM")
    offset = timedelta(hours=int(match["offset_hours"]), minutes=int(match["offset_minutes"]))
    if match["sign"] == "-":
        offset = -offset
    try:
        shown = datetime(
            int(match["year"]),
            int(match["month"]),
            int(match["day"]),
            int(match["hour"]),
            int(match["minute"]),
            int(match["second"]),
            tzinfo=timezone(offset),
        )
    except ValueError as error:
        raise ExportFormatError(f"date title {title!r} is not a valid time: {error}") from error
    return shown.astimezone(timezone.utc)


def is_photo_reference(href: str) -> bool:
    """A photo reference is a full-size media href: not a ``_thumb`` file and not a UI image under ``images/``."""
    return bool(href) and not href.startswith("images/") and _THUMB_FILE.search(href) is None


def _page_number(name: str) -> int:
    """``messages.html`` is page 1; ``messages9.html`` is page 9."""
    page = _PAGE_NAME.match(name)
    assert page is not None
    digits = page.group(1)
    return int(digits) if digits else 1


def _media_kind(classes: frozenset[str]) -> MediaKind | None:
    """The kind of a generic media block or a poll, or ``None`` for any other element."""
    if "media" not in classes and "media_poll" not in classes:
        return None
    for name in classes:
        if name.startswith("media_") and name not in {"media_wrap", "media_poll"}:
            return _MEDIA_KINDS.get(name.removeprefix("media_"), "other")
    return "poll"


@dataclass
class _RawMessage:
    """One channel message block as the parser collects it."""

    id: int
    joined: bool
    date_title: str | None = None
    reply_to: int | None = None
    media: list[tuple[MediaKind, str | None]] = field(default_factory=list[tuple[MediaKind, str | None]])
    texts: list[str] = field(default_factory=list[str])
    forwarded: bool = False
    edited: bool = False

    @property
    def text(self) -> str:
        return "\n\n".join(self.texts)


class _PageParser(HTMLParser):
    """Turns one ``messages*.html`` page into raw channel message blocks; service blocks are skipped."""

    def __init__(self, *, page: str) -> None:
        super().__init__(convert_charrefs=True)
        self._page = page
        self._stack: list[tuple[str, frozenset[str]]] = []
        self._message: _RawMessage | None = None
        self._message_depth = 0
        self._date_depth: int | None = None
        self._reply_depth: int | None = None
        self._edited_depth: int | None = None
        self._text_depth: int | None = None
        self._text_parts: list[str] = []
        self._text_at_start = False
        self.messages: list[_RawMessage] = []
        self.message_blocks = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = _classes(attrs)
        if tag in _VOID_ELEMENTS:
            self._start(tag, attrs, classes, len(self._stack) + 1)
            return
        self._stack.append((tag, classes))
        self._start(tag, attrs, classes, len(self._stack))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, _classes(attrs), len(self._stack) + 1)

    def handle_endtag(self, tag: str) -> None:
        depth_before = len(self._stack)
        for index in range(depth_before - 1, -1, -1):
            if self._stack[index][0] == tag:
                del self._stack[index:]
                break
        depth = len(self._stack)
        if depth == depth_before:
            return  # a stray end tag closes nothing
        if self._text_depth is not None and depth < self._text_depth:
            self._finish_text()
        if self._date_depth is not None and depth < self._date_depth:
            self._date_depth = None
        if self._reply_depth is not None and depth < self._reply_depth:
            self._reply_depth = None
        if self._edited_depth is not None and depth < self._edited_depth:
            self._edited_depth = None
        if self._message is not None and depth < self._message_depth:
            self._finish_message()

    def handle_data(self, data: str) -> None:
        message = self._message
        if message is None:
            return
        if self._text_depth is not None:
            if self._edited_depth is not None:
                return  # an edit label is a marker, not message text
            if self._text_at_start:
                self._text_at_start = False
                if data.startswith("\n"):
                    data = data[1:]  # the exporter's newline after <div class="text">
            if data:
                self._text_parts.append(data)
        elif self._date_depth is not None and "edited" in data.lower():
            message.edited = True

    def _start(self, tag: str, attrs: list[tuple[str, str | None]], classes: frozenset[str], depth: int) -> None:
        if tag == "div" and "message" in classes:
            self.message_blocks += 1
            if self._message is not None:
                self._finish_message()  # an unclosed block: keep what was collected
            if "service" in classes:
                return  # a date separator or a pin notice is a service block, not an observation (OBS-6)
            self._message = _RawMessage(id=_message_id(attrs, page=self._page), joined="joined" in classes)
            self._message_depth = depth
            return
        message = self._message
        if message is None:
            return  # page chrome
        if self._text_depth is not None and self._edited_depth is not None:
            return
        if tag == "br" and self._text_depth is not None:
            self._text_parts.append("\n")
            return
        if tag == "div":
            if "date" in classes and "details" in classes and message.date_title is None:
                # The send time is the first date block of the message; a forwarded header's date is a span.
                message.date_title = _attribute(attrs, "title")
                self._date_depth = depth
                if "edited" in (message.date_title or "").lower():
                    message.edited = True
                return
            if "reply_to" in classes:
                self._reply_depth = depth
                return
            if "forwarded" in classes:
                message.forwarded = True
                return
            if "text" in classes and self._text_depth is None:
                self._text_depth = depth
                self._text_parts = []
                self._text_at_start = True
                return
        if "edited" in classes:
            message.edited = True
            self._edited_depth = depth
            return
        if tag == "a":
            href = _attribute(attrs, "href") or ""
            if "photo_wrap" in classes:
                if is_photo_reference(href):
                    message.media.append(("photo", href))
                return
            if self._reply_depth is not None and message.reply_to is None:
                target = _REPLY_TARGET.search(href) or _REPLY_TARGET.search(_attribute(attrs, "onclick") or "")
                if target is not None:
                    message.reply_to = int(target.group(1))
                return
        kind = _media_kind(classes)
        if kind is not None:
            message.media.append((kind, _attribute(attrs, "href") if tag == "a" else None))

    def _finish_text(self) -> None:
        message = self._message
        if message is not None:
            # The exporter closes a text block with a newline and its indent, and an edit label it may
            # show after the text leaves a space; neither is text. A line break before them stays.
            text = _TRAILING_INDENT.sub("", "".join(self._text_parts)).rstrip(" ")
            if text.strip():
                message.texts.append(text)
        self._text_depth = None
        self._text_parts = []

    def _finish_message(self) -> None:
        message = self._message
        self._message = None
        self._message_depth = 0
        self._date_depth = None
        self._reply_depth = None
        self._edited_depth = None
        if self._text_depth is not None:
            self._finish_text()
        if message is not None:
            self.messages.append(message)


def _classes(attrs: list[tuple[str, str | None]]) -> frozenset[str]:
    return frozenset((_attribute(attrs, "class") or "").split())


def _attribute(attrs: list[tuple[str, str | None]], name: str) -> str | None:
    for key, value in attrs:
        if key == name:
            return value
    return None


def _message_id(attrs: list[tuple[str, str | None]], *, page: str) -> int:
    identifier = _attribute(attrs, "id") or ""
    match = _MESSAGE_ID.match(identifier)
    if match is None:
        raise ExportFormatError(f"a channel message on {page} has no numeric id (id={identifier!r})")
    return int(match.group(1))


class ExportReader:
    """The saved-export input adapter: supplies the observations of an export directory in original order.

    Implements ``SourceObservationProtocol``; the composition root selects it. Invalid or missing input
    raises ``ExportFormatError`` when the observations are read, never a partial stream.
    """

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def observations(self) -> Iterator[SourceObservation]:
        # Every page is read and checked before the first observation is yielded, so a broken page
        # never leaves the consumer with half a stream.
        parsed: list[SourceObservation] = []
        for page in self.pages():
            try:
                html = page.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                raise ExportFormatError(f"cannot read {page}: {error}") from error
            parser = _PageParser(page=page.name)
            parser.feed(html)
            parser.close()
            if parser.message_blocks == 0:
                raise ExportFormatError(f"{page} holds no Telegram message block — not an export page")
            parsed.extend(self._observation(raw, page=page.name) for raw in parser.messages)
        return iter(parsed)

    def pages(self) -> list[Path]:
        """The export's ``messages*.html`` pages in page order; an export without any is an error."""
        if not self._root.is_dir():
            raise ExportFormatError(f"{self._root} is not a directory")
        pages = [path for path in self._root.glob("messages*.html") if _PAGE_NAME.match(path.name)]
        if not pages:
            raise ExportFormatError(f"{self._root} holds no messages*.html page — not a saved Telegram export")
        return sorted(pages, key=lambda path: _page_number(path.name))

    def _observation(self, raw: _RawMessage, *, page: str) -> SourceObservation:
        if raw.date_title is None:
            raise ExportFormatError(f"message {raw.id} on {page} has no date block")
        markers: list[str] = []
        if raw.edited:
            markers.append(EDIT_TIME_UNKNOWN)
        for kind, path in raw.media:
            if kind == "photo" and (path is None or not self._holds(path)):
                markers.append(PHOTO_FILE_MISSING)
        sent_at = parse_date_title(raw.date_title)
        return SourceObservation(
            source="export",
            id=raw.id,
            kind="message",
            sent_at=sent_at,
            observed_at=sent_at,
            reply_to=raw.reply_to,
            text=raw.text,
            media=tuple(MediaReference(kind=kind, path=path) for kind, path in raw.media),
            forwarded=raw.forwarded,
            edited=raw.edited,
            joined=raw.joined,
            markers=tuple(dict.fromkeys(markers)),
        )

    def _holds(self, path: str) -> bool:
        return (self._root / unquote(path)).is_file()
