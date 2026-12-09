"""Announcements — the 📌 header, its body and its tag line (FACT-2, FACT-13, FACT-14, FACT-16).

The channel's announce shapes in this export:

- ``📌 BASE / QUOTE - TF`` — a crypto pair (8700 «1000PEPE / USDT - 1D»), single- and double-letter
  bases included (O1: 8720 «H / USDT - 4H»);
- ``📌 Name (TICKER) - TF`` — an instrument announced by name, without a quote (FACT-13): commodities
  (8821 «Золото (XAUT)», 8822 «Серебро (XAG)», 8893 «Медь (XCUUSD)», 8946 «Нефть (UKO) - 24H») and
  stocks (9294 «НОВАТЭК (NVTK)», 9295 «Озон (OZON)», 9298 «Лукойл (LKOH)»);
- ``📌 Открыл хэдж-шорты на 1D-ТФ: 1) BTC - на 3 СП 2) ETH - на 3 СП 3) XRP - на 1 СП`` with the tags
  joined by ``|`` (8833): one announce per instrument, each with its own size (FACT-17);
- ``📌 Открыл еще один хэдж-шорт по BNB на 1.5 СП`` (8835).

The entry kind comes from the body (FACT-14): «С текущих» and its variants are market; «Отложка»,
«поставил новую отложку» are deferred; «Хэдж-шорт» / «Открыл …» say neither, the kind is not stated and
the reading rests on the chart (UNC-6, ``entry_kind_not_stated``). The stream's pinned posts carry a
📌 too and no deal (9278, 9281, 9300): they are commentary, never announces (NOSIG-1).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from analyst.domain.signals.vocabulary import LevelColor
from analyst.profiles.mozart.tags import Tag, tag_token
from analyst.profiles.mozart.text import (
    leading_tags,
    lines_of,
    size,
    timeframe,
    timeframe_word,
)

_NUMBER = r"\d+(?:[.,]\d+)?"

HEADER_PAIR = re.compile(r"^📌\s*(?P<base>[A-Z0-9]+)\s*/\s*(?P<quote>[A-Z0-9]+)\s*-\s*(?P<tf>[A-Za-zА-Яа-яЁё0-9]+)\s*$")
"""``📌 BTC / USDT - 1D``: base, quote and timeframe."""
HEADER_NAMED = re.compile(r"^📌\s*(?P<name>[^()\n]+?)\s*\((?P<symbol>[A-Z0-9]+)\)\s*-\s*(?P<tf>[A-Za-zА-Яа-яЁё0-9]+)\s*$")
"""``📌 Золото (XAUT) - 1D``, ``📌 НОВАТЭК (NVTK) - 1D``: the name, the symbol, no quote."""
HEADER_SHORTS = re.compile(r"^📌\s*Открыл\s+хэдж-шорты\s+на\s+(?P<tf>[A-Za-zА-Яа-яЁё0-9]+)-ТФ\s*:?\s*$", flags=re.IGNORECASE)
"""``📌 Открыл хэдж-шорты на 1D-ТФ:`` (8833): several shorts, listed in the body, one timeframe."""
HEADER_ONE_SHORT = re.compile(rf"^📌\s*Открыл\s+еще\s+один\s+хэдж-шорт\s+по\s+(?P<symbol>[A-Z0-9]+)\s+на\s+(?P<num>{_NUMBER})\s*СП\s*$", flags=re.IGNORECASE)
"""``📌 Открыл еще один хэдж-шорт по BNB на 1.5 СП`` (8835)."""
SHORT_ITEM = re.compile(rf"^(?P<n>\d)\)\s*(?P<symbol>[A-Z0-9]+)\s*-\s*на\s+(?P<num>{_NUMBER})\s*СП", flags=re.IGNORECASE)
"""``1) BTC - на 3 СП``: one instrument of the list, with its own size."""

MARKET_WORDS = (re.compile(r"\bс\s+текущ\w*", flags=re.IGNORECASE),)
"""«С текущих» (FACT-14)."""
MARKET_VARIANTS = (re.compile(r"\b(?:попробую|перезайду(?:\s+ещ[её]\s+раз)?)\b", flags=re.IGNORECASE),)
"""The market word's own variants — «С текущих, попробую» (8745, 8753), «С текущих, перезайду» (8984), «С текущих
(перезайду еще раз)» (9224): part of the instruction, not prose beside it."""
DEFERRED_WORDS = (
    re.compile(r"\bпоставил\w*\s+(?:нов\w+\s+)?отложк\w*", flags=re.IGNORECASE),
    re.compile(r"\b(?:нов\w+\s+)?отложк\w*", flags=re.IGNORECASE),
)
"""«Отложка», «Новая отложка на 3 СП», and the verb with it, «поставил новую отложку» (8767, 8790) — the whole
phrase is the deferred word (FACT-14), the longer first so the removal takes it whole."""
HEDGE_WORDS = (re.compile(r"хэдж-шорт\w*", flags=re.IGNORECASE),)
"""«Хэдж-шорт»: the hedge flag; the side is the tag's (O5). Hedge prose elsewhere is ignored (O5)."""
RISK_WORDS = (
    re.compile(r"рисков\w*\s+сделк\w*", flags=re.IGNORECASE),
    re.compile(r"высокий\s+риск", flags=re.IGNORECASE),
    re.compile(r"⚠️?\s*РИСК\b"),
)
"""«это рисковая сделка» (8720, 8722), «Высокий риск» (8934), «⚠️ РИСК» (9287, 9288) — FACT-16."""
TAKE_DEFERRED_WORDS = (re.compile(r"\b(?:пока\s+)?без\s+тейка", flags=re.IGNORECASE),)
"""«без тейка», «пока без тейка»: only the entry is placed, the take is announced later (O3, FACT-16)."""
SIZE_WORDS = re.compile(rf"\bна\s+(?P<num>{_NUMBER})\s*СП\b", flags=re.IGNORECASE)
"""«на 2 СП», «на 3 СП», «на 1.5 СП» (FACT-11); absent, the engine applies the 1 СП default (O12, O18)."""
ZONE_FORMS: dict[str, tuple[LevelColor, bool]] = {
    "голубым": ("blue", True), "желтым": ("yellow", True), "жёлтым": ("yellow", True), "синим": ("blue", True),
    "голубой": ("blue", False), "желтой": ("yellow", False), "жёлтой": ("yellow", False), "синей": ("blue", False),
}
"""The adjective's number decides: plural means all the lines of that color on the chart (O18); the
channel writes «желтым» and «жёлтым» alike (8804 without ё)."""
ZONE_WORDS = re.compile(rf"\bпо\s+(?P<adj>{'|'.join(ZONE_FORMS)})\s+лини(?P<number>ям|и)", flags=re.IGNORECASE)
"""«по голубым линиям» (8742, 8779), «по желтым линиям» (8804), «по голубой линии» (singular) — O18."""
TIMEFRAME_IN_WORDS = re.compile(r"\bпо\s+(?P<word>[А-Яа-яЁё]+)\s*$", flags=re.IGNORECASE)
"""«поставил новую отложку по дневке» (8723): the timeframe in the channel's own words."""

COMMODITIES: dict[str, str] = {"золото": "XAUT", "серебро": "XAG", "медь": "XCUUSD", "нефть": "UKO"}
"""The names FACT-13 lists as commodities announced without a quote; the bulk cancel's «Кроме товарки»
scopes by this flag (O23). A stock announced the same way (9294) is not a commodity."""

CONNECTIVES = frozenset({"но", "это", "тоже", "пока", "что", "на", "еще", "ещё", "и", "с", "в", "а", "здесь", "прямо", "тк", "т", "к"})
"""Words that carry nothing once the tables above have taken their phrases: what is left is prose."""

EntryKind = Literal["market", "deferred"]

_PHRASES = (*MARKET_WORDS, *MARKET_VARIANTS, *DEFERRED_WORDS, *HEDGE_WORDS, *RISK_WORDS, *TAKE_DEFERRED_WORDS, SIZE_WORDS, ZONE_WORDS, TIMEFRAME_IN_WORDS)


@dataclass(frozen=True)
class Instrument:
    """One announced instrument: the header's symbol and quote, the timeframe, the size the text
    states for it, and the commodity flag (FACT-13)."""

    symbol: str
    quote: str | None = None
    timeframe: str | None = None
    commodity: bool = False
    size_sp: Fraction | None = None


@dataclass(frozen=True)
class Zone:
    """A zone set the text names: by the color of its lines («по голубым линиям», O18) or only as the
    deal's add zones («параметры добора», 8774) — ``color`` is ``None`` when no color is named."""

    color: LevelColor | None
    plural: bool = False


@dataclass(frozen=True)
class BodyReading:
    """What the announce's body states beyond the instrument (FACT-14, FACT-16). ``extra_text`` is
    true when prose was dropped from the facts (FACT-18, marker ``ignored_extra_text``)."""

    entry_kind: EntryKind
    hedge: bool = False
    risk: bool = False
    take_deferred: bool = False
    size_sp: Fraction | None = None
    zone: Zone | None = None
    timeframe: str | None = None
    extra_text: bool = False


@dataclass(frozen=True)
class AnnounceReading:
    instruments: tuple[Instrument, ...]
    tags: tuple[Tag, ...]
    body: BodyReading
    multi_panel: bool = False


def read_zone(text: str) -> Zone | None:
    match = ZONE_WORDS.search(text)
    if match is None:
        return None
    color, plural = ZONE_FORMS[match.group("adj").lower()]
    return Zone(color=color, plural=plural and match.group("number").lower() == "ям")


def drops_prose(body: str) -> bool:
    rest = body
    for pattern in _PHRASES:
        for match in reversed(list(pattern.finditer(rest))):
            rest = rest[: match.start()] + " " + rest[match.end() :]
    words = (word.strip(".,!?:;()•-") for word in rest.split())
    return any(word and word.lower() not in CONNECTIVES for word in words)  # a punctuation-only token is not prose


def read_body(body: str) -> BodyReading | None:
    """The body's instruction: ``None`` when it names no entry word at all (not an announce body)."""
    hedge = any(word.search(body) for word in HEDGE_WORDS)
    market = any(word.search(body) for word in MARKET_WORDS)
    deferred = any(word.search(body) for word in DEFERRED_WORDS)
    if hedge or market:
        kind: EntryKind = "market"  # a hedge's kind rests on the chart (UNC-6); «С текущих» states it
    elif deferred:
        kind = "deferred"
    else:
        return None
    size_match = SIZE_WORDS.search(body)
    tf_match = TIMEFRAME_IN_WORDS.search(body)
    return BodyReading(
        entry_kind=kind,
        hedge=hedge,
        risk=any(word.search(body) for word in RISK_WORDS),
        take_deferred=any(word.search(body) for word in TAKE_DEFERRED_WORDS),
        size_sp=size(size_match.group("num")) if size_match else None,
        zone=read_zone(body),
        timeframe=timeframe_word(tf_match.group("word")) if tf_match else None,
        extra_text=drops_prose(body),
    )


def _tag_line(lines: list[str]) -> tuple[tuple[Tag, ...], list[str]]:
    """The tag-list lines of a 📌 message and the body lines before them; a tag named inside the body
    (9202: «прошлый #ltc_l_7») is prose and never counts (O5)."""
    tags: list[Tag] = []
    body: list[str] = []
    for line in lines:
        leading, clause = leading_tags(line)
        if leading and not clause:
            tags.extend(leading)
        elif not tags:
            body.append(line)
    return tuple(tags), body


def _single(instrument: Instrument, lines: list[str]) -> AnnounceReading | None:
    tags, body = _tag_line(lines)
    if len(tags) != 1 or tag_token(instrument.symbol) != tags[0].token:
        return None
    reading = read_body("\n".join(body))
    if reading is None:
        return None
    return AnnounceReading(instruments=(instrument,), tags=tags, body=reading)


def read_announce(text: str) -> AnnounceReading | None:
    """The announce a 📌 message states, or ``None`` when it is not one: no 📌, a header of another
    shape (the pinned posts), or no tag line that matches the announced symbol."""
    lines = lines_of(text)
    if not lines or not lines[0].startswith("📌"):
        return None
    header, rest = lines[0], lines[1:]
    pair = HEADER_PAIR.match(header)
    if pair is not None:
        return _single(Instrument(symbol=pair.group("base"), quote=pair.group("quote"), timeframe=timeframe(pair.group("tf"))), rest)
    named = HEADER_NAMED.match(header)
    if named is not None:
        return _single(
            Instrument(
                symbol=named.group("symbol"),
                quote=None,
                timeframe=timeframe(named.group("tf")),
                commodity=named.group("name").strip().lower() in COMMODITIES,
            ),
            rest,
        )
    shorts = HEADER_SHORTS.match(header)
    if shorts is not None:
        tags, body = _tag_line(rest)
        items = [SHORT_ITEM.match(line) for line in body]
        if not tags or len(items) != len(tags) or any(item is None for item in items):
            return None
        instruments = tuple(
            Instrument(symbol=item.group("symbol"), timeframe=timeframe(shorts.group("tf")), size_sp=size(item.group("num")))
            for item in items
            if item is not None
        )
        if [tag_token(instrument.symbol) for instrument in instruments] != [tag.token for tag in tags]:
            return None
        reading = read_body("Хэдж-шорт")
        assert reading is not None
        return AnnounceReading(instruments=instruments, tags=tags, body=reading, multi_panel=True)
    one_short = HEADER_ONE_SHORT.match(header)
    if one_short is not None:
        tags, body = _tag_line(rest)
        if len(tags) != 1 or tag_token(one_short.group("symbol")) != tags[0].token or body:
            return None
        reading = read_body("Хэдж-шорт")
        assert reading is not None
        instrument = Instrument(symbol=one_short.group("symbol"), size_sp=size(one_short.group("num")))
        return AnnounceReading(instruments=(instrument,), tags=tags, body=reading)
    return None


__all__ = [
    "AnnounceReading",
    "BodyReading",
    "COMMODITIES",
    "DEFERRED_WORDS",
    "HEDGE_WORDS",
    "Instrument",
    "MARKET_VARIANTS",
    "MARKET_WORDS",
    "RISK_WORDS",
    "SIZE_WORDS",
    "TAKE_DEFERRED_WORDS",
    "ZONE_FORMS",
    "ZONE_WORDS",
    "Zone",
    "read_announce",
    "read_body",
    "drops_prose",
    "read_zone",
]
