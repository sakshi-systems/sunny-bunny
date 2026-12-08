"""Reading a message into facts, and accounting for every clause of it.

`read` turns the action rows a message matches into facts, with the qualifiers
applied and no veto, then fills the chart elements of a tag-referenced fact from the
chart evidence. `accounted` says whether every clause of every line is
accounted for by a row's wording, a listed remark or symbols alone; the profile
refuses a message whose clause is left over. `references` lists the deals a message
the profile does not process names: through the facts its rows yield, else by its own
deal tag, else by its reply. A list of tags standing alone on its lines names nothing
unless a row gives it meaning.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass

from analyst.domain.channel import (
    BulkReference,
    Fact,
    MessageObservation,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import ENTRY_CLASSES, ChartEvidence

from .chart import fill
from .rows.announcements import ANNOUNCEMENT_ROWS
from .rows.exits import EXIT_ROWS
from .rows.pendings import PENDING_ROWS
from .rows.remarks import REMARK_ROWS
from .rows.stops import STOP_ROWS
from .rows.takes import TAKE_ROWS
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

_ROWS: tuple[Row, ...] = (
    *ANNOUNCEMENT_ROWS,
    *PENDING_ROWS,
    *TAKE_ROWS,
    *STOP_ROWS,
    *EXIT_ROWS,
    *REMARK_ROWS,
)


def read_tag(text: str) -> TagReference | None:
    """The first deal tag in the text, normalized: lowercase tag, uppercase ticker."""
    match = _TAG.search(text)
    return None if match is None else _tag_reference(match)


def references(
    observation: MessageObservation,
) -> tuple[TagReference | ReplyReference, ...]:
    """The deals a message names, each once: through its facts, else its own tag, else its reply.

    The references of the facts `read` yields come first, in the order the facts come; a
    bulk reference names no deal and is left out. Without facts, the message's own deal
    tag stands: the one a line opens with, and the one that ends a pinned message. A tag
    inside a line, and a list of tags standing alone on its lines that no row reads, name
    nothing. Without a tag, the reply stands.
    """
    named: dict[TagReference | ReplyReference, None] = {}
    for fact in read(observation):
        if isinstance(fact.reference, TagReference | ReplyReference):
            named.setdefault(fact.reference)
    if named:
        return tuple(named)
    text = observation.content.text
    raw = [] if text is None else text.splitlines()
    pin_index = _pin_index(raw)
    found: dict[str, TagReference] = {}
    for index, line in enumerate(raw):
        if index == pin_index or _is_lone_tag_line(line):
            continue
        opening = _TAG.match(line.lstrip())
        if opening is not None:
            reference = _tag_reference(opening)
            found.setdefault(reference.tag, reference)
    ending = _pin_tag(raw, pin_index)
    if ending is not None:
        found.setdefault(ending.tag, ending)
    if found:
        return tuple(found.values())
    if observation.reply_to is not None:
        return (ReplyReference(observation.reply_to),)
    return ()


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


def _pin_tag(raw: list[str], pin_index: int | None) -> TagReference | None:
    """The tag that ends a pinned message: its last non-blank line, when it holds only tags."""
    if pin_index is None:
        return None
    last = [index for index, line in enumerate(raw) if line.strip()][-1]
    return read_tag(raw[last]) if _is_lone_tag_line(raw[last]) else None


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


def _pin_index(raw: list[str]) -> int | None:
    """The index of the pin line: the first non-blank line, when it reads as a pin."""
    for index, line in enumerate(raw):
        if line.strip():
            return index if _pin_timeframe(line) is not None else None
    return None


@dataclass(frozen=True, slots=True)
class _Span:
    start: int
    end: int
    row: Row
    slots: Mapping[str, str]
    order: int
    # Empty for a row whose reference is "none", or for a non-action row: it names no deal reference of its own.
    references: tuple[Reference, ...]


@dataclass(frozen=True, slots=True)
class _Line:
    text: str
    spans: tuple[_Span, ...]


@dataclass(frozen=True, slots=True)
class _Reading:
    timeframe: str | None
    lines: tuple[_Line, ...]


def _references_of(
    row: Row,
    tag: TagReference | None,
    listed: tuple[TagReference, ...],
    observation: MessageObservation,
) -> tuple[Reference, ...] | None:
    """What a row's reference resolves to in one line: references, none needed, or absent."""
    match row.reference:
        case "tag":
            return None if tag is None else (tag,)
        case "reply":
            if observation.reply_to is None:
                return None
            return (ReplyReference(observation.reply_to),)
        case "bulk":
            # The selector of a bulk action row is built from each match's slots.
            return ()
        case "none":
            return ()
        case "listed tags":
            return listed or None


def _references_for(
    row: Row, slots: Mapping[str, str], references: tuple[Reference, ...]
) -> tuple[Reference, ...]:
    """The references of one match: a bulk row's selector is built from the match."""
    return references if row.bulk is None else (row.bulk(slots),)


def _candidates(
    text: str,
    tag: TagReference | None,
    listed: tuple[TagReference, ...],
    has_pin: bool,
    observation: MessageObservation,
) -> list[_Span]:
    found: list[_Span] = []
    for order, row in enumerate(_ROWS):
        references = _references_of(row, tag, listed, observation)
        if references is None:
            continue
        if row.role == "action" and row.requires_pin and not has_pin:
            continue
        if row.role == "action" and not references and row.bulk is None:
            raise ValueError(f"Row {row.wording!r}: its reference has no reading")
        for match in row.pattern.finditer(text):
            slots = {k: v for k, v in match.groupdict().items() if v is not None}
            found.append(
                _Span(
                    match.start(),
                    match.end(),
                    row,
                    slots,
                    order,
                    _references_for(row, slots, references),
                )
            )
        for pattern, (_, stated) in zip(row.alias_patterns, row.aliases):
            for match in pattern.finditer(text):
                found.append(
                    _Span(
                        match.start(),
                        match.end(),
                        row,
                        dict(stated),
                        order,
                        _references_for(row, dict(stated), references),
                    )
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
    pin_index = _pin_index(raw)
    timeframe = _pin_timeframe(raw[pin_index]) if pin_index is not None else None
    message_tag = _pin_tag(raw, pin_index)
    listed = tuple(
        _tag_reference(match)
        for line in raw
        if _is_lone_tag_line(line)
        for match in _TAG.finditer(line)
    )
    lines: list[_Line] = []
    # The tag of the nearest line above that opens with one; a line that opens with no tag
    # takes it, unless the message is pinned, where it takes the message's tag.
    carried: TagReference | None = None
    for index, line in enumerate(raw):
        if index == pin_index or _is_lone_tag_line(line):
            continue
        opening = _TAG.match(line.lstrip())
        if opening is not None:
            carried = _tag_reference(opening)
            tag = carried
        elif pin_index is not None:
            tag = message_tag
        else:
            tag = carried
        cleaned = strip_tags(line)
        spans = _accept(_candidates(cleaned, tag, listed, timeframe is not None, observation))
        lines.append(_Line(cleaned, spans))
    return _Reading(timeframe, tuple(lines))


def read(
    observation: MessageObservation, evidence: ChartEvidence | None = None
) -> tuple[Fact, ...]:
    """The facts of every action row the message matches, with no accounting applied.

    The chart evidence fills the chart elements of a fact that carries a deal tag; every
    such fact reads the same evidence, and a fact keeps each gap the chart does not settle.
    """
    reading = _analyse(observation)
    if reading is None:
        return ()
    bases: dict[FactKey, Elements] = {}
    reached: dict[FactKey, list[_Span]] = {}
    last_keys: list[FactKey] = []
    for line in reading.lines:
        keys: list[FactKey] = []
        line_last_keys: list[FactKey] = []
        for span in line.spans:
            if span.row.role != "action":
                continue
            assert span.row.build is not None  # Row guarantees it on an action row
            assert span.references  # an action span always has one
            elements = span.row.build(span.slots)
            span_keys = [(reference, elements.action_class) for reference in span.references]
            for key in span_keys:
                if key not in bases:
                    bases[key] = elements
                    reached[key] = []
                if key not in keys:
                    keys.append(key)
            line_last_keys = span_keys
        qualifiers = [span for span in line.spans if span.row.role == "qualifier"]
        # A qualifier acts on the action rows of its own line; a line of qualifiers
        # alone acts on the nearest action row before it, on every fact of that row.
        if keys:
            targets = keys
        elif qualifiers and all(span.row.role == "qualifier" for span in line.spans):
            targets = last_keys
        else:
            targets = []
        for key in targets:
            reached[key].extend(
                qualifier for qualifier in qualifiers if _reaches(qualifier, key)
            )
        if line_last_keys:
            last_keys = line_last_keys
    facts: list[Fact] = []
    for key, elements in bases.items():
        for qualifier in reached[key]:
            assert qualifier.row.effect is not None  # Row guarantees it
            elements = qualifier.row.effect(elements, qualifier.slots)
        reference, _ = key
        if isinstance(reference, TagReference):
            elements = fill(elements, reference.direction, evidence)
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
                timeframe=_timeframe(elements, reading),
                gaps=elements.gaps,
            )
        )
    return tuple(facts)


def _reaches(qualifier: _Span, key: FactKey) -> bool:
    """A qualifier that names a ticker reaches only the tag of that ticker."""
    ticker = qualifier.slots.get("TICKER")
    if ticker is None:
        return True
    reference, _ = key
    return isinstance(reference, TagReference) and reference.ticker == ticker.upper()


def _timeframe(elements: Elements, reading: _Reading) -> str | None:
    if elements.action_class not in ENTRY_CLASSES:
        return None
    return elements.timeframe if elements.timeframe is not None else reading.timeframe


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
