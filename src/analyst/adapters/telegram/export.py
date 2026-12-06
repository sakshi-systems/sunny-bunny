"""Saved Telegram HTML export read into source observations.

Telegram Desktop writes a chat as ``messages.html``, ``messages2.html`` and so on. Each page
holds one ``div.message`` per message or service row: the message id in the ``id`` attribute,
the original time in the ``title`` of the ``date`` row, the reply link in ``reply_to``, the
photo link in ``photo_wrap`` and the text in a ``text`` block under the message body. The
reader walks the pages with the standard library's ``html.parser`` and yields one observation
per message in the export's own order, keeping every time in its original zone.

Telegram Desktop's HTML export marks neither edits nor deletions, so an observation read from
it always has ``edited`` and ``deleted`` false; the model keeps the markers for live receipt.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from analyst.domain.channel.observations import Media, SourceObservation
from analyst.ports.source import SourceReadError


class ExportReadError(SourceReadError):
    """The export directory or one of its pages could not be read."""


_PAGE_NAME = re.compile(r"messages(\d*)\.html")
_MESSAGE_ID = re.compile(r"message(-?\d+)")
_GOTO_CALL = re.compile(r"\bGoToMessage\((\d+)\)")
_GO_TO_FRAGMENT = re.compile(r"\bgo_to_message(\d+)")
_DATE_TITLES = ("%d.%m.%Y %H:%M:%S UTC%z", "%d.%m.%Y %H:%M:%S UTC")


class ExportObservationSource:
    """Reads a saved Telegram export directory into observations, page by page."""

    def __init__(self, export_dir: Path) -> None:
        self._export_dir = export_dir

    @property
    def export_dir(self) -> Path:
        return self._export_dir

    def observe(self) -> Iterator[SourceObservation]:
        """Yields every message of the export in its original order.

        The directory is checked when the call is made, so a missing or empty export raises
        :class:`ExportReadError` here rather than at the first iteration.
        """
        pages = _pages(self._export_dir)
        return self._observe_pages(pages)

    def _observe_pages(self, pages: list[Path]) -> Iterator[SourceObservation]:
        for page in pages:
            yield from _read_page(page)


def _reason(exc: OSError | UnicodeDecodeError) -> str:
    if isinstance(exc, OSError):
        return exc.strerror or str(exc)
    return str(exc)


def _pages(export_dir: Path) -> list[Path]:
    """The export's pages in Telegram's page order: ``messages.html``, ``messages2.html``, ..."""
    try:
        entries = sorted(export_dir.iterdir(), key=lambda entry: entry.name)
        files = [entry for entry in entries if entry.is_file()]
    except OSError as exc:
        raise ExportReadError(f"cannot read export directory {export_dir}: {_reason(exc)}") from exc
    pages: list[tuple[tuple[int, str], Path]] = []
    for entry in files:
        match = _PAGE_NAME.fullmatch(entry.name)
        if match is not None:
            pages.append(((int(match.group(1) or 1), entry.name), entry))
    if not pages:
        raise ExportReadError(f"no Telegram export pages (messages.html, messages2.html, ...) in {export_dir}")
    return [entry for _, entry in sorted(pages)]


def _read_page(page: Path) -> Iterator[SourceObservation]:
    try:
        markup = page.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ExportReadError(f"cannot read export page {page}: {_reason(exc)}") from exc
    parser = _PageParser(page)
    parser.feed(markup)
    parser.close()
    parser.finish()
    return iter(parser.observations)


def _message_id(element_id: str | None) -> int | None:
    match = _MESSAGE_ID.fullmatch(element_id or "")
    if match is None:
        return None
    value = int(match.group(1))
    return value if value > 0 else None


def _reply_target(attributes: dict[str, str | None]) -> int | None:
    """The id behind the reply link.

    Telegram Desktop links a reply on the same page as ``#go_to_messageN`` with a
    ``GoToMessage(N)`` handler, and a reply to an earlier page as ``messages8.html#go_to_messageN``.
    """
    call = _GOTO_CALL.search(attributes.get("onclick") or "")
    if call is not None:
        return int(call.group(1))
    fragment = _GO_TO_FRAGMENT.search(attributes.get("href") or "")
    if fragment is not None:
        return int(fragment.group(1))
    return None


def _parse_time(title: str) -> datetime:
    """``DD.MM.YYYY HH:MM:SS UTC+06:00`` as an offset-aware datetime in its original zone."""
    try:
        return datetime.strptime(title, _DATE_TITLES[0])
    except ValueError:
        return datetime.strptime(title, _DATE_TITLES[1]).replace(tzinfo=timezone.utc)


def _plain_text(raw: str | None) -> str | None:
    """The text block without the page's framing whitespace; an empty block means no text."""
    if raw is None:
        return None
    return raw.strip() or None


def _classes(attributes: dict[str, str | None]) -> frozenset[str]:
    return frozenset((attributes.get("class") or "").split())


@dataclass(slots=True)
class _Block:
    """What one ``div.message`` on a page carries before it becomes an observation."""

    classes: frozenset[str]
    element_id: str | None
    date_title: str | None = None
    reply_to: int | None = None
    photo: str | None = None
    voice: bool = False
    text: str | None = None


class _PageParser(HTMLParser):
    """Collects the message blocks of one export page in document order."""

    def __init__(self, page: Path) -> None:
        super().__init__(convert_charrefs=True)
        self._page = page
        self._depth = 0
        self._block: _Block | None = None
        self._block_depth = 0
        self._text_depth: int | None = None
        self._text_parts: list[str] = []
        self._reply_depth: int | None = None
        self.observations: list[SourceObservation] = []

    def finish(self) -> None:
        if self._block is not None:
            raise ExportReadError(f"{self._page.name}: page ends inside message block {self._block.element_id!r}")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = _classes(attributes)
        if tag == "div":
            self._depth += 1
        if self._block is None:
            if tag == "div" and "message" in classes:
                self._block = _Block(classes=classes, element_id=attributes.get("id"))
                self._block_depth = self._depth
            return
        block = self._block
        in_body = self._depth == self._block_depth + 2
        if tag == "div":
            if in_body and "date" in classes:
                block.date_title = attributes.get("title")
            elif in_body and "text" in classes and self._text_depth is None:
                self._text_depth = self._depth
                self._text_parts = []
            elif "reply_to" in classes:
                self._reply_depth = self._depth
            elif "media_voice_message" in classes:
                block.voice = True
        elif tag == "a":
            if "photo_wrap" in classes:
                if block.photo is None:
                    block.photo = attributes.get("href")
            elif self._reply_depth is not None and block.reply_to is None:
                block.reply_to = _reply_target(attributes)
        elif tag == "br" and self._text_depth is not None:
            self._text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag != "div":
            return
        block = self._block
        if block is not None:
            if self._text_depth == self._depth:
                block.text = "".join(self._text_parts)
                self._text_depth = None
            if self._reply_depth == self._depth:
                self._reply_depth = None
            if self._depth == self._block_depth:
                self._block = None
                self._text_depth = None
                self._reply_depth = None
                self._finish(block)
        self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._text_depth is not None:
            self._text_parts.append(data)

    def _finish(self, block: _Block) -> None:
        if "service" in block.classes:
            return
        where = f"{self._page.name} message {block.element_id or '(no id)'}"
        message_id = _message_id(block.element_id)
        if message_id is None:
            raise ExportReadError(f"{where}: message block has no usable id")
        if block.date_title is None:
            raise ExportReadError(f"{where}: message block has no date title")
        try:
            time = _parse_time(block.date_title)
        except ValueError as exc:
            raise ExportReadError(f"{where}: unreadable date title {block.date_title!r}") from exc
        media: Media = "voice" if block.voice else "photo" if block.photo is not None else "none"
        self.observations.append(
            SourceObservation(
                source="export",
                message_id=message_id,
                time=time,
                text=_plain_text(block.text),
                photo=block.photo,
                reply_to=block.reply_to,
                joined="joined" in block.classes,
                media=media,
            )
        )
