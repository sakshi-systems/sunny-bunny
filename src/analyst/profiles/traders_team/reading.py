"""Reading a message into facts, and accounting for every clause of it.

`read` turns the action rows a message matches into facts, with the qualifiers
applied and no veto. `accounted` says whether every clause of every line is
accounted for by a row's wording, a listed remark or symbols alone; the profile
refuses a message whose clause is left over.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from analyst.domain.channel import (
    BulkReference,
    Fact,
    MessageObservation,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import ENTRY_CLASSES

from .rows.announcements import ANNOUNCEMENT_ROWS
from .rows.remarks import REMARK_ROWS
from .table import Elements, Row, compile_wording

Reference = TagReference | ReplyReference | BulkReference
FactKey = tuple[Reference, str]

_PIN_MARK = "📌"
# The pin wordings after the mark; `compile_wording` reads the mark as a separator,
# so the mark itself is checked separately.
_PIN_WORDINGS = (
    compile_wording("⟨TICKER⟩ / USDT - ⟨TF⟩"),
    compile_wording("Серебро (XAG) - ⟨TF⟩"),
    compile_wording("Золото (XAUT) - ⟨TF⟩"),
)

_TAG = re.compile(
    r"#(?P<ticker>[0-9A-Za-z]+)_(?P<side>[lLsS])_(?P<serial>\d+)(?![0-9A-Za-z_])"
)

_CLAUSE_MARKS = ".!?;,:()"
_ABBREVIATION = re.compile(r"(?<!\w)(?:см\.|т\.к\.)", re.IGNORECASE)
_WORD = re.compile(r"[^\W_]+")
_TICKER_TOKEN = re.compile(r"[A-Z0-9]+")

_ROWS: tuple[Row, ...] = (*ANNOUNCEMENT_ROWS, *REMARK_ROWS)


def read_tag(text: str) -> TagReference | None:
    """The first deal tag in the text, normalized: lowercase tag, uppercase ticker."""
    match = _TAG.search(text)
    return None if match is None else _tag_reference(match)


def strip_tags(line: str) -> str:
    """The line without its deal tags."""
    return _TAG.sub("", line)


def _tag_reference(match: re.Match[str]) -> TagReference:
    return TagReference(
        tag=match.group(0)[1:].lower(),
        ticker=match.group("ticker").upper(),
        direction="long" if match.group("side").lower() == "l" else "short",
    )


def _is_lone_tag_line(line: str) -> bool:
    """A tag stands alone on its line when nothing but marks is left beside it."""
    return read_tag(line) is not None and not any(
        char.isalnum() for char in strip_tags(line)
    )


def _pin_timeframe(line: str) -> str | None:
    stripped = line.strip()
    if not stripped.startswith(_PIN_MARK):
        return None
    rest = stripped[len(_PIN_MARK) :].strip()
    for wording in _PIN_WORDINGS:
        match = wording.fullmatch(rest)
        if match is not None:
            return match.group("TF")
    return None


@dataclass(frozen=True, slots=True)
class _Span:
    start: int
    end: int
    row: Row
    slots: Mapping[str, str]
    order: int
    reference: Reference | None


@dataclass(frozen=True, slots=True)
class _Line:
    text: str
    spans: tuple[_Span, ...]


@dataclass(frozen=True, slots=True)
class _Reading:
    timeframe: str | None
    lines: tuple[_Line, ...]


def _reference_of(
    row: Row, tag: TagReference | None, observation: MessageObservation
) -> Reference | Literal[True] | None:
    """What a row's reference resolves to in one line: a value, absent, or no value needed."""
    match row.reference:
        case "tag":
            return tag
        case "reply":
            if observation.reply_to is None:
                return None
            return ReplyReference(observation.reply_to)
        case "bulk" | "none":
            return True
        case "listed tags":
            return None


def _candidates(
    text: str,
    tag: TagReference | None,
    has_pin: bool,
    observation: MessageObservation,
) -> list[_Span]:
    found: list[_Span] = []
    for order, row in enumerate(_ROWS):
        resolved = _reference_of(row, tag, observation)
        if resolved is None:
            continue
        if row.role == "action" and row.requires_pin and not has_pin:
            continue
        reference = None if resolved is True else resolved
        if row.role == "action" and reference is None:
            raise ValueError(f"Row {row.wording!r}: its reference has no reading")
        for match in row.pattern.finditer(text):
            slots = {k: v for k, v in match.groupdict().items() if v is not None}
            found.append(_Span(match.start(), match.end(), row, slots, order, reference))
        for pattern, (_, stated) in zip(row.alias_patterns, row.aliases):
            for match in pattern.finditer(text):
                found.append(
                    _Span(match.start(), match.end(), row, dict(stated), order, reference)
                )
    return found


def _accept(candidates: list[_Span]) -> tuple[_Span, ...]:
    """The longer wording applies, then the earlier start, then the earlier row."""
    accepted: list[_Span] = []
    for span in sorted(
        candidates, key=lambda span: (span.start - span.end, span.start, span.order)
    ):
        if all(span.start >= other.end or other.start >= span.end for other in accepted):
            accepted.append(span)
    return tuple(sorted(accepted, key=lambda span: span.start))


def _analyse(observation: MessageObservation) -> _Reading | None:
    text = observation.content.text
    if text is None:
        return None
    raw = text.splitlines()
    filled = [index for index, line in enumerate(raw) if line.strip()]
    timeframe = _pin_timeframe(raw[filled[0]]) if filled else None
    pin_index = filled[0] if timeframe is not None else None
    message_tag: TagReference | None = None
    if pin_index is not None and _is_lone_tag_line(raw[filled[-1]]):
        message_tag = read_tag(raw[filled[-1]])
    lines: list[_Line] = []
    for index, line in enumerate(raw):
        if index == pin_index or _is_lone_tag_line(line):
            continue
        opening = _TAG.match(line.lstrip())
        tag = _tag_reference(opening) if opening is not None else message_tag
        cleaned = strip_tags(line)
        spans = _accept(_candidates(cleaned, tag, timeframe is not None, observation))
        lines.append(_Line(cleaned, spans))
    return _Reading(timeframe, tuple(lines))


def read(observation: MessageObservation) -> tuple[Fact, ...]:
    """The facts of every action row the message matches, with no accounting applied."""
    reading = _analyse(observation)
    if reading is None:
        return ()
    bases: dict[FactKey, Elements] = {}
    reached: dict[FactKey, list[_Span]] = {}
    last_key: FactKey | None = None
    for line in reading.lines:
        keys: list[FactKey] = []
        line_last: FactKey | None = None
        for span in line.spans:
            if span.row.role != "action":
                continue
            assert span.row.build is not None  # Row guarantees it on an action row
            assert span.reference is not None  # an action span always has one
            elements = span.row.build(span.slots)
            key = (span.reference, elements.action_class)
            if key not in bases:
                bases[key] = elements
                reached[key] = []
            if key not in keys:
                keys.append(key)
            line_last = key
        qualifiers = [span for span in line.spans if span.row.role == "qualifier"]
        # A qualifier acts on the action rows of its own line; a line of qualifiers
        # alone acts on the nearest action row before it.
        if keys:
            targets = keys
        elif qualifiers and all(span.row.role == "qualifier" for span in line.spans):
            targets = [] if last_key is None else [last_key]
        else:
            targets = []
        for key in targets:
            reached[key].extend(qualifiers)
        if line_last is not None:
            last_key = line_last
    facts: list[Fact] = []
    for key, elements in bases.items():
        for qualifier in reached[key]:
            assert qualifier.row.effect is not None  # Row guarantees it
            elements = qualifier.row.effect(elements, qualifier.slots)
        reference, _ = key
        facts.append(
            Fact(
                reference=reference,
                action_class=elements.action_class,
                source=observation.source,
                message_id=observation.message_id,
                time=observation.time,
                levels=elements.levels,
                size=elements.size,
                execution_kind=elements.execution_kind,
                stop=elements.stop,
                timeframe=(
                    reading.timeframe if elements.action_class in ENTRY_CLASSES else None
                ),
                gaps=elements.gaps,
            )
        )
    return tuple(facts)


def accounted(observation: MessageObservation) -> bool:
    """Whether every clause of every line is accounted for."""
    reading = _analyse(observation)
    if reading is None:
        return True
    return all(_line_accounted(line) for line in reading.lines)


def _line_accounted(line: _Line) -> bool:
    for start, end in _clauses(line.text, line.spans):
        inside = [span for span in line.spans if start <= span.start and span.end <= end]
        if inside:
            rest = "".join(
                line.text[position]
                for position in range(start, end)
                if not any(span.start <= position < span.end for span in inside)
            )
            if any(char.isalpha() for char in rest):
                return False
        elif not _symbols_only(line.text[start:end]):
            return False
    return True


def _clauses(text: str, spans: tuple[_Span, ...]) -> list[tuple[int, int]]:
    """Clause bounds: a mark ends a clause unless a wording or a number spans it."""
    protected: set[int] = set()
    for span in spans:
        protected.update(range(span.start, span.end))
    for abbreviation in _ABBREVIATION.finditer(text):
        protected.update(
            position
            for position in range(abbreviation.start(), abbreviation.end())
            if text[position] == "."
        )
    bounds: list[tuple[int, int]] = []
    begin = 0
    for position, char in enumerate(text):
        if char not in _CLAUSE_MARKS or position in protected:
            continue
        if char in ".," and _between_digits(text, position):
            continue
        bounds.append((begin, position))
        begin = position + 1
    bounds.append((begin, len(text)))
    return bounds


def _between_digits(text: str, position: int) -> bool:
    return (
        0 < position < len(text) - 1
        and text[position - 1].isdigit()
        and text[position + 1].isdigit()
    )


def _symbols_only(clause: str) -> bool:
    """Emoji, punctuation, numbers and uppercase Latin tickers hold no word."""
    return all(_TICKER_TOKEN.fullmatch(word) for word in _WORD.findall(clause))
