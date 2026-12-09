"""Message text as the channel structures it, and the small vocabularies every family shares.

A message is a short instruction block — tags, a clause — optionally followed by a separator line
(``—``) and prose the profile drops from the facts (FACT-18, O5). Numbers are sizes in СП (FACT-11)
or prices in dollars; timeframes come from the announce header, from «ТФ на 4H» or from «по дневке».
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction

from .tags import TAG, Tag, parse_tag

PROSE_SEPARATORS = frozenset({"—", "--"})
"""A line that is only a separator ends the instruction block; what follows is prose. A separator
that stands right after a tag list only divides the list from its clause (8734: tags, ``—``, «Закрыл
эти лонги …»)."""

_NUMBER = r"\d+(?:[.,]\d+)?"
SIZE = re.compile(rf"(?P<num>{_NUMBER})\s*СП\b", flags=re.IGNORECASE)
"""«3 СП», «1.5 СП»: a size in standard positions (PIN-2, FACT-11)."""
PRICE = re.compile(rf"(?P<num>{_NUMBER})\s*\$", flags=re.IGNORECASE)
"""«0.4515$»: a price the text states (FACT-10, origin text)."""

# The timeframes the channel writes, normalized to the contract's upper-case form.
TIMEFRAMES: dict[str, str] = {
    "1m": "1M", "5m": "5M", "15m": "15M", "1h": "1H", "2h": "2H", "4h": "4H", "12h": "12H",
    "1d": "1D", "24h": "24H", "1w": "1W",
}
TIMEFRAME_WORDS: dict[str, str] = {
    "дневке": "1D", "дневку": "1D", "дневки": "1D", "дневной": "1D", "дневного": "1D", "дневным": "1D",
    "недельке": "1W", "недельному": "1W", "недельной": "1W",
}
"""«поставил новую отложку по дневке» (8723): the timeframe in the channel's own words."""
_LOOKALIKES = str.maketrans({"Н": "H", "Т": "T", "А": "A", "В": "B", "Е": "E", "О": "O", "Р": "P", "С": "C", "М": "M", "Х": "X", "К": "K"})

_TAG_LIST_LINE = re.compile(r"^[\s#a-z0-9_lsvи|]+$", flags=re.IGNORECASE)


def size(text: str | None) -> Fraction | None:
    """A stated size as an exact fraction — «1.5» is 3/2; a float never reaches a fact."""
    return None if text is None else Fraction(Decimal(text.replace(",", ".")))


def price(text: str | None) -> Decimal | None:
    return None if text is None else Decimal(text.replace(",", "."))


def timeframe(token: str | None) -> str | None:
    """A timeframe token as the contract writes it, or ``None`` when the channel does not use it."""
    if not token:
        return None
    key = token.strip().translate(_LOOKALIKES).lower()
    return TIMEFRAMES.get(key)


def timeframe_word(word: str | None) -> str | None:
    """A timeframe in the channel's own words («по дневке»), or ``None``."""
    if not word:
        return None
    return TIMEFRAME_WORDS.get(word.strip().lower())


def lines_of(text: str) -> list[str]:
    """The message's lines, stripped and without the empty ones."""
    return [line.strip() for line in text.split("\n") if line.strip()]


def leading_tags(line: str) -> tuple[tuple[Tag, ...], str]:
    """The tags a line opens with — ``#a - …``, ``#a и #b …``, ``#a | #b`` — and the clause after
    them (empty when the line is a tag list). A tag inside the clause does not count (O5: a tag
    named in a commentary list is not an instruction)."""
    tags: list[Tag] = []
    position = 0
    while True:
        match = TAG.match(line, position)
        if match is None:
            break
        parsed = parse_tag(match.group(0))
        assert parsed is not None
        tags.append(parsed)
        position = match.end()
        gap = re.compile(r"\s*(?:[|]|и)?\s*").match(line, position)
        position = gap.end() if gap else position
    if not tags:
        return (), line
    clause = re.compile(r"[\s–-]*").match(line, position)
    return tuple(tags), line[clause.end() if clause else position :].strip()


@dataclass(frozen=True)
class Segment:
    """One instruction of a message: the tags it acts on, its clause, the tags listed after the
    clause (a bound cancel's or an inline announce's list) and the prose dropped from the facts."""

    tags: tuple[Tag, ...] = ()
    clause: str = ""
    listed: tuple[Tag, ...] = ()
    prose: str = ""

    @property
    def all_tags(self) -> tuple[Tag, ...]:
        return self.tags + self.listed


def structure(text: str) -> tuple[Segment, ...]:
    """Split a message into its instruction segments and the prose it carries.

    Tag-list lines collect until a clause arrives (``#a``, ``#b``, «Закрыл …»); a line that opens
    with tags starts a segment of its own; a plain line continues the open segment, or opens one
    with no tags. Tag-list lines after a clause are that clause's listed tags — the targets of a
    bound cancel («эти 2 лимитки снял: #a #b», 8803) or of an inline announce (8723). The prose after
    a separator never enters a clause.
    """
    segments: list[Segment] = []
    open_tags: list[Tag] = []
    current: Segment | None = None
    prose = ""
    lines = lines_of(text)
    for index, line in enumerate(lines):
        if line in PROSE_SEPARATORS:
            if open_tags and current is None:
                continue  # a tag list's separator: the clause is still to come (8734)
            prose = "\n".join(lines[index + 1 :])
            break
        tags, clause = leading_tags(line)
        if tags and not clause:
            open_tags.extend(tags)
            continue
        if tags:
            current = Segment(tags=tuple(open_tags) + tags, clause=clause)
            open_tags = []
            segments.append(current)
            continue
        if open_tags:
            current = Segment(tags=tuple(open_tags), clause=line)
            open_tags = []
            segments.append(current)
        elif current is not None:
            current = replace(current, clause=f"{current.clause}\n{line}")
            segments[-1] = current
        else:
            current = Segment(clause=line)
            segments.append(current)
    if open_tags:
        if current is None:
            current = Segment(listed=tuple(open_tags))
            segments.append(current)
        else:
            current = replace(current, listed=tuple(open_tags))
            segments[-1] = current
    if prose and current is not None:
        segments[-1] = replace(current, prose=prose)
    return tuple(segments)


__all__ = [
    "PRICE",
    "PROSE_SEPARATORS",
    "SIZE",
    "TIMEFRAMES",
    "TIMEFRAME_WORDS",
    "Segment",
    "leading_tags",
    "lines_of",
    "price",
    "size",
    "structure",
    "timeframe",
    "timeframe_word",
]
