import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    Photo,
    Poll,
)

_PAGE_NAME = re.compile(r"messages(\d*)\.html")
_MESSAGE_ID = re.compile(r"message(\d+)")
_SERVICE_DATE_ID = re.compile(r"message-\d+")
_TIME_TITLE = re.compile(
    r"(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2}):(\d{2}) UTC([+-])(\d{2}):(\d{2})"
)
_REPLY_HREF = re.compile(r"(?:messages\d*\.html)?#go_to_message(\d+)")
_GO_TO_MESSAGE = re.compile(r"return GoToMessage\(\d+\)")
_TRAILING_FRAME = re.compile(r"\n[ \t]*\Z")

_ABSENT_DESCRIPTION = "Not included, change data exporting settings to download."
_ABSENT_KINDS: dict[str, Literal["voice message", "video", "file"]] = {
    "media_voice_message": "voice message",
    "media_video": "video",
    "media_file": "file",
}

VOID = frozenset({"br", "img", "meta", "link", "input", "hr"})


class UnrecognizedExportInputError(ValueError):
    """The export holds input of a kind the reader does not know."""


@dataclass(slots=True)
class _Node:
    tag: str
    attrs: dict[str, str]
    classes: frozenset[str]
    children: list["_Node | str"] = field(default_factory=lambda: [])

    def has(self, *classes: str) -> bool:
        return all(name in self.classes for name in classes)

    def elements(self) -> Iterator["_Node"]:
        for child in self.children:
            if isinstance(child, _Node):
                yield child

    def descendants(self) -> Iterator["_Node"]:
        for child in self.elements():
            yield child
            yield from child.descendants()

    def find(self, tag: str, *classes: str) -> "_Node | None":
        for node in self.descendants():
            if node.tag == tag and node.has(*classes):
                return node
        return None

    def text(self, skip: Callable[["_Node"], bool] | None = None) -> str:
        parts: list[str] = []
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == "br":
                parts.append("\n")
            elif skip is None or not skip(child):
                parts.append(child.text(skip))
        return "".join(parts)


class _TreeRecorder(HTMLParser):
    """Records the page as a tree of elements and decoded text pieces."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#document", {}, frozenset())
        self._stack: list[_Node] = [self.root]

    def _node(self, tag: str, attrs: list[tuple[str, str | None]]) -> _Node:
        values = {name: value or "" for name, value in attrs}
        return _Node(tag, values, frozenset(values.get("class", "").split()))

    def _void(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._stack[-1].children.append(self._node(tag, attrs))

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag in VOID:
            self._void(tag, attrs)
            return
        node = self._node(tag, attrs)
        self._stack[-1].children.append(node)
        self._stack.append(node)

    def handle_startendtag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag in VOID:
            self._void(tag, attrs)
            return
        super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        if len(self._stack) > 1 and self._stack[-1].tag == tag:
            self._stack.pop()

    def handle_data(self, data: str) -> None:
        self._stack[-1].children.append(data)


def _parse(text: str) -> _Node:
    recorder = _TreeRecorder()
    recorder.feed(text)
    recorder.close()
    return recorder.root


class _Failure(Exception):
    """A block-level failure, completed with its page and block id by the caller."""


def _frame_removed(text: str) -> str | None:
    if text.startswith("\n"):
        text = text[1:]
    text = _TRAILING_FRAME.sub("", text)
    return text or None


def _parse_time(title: str | None) -> datetime:
    if title is None:
        raise _Failure("the message block has no time")
    match = _TIME_TITLE.fullmatch(title)
    if match is None:
        raise _Failure(f"unrecognized time {title!r}")
    day, month, year, hour, minute, second = (int(g) for g in match.groups()[:6])
    sign = -1 if match.group(7) == "-" else 1
    offset_hours, offset_minutes = int(match.group(8)), int(match.group(9))
    try:
        zone = timezone(
            sign * timedelta(hours=offset_hours, minutes=offset_minutes)
        )
        return datetime(year, month, day, hour, minute, second, tzinfo=zone)
    except ValueError as error:
        raise _Failure(f"unrecognized time {title!r}: {error}") from error


def _parse_reply(reply: _Node) -> int:
    link = reply.find("a")
    if link is None:
        raise _Failure("the reply holds no link")
    href = link.attrs.get("href", "")
    match = _REPLY_HREF.fullmatch(href)
    if match is None:
        raise _Failure(f"unrecognized reply link {href!r}")
    return int(match.group(1))


def _parse_absent(media: _Node, kind: str) -> AbsentMedia:
    description = media.find("div", "description")
    if description is None:
        raise _Failure(f"{kind} has no description")
    if (
        any(True for _ in description.elements())
        or description.text().strip() != _ABSENT_DESCRIPTION
    ):
        raise _Failure(f"{kind} payload is included or its description is unknown")
    return AbsentMedia(_ABSENT_KINDS[kind])


def _parse_poll(poll: _Node) -> Poll:
    question = next(
        (
            node.text().strip()
            for node in poll.elements()
            if node.tag == "div" and node.has("question")
        ),
        "",
    )
    answers = tuple(
        node.text(lambda child: child.tag == "span" and child.has("details"))
        .strip()
        .removeprefix("- ")
        .strip()
        for node in poll.elements()
        if node.tag == "div" and node.has("answer")
    )
    return Poll(question, answers)


def _parse_media(wrap: _Node) -> Photo | AbsentMedia | Poll:
    children = list(wrap.elements())
    if len(children) != 1:
        raise _Failure(f"media_wrap holds {len(children)} elements, expected one")
    child = children[0]
    if child.tag == "a" and child.has("photo_wrap") and "href" in child.attrs:
        return Photo(child.attrs["href"])
    if child.tag == "div" and child.has("media"):
        for name in _ABSENT_KINDS:
            if child.has(name):
                return _parse_absent(child, name)
    if child.tag == "div" and child.has("media_poll"):
        return _parse_poll(child)
    raise _Failure(f"unrecognized media <{child.tag} class={sorted(child.classes)}>")


def _parse_message(block: _Node, source: str) -> MessageObservation:
    match = _MESSAGE_ID.fullmatch(block.attrs.get("id", ""))
    if match is None:
        raise _Failure("the message id is not message<digits>")
    message_id = int(match.group(1))
    body = next(
        (node for node in block.elements() if node.tag == "div" and node.has("body")),
        None,
    )
    date: _Node | None = None
    reply: _Node | None = None
    media_wrap: _Node | None = None
    text_node: _Node | None = None
    if body is not None:
        for child in body.elements():
            if child.has("pull_right", "date", "details"):
                date = date or child
            elif child.has("from_name"):
                pass
            elif child.has("reply_to", "details"):
                reply = reply or child
            elif child.has("media_wrap"):
                media_wrap = media_wrap or child
            elif child.has("text"):
                text_node = text_node or child
            else:
                raise _Failure(
                    f"unknown child <{child.tag} class={sorted(child.classes)}> of the body"
                )
    time = _parse_time(date.attrs.get("title") if date is not None else None)
    media = _parse_media(media_wrap) if media_wrap is not None else None
    text = _frame_removed(text_node.text()) if text_node is not None else None
    reply_to = _parse_reply(reply) if reply is not None else None
    return MessageObservation(
        source=source,
        message_id=message_id,
        time=time,
        content=Content(text=text, media=media),
        reply_to=reply_to,
    )


def _check_service(block: _Node) -> None:
    body = next(
        (
            node
            for node in block.elements()
            if node.tag == "div" and node.has("body", "details")
        ),
        None,
    )
    if body is None:
        raise _Failure("unknown service block")
    block_id = block.attrs.get("id", "")
    children = list(body.elements())
    if _SERVICE_DATE_ID.fullmatch(block_id) and not children:
        return
    if _MESSAGE_ID.fullmatch(block_id) and len(children) == 1:
        link = children[0]
        if link.tag == "a" and _GO_TO_MESSAGE.fullmatch(link.attrs.get("onclick", "")):
            return
    raise _Failure("unknown service block")


def _channel_title(document: _Node) -> str | None:
    header = document.find("div", "page_header")
    if header is None:
        return None
    title = header.find("div", "text", "bold")
    if title is None:
        return None
    return title.text().strip() or None


def _page_number(name: str) -> int | None:
    match = _PAGE_NAME.fullmatch(name)
    if match is None:
        return None
    return int(match.group(1)) if match.group(1) else 1


class SavedExportReader:
    """Reads a saved Telegram HTML export as message observations."""

    def __init__(self, export_root: Path, channel_id: int | None = None) -> None:
        self._export_root = export_root
        self._channel_id = channel_id

    def _pages(self) -> list[Path]:
        numbered = [
            (number, path)
            for path in self._export_root.iterdir()
            if path.is_file()
            and (number := _page_number(path.name)) is not None
        ]
        if not numbered:
            raise UnrecognizedExportInputError(
                f"no export page found in {self._export_root}"
            )
        numbered.sort(key=lambda item: (item[0], item[1].name))
        return [path for _, path in numbered]

    def _source(self, page: Path, document: _Node | None = None) -> str:
        if self._channel_id is not None:
            return str(self._channel_id)
        if document is None:
            document = _parse(page.read_text(encoding="utf-8"))
        title = _channel_title(document)
        if title is None:
            raise UnrecognizedExportInputError(
                f"{page.name}: the page has no channel title"
            )
        return title

    @property
    def identity(self) -> str:
        """The source identity every observation is stamped with."""
        return self._source(self._pages()[0])

    def observations(self) -> tuple[MessageObservation, ...]:
        documents: list[tuple[Path, _Node]] = []
        for path in self._pages():
            documents.append((path, _parse(path.read_text(encoding="utf-8"))))

        source = self._source(documents[0][0], documents[0][1])
        if self._channel_id is None:
            for path, document in documents[1:]:
                self._source(path, document)

        result: list[MessageObservation] = []
        for path, document in documents:
            history = document.find("div", "history")
            if history is None:
                continue
            for block in history.elements():
                try:
                    if block.tag == "div" and block.has("message", "default"):
                        result.append(_parse_message(block, source))
                    elif block.tag == "div" and block.has("message", "service"):
                        _check_service(block)
                    elif block.tag == "a" and block.has("pagination"):
                        continue
                    else:
                        raise _Failure(f"unknown element <{block.tag}> in the history")
                except _Failure as failure:
                    block_id = block.attrs.get("id", "(no id)")
                    raise UnrecognizedExportInputError(
                        f"{path.name}: block {block_id}: {failure}"
                    ) from failure
        return tuple(result)
