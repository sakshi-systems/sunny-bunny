"""Reader for the Telegram desktop HTML chat export.

The export is a directory of ``messages*.html`` pages. Each page carries
message blocks shaped like::

    <div class="message default clearfix" id="message8700">
      <div class="body">
        <div class="pull_right date details"
             title="05.01.2026 20:21:32 UTC+06:00">20:21</div>
        <div class="from_name">Traders team by Mozart</div>
        <div class="reply_to details">In reply to
          <a href="#go_to_message8700">this message</a></div>
        <div class="media_wrap clearfix">
          <a class="photo_wrap pull_left" href="photos/photo_1.jpg">
            <img class="photo" src="photos/photo_1_thumb.jpg"/>
          </a>
        </div>
        <div class="text">message text</div>
      </div>
    </div>

Joined blocks (``message default clearfix joined``) carry no date and no
``from_name`` div, so their ``time`` and ``from_name`` are ``None``.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

from analyst.domain.channel.observation import SourceObservation

_MESSAGE_ID_RE = re.compile(r"^message(\d+)$")
_REPLY_HREF_RE = re.compile(r"^#go_to_message(\d+)$")
_DATE_TITLE_RE = re.compile(
    r"^(\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}:\d{2}) UTC([+-]\d{2}:\d{2})$"
)
_DATE_TIME_FORMAT = "%d.%m.%Y %H:%M:%S %z"
_HORIZONTAL_WHITESPACE_RE = re.compile(r"[^\S\n]+")
_REQUIRED_BLOCK_CLASSES = frozenset({"message", "default", "clearfix"})
_EDITED_MARKER = "edited"


def normalize_text(raw: str) -> str | None:
    """Collapse horizontal whitespace to single spaces; empty becomes ``None``.

    Shared text semantics of the input adapters: the HTML export reader
    (where ``<br>`` has already become a newline) and the Bot API live
    source (where newlines arrive as real newlines in the API text)
    reduce the same message to the same plain-text form. Newlines are
    preserved; only horizontal whitespace runs are collapsed.
    """
    collapsed = _HORIZONTAL_WHITESPACE_RE.sub(" ", raw).strip()
    return collapsed or None


def _attr_value(attrs: list[tuple[str, str | None]], name: str) -> str | None:
    for attr_name, value in attrs:
        if attr_name == name:
            return value
    return None


def _class_tokens(attrs: list[tuple[str, str | None]]) -> list[str]:
    class_attr = _attr_value(attrs, "class")
    if class_attr is None:
        return []
    return class_attr.split()


def _is_message_block(tokens: list[str]) -> bool:
    return _REQUIRED_BLOCK_CLASSES <= set(tokens)


def _has_edited_marker(tokens: list[str]) -> bool:
    return any(_EDITED_MARKER in token for token in tokens)


def _parse_date_title(title: str) -> datetime:
    """Parse a ``DD.MM.YYYY HH:MM:SS UTC+HH:MM`` date title as-is."""
    match = _DATE_TITLE_RE.match(title)
    if match is None:
        raise ValueError(f"malformed date title: {title!r}")
    stamp, offset = match.groups()
    try:
        return datetime.strptime(f"{stamp} {offset}", _DATE_TIME_FORMAT)
    except ValueError as error:
        raise ValueError(f"malformed date title: {title!r}") from error


class _ExportPageParser(HTMLParser):
    """Extracts observations from a single export page."""

    def __init__(self, source_page: str) -> None:
        super().__init__(convert_charrefs=True)
        self.source_page = source_page
        self.observations: list[SourceObservation] = []
        self._in_block = False
        self._div_depth = 0
        self._message_id = 0
        self._joined = False
        self._edited = False
        self._time: datetime | None = None
        self._from_name: str | None = None
        self._text: str | None = None
        self._text_parts: list[str] | None = None
        self._text_depth = 0
        self._from_name_parts: list[str] | None = None
        self._from_name_depth = 0
        self._in_reply_to = False
        self._reply_to_depth = 0
        self._reply_to_message_id: int | None = None
        self._photo_paths: list[str] = []
        self._thumb_paths: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        tokens = _class_tokens(attrs)
        if not self._in_block:
            if tag == "div" and _is_message_block(tokens):
                self._open_block(attrs, tokens)
            return
        if not self._edited and _has_edited_marker(tokens):
            self._edited = True
        if tag == "div":
            self._div_depth += 1
            self._open_inner_div(attrs, tokens)
        else:
            self._open_inner_tag(tag, attrs, tokens)

    def handle_endtag(self, tag: str) -> None:
        if not self._in_block or tag != "div":
            return
        if self._text_parts is not None and self._div_depth == self._text_depth:
            self._close_text()
        if (
            self._from_name_parts is not None
            and self._div_depth == self._from_name_depth
        ):
            self._close_from_name()
        if self._in_reply_to and self._div_depth == self._reply_to_depth:
            self._in_reply_to = False
        self._div_depth -= 1
        if self._div_depth == 0:
            self._close_block()

    def handle_data(self, data: str) -> None:
        if self._text_parts is not None:
            self._text_parts.append(data)
        elif self._from_name_parts is not None:
            self._from_name_parts.append(data)

    def _open_block(
        self, attrs: list[tuple[str, str | None]], tokens: list[str]
    ) -> None:
        identifier = _attr_value(attrs, "id")
        if identifier is None:
            raise ValueError("message block without id attribute")
        match = _MESSAGE_ID_RE.match(identifier)
        if match is None:
            raise ValueError(f"malformed message block id: {identifier!r}")
        self._in_block = True
        self._div_depth = 1
        self._message_id = int(match.group(1))
        self._joined = "joined" in tokens
        self._edited = _has_edited_marker(tokens)
        self._time = None
        self._from_name = None
        self._text = None
        self._text_parts = None
        self._from_name_parts = None
        self._in_reply_to = False
        self._reply_to_message_id = None
        self._photo_paths = []
        self._thumb_paths = []

    def _open_inner_div(
        self, attrs: list[tuple[str, str | None]], tokens: list[str]
    ) -> None:
        if "text" in tokens and self._text_parts is None:
            self._text_parts = []
            self._text_depth = self._div_depth
        elif "from_name" in tokens and not self._joined:
            self._from_name_parts = []
            self._from_name_depth = self._div_depth
        elif "reply_to" in tokens:
            self._in_reply_to = True
            self._reply_to_depth = self._div_depth
        if "date" in tokens and "pull_right" in tokens and not self._joined:
            title = _attr_value(attrs, "title")
            if title is not None:
                self._time = _parse_date_title(title)

    def _open_inner_tag(
        self, tag: str, attrs: list[tuple[str, str | None]], tokens: list[str]
    ) -> None:
        if tag == "br":
            if self._text_parts is not None:
                self._text_parts.append("\n")
            return
        if tag == "img" and "photo" in tokens:
            src = _attr_value(attrs, "src")
            if src is not None:
                self._thumb_paths.append(src)
            return
        if tag != "a":
            return
        if "photo_wrap" in tokens:
            href = _attr_value(attrs, "href")
            if href is not None:
                self._photo_paths.append(href)
            return
        if self._in_reply_to:
            href = _attr_value(attrs, "href")
            if href is not None:
                match = _REPLY_HREF_RE.match(href)
                if match is not None:
                    self._reply_to_message_id = int(match.group(1))

    def _close_text(self) -> None:
        assert self._text_parts is not None
        self._text = normalize_text("".join(self._text_parts))
        self._text_parts = None

    def _close_from_name(self) -> None:
        assert self._from_name_parts is not None
        self._from_name = normalize_text("".join(self._from_name_parts))
        self._from_name_parts = None

    def _close_block(self) -> None:
        self.observations.append(
            SourceObservation(
                message_id=self._message_id,
                time=self._time,
                from_name=self._from_name,
                text=self._text,
                photo_paths=tuple(self._photo_paths),
                thumb_paths=tuple(self._thumb_paths),
                edited=self._edited,
                reply_to_message_id=self._reply_to_message_id,
                source_page=self.source_page,
            )
        )
        self._in_block = False
        self._div_depth = 0


def _page_sort_key(path: Path) -> tuple[int, str]:
    """Sort ``messages*.html`` pages by their number, ``messages.html`` = 0.

    A plain lexicographic sort would put ``messages10.html`` before
    ``messages2.html``; exports with ten or more pages would read out of
    order. Unknown names keep a stable lexicographic tail.
    """
    match = re.match(r"^messages(\d*)\.html$", path.name)
    number = int(match.group(1)) if match and match.group(1) else 0
    return (number, path.name)


def read_export(export_dir: Path) -> Iterator[SourceObservation]:
    """Yield observations from all export pages, in page order.

    Pages are the ``messages*.html`` files inside ``export_dir`` sorted
    by page number (``messages.html``, ``messages2.html``, ...,
    ``messages10.html``). Within a page, observations keep the order they
    appear in.
    """
    for page in sorted(export_dir.glob("messages*.html"), key=_page_sort_key):
        parser = _ExportPageParser(page.name)
        parser.feed(page.read_text(encoding="utf-8"))
        parser.close()
        yield from parser.observations
