"""The entry lifecycle under a tag (FACT-3, FACT-4, O17, O22, O23) and the families that are no deal action.

Every family is a table of patterns; ``scan`` finds them all in a clause, keeps the best reading
where patterns overlap (a cancel-and-enter beats the plain cancel it contains) and leaves the rest
of the clause as leftover text. Phase 4b's position grammar — takes, stops, exits — is not parsed
here: a clause that carries it is an ``UNHANDLED`` note ``position_grammar_pending`` beside whatever
entry facts the same message states (8843: «откупился и быстро закрыл тейк»).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Literal

from analyst.profiles.mozart.announces import TAKE_DEFERRED_WORDS, ZONE_FORMS, Zone
from analyst.profiles.mozart.text import price, size, timeframe, timeframe_word

_NUMBER = r"\d+(?:[.,]\d+)?"
_ADJ = "голубым|желтым|синим|голубой|желтой|синей"

Family = Literal["cancel_market", "add", "fill", "change", "cancel", "cancel_bound", "new_pending", "market_entry", "bulk_cancel"]
Target = Literal["own", "listed", "none"]

# ---- the families, in priority order (the first listed wins an overlap) ------------------------------------

CANCEL_MARKET = (
    re.compile(r"\bубрал\s+отложку,?\s*(?:поменял\s+параметры\s+сделки\s+и\s+)?(?:зашел|вошел)\s+по\s+текущим\b", flags=re.IGNORECASE),
    re.compile(r"\bпоменял\s+ТФ\s+на\s+(?P<tfword>\w+),\s*параметры\s+сделки\s+и\s+(?:зашел|вошел)\s+по\s+текущим\b", flags=re.IGNORECASE),
    re.compile(rf"\bактивировал\s+вручную(?:\s+прямо\s+у\s+ТВХ)?(?:,?\s*по\s+(?P<num>{_NUMBER})\s*\$)?", flags=re.IGNORECASE),
)
"""«убрал отложку, поменял параметры сделки и зашел по текущим» (8918, 8926, 8943, 8950, 9143),
«убрал отложку и вошел по текущим с другими параметрами» (8999, 9000), «поменял ТФ на 4H, параметры
сделки и вошел по текущим» (8752), «активировал вручную прямо у ТВХ, по 0.4515$» (8755): the pending
is cancelled and the deal enters at market — cancel-only plus a hand activation (O17, FACT-3, FACT-14)."""
ADD = (
    re.compile(
        rf"\bпо\s+(?P<adj>{_ADJ})\s+лини(?P<number>ям|и)\s+(?P<verb>добавл\w*|доб[ео]р\w*)(?:\s+(?P<asset>[A-Z0-9]{{1,10}}))?(?:\s+ещ[её])?(?:\s+на\s+(?P<num>{_NUMBER})\s*СП)?",
        flags=re.IGNORECASE,
    ),
)
"""«по голубым линиям добавлюсь еще на 2 СП» (8779), «по желтым линиям добору BTC еще на 3 СП» (8804):
the position grows at the chart's colored zones, the size splits among them (FACT-4, O18)."""
FILL = (re.compile(r"\b(?:этот\s+|и\s+этот\s+тоже\s+)?откупил(?:ся|ось)\b", flags=re.IGNORECASE),)
"""«откупился», «этот откупился», «Откупилось 4 мая» (8803, 8843, 9056, 9113): an explicit fill report
(FACT-3, LEDGER-2) — never «откупаю», which is the O7 re-buy the profile does not process."""
NEW_PENDING = (re.compile(r"\bпоставил\s+новую\s+отложку(?:\s+по\s+(?P<word>[А-Яа-яЁё]+))?", flags=re.IGNORECASE),)
"""«Поставил новую отложку по дневке #xmr_l_3» inside an update message (8723): a deferred announce
beside the update (FACT-2, FACT-17)."""
CANCEL_BOUND = (re.compile(r"\b\d+\s+лимитк\w*\s+снял\b", flags=re.IGNORECASE),)
"""«А вот эти 2 лимитки снял: #zec_l_10 #trx_l_9» (8803): cancels for the tags listed after the clause
(O22, O23: cancelling limit orders is a plain cancel)."""
CHANGE = (
    re.compile(rf"\b(?:снова\s+)?поменял\s+отложку(?:\s+и\s+ТФ\s+на\s+(?P<tfword>\w+))?(?:\s+по\s+(?P<adj>{_ADJ})\s+лини(?P<number>ям|и))?", flags=re.IGNORECASE),
    re.compile(r"\bвернул\s+отложку\s+с\s+новыми\s+параметрами\b", flags=re.IGNORECASE),
    re.compile(rf"\bпоменял\s+параметры\s+добора(?:\s+и\s+увеличил\s+объем\s+добора\s+до\s+(?P<num>{_NUMBER})\s*СП)?", flags=re.IGNORECASE),
)
"""«поменял отложку», «снова поменял отложку», «поменял отложку и ТФ на 4H» (8751), «вернул отложку с
новыми параметрами» (8732), «поменял параметры добора и увеличил объем добора до 3 СП» (8774): the
pending is replaced — the broker does cancel + place (O17, READY-1); a re-placement under a withdrawn
deal re-activates it (LEDGER-1)."""
CANCEL = (
    re.compile(r"\b(?:снял|убрал)\s+(?:эту\s+)?отложку\b", flags=re.IGNORECASE),
    re.compile(r"\bэту\s+отложку\s+(?:тоже\s+)?снял\b", flags=re.IGNORECASE),
)
"""«снял (эту) отложку», «эту отложку тоже снял», «убрал отложку» (8706, 8716, 8782, 8786, 8788, 8971,
9200): cancel-only, nothing is re-placed (O17, READY-2)."""
MARKET_ENTRY = (re.compile(r"\b(?:зашел|вошел)\s+по\s+текущим\b", flags=re.IGNORECASE),)
"""A hand entry at market stated alone (FACT-14)."""
BULK_CANCEL = (
    re.compile(r"\bвсе\s+оставшиеся\s+отложки\b.*\bснял\b", flags=re.IGNORECASE),
    re.compile(r"\bснял\s+все\s+оставши\w*\s+отложки\b", flags=re.IGNORECASE),
)
"""«⚠️ ВСЕ оставшиеся отложки пока что снял» (9001), «Снял все оставшиеся отложки, которые не
откупились» (9046): every open pending is cancelled — a scope, not a deal (O23, LEDGER-12, RES-12)."""
COMMODITY_EXCLUSION = (re.compile(r"\bкроме\s+товарки\b", flags=re.IGNORECASE),)
"""«* Кроме товарки» (9001): the commodity deals are spared (O23, FACT-13)."""

# ---- what a clause without an entry family is -----------------------------------------------------------------

POSITION_GRAMMAR = (
    re.compile(r"\bзакры\w*", flags=re.IGNORECASE),
    re.compile(r"\bвы[шж]ел\w*|\bвышл\w*|\bвыход\w*|\bвыйти\b|\bвыхожу\b|\bвыходить\b|\bпересиживать\b", flags=re.IGNORECASE),
    re.compile(r"\bвылетел\w*|\bвыбил\w*|\bвыбило\b", flags=re.IGNORECASE),
    re.compile(r"\bзацепил\w*|\bзацепило\b", flags=re.IGNORECASE),
    re.compile(r"\bударил\w*|\bпрошил\w*|\bотскочил\w*", flags=re.IGNORECASE),
    re.compile(r"\bзафиксировал\w*", flags=re.IGNORECASE),
    re.compile(r"\bтейк\w*|\bТП\w*", flags=re.IGNORECASE),
    re.compile(r"\bстоп\w*|\bСЛ\b|\bСТ\b|\bБУ\b|\bГП\b", flags=re.IGNORECASE),
    re.compile(r"\bпрофит\w*|\bубыт\w*|\bминус\b|\bноль\b|\bнол\w*", flags=re.IGNORECASE),
    re.compile(r"\bпоз[аыу]\w*", flags=re.IGNORECASE),
    re.compile(r"\bостат\w*", flags=re.IGNORECASE),
    re.compile(r"\bполовин\w*|\bтреть\b|\bтрети\b|\bтретью\b|\bдолю\b", flags=re.IGNORECASE),
    re.compile(r"\b\d+\s*/\s*\d+\b"),
    re.compile(r"\bраздел\w*|\bразбил\w*", flags=re.IGNORECASE),
    re.compile(r"\bравн\w*\s+тейк\w*|\bподнял\w*", flags=re.IGNORECASE),
    re.compile(r"\bлимитк\w*", flags=re.IGNORECASE),
    *TAKE_DEFERRED_WORDS,
)
"""Phase 4b's vocabulary — takes, stops, exits, shares: recognized here only to tell a position
message from a remark. Such a clause is ``UNHANDLED`` with the note ``position_grammar_pending``."""
PRAISE = (
    re.compile(r"\bготово\b|\bготов\b", flags=re.IGNORECASE),
    re.compile(r"\bсделка\s+(?:полностью\s+)?закрыт\w*", flags=re.IGNORECASE),
    re.compile(r"\bсняли\b|\bwell\s+done\b", flags=re.IGNORECASE),
    re.compile(r"[✔✅]"),
)
"""Retrospective praise and completion remarks (O16, LEDGER-7, NOSIG-5): commentary, never a close."""
UNHANDLED_INSTRUCTIONS = (
    re.compile(r"^\s*отмена\b", flags=re.IGNORECASE),
    re.compile(r"^\s*откупа\w*", flags=re.IGNORECASE),
)
"""«Отмена, откупаю все это обратно» (9165, 9166; O7): outside the standard set — ignored with the
note that the message was not processed (NOSIG-2), never guessed into a re-entry."""
REMARKS = (
    re.compile(r"\bсредн\w*\s+(?:ТВХ|вход\w*|цен\w*)", flags=re.IGNORECASE),
    re.compile(r"\bоживает\b|\bоживать\b|\bактуальны\b", flags=re.IGNORECASE),
    re.compile(r"\bпо\s+товарке\b", flags=re.IGNORECASE),
)
"""Status remarks under a tag — the author's average entry (8806, O10), «монеро оживает» (9185), «BNB тоже
начинает оживать» (9190), the review's «По товарке - #xaut_l_2 и #xag_l_3» (9173): information, no
instruction (FACT-9, NOSIG-1). A tagged clause of no family and
none of these is an instruction the dictionary does not hold: UNHANDLED, kept in the note (O4, scope 6)."""
ACTION_OPENERS = (re.compile(r"^\s*(?:закрыл\w*|вы[шж]ел\w*|купил\w*|продал\w*|откупил\w*|поставил\w*|снял\w*|убрал\w*|зашел\w*|вошел\w*)\b", flags=re.IGNORECASE),)
"""A clause that opens with a first-person deal verb and names no tag (9277: «Закрыл все оставшиеся
лонги, КРОМЕ …»): an instruction of Phase 4b's — carried as pending, never read as a market remark."""

ACTION_REPORTS = (
    re.compile(r"\bзакрыл\w*|закрылс\w*|вы[шж]ел\w*|вылетел\w*|выбил\w*|выбило\b|зацепил\w*|зацепило\b|ударил\w*|прошил\w*|зафиксировал\w*|закрываю\b|выхожу\b|разделил\w*|разбил\w*", flags=re.IGNORECASE),
)
"""A leftover that reports a deal event in the first person — «закрыл тейк», «вышел около ноля» —
is Phase 4b's position grammar pending beside the entry fact; a remark in the conditional or the
future («будет с быстрым выходом») is prose and is dropped (FACT-18)."""
PLAN_REPORTS = (
    re.compile(r"\bтейк\w*|\bТП\w*|\bподнял\w*", flags=re.IGNORECASE),
)
"""A leftover that states a take plan — «(на равных 2 тейка)» (8752), «На остаток поднял тейк» (FACT-5) —
is Phase 4b's too: pending beside the entry fact, never dropped as prose (the 8843 rule, FACT-17)."""

_PRIORITY: dict[str, int] = {
    "cancel_market": 6, "add": 5, "fill": 5, "new_pending": 5, "cancel_bound": 5, "change": 4, "cancel": 4, "market_entry": 1, "bulk_cancel": 5,
}


@dataclass(frozen=True)
class Reading:
    """One family found in a clause: where, and what it states."""

    family: Family
    start: int
    end: int
    targets: Target = "own"
    timeframe: str | None = None
    size_sp: Fraction | None = None
    price: Decimal | None = None
    zone: Zone | None = None
    excludes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Scan:
    readings: tuple[Reading, ...]
    leftovers: tuple[tuple[int, str], ...]
    """The text no family covers: ``(position, text)``, so a note keeps its place in the message."""


def _reading(family: Family, pattern: re.Pattern[str], match: re.Match[str], targets: Target = "own") -> Reading:
    groups = match.groupdict()
    zone: Zone | None = None
    if "adj" in groups and groups["adj"]:
        color, plural = ZONE_FORMS[groups["adj"].lower()]
        zone = Zone(color=color, plural=plural and groups["number"].lower() == "ям")
    elif family == "change" and "добора" in match.group(0):
        zone = Zone(color=None)  # «поменял параметры добора» (8774): the deal's add zones, no color named
    return Reading(
        family=family,
        start=match.start(),
        end=match.end(),
        targets=targets,
        timeframe=timeframe(groups.get("tfword")) or timeframe_word(groups.get("word")),
        size_sp=size(groups["num"]) if groups.get("num") else None,
        price=price(groups["num"]) if family == "cancel_market" and groups.get("num") else None,
        zone=zone,
    )


# The family tables and the tags each acts on: the clause's own tags, the tags listed after it, or no
# deal at all (a scope).
_FAMILIES: tuple[tuple[Family, tuple[re.Pattern[str], ...], Target], ...] = (
    ("cancel_market", CANCEL_MARKET, "own"),
    ("add", ADD, "own"),
    ("fill", FILL, "own"),
    ("new_pending", NEW_PENDING, "listed"),
    ("cancel_bound", CANCEL_BOUND, "listed"),
    ("change", CHANGE, "own"),
    ("cancel", CANCEL, "own"),
    ("bulk_cancel", BULK_CANCEL, "none"),
    ("market_entry", MARKET_ENTRY, "own"),
)
_PATTERNS: tuple[tuple[Family, re.Pattern[str], Target], ...] = tuple(
    (family, pattern, targets) for family, patterns, targets in _FAMILIES for pattern in patterns
)


def scan(clause: str) -> Scan:
    """Every family the clause states, in text order, with the overlaps resolved in favor of the
    more specific family; and the text no family covers, clause line by clause line."""
    found: list[Reading] = []
    for family, pattern, targets in _PATTERNS:
        for match in pattern.finditer(clause):
            found.append(_reading(family, pattern, match, targets))
    chosen: list[Reading] = []
    for reading in sorted(found, key=lambda reading: (-_PRIORITY[reading.family], reading.start, -(reading.end - reading.start))):
        if all(reading.end <= kept.start or reading.start >= kept.end for kept in chosen):
            chosen.append(reading)
    chosen.sort(key=lambda reading: reading.start)
    leftovers: list[tuple[int, str]] = []
    position = 0
    for reading in chosen:
        if clause[position : reading.start].strip():
            leftovers.append((position, clause[position : reading.start].strip()))
        position = reading.end
    if clause[position:].strip():
        leftovers.append((position, clause[position:].strip()))
    return Scan(readings=tuple(chosen), leftovers=tuple(leftovers))


def has_position_grammar(text: str) -> bool:
    return any(pattern.search(text) for pattern in POSITION_GRAMMAR)


def is_praise(text: str) -> bool:
    """A remark of praise or completion only (O16): nothing of it is an instruction."""
    words = [word for word in re.split(r"[\s,.!?:;()•-]+", text) if word]
    content = [word for word in words if not any(pattern.search(word) for pattern in PRAISE)]
    return bool(words) and not content


def starts_with_praise(text: str) -> bool:
    return bool(PRAISE[0].match(text.strip()))


def is_unhandled_instruction(text: str) -> bool:
    return any(pattern.search(text) for pattern in UNHANDLED_INSTRUCTIONS)


def is_remark(text: str) -> bool:
    return any(pattern.search(text) for pattern in REMARKS)


def opens_with_action(text: str) -> bool:
    return any(pattern.search(text) for pattern in ACTION_OPENERS)


def without_praise(text: str) -> str:
    """The text with its praise and completion phrases removed (NOSIG-5: they are notes, not actions)."""
    bare = text
    for pattern in PRAISE:
        bare = pattern.sub(" ", bare)
    return re.sub(r"[ \t]{2,}", " ", bare)


def reports_action(text: str) -> bool:
    """Whether a leftover reports a deal event or a take plan (Phase 4b's grammar) rather than a remark."""
    return any(pattern.search(text) for pattern in (*ACTION_REPORTS, *PLAN_REPORTS))


def reports_plan(text: str) -> bool:
    """Whether a leftover states a take plan (Phase 4b's FACT-5 grammar)."""
    return any(pattern.search(text) for pattern in PLAN_REPORTS)



__all__ = [
    "ADD",
    "BULK_CANCEL",
    "CANCEL",
    "CANCEL_BOUND",
    "CANCEL_MARKET",
    "CHANGE",
    "COMMODITY_EXCLUSION",
    "FILL",
    "MARKET_ENTRY",
    "NEW_PENDING",
    "POSITION_GRAMMAR",
    "PRAISE",
    "Reading",
    "Scan",
    "UNHANDLED_INSTRUCTIONS",
    "has_position_grammar",
    "is_praise",
    "is_remark",
    "is_unhandled_instruction",
    "opens_with_action",
    "reports_action",
    "reports_plan",
    "without_praise",
    "scan",
    "starts_with_praise",
]
