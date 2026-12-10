"""The position lifecycle under a tag (FACT-5, FACT-6, FACT-7, FACT-8): takes, take-plan changes, stops,
stop-outs, manual and bulk exits, corrections — and the remarks that accompany them.

Every family is a table of phrases read line by line; ``scan`` finds them all in a clause, in the text's
order, and leaves the rest of each line as prose. What the text states is carried as it states it and
nothing is inferred: the share in its own basis (O2: «треть» is 1/3 of the original, «половину остатка» a
share of the remainder), the price from the text when it names one and an unresolved chart level when it
does not (O8), market execution only where the text makes the close manual («вручную», «руками», «по
текущим» — O9, O21) or where the trader describes the close by its result (O21); a take the text does not
price is at market all the same, at the chart's current price (O37). A close that names a take of the plan
says so on its reading («первый тейк закрыл вручную», «у последнего тейка, закрыл его руками»): a close by
hand that names no take leaves the plan standing (O38).

The grammatical subject decides a stop-out from a manual close (LEDGER-9, O15, O21): «оставшаяся треть
вылетела в БУ», «эта … вышла в ноль» — the position is the subject, the stop fired (``STOP_OUT``); «вышел
в ноль», «закрыл около ноля» — the trader is the subject, a close at market (``EXIT``). Retrospective
praise and completion remarks («Сделка закрыта ✔», «Готово», «Well Done», «Тем не менее, бОльшая часть
сделка закрыта с профитом») are dropped from the facts and never become a second close (O16, LEDGER-7,
NOSIG-5); a line that sums the trade up («Учитывая профит сверху в общем закрыл около ноля») is the same
retrospect and yields nothing. A size stated as an aside («в сделке было 2СП») is a ``size_note``, a
remark that reconciles the position («на руках осталась половина») a ``reconciliation_note``, a report of
what happened earlier («Вчера закрылся …») a ``late_report`` — markers, never instructions.

Bulk exits state their scope as the text gives it: the clause's own tags (``EXIT`` per target), the tags
listed after «кроме:», or bare tickers after «КРОМЕ:» (O7 — the profile maps each to the latest open deal
the ledger holds under the ticker and records the mapping on the scope). A correction («извиняюсь, это #vet_l_5, а не #neo_l_3»)
is a ``RETRACTION`` of the replied-to message, re-attributed to the right tag (FACT-8).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from typing import Literal

from analyst.domain.signals.values import (
    Share,
    ShareOfOriginal,
    ShareOfRemainder,
    WholeRemainder,
)
from analyst.domain.signals.vocabulary import Marker, Side, StopBasis
from analyst.profiles.mozart.text import price

_NUM = r"\d+(?:[.,]\d+)?"
_FRACTION_WORDS = "треть|третью|трети|половин[ауы]|четверт[ауь]|четверть"
_SHARE = rf"(?:{_NUM}\s*/\s*{_NUM}|{_NUM}\s*%|{_FRACTION_WORDS})"

Family = Literal["take", "exit", "stop_out", "plan", "stop_set", "stop_suppress", "bulk_exit"]
PlanChange = Literal["set", "split", "equal", "raise"]
MessageMarker = Literal["size_note", "reconciliation_note", "late_report"]
"""The markers a message states about its own facts (RES-8, §6.3)."""

# ---- what accompanies an action and is never one ---------------------------------------------------------------

PRAISE = (
    re.compile(r"\bготово\b|^\s*готов\b", flags=re.IGNORECASE | re.MULTILINE),
    re.compile(r"\bсделк[аиу]\s+(?:(?:полностью|на\s+\d+(?:[.,]\d+)?\s*СП)\s+)*закрыт\w*[^.]*", flags=re.IGNORECASE),
    re.compile(r"\bвся\s+сделк[аи]\s+закрыт\w*[^.]*", flags=re.IGNORECASE),
    re.compile(r"\bсняли\b[^.]*", flags=re.IGNORECASE),
    re.compile(r"\bwell\s+done\b", flags=re.IGNORECASE),
    re.compile(r"[✔✅]\ufe0f?"),
    re.compile(r"\bздесь\s+почти\s+вся\s+сделка\s+закрыта[^.]*", flags=re.IGNORECASE),
    re.compile(r"\bсверху\s+получилось\s+снять[^.]*", flags=re.IGNORECASE),
    re.compile(r"\bтем\s+не\s+менее,?\s*бОльшая\s+часть\s+сделк[аи]\s+закрыта[^.]*", flags=re.IGNORECASE),
)
"""Retrospective praise and completion remarks (O16, LEDGER-7, NOSIG-5): commentary, never a close."""
RETROSPECTIVE = (
    re.compile(r"^(?:учитывая|с\s+учетом|суммарно|в\s+итоге|итог\w*|в\s+общем)\b", flags=re.IGNORECASE),
    re.compile(r"\bполучилось\b", flags=re.IGNORECASE),
)
"""A line that sums the trade up rather than acting: no fact comes from it (LEDGER-7)."""
SIZE_NOTE = re.compile(rf"(?:в\s+сделке\s+(?:было\s+)?)?(?<![+\-−\d.])(?P<num>{_NUM})\s*СП\b", flags=re.IGNORECASE)
"""A size stated as an aside — «В сделке 2 СП», «(в сделке было 2СП)», «на 2 СП» — not an instruction (RES-11); a
signed figure in СП («-0.08 СП», «+1.5 СП») is a result, not a size."""
_SIZE_INSTRUCTION_NOUNS = ("покупк", "отложк", "добор", "добер", "добав", "вход", "лимитк", "малин")
SIZE_LEAD = re.compile(r"по\s+(?:этой\s+)?(?:покупке|отложке|добору|входу)\s+(?:ещ[её]\s+)?(?:на|до)\s+|объем\s+\w+\s+до\s+", flags=re.IGNORECASE)
"""The lead of a size that is an entry instruction's own — «по этой покупке на 3 СП», «объем добора до 3 СП»."""
SIZE_NOTE_PREFIX = re.compile(rf"(?:{'|'.join(_SIZE_INSTRUCTION_NOUNS)})\w*\s+(?:ещ[её]\s+)?(?:на|до)?\s*$", flags=re.IGNORECASE)
"""A size that belongs to an entry instruction («по этой покупке на 3 СП», «объем добора до 3 СП») is not an aside."""
RECONCILIATION = re.compile(r"на\s+руках\s+остал\w*[^,.;]*", flags=re.IGNORECASE)
"""«на руках осталась половина»: a remark that reconciles the position, not an action (9067)."""
LATE_REPORT = (
    re.compile(r"\b(?:вчера|позавчера)\b", flags=re.IGNORECASE),
    re.compile(r"\b\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b", flags=re.IGNORECASE),
)
"""«Вчера закрылся …», «Откупилось 4 мая»: the result reports what happened earlier (RES-10, O26). A date inside a
comparison («объемом чем позавчера») is prose and marks nothing: the word must share its line with the event."""
_REPORTED_EVENT = re.compile(r"откупил\w*|закрыл\w*|закрылся|вышел\w*|вылетел\w*|выбил\w*|ударил\w*|прошил\w*|зацепил\w*", flags=re.IGNORECASE)


def _late_report(text: str) -> bool:
    """A time word right beside the event it dates — «Вчера закрылся …», «Откупилось 4 мая» — reports the past; a date
    the prose compares against («… чем позавчера», «от реверса 28 мая») dates nothing here (RES-10)."""
    for word in LATE_REPORT:
        for found in word.finditer(text):
            near = text[max(0, found.start() - 16) : found.end() + 8]
            if _REPORTED_EVENT.search(near):
                return True
    return False


CONTESTED = re.compile(r"\bактуальны\b", flags=re.IGNORECASE)
"""«Оба ранее поставленных тейка актуальны» beside a stop-out: the text supports more than one reading (UNC-6)."""
REMARKS = (
    re.compile(r"\bсредн\w*\s+(?:ТВХ|вход\w*|цен\w*)", flags=re.IGNORECASE),
    re.compile(r"\bоживает\b|\bоживать\b|\bактуальны\b", flags=re.IGNORECASE),
    re.compile(r"\bпо\s+товарке\b", flags=re.IGNORECASE),
    re.compile(r"\bсделк[аи]\s+открыт\w*|\bтам\s+пока\b", flags=re.IGNORECASE),
    re.compile(r"\bбез\s+изменений\b", flags=re.IGNORECASE),
)
"""Status remarks under a tag — the author's average entry (8806, O10), «монеро оживает» (9185), «оба … ТП
актуальны» (9176), «верхний ТП без изменений» (8882), the review's «По товарке - …» (9173), «по #neo_l_3 сделка
открыта, там пока без фиксаций и без БУ» (8921, O10): information, no instruction (FACT-9, NOSIG-1)."""

# ---- the families -------------------------------------------------------------------------------------------------

_BU = r"(?:БУ|ГП)"
"""The channel's two spellings of breakeven as a word a suppression names: БУ and ГП (O3, O42)."""
_STOP_WORD = r"(?:БУ|ГП|гарантированный\s+профит|безубыток)"
"""The words a stated stop is read by: БУ (breakeven) and ГП, «гарантированный профит» (guaranteed profit — a
fixed stop with a basis of its own, which may stand above the entry and is never a trigger stop, O42)."""
SUPPRESS = (
    re.compile(rf"стоп\s+в\s+{_BU}\s+пока\s+(?:что\s+)?не\s+перевожу", flags=re.IGNORECASE),
    re.compile(rf"(?:пока\s+(?:что\s+)?)?без\s+{_BU}\b(?:\s+пока\s+(?:что)?)?", flags=re.IGNORECASE),
)
"""«Стоп в БУ пока что НЕ перевожу», «Без БУ пока что», «Пока что без БУ», «без БУ»: take now, do not move to BU
(O3, O19-A). Read before the plain «Стоп в БУ» it contains."""
STOP_SET = (
    re.compile(rf"стоп\s+(?:сразу\s+)?в\s+(?P<stop>{_STOP_WORD})(?:\s+здесь)?(?:,?\s+на\s+(?P<num>{_NUM})\s*\$)?", flags=re.IGNORECASE),
    re.compile(rf"стоп\s+(?:перевел|стоит)\s+в\s+(?P<stop>{_STOP_WORD})", flags=re.IGNORECASE),
    re.compile(rf"(?P<stop>{_STOP_WORD})\s+на\s+(?P<num>{_NUM})\s*\$?\s*имеется\s*в\s*виду", flags=re.IGNORECASE),
)
"""«Стоп в БУ», «Стоп сразу в БУ», «стоп перевел в БУ», «Стоп стоит в БУ», «Стоп в БУ здесь» — fixed at the entry,
the engine resolves it (FACT-15, PIN-4); «Стоп в БУ, на 64330$», «БУ на 86230 имеется ввиду» — fixed at the stated
price, a follow-up that fixes the price of an earlier BU (8703). «ГП» and «гарантированный профит» are a fixed
stop with a basis of its own, never resolved at the entry and never a trigger stop (O42)."""
PLAN = (
    re.compile(r"(?:разделил|разбил)\s+тейк\s+пополам", flags=re.IGNORECASE),
    re.compile(r"разделил\s+на\s+(?P<n>\d+)\s+тейк\w*", flags=re.IGNORECASE),
    re.compile(r"(?:выставил|поставил|сделал)\s+(?P<n>\d+)\s+(?:равных\s+)?тейк\w*", flags=re.IGNORECASE),
    re.compile(r"на\s+равных\s+(?P<n>\d+)\s+тейк\w*", flags=re.IGNORECASE),
    re.compile(r"(?:последний\s+)?(?:ТП|тейк)\s+поднял\s+повыше", flags=re.IGNORECASE),
    re.compile(r"(?:поднял|поставил)\s+(?:тейк|ТП)\s+повыше", flags=re.IGNORECASE),
    re.compile(rf"(?:тейк|ТП)\s+(?:на|-)\s*(?P<num>{_NUM})\s*\$", flags=re.IGNORECASE),
    re.compile(rf"ставлю\s+тейк(?:\s+-\s*(?P<num>{_NUM})\s*\$)?", flags=re.IGNORECASE),
)
"""Take-plan changes (FACT-5): «разделил / разбил тейк пополам» and «разделил на N тейков» — one take becomes
N, each an N-th of the split take's share (O13a: «это разделил на 2 тейка», 8763, is the split of the take the
message replies to); «выставил 2 равных тейка», «(на равных 2 тейка)», «на остаток сделал 2 тейка» — equal shares
of the position (O13); «поднял / поставил тейк (ТП) повыше» — raised, the price on the chart (O8); «На остаток
тейк на 103890$», «На остаток ставлю тейк - 77690$» — set at the stated price."""
_INDEX: dict[str, int | None] = {
    "первый": 1, "первого": 1, "первому": 1, "первую": 1,
    "второй": 2, "второго": 2, "второму": 2, "вторую": 2,
    "третий": 3, "третьего": 3, "третьему": 3, "третью": 3,
    "последний": None, "последнего": None, "последнему": None, "последнюю": None,
    "финальный": None, "финального": None, "финальному": None, "финальную": None,
    "единственный": None, "единственного": None, "единственному": None, "единственную": None,
}
"""The take an index names, 1-based; «последний / финальный / единственный» leave it to the plan's remaining take."""
_INDEX_WORD = "|".join(_INDEX)
_TAKE_VERBS = r"(?:закрыл\w*|закрыт\w*|закрылся|закрыло|прошил\w*|ударил\w*|зацепил\w*)"
TAKE_LEVEL = (
    re.compile(rf"(?P<idx>{_INDEX_WORD})?\s*(?:тейк\w*|ТП)\s+{_TAKE_VERBS}", flags=re.IGNORECASE),
    re.compile(rf"{_TAKE_VERBS}\s+(?:ровно\s+)?в\s+(?P<idx>{_INDEX_WORD})?\s*(?:тейк\w*|ТП)", flags=re.IGNORECASE),
    re.compile(rf"{_TAKE_VERBS}\s+(?P<idx>{_INDEX_WORD})?\s*(?:тейк\w*|ТП)", flags=re.IGNORECASE),
    re.compile(rf"у\s+(?P<idx>{_INDEX_WORD})\s+тейка,?\s+закрыл\s+его\s+(?P<manual>вручную|руками)", flags=re.IGNORECASE),
)
"""A close that names a take: «закрыл тейк», «закрыл первый / второй / финальный / последний тейк», «закрыт первый
тейк», «закрылся единственный тейк», «прошил / ударил в финальный тейк», «зацепил последний тейк» — the plan's take
it names, at market at the current price the text does not state (O37); «первый тейк закрыл вручную», «у последнего
тейка, закрыл его руками» — by hand: that take's level is cancelled and no other (O9, O38)."""
_REMAINDER = rf"(?:остат\w*|(?:оставш\w+\s+|последн\w+\s+)?(?:{_SHARE}))"
"""What a stop-out's verb may name: the remainder, or a share of it — «остатки», «последнюю треть»."""
STOP_OUT = (
    re.compile(rf"(?P<pre>оставш\w+\s+)?(?P<share>{_SHARE})?\s*(?:вылетел\w*|улетел\w*)\s+(?P<after>{_REMAINDER}\s+)?в\s+БУ", flags=re.IGNORECASE),
    re.compile(rf"(?P<pre>оставш\w+\s+)?(?P<share>{_SHARE})?\s*(?:выбил|выбило|выбила)\s+(?P<after>{_REMAINDER}(?=\s+в\s+БУ)|в\s+БУ|остат\w*)", flags=re.IGNORECASE),
    re.compile(r"(?:эта|эту|поз\w*|сделк\w*|лонг\w*|шорт\w*)\s+(?:тоже\s+|также\s+|наконец-то\s+|спустя\s+долгое\s+время\s+)*(?:вышла|вышел)\s+в\s+ноль", flags=re.IGNORECASE),
    re.compile(r"\bвышла\s+в\s+ноль", flags=re.IGNORECASE),
)
"""The stop closed the remainder (O15): «выбил / выбило остатки в БУ», «оставшаяся треть вылетела в БУ», «эта … вышла в
ноль» — the position is the subject (LEDGER-9). «шанс что выбьет БУ» is a future hypothesis and never matches."""
_TRADER_VERB = re.compile(r"(?P<verb>закрыл\b|закрылся|зафиксировал\w*|вышел\w*|выхожу|закрываю)", flags=re.IGNORECASE)
"""The trader's own close verbs, first person: «закрыл», «зафиксировал», «закрылся», «вышел», «выхожу», «закрываю»;
«закрыли» (they closed) and «закрыло» (it closed) are other subjects."""
_NEGATED = re.compile(r"не\s+$", flags=re.IGNORECASE)
_SHARE_OBJECT = re.compile(
    rf"(?:ещ[её]\s+)?(?:(?P<pre>оставш\w+|последн\w+|втор\w+)\s+)?(?P<share>{_SHARE})(?:\s+(?P<post>поз\w*|остатка|оставшегося|лонга))?",
    flags=re.IGNORECASE,
)
"""The share a close names: «2/3», «75%», «треть», «половину», with its prefixes — «еще», «оставшуюся», «последнюю»,
«вторую» — and what it is a share of: «позы» (the original), «остатка / оставшегося» (the remainder, O2)."""
_WHOLE_OBJECT = re.compile(r"(?:(?<!\w)(?:весь|всего|этот|этого|этой)\s+)?(?<!\w)(?:остат\w+|все|всё|шорт\w*|лонг\w*|поз\w*|сделк\w*|хэдж\w*|эти|этих|обе|оба|их|его)\b", flags=re.IGNORECASE)
"""What a manual close names when it names no share: the remainder, everything, the position, the listed ones — whole
words only («достаточно» is not «остаток»)."""
_PNL = re.compile(
    r"в\s+ноль|около\s+нол\w*|(?:микро|мини)-?(?:убыток|профит|минус)|(?:небольш\w+|небольшой)\s+(?:минус|убыток)"
    r"|(?:с|в)\s+(?:небольшим\s+|небольшом\s+)?убытк\w*|в\s+минус|остаточн\w+\s+профит|текущий\s+профит|оставшийся\s+профит|в\s+профит",
    flags=re.IGNORECASE,
)
"""How the trader describes a manual close by its result (O21): «в ноль», «около ноля», «в микро-убыток (-0.08 СП)»,
«в микро-профит», «в небольшой минус», «с небольшим убытком», «в остаточный профит», «в текущий профит»."""
_MANUAL = re.compile(r"по\s+текущей\s+цене|по\s+т(?:ек|к)ущ\w*|вручную|руками", flags=re.IGNORECASE)
"""The words that make a close manual: at market (O9, O21). The channel's own slip «по ткущим» reads the same."""
_PRICE = re.compile(r"по\s+(?P<num>\d+(?:[.,]\d+)?)\s*(?P<sign>\$)?", flags=re.IGNORECASE)
"""«по 97000$», «по 0.0197»: the price the text states for the close (FACT-10, origin text) — a bare integer without
the sign is no price («по 2 тейка»)."""
_APPROXIMATE = re.compile(rf"~\s*(?P<num>{_NUM})\s*\$", flags=re.IGNORECASE)
"""«(~87900$)»: a reference price the text states approximately (RES-3)."""
BULK_SCOPE = re.compile(
    r"(?P<verb>закрыл\w*|вышел\w*)\s+(?:из\s+)?вс[её](?:х)?\s+(?:оставшиеся\s+)?(?P<side>лонг\w*)\s*,?\s*кроме\s*:?\s*(?P<list>[^\n]*)$",
    flags=re.IGNORECASE | re.MULTILINE,
)
"""«Вышел из всех лонгов, кроме:» with the tags listed after the clause, «Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH,
BNB, …» with bare tickers (O7): every open long except the named ones — a scope, not a deal (RES-12)."""
LIST_SEPARATOR = re.compile(r"\s*(?:,|и)\s*", flags=re.IGNORECASE)
_KEPT_ITEM = r"(?:#[A-Za-z0-9]+_[ls]_\d+|[A-Za-z0-9]{1,10})"
"""One name a «оставил только …» list may hold: a whole tag (#btc_s_6) or a bare ticker (ICP), as BULK_SCOPE's
lists are — never a pronoun, a share or a count."""
KEEP_ONLY = re.compile(
    rf"(?:^|(?<=\s))из\s+(?:(?P<latest>последних)\s+)?(?P<set>(?:хэдж-)?(?P<side>лонгов|шортов))\s+(?P<verb>оставил|оставляю)\s+только\s+(?P<list>{_KEPT_ITEM}(?:\s*(?:,|и)\s*{_KEPT_ITEM})*)[.!]?[ \t]*$",
    flags=re.IGNORECASE | re.MULTILINE,
)
"""«Из последних лонгов оставил только ICP» (9025), «Из хэдж-шортов оставляю только #btc_s_6» (8940): of the
side's open positions only the listed stay open — every other open long, or hedge short, is closed (O7, on the
owner's «массовый выход - да, по последним состояниям»): a scope of the side minus the listed, not a status remark.

The family is exactly what those two messages are, and nothing wider (the MUSA-14 review): «из» opens it, the set
is named in the genitive plural — лонгов, шортов, хэдж-шортов — with «последних» as its only qualifier, the verb
is «оставил» or «оставляю», and the kept list is whole tags or bare tickers that end their line (a sentence-final
point may follow). Anything else
is not this family and falls through to today's path: a remark on one deal in the singular («лонг оставил только
один тейк», «от лонга оставил только половину»), a conditional («хэдж-шорт оставляю только если …», which yields
no fact — FACT-18), a pronoun for the kept deal («из хэдж-шортов оставляю только его») — never a bulk exit that
closes a side (FACT-9, O4: never guessed into a deal action)."""
RETRACTION = re.compile(r"^извиняюсь,?\s+это\s+(?P<new>#\w+?),?\s+а\s+не\s+(?P<old>#\w+?)\s*[.!]?$", flags=re.IGNORECASE)
"""«извиняюсь, это #vet_l_5, а не #neo_l_3» (8920, a reply to 8915): the replied-to message's facts are withdrawn and
re-attributed to the right tag (FACT-8)."""
POSITION_WORDS = (
    re.compile(r"\bзакры\w*|\bзафиксировал\w*", flags=re.IGNORECASE),
    re.compile(r"\bвы[шж]ел\w*|\bвышл\w*|\bвыхожу\b|\bзакрываю\b", flags=re.IGNORECASE),
    re.compile(r"\bвылетел\w*|\bвыбил\w*|\bвыбило\b|\bулетел\w*", flags=re.IGNORECASE),
    re.compile(r"\bзацепил\w*|\bзацепило\b", flags=re.IGNORECASE),
    re.compile(r"\bударил\w*|\bпрошил\w*", flags=re.IGNORECASE),
    re.compile(r"\bтейк\w*|\bТП\b", flags=re.IGNORECASE),
    re.compile(r"\bстоп\w*|\bСЛ\b|\bСТ\b|\bБУ\b|\bГП\b", flags=re.IGNORECASE),
    re.compile(r"\bпоз[аыу]\w*", flags=re.IGNORECASE),
    re.compile(r"\bостат\w*", flags=re.IGNORECASE),
    re.compile(rf"\b{_FRACTION_WORDS}\b|\bдолю\b", flags=re.IGNORECASE),
    re.compile(r"\b\d+\s*/\s*\d+\b"),
    re.compile(r"\bраздел\w*|\bразбил\w*", flags=re.IGNORECASE),
    re.compile(r"\bравн\w*\s+тейк\w*|\bподнял\w*", flags=re.IGNORECASE),
)
"""The position vocabulary, recognized only to tell a position message from a remark: a clause that carries it and
reads into no family is ``UNHANDLED`` — «зацепило )», a bare «без БУ» with no take (O4, O3)."""


@dataclass(frozen=True)
class Reading:
    """One family found in a clause: where, and what it states."""

    family: Family
    start: int
    end: int
    share: Share | None = None
    manual: bool = False
    price: Decimal | None = None
    approximate: bool = False
    index: int | None = None
    change: PlanChange | None = None
    count: int = 1
    side: Side | None = None
    excludes: tuple[str, ...] = ()
    scope_listed: bool = False
    """A «кроме:» whose exceptions are the tags listed after the clause (the segment's listed tags)."""
    markers: tuple[Marker, ...] = ()
    notes: tuple[str, ...] = ()
    names_take: bool = False
    """A take that names a take of the plan — by its index, or as the remaining one — beside a share it may state."""
    stop_basis: StopBasis | None = None
    """The basis a stated stop names: ``breakeven`` (БУ) or ``guaranteed_profit`` (ГП — O42)."""
    scope_unclear: bool = False
    """A bulk instruction whose set the text narrows without naming it («из последних лонгов»): which of the
    side's open positions are meant is not said, and the engine resolves no target (O33)."""


PositionReading = Reading
"""A reading of the position families, for the profile's signatures."""


@dataclass(frozen=True)
class Scan:
    """What a clause states of the position lifecycle."""

    readings: tuple[Reading, ...] = ()
    leftovers: tuple[tuple[int, str], ...] = ()
    """The prose no family covers: ``(position, text)``, so the profile can mark it dropped."""
    markers: tuple[MessageMarker, ...] = ()
    """Markers the message states about its own facts: ``size_note``, ``reconciliation_note``, ``late_report``."""
    closing_markers: tuple[MessageMarker, ...] = ()
    """Of those, the ones that describe the position — ``size_note``, ``reconciliation_note`` — for the closes alone."""
    praise: tuple[str, ...] = ()
    unparsed: tuple[str, ...] = ()
    """Lines of the position vocabulary that no table reads: UNHANDLED with the message kept in the note (O4)."""
    suppress_only: bool = False
    """A «без БУ» with no take in the message: nothing is suppressed (O3) — UNHANDLED with a note."""


@dataclass(frozen=True)
class _Line:
    readings: tuple[Reading, ...] = ()
    prose: str = ""
    markers: tuple[MessageMarker, ...] = ()
    praise: tuple[str, ...] = ()
    has_close: bool = False
    suppress: bool = False
    remark: bool = False
    """A line that only sums the trade up: dropped whole, prose and all (LEDGER-7)."""


def _share(text: str | None) -> Fraction | None:
    """The fraction a share phrase states: «2/3», «75%», «треть», «половину» (O2)."""
    if text is None:
        return None
    text = text.strip()
    if "/" in text:
        left, right = text.split("/", 1)
        return Fraction(int(left), int(right))
    if text.endswith("%"):
        return Fraction(Decimal(text[:-1].strip().replace(",", "."))) / 100
    word = text.lower()
    if word.startswith("трет"):
        return Fraction(1, 3)
    if word.startswith("четверт"):
        return Fraction(1, 4)
    return Fraction(1, 2)


def _mask(text: str, start: int, end: int) -> str:
    return text[:start] + " " * (end - start) + text[end:]


def _content(text: str) -> bool:
    return bool(re.search(r"[^\W\d_]", text)) and bool(re.sub(r"[\s,.;:()\-—–…•]+", "", text))


def _index(word: str | None) -> int | None:
    return None if word is None else _INDEX[word.lower()]


_ON_REMAINDER = re.compile(r"на\s+остат(?:ок|ке)\s+(?:поставил\s+|ставлю\s+|сделал\s+|поднял\s+)?$", flags=re.IGNORECASE)
"""«На остаток поставил тейк …», «На остаток тейк на 103890$»: the instruction's own lead — consumed with it."""


def _plan_reading(match: re.Match[str], change: PlanChange) -> Reading:
    groups = match.groupdict()
    count = int(groups["n"]) if groups.get("n") else 2 if change == "split" else 1
    lead = _ON_REMAINDER.search(match.string[: match.start()])
    start = match.start() - len(lead.group(0)) if lead else match.start()
    return Reading(
        family="plan",
        start=start,
        end=match.end(),
        change=change,
        count=count,
        price=price(groups["num"]) if groups.get("num") else None,
    )


def _stop_out_reading(match: re.Match[str]) -> Reading:
    """A stop-out closes all that remains; «оставшаяся треть вылетела в БУ», «выбил последнюю треть в БУ» name the
    share — 1/3 of the original (O2), as the acceptance corpus reads 9090."""
    groups = match.groupdict()
    fraction: Fraction | None = None
    for text in (groups.get("share"), groups.get("after")):
        found = re.search(_SHARE, text) if text else None
        if found is not None:
            fraction = _share(found.group(0))
            break
    share = None if fraction is None else ShareOfOriginal(fraction=fraction)
    return Reading(family="stop_out", start=match.start(), end=match.end(), share=share)


def _window(line: str, start: int, end: int) -> tuple[str, int, str, int]:
    """The text before the verb since the last comma or sentence mark, and the text after it up to a sentence end —
    each with the offset that maps its stripped form back onto the line."""
    before_at = max(line.rfind(sep, 0, start) for sep in ",.;") + 1
    after_end = min((found for found in (line.find(sep, end) for sep in ";") if found >= 0), default=len(line))
    before_raw = line[before_at:start]
    after_raw = line[end:after_end]
    return before_raw.rstrip(), before_at, after_raw.lstrip(), end + (len(after_raw) - len(after_raw.lstrip()))


def _price_in(text: str) -> re.Match[str] | None:
    """The price the text states with «по»: a figure with the sign or a decimal part («по 97000$», «по 0.0197»)."""
    for found in _PRICE.finditer(text):
        if found.group("sign") or "." in found.group("num") or "," in found.group("num"):
            return found
    return None


_LEAD_PRICE = re.compile(rf"(?:по\s+{_NUM}\s*\$|от\s+{_NUM}\s*\$?|~\s*{_NUM}\s*\$)\s*$", flags=re.IGNORECASE)
"""The price a close states before its verb: «по 97000$ закрыл 2/3 позы» — part of the instruction."""


def _trader_close(rest: str, match: re.Match[str]) -> Reading | None:
    """The trader's own close: a take at a level, or a manual close at market (O9, O21)."""
    verb = match.group("verb").lower()
    before, before_at, after, after_at = _window(rest, match.start(), match.end())
    lead = _LEAD_PRICE.search(before)
    start = before_at + lead.start() if lead else match.start()
    manual = bool(_MANUAL.search(after)) or bool(_MANUAL.search(before))
    pnl = _PNL.search(after) or _PNL.search(before)
    priced = _price_in(after) or _price_in(before)
    approximate = _APPROXIMATE.search(rest)
    reference_price: Decimal | None = None
    markers: tuple[Marker, ...] = ()
    if approximate:
        reference_price = price(approximate.group("num"))
        markers += ("reference_price_approximate",)
    elif priced:
        reference_price = price(priced.group("num"))
    notes: tuple[str, ...] = (pnl.group(0).strip(),) if pnl else ()
    end = match.end()
    # The instruction's own words — its object, its manner, the price it names — are consumed with the verb; what is
    # left of the line is the channel's prose.
    for found in (priced if priced is not None and priced.string is after else None, _MANUAL.search(after), pnl if pnl is not None and pnl.string is after else None, approximate):
        if found is not None:
            end = max(end, (after_at + found.end()) if found.string is after else found.end())
    parenthetical = re.compile(r"\s*\([^)]*\)").match(rest, end)
    if parenthetical is not None and (pnl is not None or manual):
        end = parenthetical.end()  # the figure the manner carries: «в микро-убыток (-0.08 СП)»
    elif rest[end : end + 1] == ")":
        end += 1  # the approximate price's bracket: «(~87900$)»
    object_match = _SHARE_OBJECT.match(after) if after else None
    object_after = object_match is not None
    if object_match is None:
        object_match = _SHARE_OBJECT.search(before) if before else None
    whole = _WHOLE_OBJECT.search(after) or _WHOLE_OBJECT.search(before)
    if object_match is not None:
        pre = (object_match.group("pre") or "").strip().lower()
        post = (object_match.group("post") or "").strip().lower()
        fraction = _share(object_match.group("share"))
        assert fraction is not None
        share: Share
        if post in ("остатка", "оставшегося"):
            share = ShareOfRemainder(fraction=fraction)  # «половину остатка» (O2)
        elif pre.startswith(("оставш", "последн")):
            share = WholeRemainder()  # «оставшуюся 1/3 лонга», «последнюю треть»: all that remains
        else:
            share = ShareOfOriginal(fraction=fraction)
        if object_after:
            end = max(end, after_at + object_match.end())
        if pnl is not None or (manual and isinstance(share, WholeRemainder)) or verb.startswith("закрыва"):
            # An exit at market: a close described by its result or being made now («закрываю 80%» — O21), or made by
            # hand of all that remains («закрыл последнюю треть по текущим» — the close that is named).
            return Reading(family="exit", start=start, end=end, share=share, price=reference_price, approximate=bool(approximate), markers=markers, notes=notes)
        # Otherwise a take: at the text's price when it names one (limit), else at market at the chart's current
        # price (O37). By hand («закрыл половину по текущим») it names no take of the plan: the plan stands (O38).
        return Reading(family="take", start=start, end=end, share=share, manual=manual, price=price(priced.group("num")) if priced else None, markers=markers, notes=notes)
    if whole is not None:
        if whole.string is after:
            end = max(end, after_at + whole.end())
    if whole is not None or pnl is not None or manual or verb.startswith(("выш", "вых", "закрыва")):
        # «закрыл остаток», «закрыл все …», «вышел в ноль», «закрываю 80%» — the close that is named, at market.
        return Reading(family="exit", start=start, end=end, price=reference_price, approximate=bool(approximate), markers=markers, notes=notes)
    return None


def _read_line(text: str) -> _Line:
    """One line: its readings (positions relative to the line), the prose left, the markers it states, the praise it
    carries, whether it holds a close, and whether a «без БУ» stands in it."""
    rest = text
    praise: list[str] = []
    for pattern in PRAISE:
        for found in reversed(list(pattern.finditer(rest))):
            praise.append(found.group(0).strip())
            rest = _mask(rest, found.start(), found.end())
    if not _content(rest):
        return _Line(praise=tuple(praise))
    if any(pattern.search(rest) for pattern in RETROSPECTIVE):
        return _Line(praise=tuple(praise), remark=True)
    markers: list[MessageMarker] = []
    if _late_report(rest):
        markers.append("late_report")
    for found in reversed(list(RECONCILIATION.finditer(rest))):
        rest = _mask(rest, found.start(), found.end())
        if "reconciliation_note" not in markers:
            markers.append("reconciliation_note")
    for found in reversed(list(SIZE_NOTE.finditer(rest))):
        if not SIZE_NOTE_PREFIX.search(rest[max(0, found.start() - 24) : found.start()]):
            rest = _mask(rest, found.start(), found.end())
            if "size_note" not in markers:
                markers.append("size_note")

    readings: list[Reading] = []
    occupied: list[tuple[int, int]] = []

    def free(found: re.Match[str]) -> bool:
        return all(found.end() <= start or found.start() >= end for start, end in occupied)

    def take(found: re.Match[str], reading: Reading) -> None:
        occupied.append((reading.start, reading.end))
        readings.append(reading)
        nonlocal rest
        rest = _mask(rest, reading.start, reading.end)

    suppress = False
    for pattern in SUPPRESS:
        for found in pattern.finditer(rest):
            if free(found):
                take(found, Reading(family="stop_suppress", start=found.start(), end=found.end()))
                suppress = True
    for pattern in STOP_SET:
        for found in pattern.finditer(rest):
            if free(found):
                word = (found.groupdict().get("stop") or "").lower()
                take(found, Reading(family="stop_set", start=found.start(), end=found.end(), price=price(found.group("num")) if found.groupdict().get("num") else None, stop_basis="guaranteed_profit" if word.startswith(("гп", "гарантирован")) else "breakeven"))
    changes: tuple[PlanChange, ...] = ("split", "split", "equal", "equal", "raise", "raise", "set", "set")
    for pattern, change in zip(PLAN, changes, strict=True):
        for found in pattern.finditer(rest):
            if free(found):
                take(found, _plan_reading(found, change))
    for pattern in STOP_OUT:
        for found in pattern.finditer(rest):
            if free(found):
                take(found, _stop_out_reading(found))
    for pattern in TAKE_LEVEL:
        for found in pattern.finditer(rest):
            if free(found):
                take(found, Reading(family="take", start=found.start(), end=found.end(), manual=bool(found.groupdict().get("manual")) or bool(_MANUAL.search(rest)), index=_index(found.groupdict().get("idx")), names_take=True))
    for found in _TRADER_VERB.finditer(rest):
        if not free(found) or _NEGATED.search(rest[max(0, found.start() - 4) : found.start()]):
            continue
        reading = _trader_close(rest, found)
        if reading is None:
            continue
        occupied.append((reading.start, reading.end))
        readings.append(reading)
        rest = _mask(rest, reading.start, reading.end)
    has_close = any(reading.family in ("take", "exit", "stop_out") for reading in readings)
    return _Line(
        readings=tuple(sorted(readings, key=lambda reading: reading.start)),
        prose=rest.strip(),
        markers=tuple(dict.fromkeys(markers)),
        praise=tuple(praise),
        has_close=has_close,
        suppress=suppress,
    )


def _bulk_scope(clause: str) -> Reading | None:
    found = BULK_SCOPE.search(clause)
    if found is not None:
        names: list[str] = []
        for piece in LIST_SEPARATOR.split(found.group("list").strip()):
            piece = piece.strip(" .,:;()") if piece else ""
            if piece:
                names.append(piece)
        return Reading(
            family="bulk_exit",
            start=found.start(),
            end=found.end(),
            side="short" if found.group("side").lower().startswith("шорт") else "long",
            excludes=tuple(names),
            scope_listed=not names,
        )
    kept = KEEP_ONLY.search(clause)
    if kept is None:
        return None
    names = []
    for piece in LIST_SEPARATOR.split(kept.group("list").strip()):
        piece = piece.strip(" .,:;()") if piece else ""
        if piece:
            names.append(piece)
    side = "short" if "шорт" in kept.group("side") else "long"
    latest = kept.group("latest")
    if latest:
        # «из последних лонгов»: the text narrows the set to the latest positions and does not say which
        # they are — the channel's own later messages show positions still open that «every other open
        # long» would close (9173, 9277). The instruction is real (O7: «массовый выход - да»), its targets
        # are not concrete: the scope is unclear and the engine logs it as important (O33).
        notes = (f"«{latest.strip()}»: which positions of the side are the latest is not stated, and the text names none that are closed — only the one that stays open; no target is resolved (O33).",)
    else:
        notes = ("Of the side's open positions only the listed stay open; every other one the ledger holds open is closed (O7, LEDGER-12).",)
    return Reading(
        family="bulk_exit",
        start=kept.start(),
        end=kept.end(),
        side=side,
        excludes=tuple(names),
        scope_listed=not names,
        notes=notes,
        scope_unclear=bool(latest),
    )


def scan(clause: str) -> Scan:
    """Every position family a clause states, line by line, in the text's order; the prose no family covers; the
    markers the message states; and the lines of the position vocabulary that read into nothing — the latter only
    when nothing in the clause read: beside an action, a line of that vocabulary is the channel's prose."""
    readings: list[Reading] = []
    leftovers: list[tuple[int, str]] = []
    markers: list[MessageMarker] = []
    praise: list[str] = []
    unparsed: list[tuple[int, str]] = []
    has_close = False
    suppress = False
    scope = _bulk_scope(clause)
    offset = 0
    for line in clause.split("\n"):
        text = line.strip()
        base = offset + (len(line) - len(line.lstrip()))
        if text and not (scope is not None and base < scope.end and base + len(text) > scope.start):
            read = _read_line(text)
            readings.extend(replace(reading, start=base + reading.start, end=base + reading.end) for reading in read.readings)
            has_close = has_close or read.has_close
            suppress = suppress or read.suppress
            markers.extend(marker for marker in read.markers if marker not in markers)
            praise.extend(read.praise)
            if read.remark:
                pass
            elif _content(read.prose):
                if read.readings or not any(pattern.search(read.prose) for pattern in POSITION_WORDS):
                    leftovers.append((base, read.prose))
                else:
                    unparsed.append((base, read.prose))
            elif not read.readings and not read.praise and not read.markers and any(pattern.search(text) for pattern in POSITION_WORDS):
                unparsed.append((base, text))
        offset += len(line) + 1
    if scope is not None:
        readings.append(scope)
    if readings:
        # Prose beside an action is dropped; only a clause that reads into nothing is unhandled (O4).
        leftovers.extend(unparsed)
        unparsed = []
    closing: tuple[MessageMarker, ...] = tuple(marker for marker in dict.fromkeys(markers) if marker in ("size_note", "reconciliation_note"))
    return Scan(
        readings=tuple(sorted(readings, key=lambda reading: reading.start)),
        leftovers=tuple(sorted(leftovers)),
        markers=tuple(dict.fromkeys(markers)),
        closing_markers=closing,
        praise=tuple(praise),
        unparsed=tuple(text for _, text in unparsed),
        suppress_only=suppress and not has_close,
    )


def retraction(text: str) -> tuple[str, str] | None:
    """«извиняюсь, это #new, а не #old»: the two tags as written, or ``None``."""
    found = RETRACTION.match(text.strip())
    return None if found is None else (found.group("new"), found.group("old"))


def dropped_prose(clause: str, spans: Iterable[tuple[int, int]]) -> str:
    """The text of a clause that no reading covers, once the praise and the asides are removed too: what the profile
    dropped as the channel's prose (FACT-18) — empty when the message was all instruction."""
    rest = clause
    for start, end in sorted({*spans, *(reading_span for reading_span in _aside_spans(clause))}, reverse=True):
        rest = _mask(rest, start, end)
    return re.sub(r"\s+", " ", rest).strip()


def _aside_spans(clause: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for pattern in (*PRAISE, *LATE_REPORT, RECONCILIATION, SIZE_NOTE, SIZE_LEAD):
        spans.extend((found.start(), found.end()) for found in pattern.finditer(clause))
    return spans


def is_remark(text: str) -> bool:
    return any(pattern.search(text) for pattern in REMARKS)


def is_result_figure(text: str) -> bool:
    """«+1.5 СП (в сделке было 2СП)»: a result stated as a figure — commentary, never a close (O16, RES-11)."""
    rest = re.sub(r"\bСП\b", " ", SIZE_NOTE.sub(" ", text))
    return bool(text.strip()) and not re.search(r"[^\W\d_]", rest)


def has_position_words(text: str) -> bool:
    return any(pattern.search(text) for pattern in POSITION_WORDS)


def has_content(text: str) -> bool:
    """Whether anything but layout is left in ``text`` (after the praise is masked out, say)."""
    return _content(text)


def contested(text: str) -> bool:
    """A stop-out beside «тейки актуальны»: the message's own text supports more than one reading (UNC-6, 9274)."""
    return bool(CONTESTED.search(text))


__all__ = [
    "BULK_SCOPE",
    "CONTESTED",
    "Family",
    "LIST_SEPARATOR",
    "MessageMarker",
    "PRAISE",
    "PLAN",
    "POSITION_WORDS",
    "PositionReading",
    "REMARKS",
    "Reading",
    "STOP_OUT",
    "STOP_SET",
    "SUPPRESS",
    "Scan",
    "TAKE_LEVEL",
    "contested",
    "has_position_words",
    "is_remark",
    "is_result_figure",
    "retraction",
    "scan",
]
