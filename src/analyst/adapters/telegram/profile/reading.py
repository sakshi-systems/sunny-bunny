"""One message of the first channel read into facts by its standard wording.

The reader is stateless between messages; what it may recall of the run (which tags a message
spoke about, which instrument a deal was announced with, which tags were announced) lives in
:class:`Recall` and is owned by the profile. A message is read in the order of the vocabulary
table: its tags first, then the 📌 header, then the announcement, pending, exit, stop and take
wording, then the bulk forms and the corrections, and last the non-signals. Each recognized
phrase is consumed, so a later pattern never reads the same words twice; the prose around the
standard wording is free and is never interpreted.

Facts come out in the message's own order, which is the order the engine's results take, with
two exceptions the engine's reading of one message needs: a fill the message reports precedes
the exit it carries, and a close confirmation follows the exit that closes the deal.

Levels, takes and stops the text does not price are ``None`` with source ``chart`` and
``U-LEVEL-ON-CHART``: the profile never guesses a number. When the composition hands the reader
the observation's :class:`ChartReading`, those levels come from it: entries from the magenta
labels (or the colour the text names), takes from the green, the stop from the red one that is
not the current price, and a label the reader doubted stays ``None`` with ``U-CHART-DOUBT``.
The reading's chart order is top to bottom; the profile lists levels in first-hit order for the
deal's side (a long's entries from the highest and its takes from the lowest, a short's the
reverse), so that «первый тейк» is the first take the price reaches. A reading that says the
chart could not be read — a multi-panel composite serving several deals, no level label at all
— leaves every level ``None`` with ``U-CHART-UNREAD``, one unread take and an unread stop: the
chart has them, and nothing says what they are. The plural rule is the profile's (O18): «по
голубым линиям» makes every cyan label a level, a singular wording with several candidates picks
none and carries them all with ``U-CHART-AMBIGUOUS``; a ``добор`` that names no colour means the
cyan zones. Take, stop and other *counts* are never taken from the chart (O24): a text that
names a count keeps it, and the chart supplies prices only when its candidates match that
count. A price the text states is never overridden (O24). Deal meaning (whether a pending is a
position, which deal a reused tag routes to, what a bulk fact's targets are, whether a 📌 is a
re-post) is left to the engine: every announcement reaches it as ``entry_announced``.
"""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from fractions import Fraction
from typing import Literal, TypeVar

from analyst.adapters.telegram.profile import vocabulary as v
from analyst.adapters.telegram.profile.tags import (
    Header,
    Tag,
    header_instrument,
    read_header,
    tags_in,
)
from analyst.domain.channel.facts import (
    AutoBuWithheld,
    BulkCancel,
    BulkExit,
    CloseConfirmed,
    Correction,
    EntryActivated,
    EntryAnnounced,
    EntryCancelled,
    EntryChanged,
    EntryReplacedWithMarket,
    EntrySpec,
    Exit,
    Fact,
    FactSource,
    Instrument,
    Level,
    NoSignal,
    Share,
    SizeAdded,
    SizeSpec,
    StopHit,
    StopMoved,
    StopSpec,
    TakeLevel,
    TakeLevelCancelled,
    TakeLevelsSet,
    TakeSplit,
    Unprocessed,
)
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.format import format_fraction
from analyst.domain.signals.chart import ChartColor, ChartLevel, ChartReading
from analyst.domain.vocabulary import (
    BULK_SCOPE_IMPLIED,
    CHART_AMBIGUOUS,
    CHART_DOUBT,
    CHART_UNREAD,
    LEVEL_ON_CHART,
    AssetClass,
    EntryKind,
    Execution,
    Flag,
    LevelSource,
    Side,
    TakeChange,
    Trigger,
    Zone,
)
from analyst.ports.profile import ProfileContext

__all__ = ["Recall", "Reader", "zone_in", "zone_word"]

_COLOR_OF_ZONE: dict[Zone, ChartColor] = {"cyan": "cyan", "yellow": "yellow", "purple": "magenta"}
"""The label colour behind each zone word: голубой → cyan, жёлтый → yellow, фиолетовый → magenta."""


def zone_word(text: str) -> tuple[Zone | None, bool]:
    """The zone a text names and its number: «по голубым линиям» is ``(cyan, True)``, «по жёлтой линии» ``(yellow, False)``."""
    match = v.ZONES.search(text)
    if match is None:
        return None, False
    color = match.group(1).lower()
    zone: Zone = "cyan" if color.startswith(("голуб", "син")) else "yellow" if color.startswith(("жёлт", "желт")) else "purple"
    return zone, v.ZONE_PLURAL.search(match.group(0)) is not None


def zone_in(text: str) -> Zone | None:
    """The zone a text names, whichever its number."""
    return zone_word(text)[0]


@dataclass(slots=True)
class Recall:
    """What the profile remembers of the run: never a deal's state, only what messages said.

    ``instruments`` maps a tag to the instrument its announcement settled;
    ``message_tags`` and ``message_instruments`` recall a message's own tags and header, so a
    reply that names neither (``БУ на 86230 имеется ввиду``, a hedge short ``по BNB``) can be
    attributed to what it replies to. ``zones`` maps a tag to the colour and number its text
    last named for its levels (``(cyan, True)`` for «по голубым линиям»), so a later
    «поменял отложку» that names none reads the same lines. ``message_times`` is the time each
    message was first observed at, so an edit's facts carry the original time. Whether a 📌 is
    a re-post is not recalled here: every announcement reaches the engine, which alone decides
    identity.
    """

    instruments: dict[str, Instrument] = field(default_factory=dict[str, Instrument])
    message_tags: dict[int, tuple[str, ...]] = field(default_factory=dict[int, tuple[str, ...]])
    message_instruments: dict[int, Instrument] = field(default_factory=dict[int, Instrument])
    zones: dict[str, tuple[Zone, bool]] = field(default_factory=dict[str, tuple[Zone, bool]])
    message_times: dict[int, datetime] = field(default_factory=dict[int, datetime])


@dataclass(frozen=True, slots=True)
class _Hit:
    """A free match: its span in the observation's text, and the match itself."""

    match: re.Match[str]
    offset: int

    @property
    def start(self) -> int:
        return self.match.start() + self.offset

    @property
    def end(self) -> int:
        return self.match.end() + self.offset

    def group(self, group: str | int = 0) -> str:
        """The matched group, ``""`` when the pattern left it unset."""
        return self.match.group(group) or ""

    def optional(self, group: str | int) -> str | None:
        """The matched group, ``None`` when the pattern left it unset."""
        return self.match.group(group)


@dataclass(slots=True)
class _Pending:
    """The facts read from one deal's text, kept with their position until the block is done."""

    items: list[tuple[int, Fact]] = field(default_factory=list[tuple[int, Fact]])

    def add(self, position: int, fact: Fact) -> None:
        self.items.append((position, fact))

    def sorted(self) -> list[Fact]:
        """The facts in the engine's reading order: fills, then the message's own order, then closes."""
        return [fact for _, fact in sorted(self.items, key=_order)]

    def has(self, *kinds: type[Fact]) -> bool:
        return any(isinstance(fact, kinds) for _, fact in self.items)


def _order(item: tuple[int, Fact]) -> tuple[int, int, int]:
    """A fact's sort key: its group, its position in the message, then its rank within the group."""
    position, fact = item
    return (_GROUP.get(type(fact), 1), position, _RANK.get(type(fact), 0))


_GROUP: dict[type[Fact], int] = {
    EntryActivated: 0,
    TakeLevelCancelled: 1,
    CloseConfirmed: 2,
}
"""Facts in the engine's reading order: a reported fill before the exits whatever its line, a close after them."""
_RANK: dict[type[Fact], int] = {TakeLevelCancelled: 0, Exit: 1, StopHit: 1}

_CHART = Level(price=None, source="chart")
_UNREAD_TAKE = TakeLevel(price=None, source="chart")
_T = TypeVar("_T")
_APPROXIMATE: Flag = "U-PRICE-APPROXIMATE"
_SENTENCE_END = re.compile(r"\n|(?<=[^0-9\s])\.(?=\s|$)|;")
_LEADING_TAG = re.compile(r"#([A-Za-z0-9]+_[ls]_\d+)")
_TAG_SEPARATOR = re.compile(r"\s*(?:/|\||,|и)?\s*")
_TAG_IN = re.compile(r"#([A-Za-z0-9]+_[ls]_\d+)")
_TAKE_ORDINAL = {"перв": 1, "втор": 2, "трет": 3, "единственн": 1}
_HALF_OF_REMAINDER = re.compile(r"половин[уы]\s+(?:остатка|оставш)", re.IGNORECASE)
_REMAINDER_PREFIX = re.compile(r"(?:оставш\w+|вторую|последн\w+)\s+", re.IGNORECASE)
_REMAINING_PERCENT = re.compile(r"оставш\w+\s+(\d+)\s*%", re.IGNORECASE)
"""«оставшиеся 20%»: the remainder, which the wording says is a fifth of the position."""
_WHOLE_REMAINDER = re.compile(r"(?:остаток|остатка|остатки|остатков|весь|всю|все|всё)$", re.IGNORECASE)
_BULK_CANCEL_WORDS = re.compile(r"\b(?:снял|убрал)\b")
_PENDING_WORDS = re.compile(r"отложк|лимитк")


class Reader:
    """Reads one observation into facts; one instance per observation.

    ``chart`` is the reading of the observation's photo as the composition made it, or ``None``
    when there is no photo or no reader ran.
    """

    def __init__(
        self,
        observation: SourceObservation,
        context: ProfileContext,
        recall: Recall,
        chart: ChartReading | None = None,
    ) -> None:
        self._observation = observation
        self._context = context
        self._recall = recall
        self._chart = chart
        self._text = observation.text or ""
        # an edit's facts keep the message's original time when the run saw it, never the edit's (O26: the result is not back-dated, and it is not re-dated either)
        time = self._recall.message_times.get(observation.message_id, observation.time) if observation.edited else observation.time
        self._source = FactSource(
            message_id=observation.message_id,
            time=time,
            reply_to=observation.reply_to,
            photo=observation.photo,
        )
        self._facts: list[Fact] = []
        self._consumed: list[tuple[int, int]] = []
        first = self._first_line()
        self._header = read_header(first, tags_in(self._text)[0].ticker if tags_in(self._text) else None) if first.startswith("📌") else None

    # -- entry point --------------------------------------------------------------------------------

    def read(self) -> list[Fact]:
        """The observation's facts, in the message's own order."""
        if self._observation.deleted:
            # no governing model says a deletion closes a position or retracts a signal: the message is reported, not acted on
            return [self._no_signal(None, "message_deleted")]
        if self._observation.media == "voice":
            return [self._no_signal(None, "voice_message")]
        if not self._text.strip():
            return [self._no_signal(None, "no_text")]
        if v.PINNED_RULES.search(self._text) is not None:
            return [self._no_signal(None, "pinned_rules")]
        tags = tags_in(self._text)
        if not tags:
            self._read_tagless()
            return self._facts
        if self._read_retarget():
            return self._facts
        if self._header is not None and self._is_announcement_post():
            self._read_announcement_post(tags)
        elif not self._led_lines(self._lines()) and self._is_status_only():
            for tag in tags:
                self._facts.append(self._no_signal(tag.deal_id, "status_statement"))
        else:
            self._read_tagged(tags)
        return self._facts

    def _is_status_only(self) -> bool:
        """A tagged message that only states a status («по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ»)."""
        return v.STATUS_STATEMENT.search(self._text) is not None and v.EXIT_VERB.search(self._text) is None and v.STOP_HIT.search(self._text) is None

    def _read_retarget(self) -> bool:
        """``извиняюсь, это #X, а не #Y``: the replied message's facts move to the corrected deal."""
        hit = self._first(v.RETARGET, self._text)
        if hit is None:
            return False
        reply_to = self._observation.reply_to
        if reply_to is None or not self._context.has_message(reply_to):
            # nothing to move: the corrected message is outside the window
            self._facts.append(self._unprocessed(None, "target_not_in_window"))
            return True
        corrected = hit.group(1)
        self._facts.append(
            Correction(
                kind="correction",
                deal_id=corrected,
                source=self._source,
                side=self._side_of(corrected),
                retargets=reply_to,
                from_deal=hit.group(2),
            )
        )
        return True

    def _is_announcement_post(self) -> bool:
        """Whether a 📌 message announces: its body places a pending, enters, or names hedge shorts, and exits nothing."""
        prose = "\n".join(line for _, line in self._lines() if not v.TAG_LINE.fullmatch(line))
        announces = (
            v.DEFERRED.search(prose) is not None
            or v.MARKET.search(prose) is not None
            or v.HEDGE.search(prose) is not None
            or any(v.ITEM.match(line) is not None for _, line in self._lines())
        )
        return announces and v.EXIT_VERB.search(prose) is None

    # -- lines, spans and phrases -------------------------------------------------------------------

    def _first_line(self) -> str:
        return self._text.split("\n", 1)[0].strip()

    def _lines(self) -> list[tuple[int, str]]:
        """The message's lines that carry words, each with its offset in the text."""
        lines: list[tuple[int, str]] = []
        offset = 0
        for raw in self._text.split("\n"):
            stripped = raw.strip()
            if stripped and not v.SEPARATOR_LINE.fullmatch(stripped):
                lines.append((offset + (len(raw) - len(raw.lstrip())), stripped))
            offset += len(raw) + 1
        return lines

    def _consume(self, start: int, end: int) -> None:
        self._consumed.append((start, end))

    def _free(self, start: int, end: int) -> bool:
        return all(end <= s or start >= e for s, e in self._consumed)

    def _hits(self, pattern: re.Pattern[str], text: str, offset: int = 0) -> Iterator[_Hit]:
        """The pattern's matches in ``text`` that no earlier reading consumed."""
        for match in pattern.finditer(text):
            hit = _Hit(match=match, offset=offset)
            if self._free(hit.start, hit.end):
                yield hit

    def _first(self, pattern: re.Pattern[str], text: str, offset: int = 0) -> _Hit | None:
        return next(self._hits(pattern, text, offset), None)

    def _sentences(self, text: str, offset: int) -> list[tuple[int, int]]:
        """The spans of the text's sentences: a line, or a clause up to a sentence end."""
        spans: list[tuple[int, int]] = []
        start = 0
        for match in _SENTENCE_END.finditer(text):
            if match.start() > start:
                spans.append((offset + start, offset + match.start()))
            start = match.end()
        if start < len(text):
            spans.append((offset + start, offset + len(text)))
        return spans

    def _sentence_of(self, start: int, end: int, position: int) -> tuple[int, int]:
        """The sentence span, within ``start``..``end``, that holds ``position``."""
        for span_start, span_end in self._sentences(self._text[start:end], start):
            if span_start <= position < span_end:
                return span_start, span_end
        return start, end

    def _consume_sentence(self, hit: _Hit, start: int, end: int) -> tuple[int, int]:
        span = self._sentence_of(start, end, hit.start)
        self._consume(*span)
        return span

    # -- fact builders ------------------------------------------------------------------------------

    def _no_signal(
        self,
        deal_id: str | None,
        reason: str,
        *,
        report: bool = True,
        position: bool = False,
        stated_remainder: str | None = None,
        flags: tuple[Flag, ...] = (),
    ) -> NoSignal:
        return NoSignal(
            kind="no_signal",
            deal_id=deal_id,
            source=self._source,
            side=self._side_of(deal_id),
            reason=reason,
            report=report,
            position=position,
            stated_remainder=stated_remainder,
            flags=flags,
        )

    def _unprocessed(self, deal_id: str | None, reason: str) -> Unprocessed:
        return Unprocessed(kind="unprocessed", deal_id=deal_id, source=self._source, side=self._side_of(deal_id), reason=reason)

    @staticmethod
    def _side_of(deal_id: str | None) -> Side | None:
        """The side a deal's tag names: ``_s_`` a short, ``_l_`` a long (O5)."""
        if deal_id is None:
            return None
        return "short" if "_s_" in deal_id else "long"

    @staticmethod
    def _side_of_wording(wording: str) -> Side | None:
        """The side a bulk wording names: шортов a short, лонгов a long."""
        if "шорт" in wording.lower():
            return "short"
        if "лонг" in wording.lower():
            return "long"
        return None

    def _instrument(self, deal: Tag) -> Instrument:
        """The deal's instrument as far as the run knows it: the tag's ticker, else what its announcement settled."""
        known = self._recall.instruments.get(deal.deal_id, Instrument())
        return Instrument(
            ticker=known.ticker or deal.ticker.upper(),
            quote=known.quote,
            display=known.display,
            timeframe=known.timeframe,
            asset_class=known.asset_class,
        )

    def _reply_instrument(self) -> Instrument:
        reply_to = self._observation.reply_to
        if reply_to is None:
            return Instrument()
        return self._recall.message_instruments.get(reply_to, Instrument())

    @staticmethod
    def _read_size(text: str) -> SizeSpec | None:
        match = v.SIZE.search(text)
        if match is None:
            return None
        return SizeSpec(units=match.group(1).replace(",", "."), basis="explicit")

    @staticmethod
    def _read_timeframe(text: str, fallback: str | None) -> str | None:
        match = v.TIMEFRAME_CHANGE.search(text)
        if match is not None:
            return match.group(1)
        if v.TIMEFRAME_DAILY.search(text) is not None:
            return "1D"
        return fallback

    @staticmethod
    def _read_price(sentence: str) -> tuple[str | None, bool]:
        """The price the sentence names after ``по`` or in parentheses, and whether it is approximate."""
        match = v.PRICE_APPROXIMATE.search(sentence)
        if match is not None:
            return match.group(1), True
        match = v.PRICE_AFTER.search(sentence)
        if match is not None:
            return match.group(2), match.group(1) is not None
        return None, False

    @staticmethod
    def _take_ordinal(word: str) -> int | None:
        for stem, index in _TAKE_ORDINAL.items():
            if word.lower().startswith(stem):
                return index
        return None

    # -- chart evidence ------------------------------------------------------------------------------

    @property
    def _unread(self) -> bool:
        """A reading ran and could read nothing of the chart: a multi-panel composite, no level label at all."""
        return self._chart is not None and self._chart.unread_reason is not None

    def _chart_levels(self, *colors: ChartColor) -> tuple[ChartLevel, ...]:
        """The reading's levels of these colours, in the order the chart draws them (top to bottom); none without a reading."""
        if self._chart is None:
            return ()
        return self._chart.of(*colors)

    @staticmethod
    def _chart_flags(levels: Sequence[ChartLevel]) -> tuple[Flag, ...]:
        """The uncertainty of a group of chart levels: unread when none, doubted when any is."""
        if not levels:
            return (CHART_UNREAD,)
        if any(level.doubt for level in levels):
            return (CHART_DOUBT,)
        return ()

    @staticmethod
    def _level(chart_level: ChartLevel, *, source: LevelSource = "chart") -> Level:
        return Level(price=chart_level.price, source=source)

    @staticmethod
    def _take(chart_level: ChartLevel) -> TakeLevel:
        return TakeLevel(price=chart_level.price, source="chart")

    @staticmethod
    def _first_hit(deal: Tag, levels: tuple[_T, ...], *, role: Literal["entry", "take"]) -> tuple[_T, ...]:
        """Levels in first-hit order for the deal's side.

        The chart draws a higher price above a lower one, so its order is the descending one. A
        long's price falls to its highest entry first and rises to its lowest take first; a
        short's does the reverse. The list order is the contract's, and a take's index follows it.
        """
        ascending = (deal.side == "long") == (role == "take")
        return tuple(reversed(levels)) if ascending else levels

    @staticmethod
    def _zone_reading(text: str) -> tuple[Zone | None, bool]:
        """The zone word and its number: («по голубым линиям» → cyan, plural), («по жёлтой линии» → yellow, singular)."""
        return zone_word(text)

    def _zone_for(self, deal: Tag, text: str) -> tuple[Zone | None, bool]:
        """The colour a level wording reads and its number: the text's own, else the ones the deal's text last named."""
        zone, plural = self._zone_reading(text)
        if zone is not None:
            return zone, plural
        return self._recall.zones.get(deal.deal_id, (None, False))

    @staticmethod
    def _addon_zone(zone: Zone | None, plural: bool) -> tuple[Zone, bool]:
        """The colour an add-on reads: the one its text names, else the cyan zones, which a ``добор`` means by default."""
        return (zone, plural) if zone is not None else ("cyan", True)

    def _entry_levels(self, deal: Tag, zone: Zone | None, plural: bool) -> tuple[tuple[Level, ...], tuple[Flag, ...]]:
        """The entry levels of a pending or market entry from the chart, and their uncertainty flags.

        Without a reading, one unread level as ever. With one: a wording naming a colour reads
        that colour's labels (O18) — plural takes them all, singular with several candidates
        takes none and carries every candidate unresolved with ``U-CHART-AMBIGUOUS``; a wording
        naming no colour reads the magenta entries, each one a level since several entries are a
        deal's own. The levels come in first-hit order for the deal's side.
        """
        if self._chart is None:
            return (_CHART,), ()
        if zone is None:
            found = self._chart_levels("magenta")
            if not found:
                return (_CHART,), (CHART_UNREAD,)
            return tuple(self._level(level) for level in self._first_hit(deal, found, role="entry")), self._chart_flags(found)
        return self._levels_of_zone(deal, zone, plural, default=(_CHART,))

    def _addon_levels(self, deal: Tag, zone: Zone | None, plural: bool) -> tuple[tuple[Level, ...], tuple[Flag, ...]]:
        """The levels an add-on reads (O18): every label of the named colour in the plural; one, or none picked, in the singular."""
        if self._chart is None:
            return (), ()
        if zone is None:
            return (), (CHART_UNREAD,)
        return self._levels_of_zone(deal, zone, plural, default=())

    def _levels_of_zone(self, deal: Tag, zone: Zone, plural: bool, *, default: tuple[Level, ...]) -> tuple[tuple[Level, ...], tuple[Flag, ...]]:
        """The levels of a named colour under the plural rule, or ``default`` when the chart shows none of it."""
        found = self._chart_levels(_COLOR_OF_ZONE[zone])
        if not found:
            return default, (CHART_UNREAD,)
        if plural or len(found) == 1:
            return tuple(self._level(level) for level in self._first_hit(deal, found, role="entry")), self._chart_flags(found)
        return (
            tuple(self._level(level, source="unresolved") for level in self._first_hit(deal, found, role="entry")),
            (CHART_AMBIGUOUS, *self._chart_flags(found)),
        )

    def _announced_takes(self, deal: Tag) -> tuple[tuple[TakeLevel, ...] | None, tuple[Flag, ...]]:
        """The takes an announcement's chart shows, in first-hit order; without a reading ``None``; one unread take when the chart could not be read; without a green label ``None`` (unread only with a reading)."""
        if self._chart is None:
            return None, ()
        if self._unread:
            return (_UNREAD_TAKE,), (CHART_UNREAD,)
        found = self._chart_levels("green")
        if not found:
            return None, (CHART_UNREAD,)
        return tuple(self._take(level) for level in self._first_hit(deal, found, role="take")), self._chart_flags(found)

    def _takes_by_count(self, deal: Tag, count: int) -> tuple[tuple[TakeLevel, ...] | None, tuple[Flag, ...]]:
        """The takes for a text that names their count (O24): the chart prices them, in first-hit order, only when its green labels are exactly that many."""
        found = self._chart_levels("green")
        if len(found) == count:
            return tuple(self._take(level) for level in self._first_hit(deal, found, role="take")), self._chart_flags(found)
        return None, (CHART_UNREAD,) if not found else (CHART_AMBIGUOUS,)

    def _one_take(self) -> tuple[TakeLevel, tuple[Flag, ...]]:
        """The one take a text sets without a count: the chart's single green label, or none picked when several are drawn (O24)."""
        found = self._chart_levels("green")
        only = next(iter(found), None)
        if len(found) == 1 and only is not None:
            return self._take(only), self._chart_flags(found)
        return _UNREAD_TAKE, (CHART_UNREAD,) if not found else (CHART_AMBIGUOUS,)

    def _announced_stop(self) -> tuple[StopSpec, tuple[Flag, ...]]:
        """The stop an announcement's chart shows: the red candle-close level, priced only when exactly one red label is read."""
        found = self._chart_levels("red")
        only = next(iter(found), None)
        if only is None:
            return StopSpec(action="set_candle_close", price=None, source="chart"), (CHART_UNREAD,)
        if len(found) > 1:
            return StopSpec(action="set_candle_close", price=None, source="chart"), (CHART_AMBIGUOUS,)
        return StopSpec(action="set_candle_close", price=only.price, source="chart"), self._chart_flags(found)

    def _chart_stop(self) -> tuple[StopSpec | None, tuple[Flag, ...]]:
        """The stop a deal's chart shows on a message that is not its announcement: the one red level that is not the current price.

        Nothing to say when the chart shows no red level or several: the deal's stop stays what
        the ledger holds, and the engine sets this one only while it holds none.
        """
        found = self._chart_levels("red")
        if self._chart is None or len(found) != 1:
            return None, ()
        return StopSpec(action="set_candle_close", price=found[0].price, source="chart"), self._chart_flags(found)

    # -- tag-less messages --------------------------------------------------------------------------

    def _read_tagless(self) -> None:
        text = self._text
        reply_to = self._observation.reply_to
        hit = self._first(v.BULK_EXIT_EXCEPT_TICKERS, text)
        if hit is not None:
            tickers = tuple(t.upper() for t in v.TICKER_LIST_SPLIT.split(hit.group("tickers")) if t)
            self._facts.append(
                BulkExit(
                    kind="bulk_exit",
                    deal_id=None,
                    source=self._source,
                    side=self._side_of_wording(hit.group(1)),
                    scope="all_open_positions",
                    except_tickers=tickers,
                )
            )
            return
        hit = self._first(v.BULK_CANCEL, text)
        if hit is not None:
            exceptions: tuple[AssetClass, ...] = ("commodity",) if v.EXCEPT_COMMODITY.search(text) is not None else ()
            self._facts.append(
                BulkCancel(
                    kind="bulk_cancel",
                    deal_id=None,
                    source=self._source,
                    scope="all_unfilled_pendings",
                    except_asset_classes=exceptions,
                )
            )
            return
        hit = self._first(v.KEEP_ONLY, text)
        if hit is not None:
            self._read_keep_only(hit)
            return
        hit = self._first(v.AMEND, text)
        if hit is not None:
            self._facts.extend(self._amend(hit, reply_to))
            return
        if v.BUY_BACK.search(text) is not None:
            self._facts.append(self._unprocessed(None, "not_in_standard_dictionary"))
            return
        if v.BARE_CANCEL_EMOJI.match(text) is not None:
            # a bare «Отмена» names no deal: what it cancels is the message it replies to, which the
            # standard wording cannot read even when the window holds it
            unread = self._reply_unread(reply_to)
            self._facts.append(self._unprocessed(None, unread or "not_in_standard_dictionary"))
            return
        deal = self._attributed()
        if v.UNPROCESSED_WORDING.search(text) is not None:
            self._facts.append(self._unprocessed(deal, "not_in_standard_dictionary"))
        elif v.STATUS_STATEMENT.search(text) is not None:
            self._facts.append(self._no_signal(deal, "status_statement"))
        else:
            self._facts.append(self._no_signal(deal, "commentary"))

    def _read_keep_only(self, hit: _Hit) -> None:
        """``оставляю только #tag`` implies a bulk exit of the others; a qualifier the ledger cannot resolve leaves it unresolved."""
        kept = hit.group("kept")
        side = self._side_of_wording(hit.group("scope"))
        if hit.group("qualifier"):
            self._facts.append(
                NoSignal(
                    kind="no_signal",
                    deal_id=None,
                    source=self._source,
                    side=side,
                    flags=(BULK_SCOPE_IMPLIED,),
                    reason="bulk_scope_unresolved",
                )
            )
            return
        except_deals = (kept[1:],) if kept.startswith("#") else ()
        except_tickers = () if kept.startswith("#") else (kept.upper(),)
        self._facts.append(
            BulkExit(
                kind="bulk_exit",
                deal_id=None,
                source=self._source,
                side=side,
                scope="all_open_positions",
                except_deals=except_deals,
                except_tickers=except_tickers,
                implied=True,
            )
        )

    def _reply_unread(self, reply_to: int | None) -> str | None:
        """Why the replied message cannot be consulted: outside the observed window, or never read by this run."""
        if reply_to is None or not self._context.has_message(reply_to):
            return "target_not_in_window"
        if reply_to not in self._recall.message_tags:
            return "target_not_read"
        return None

    def _attributed(self) -> str | None:
        """The deal a tag-less message speaks about: the single tag of the message it replies to.

        An apology names no deal (``второй XRP, извиняюсь`` corrects a wording, not a deal).
        """
        if v.APOLOGY.search(self._text) is not None:
            return None
        reply_to = self._observation.reply_to
        if reply_to is None:
            return None
        tags = self._recall.message_tags.get(reply_to, ())
        return tags[0] if len(tags) == 1 else None

    def _amend(self, hit: _Hit, reply_to: int | None) -> list[Fact]:
        """``БУ на PRICE имеется ввиду``: an amendment of the stop change in the replied message."""
        price = hit.group(1)
        unread = self._reply_unread(reply_to)
        if unread is not None or reply_to is None:
            return [self._unprocessed(None, unread or "target_not_in_window")]
        tags = self._recall.message_tags.get(reply_to, ())
        if len(tags) != 1:
            return [self._unprocessed(None, "target_not_read")]
        return [
            Correction(
                kind="correction",
                deal_id=tags[0],
                source=self._source,
                side=self._side_of(tags[0]),
                amends=reply_to,
                stop=StopSpec(action="to_breakeven", price=price, source="text"),
            )
        ]

    # -- 📌 announcements ---------------------------------------------------------------------------

    def _read_announcement_post(self, tags: list[Tag]) -> None:
        lines = self._lines()
        body = [(offset, line) for offset, line in lines if not line.startswith("📌")]
        body_text = "\n".join(line for _, line in body)
        items: list[tuple[int, re.Match[str]]] = []
        for offset, line in body:
            item = v.ITEM.match(line)
            if item is not None:
                items.append((offset, item))
        tag_lines = [(offset, line) for offset, line in body if v.TAG_LINE.fullmatch(line)]
        tag_position = tag_lines[0][0] if tag_lines else lines[0][0]
        listed = [tag for _, line in tag_lines for tag in tags_in(line)] or tags
        pending = _Pending()
        if items:
            self._announce_items(listed, items, tag_position, pending)
        else:
            self._announce(listed[0], self._text if v.HEDGE_ONE.search(self._first_line()) is not None else body_text, tag_position, self._announcement_instrument(listed[0], body_text), pending)
        # a stop hit the body reports on another deal (``прошлый #ltc_l_7 выбил последнюю треть в БУ``)
        self._stop_hits(pending, self._text, body[0][0] if body else tag_position, len(self._text), default_deal=None)
        self._facts.extend(pending.sorted())

    def _announcement_instrument(self, deal: Tag, body: str) -> Instrument:
        """The announced deal's instrument: the header's fields, else the replied message's, else the tag's ticker."""
        header = self._header or Header()
        replied = self._reply_instrument()
        same_ticker = replied.ticker is not None and replied.ticker == deal.ticker.upper()
        return Instrument(
            ticker=header.ticker or (replied.ticker if same_ticker else None) or deal.ticker.upper(),
            quote=header.quote or (replied.quote if same_ticker else None),
            display=header.display or (replied.display if same_ticker else None),
            timeframe=header.timeframe or replied.timeframe,
            asset_class=header_instrument(header, body).asset_class if header.timeframe is not None or header.display is not None else (replied.asset_class if same_ticker else "crypto"),
        )

    def _announce_items(self, tags: list[Tag], items: list[tuple[int, re.Match[str]]], tag_position: int, pending: _Pending) -> None:
        """One message announcing several deals: ``1) BTC - на 3 СП  2) ETH - на 3 СП … #btc_s_6 | #eth_s_5``."""
        header = self._header or Header()
        by_ticker = {tag.ticker.upper(): tag for tag in tags}
        for _, match in items:
            deal = by_ticker.get(match.group(2).upper())
            if deal is None:
                continue
            instrument = Instrument(
                ticker=match.group(2).upper(),
                quote=header.quote,
                display=header.display,
                timeframe=header.timeframe or self._reply_instrument().timeframe,
                asset_class=header_instrument(header, match.group(0)).asset_class,
            )
            self._announce(deal, match.group(0), tag_position, instrument, pending, size=SizeSpec(units=match.group(3), basis="explicit"))

    def _announce(
        self,
        deal: Tag,
        text: str,
        position: int,
        instrument: Instrument,
        pending: _Pending,
        *,
        kind: EntryKind | None = None,
        size: SizeSpec | None = None,
    ) -> None:
        """A new deal: its entry kind, size, zones and take deferral as the announcement words them."""
        entry_kind: EntryKind | None = kind
        if entry_kind is None and v.DEFERRED.search(text) is not None:
            entry_kind = "deferred"
        elif entry_kind is None and (v.MARKET.search(text) is not None or v.HEDGE_OPENED.search(self._text) is not None):
            # «С текущих» enters at market; so does «Открыл хэдж-шорт», a short the export closes as a position
            entry_kind = "market"
        settled = Instrument(
            ticker=instrument.ticker or deal.ticker.upper(),
            quote=instrument.quote,
            display=instrument.display,
            timeframe=instrument.timeframe or self._read_timeframe(text, None),
            asset_class=instrument.asset_class,
        )
        zone, plural = self._zone_reading(text)
        levels, level_flags = self._entry_levels(deal, zone, plural)
        deferred = v.TAKE_DEFERRED.search(text) is not None
        takes, take_flags = (None, ()) if deferred else self._announced_takes(deal)
        stop, stop_flags = (None, ()) if self._chart is None else self._announced_stop()
        pending.add(
            position,
            EntryAnnounced(
                kind="entry_announced",
                deal_id=deal.deal_id,
                source=self._source,
                side=deal.side,
                instrument=settled,
                flags=(LEVEL_ON_CHART, *level_flags, *take_flags, *stop_flags),
                entry=EntrySpec(
                    kind=entry_kind,
                    levels=levels,
                    size=size or self._read_size(text) or SizeSpec(units="1", basis="default"),
                    zones=zone,
                ),
                takes=takes,
                takes_count=None,
                take_source=None,
                take_deferred=deferred,
                stop=stop,
                risk_mark=v.RISK_MARK.search(self._text) is not None,
                pinned=self._text.lstrip().startswith("📌"),
            ),
        )
        self._recall.instruments[deal.deal_id] = settled
        if zone is not None:
            self._recall.zones[deal.deal_id] = (zone, plural)

    # -- tagged messages ---------------------------------------------------------------------------

    def _read_tagged(self, tags: list[Tag]) -> None:
        lines = self._lines()
        led = self._led_lines(lines)
        if not led:
            self._read_bulk(tags, [(offset, line) for offset, line in lines])
            return
        for index, (offset, leading, _rest, dashed) in enumerate(led):
            block_end = led[index + 1][0] if index + 1 < len(led) else len(self._text)
            block_lines = [(o, line) for o, line in lines if offset <= o < block_end]
            if not dashed and len(leading) > 1:
                # a line opening with several tags is a bulk line (``#a и #b закрыл …``)
                self._read_bulk(leading, block_lines)
                continue
            pending = _Pending()
            self._read_actions(leading[0], offset, block_end, block_lines, pending)
            self._read_listings(leading[0], offset, block_end, block_lines, pending)
            self._facts.extend(pending.sorted())

    def _led_lines(self, lines: list[tuple[int, str]]) -> list[tuple[int, list[Tag], str, bool]]:
        """The lines that open with tags: their offset, the leading tags, the rest, and whether a dash follows."""
        led: list[tuple[int, list[Tag], str, bool]] = []
        for offset, line in lines:
            if not line.startswith("#"):
                continue
            position = 0
            leading: list[Tag] = []
            while True:
                match = _LEADING_TAG.match(line, position)
                if match is None:
                    break
                tag = tags_in(match.group(0))[0]
                if tag not in leading:
                    leading.append(tag)
                position = match.end()
                separator = _TAG_SEPARATOR.match(line, position)
                if separator is None:
                    break
                position = separator.end()
            rest = line[position:]
            if not rest.strip():
                # tags alone on a line are a listing, not an action line
                continue
            dashed = rest.startswith("-") or rest.startswith("—")
            led.append((offset, leading, rest.lstrip("-— ").strip() if dashed else rest, dashed))
        return led

    def _read_listings(
        self,
        deal: Tag,
        offset: int,
        block_end: int,
        block_lines: list[tuple[int, str]],
        pending: _Pending,
    ) -> None:
        """Tags listed alone inside a deal's block: limits named as removed, or a new pending placed."""
        body = [(o, line) for o, line in block_lines if not line.startswith("#")]
        listings = [(o, line) for o, line in block_lines if v.TAG_LINE.fullmatch(line)]
        if not listings:
            return
        if any(v.LISTED_LIMITS.search(line) is not None for _, line in body):
            for list_offset, line in listings:
                for tag in tags_in(line):
                    pending.add(
                        list_offset + line.find(tag.deal_id),
                        EntryCancelled(
                            kind="entry_cancelled",
                            deal_id=tag.deal_id,
                            source=self._source,
                            side=tag.side,
                            instrument=self._instrument(tag),
                        ),
                    )
            return
        placed = [
            (o, line)
            for o, line in body
            if (v.DEFERRED.search(line) is not None or v.MARKET.search(line) is not None)
            and v.EXIT_VERB.search(line) is None
            and v.STOP_HIT.search(line) is None
        ]
        if placed and not pending.has(EntryAnnounced):
            for list_offset, line in listings:
                for tag in tags_in(line):
                    self._announce(tag, placed[0][1], list_offset + line.find(tag.deal_id), self._announcement_instrument(tag, placed[0][1]), pending)
            return
        for list_offset, line in listings:
            for tag in tags_in(line):
                pending.add(list_offset + line.find(tag.deal_id), self._no_signal(tag.deal_id, "commentary"))

    # -- one deal's action text ---------------------------------------------------------------------

    def _read_actions(self, deal: Tag, offset: int, block_end: int, block_lines: list[tuple[int, str]], pending: _Pending) -> None:
        text = self._text[offset:block_end]
        instrument = self._instrument(deal)
        # a status statement is never an action, whatever words it borrows («сделка открыта, там пока без фиксаций и без БУ»)
        reaffirmed = False
        status = False
        for hit in self._hits(v.STATUS_STATEMENT, text, offset):
            status = True
            span_start, span_end = self._sentence_of(offset, block_end, hit.start)
            if v.TAKES_REAFFIRMED.search(self._text[span_start:span_end]) is not None:
                reaffirmed = True
            self._consume(span_start, span_end)
        self._pending_operations(deal, text, offset, block_end, instrument, pending)
        self._fills(deal, text, offset, block_end, instrument, pending)
        self._add_ons(deal, text, offset, block_end, instrument, pending)
        self._take_structure(deal, text, offset, block_end, instrument, pending)
        self._stops(deal, text, offset, instrument, pending)
        self._exits(deal, text, offset, block_end, block_lines, instrument, pending)
        self._closings(deal, text, offset, block_end, instrument, pending)
        self._annotations(deal, text, offset, block_end, block_lines, pending)
        ready = self._first(v.READY_ACK, text, offset)
        if ready is not None and pending.has(Exit):
            # «Готово ✔» after an exit confirms the deal is done; a bare one acknowledges the exit it replies to
            pending.add(ready.start, CloseConfirmed(kind="close_confirmed", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume(ready.start, ready.end)
        if reaffirmed and pending.items:
            pending.add(block_end - 1, self._no_signal(deal.deal_id, "takes_reaffirmed", report=False))
        if not pending.items:
            if v.UNPROCESSED_WORDING.search(text) is not None:
                pending.add(offset, self._unprocessed(deal.deal_id, "not_in_standard_dictionary"))
            elif ready is not None:
                pending.add(ready.start, self._no_signal(deal.deal_id, "exit_acknowledged"))
            elif status:
                pending.add(offset, self._no_signal(deal.deal_id, "status_statement"))
            else:
                pending.add(offset, self._no_signal(deal.deal_id, "commentary"))

    def _pending_operations(
        self, deal: Tag, text: str, offset: int, block_end: int, instrument: Instrument, pending: _Pending
    ) -> None:
        for hit in self._hits(v.REPLACED_WITH_MARKET, text, offset):
            pending.add(hit.start, EntryCancelled(kind="entry_cancelled", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            equal = v.EQUAL_TAKES.search(text)
            takes_count = int(equal.group(1)) if equal is not None else None
            zone, plural = self._zone_for(deal, hit.group(0))
            levels, level_flags = self._entry_levels(deal, zone, plural)
            # the market entry takes the chart's takes and stop as an announcement does: the takes by the
            # count the text names, priced only when the green labels match it (O24), else every green one
            stop: StopSpec | None = None
            stop_flags: tuple[Flag, ...] = ()
            if self._chart is None:
                takes, take_flags = None, ()
            elif takes_count is not None:
                takes, take_flags = self._takes_by_count(deal, takes_count)
                stop, stop_flags = self._announced_stop()
            else:
                takes, take_flags = self._announced_takes(deal)
                stop, stop_flags = self._announced_stop()
            pending.add(
                hit.end - 1,
                EntryReplacedWithMarket(
                    kind="entry_replaced_with_market",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=self._with_timeframe(instrument, self._read_timeframe(hit.group(0), instrument.timeframe)),
                    flags=(LEVEL_ON_CHART, *level_flags, *take_flags, *stop_flags),
                    entry=EntrySpec(kind="market", levels=levels, size=self._read_size(text), zones=zone),
                    takes=takes,
                    takes_count=takes_count if takes is None else None,
                    take_source="chart" if takes is None and takes_count is not None else None,
                    stop=stop,
                ),
            )
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.CANCEL, text, offset):
            pending.add(hit.start, EntryCancelled(kind="entry_cancelled", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.REPLACED_AGAIN, text, offset):
            self._announce(deal, hit.group(0), hit.start, instrument, pending, kind="deferred")
            self._consume_sentence(hit, offset, block_end)
        addon = self._first(v.ADDON_CHANGED, text, offset)
        if addon is not None:
            size = v.ADDON_SIZE.search(text)
            # a добор that names no colour means the cyan zones
            zone, plural = self._addon_zone(*self._zone_for(deal, text))
            stop, stop_flags = self._chart_stop()
            # without a reading the add-on keeps its one unread level, as a change does
            levels, level_flags = ((_CHART,), ()) if self._chart is None else self._addon_levels(deal, zone, plural)
            pending.add(
                addon.start,
                EntryChanged(
                    kind="entry_changed",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    flags=(LEVEL_ON_CHART, *level_flags, *stop_flags),
                    levels=levels,
                    size=size.group(1) if size is not None else None,
                    size_basis="added",
                    zones=zone,
                    stop=stop,
                ),
            )
            self._consume_sentence(addon, offset, block_end)
            return
        for hit in self._hits(v.CHANGED, text, offset):
            zone, plural = self._zone_for(deal, hit.group(0))
            levels, level_flags = self._entry_levels(deal, zone, plural)
            stop, stop_flags = self._chart_stop()
            pending.add(
                hit.start,
                EntryChanged(
                    kind="entry_changed",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=self._with_timeframe(instrument, self._read_timeframe(text, instrument.timeframe)),
                    flags=(LEVEL_ON_CHART, *level_flags, *stop_flags),
                    levels=levels,
                    zones=zone,
                    stop=stop,
                ),
            )
            self._consume_sentence(hit, offset, block_end)

    def _fills(
        self, deal: Tag, text: str, offset: int, block_end: int, instrument: Instrument, pending: _Pending
    ) -> None:
        for hit in self._hits(v.MANUAL_ACTIVATION, text, offset):
            pending.add(
                hit.start,
                EntryActivated(kind="entry_activated", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, price=hit.group(1), manual=True),
            )
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.FILLED_ON, text, offset):
            pending.add(
                hit.start,
                EntryActivated(
                    kind="entry_activated",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    reported_late=True,
                    filled_on=self._date_of(hit.group(1), hit.group(2)),
                ),
            )
            self._consume(hit.start, hit.end)
        for hit in self._hits(v.FILLED, text, offset):
            pending.add(hit.start, EntryActivated(kind="entry_activated", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume(hit.start, hit.end)

    def _add_ons(self, deal: Tag, text: str, offset: int, block_end: int, instrument: Instrument, pending: _Pending) -> None:
        for hit in self._hits(v.ADDED, text, offset):
            size_hit = v.SIZE.search(text)
            size = hit.group(1) or (size_hit.group(1) if size_hit is not None else "1")
            zone_hit = v.ZONES.search(text)
            # the colour the text names, else the one the deal's add-ons last read, else the cyan zones a добор means
            zone, plural = self._addon_zone(*self._zone_for(deal, text))
            if self._chart is None:
                # the chart arbitrates the count of a plural zone family (O18, O24); the text leaves the count to it
                levels, level_flags = ((), ()) if plural or zone_hit is None else ((_CHART,), ())
            else:
                levels, level_flags = self._addon_levels(deal, zone, plural)
            stop, stop_flags = self._chart_stop()
            deferred = v.TAKE_DEFERRED.search(text)
            pending.add(
                hit.start,
                SizeAdded(
                    kind="size_added",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    flags=(LEVEL_ON_CHART, *level_flags, *stop_flags),
                    size=size.replace(",", "."),
                    zones=zone,
                    levels=levels,
                    takes=None,
                    take_deferred=deferred is not None,
                    stop=stop,
                ),
            )
            if zone_hit is not None:
                self._recall.zones[deal.deal_id] = (zone, plural)
                self._consume(zone_hit.start(), zone_hit.end())
            if deferred is not None:
                # the chart arbitrates the count of a plural zone family (O18, O24); the text leaves the count to it
                pending.add(deferred.start(), self._no_signal(deal.deal_id, "take_deferred", report=False))
                self._consume(deferred.start(), deferred.end())
            self._consume_sentence(hit, offset, block_end)

    def _take_structure(
        self, deal: Tag, text: str, offset: int, block_end: int, instrument: Instrument, pending: _Pending
    ) -> None:
        for hit in self._hits(v.TAKE_CANCELLED, text, offset):
            index = self._take_ordinal(hit.group(1)) or 1
            pending.add(hit.start, TakeLevelCancelled(kind="take_level_cancelled", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, take_index=index))
            pending.add(hit.end - 1, Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, take_index=index, execution="manual", trigger="manual"))
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.TAKE_SPLIT, text, offset):
            parts = int(hit.group(1)) if hit.group(1) else 2
            # the count is the text's (O24); the chart prices the parts only when its green labels are exactly that many
            takes, extra = (None, ()) if self._chart is None else self._takes_by_count(deal, parts)
            pending.add(
                hit.start,
                TakeSplit(
                    kind="take_split",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    flags=(LEVEL_ON_CHART, *extra),
                    parts=parts,
                    takes=takes,
                ),
            )
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.EQUAL_TAKES_SET, text, offset):
            count = int(hit.group(1))
            # the count is the text's (O24); the chart prices those takes only when its green labels match it
            takes, extra = ((None, ()) if self._chart is None else self._takes_by_count(deal, count))
            pending.add(
                hit.start,
                TakeLevelsSet(
                    kind="take_levels_set",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    flags=(LEVEL_ON_CHART, *extra),
                    takes=takes,
                    takes_count=count if takes is None else None,
                    level_source="chart" if takes is None else None,
                    change="set",
                ),
            )
            self._consume_sentence(hit, offset, block_end)
        for hit in self._hits(v.TAKE_LINE, text, offset):
            span_start, span_end = self._sentence_of(offset, block_end, hit.start)
            line = self._text[span_start:span_end]
            on: Literal["remainder"] | None = "remainder" if v.ON_REMAINDER.search(line) is not None else None
            change: TakeChange = "raise" if v.RAISED.search(line) is not None else "set"
            count = v.TAKE_COUNT.search(line)
            price = v.TAKE_PRICE.search(line)
            takes: tuple[TakeLevel, ...] | None = None
            takes_count: int | None = None
            source: LevelSource | None
            flags: tuple[Flag, ...] = ()
            if price is not None:
                takes = (TakeLevel(price=price.group(1), source="text"),)
                source = "text"
            else:
                source = "chart"
                extra: tuple[Flag, ...] = ()
                if count is not None:
                    # the count is the text's (O24); the chart prices those takes only when its green labels match it
                    if self._chart is None:
                        takes_count = int(count.group(1))
                    else:
                        takes, extra = self._takes_by_count(deal, int(count.group(1)))
                        takes_count = int(count.group(1)) if takes is None else None
                elif self._chart is None:
                    takes = (TakeLevel(price=None, source="chart"),)
                else:
                    take, extra = self._one_take()
                    takes = (take,)
                flags = (LEVEL_ON_CHART, *extra)
            pending.add(
                hit.start,
                TakeLevelsSet(
                    kind="take_levels_set",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    flags=flags,
                    takes=takes,
                    takes_count=takes_count,
                    level_source=source,
                    on=on,
                    change=change,
                ),
            )
            self._consume(hit.start, hit.end)

    def _stops(self, deal: Tag, text: str, offset: int, instrument: Instrument, pending: _Pending) -> None:
        for hit in self._hits(v.WITHHOLD, text, offset):
            pending.add(hit.start, AutoBuWithheld(kind="auto_bu_withheld", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume(hit.start, hit.end)
        for hit in self._hits(v.STOP_MOVED, text, offset):
            price = hit.optional(1)
            pending.add(
                hit.start,
                StopMoved(
                    kind="stop_moved",
                    deal_id=deal.deal_id,
                    source=self._source,
                    side=deal.side,
                    instrument=instrument,
                    action="to_breakeven",
                    price=price,
                    level_source="text" if price is not None else None,
                ),
            )
            self._consume(hit.start, hit.end)

    def _exits(
        self,
        deal: Tag,
        text: str,
        offset: int,
        block_end: int,
        block_lines: list[tuple[int, str]],
        instrument: Instrument,
        pending: _Pending,
    ) -> None:
        self._stop_hits(pending, text, offset, block_end, default_deal=deal)
        exited = pending.has(Exit, StopHit)
        for span_start, span_end in self._sentences(text, offset):
            if exited:
                continue
            sentence = self._text[span_start:span_end]
            verb = self._first(v.EXIT_VERB, sentence, span_start)
            if verb is None:
                continue
            if verb.group(0).lower() in {"зацепил", "ударил"} and v.TAKE_BARE.search(sentence) is None:
                continue
            # one exit per deal per message: a later clause retells the first («в общем закрыл около ноля»)
            fact = self._read_exit(deal, instrument, verb, span_start, span_end)
            if fact is not None:
                pending.add(verb.start, fact)
                exited = True
            self._consume(verb.start, verb.end)

    def _stop_hits(self, pending: _Pending, text: str, offset: int, block_end: int, default_deal: Tag | None) -> None:
        """``выбил остатки в БУ`` / ``вышла в ноль`` with the position as subject: the stop fired (O15)."""
        for hit in self._hits(v.STOP_HIT, text, offset):
            span_start, span_end = self._sentence_of(offset, block_end, hit.start)
            sentence = self._text[span_start:span_end]
            named = _TAG_IN.search(sentence)
            deal_id = named.group(1) if named is not None else (default_deal.deal_id if default_deal is not None else None)
            if deal_id is None:
                continue
            pending.add(hit.start, StopHit(kind="stop_hit", deal_id=deal_id, source=self._source, side=self._side_of(deal_id)))
            self._consume(span_start, span_end)

    def _read_exit(self, deal: Tag, instrument: Instrument, verb: _Hit, span_start: int, span_end: int) -> Fact | None:
        """One exit clause: its share, price, take and execution as the wording settles them."""
        sentence = self._text[span_start:span_end]
        after = self._text[verb.end : min(span_end, verb.end + 48)]
        before = self._text[span_start : verb.start]
        manual = v.MANUAL_WORDING.search(sentence) is not None
        price, approximate = self._read_price(sentence)
        flags: tuple[Flag, ...] = (_APPROXIMATE,) if approximate else ()
        whole = Share(basis="remainder", fraction="1")
        share, final, remainder_before = self._read_share(after, before)
        if v.NEAR_ZERO.search(sentence) is not None:
            # the trader left near breakeven: the whole remainder, whatever share the words name beside it
            return Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, flags=flags, share=whole, price=price, execution="market", trigger="manual", remainder_before=remainder_before)
        if v.TAKE_LAST.search(sentence) is not None:
            return Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, flags=flags, share=whole, price=price, execution="manual" if manual else "limit", trigger="manual" if manual else "take")
        index_hit = v.TAKE_INDEX.search(sentence)
        if index_hit is not None:
            index = self._take_ordinal(index_hit.group(1))
            # «единственный тейк» asks for the whole position by wording; when the ledger knows that take, its own share wins (O9)
            only = Share(basis="original", fraction="1") if index_hit.group(1).lower().startswith("единственн") else None
            return Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, flags=flags, share=only, take_index=index, price=price, execution="manual" if manual else "limit", trigger="manual" if manual else "take")
        if v.TAKE_RIGHT_AFTER.match(after) is not None and v.TAKE_VERB.fullmatch(verb.group(0)) is not None:
            # «закрыл тейк» / «ударил в тейк»: a take the wording names by no index; the ledger resolves its one live take
            return Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, flags=flags, price=price, execution="manual" if manual else "limit", trigger="manual" if manual else "take")
        if share is None and price is None:
            # «закрыл» / «вышел» naming neither a share nor a level: the trader left the whole remainder (O21)
            share = whole
        if manual or price is None:
            execution: Execution = "market"
            trigger: Trigger = "manual"
        else:
            execution = "limit"
            trigger = "take"
        return Exit(kind="exit", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument, flags=flags, share=share, price=price, execution=execution, trigger=trigger, final=final, remainder_before=remainder_before)

    @staticmethod
    def _read_share(after: str, before: str) -> tuple[Share | None, bool, str | None]:
        """The exit's share: of the original position, or of the remainder the wording names (O2, O14).

        The third value is the remainder the wording says the exit closes («оставшиеся 20%» is
        a fifth of the position), for the ledger to check against its own before the exit.
        """
        match = v.SHARE_AFTER.match(after)
        if match is None:
            if v.SHARE_BEFORE.search(before) is not None:
                return Share(basis="remainder", fraction="1"), False, None
            return None, False, None
        words = match.group("share")
        if _HALF_OF_REMAINDER.match(words) is not None:
            return Share(basis="remainder", fraction="1/2"), False, None
        if _REMAINDER_PREFIX.match(words) is not None:
            percent = _REMAINING_PERCENT.match(words)
            return Share(basis="remainder", fraction="1"), words.lower().startswith("последн"), f"{percent.group(1)}/100" if percent is not None else None
        if _WHOLE_REMAINDER.fullmatch(words) is not None:
            return Share(basis="remainder", fraction="1"), False, None
        fraction = _fraction_text(words)
        return (Share(basis="original", fraction=fraction), False, None) if fraction is not None else (None, False, None)

    def _closings(self, deal: Tag, text: str, offset: int, block_end: int, instrument: Instrument, pending: _Pending) -> None:
        """``Сделка закрыта`` after the exit that closes the deal; retrospective praise is not a close (O16)."""
        for hit in self._hits(v.CLOSE_CONFIRMED, text, offset):
            if hit.group("guard"):
                continue
            pending.add(hit.start, CloseConfirmed(kind="close_confirmed", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume(hit.start, hit.end)
        sweep = self._first(v.SWEEP, text, offset)
        if sweep is not None and pending.has(Exit):
            pending.add(sweep.start, CloseConfirmed(kind="close_confirmed", deal_id=deal.deal_id, source=self._source, side=deal.side, instrument=instrument))
            self._consume(sweep.start, sweep.end)

    def _annotations(
        self,
        deal: Tag,
        text: str,
        offset: int,
        block_end: int,
        block_lines: list[tuple[int, str]],
        pending: _Pending,
    ) -> None:
        """What the message states without acting: a remainder left, a size restated, a future intent."""
        for hit in self._hits(v.STATED_REMAINDER, text, offset):
            pending.add(hit.start, self._no_signal(deal.deal_id, "stated_remainder", report=False, stated_remainder=self._fraction_of(hit.group(1))))
            self._consume(hit.start, hit.end)
        for line_offset, line in block_lines:
            if v.EXIT_VERB.search(line) is not None or v.STOP_HIT.search(line) is not None or v.TAKE_LINE.search(line) is not None:
                continue
            restated = v.SIZE_RESTATED.match(line)
            if restated is not None:
                pending.add(line_offset, self._no_signal(deal.deal_id, "size_restated", report=False))
        for hit in self._hits(v.HYPOTHETICAL_CHANGE, text, offset):
            pending.add(hit.start, self._no_signal(deal.deal_id, "hypothetical"))
            self._consume_sentence(hit, offset, block_end)

    def _date_of(self, day: str, month: str) -> str:
        """``4 мая`` as the message's own year sees it (O26: the fill happened before the message)."""
        return f"{self._source.time.year:04d}-{v.MONTHS[month.lower()]:02d}-{int(day):02d}"

    @staticmethod
    def _fraction_of(words: str) -> str:
        """A stated remainder as a reduced fraction: «50%» is ``1/2``, «половина» is ``1/2``."""
        fraction = _fraction_text(words)
        if fraction is None:
            return "1/2"
        return format_fraction(Fraction(fraction))

    @staticmethod
    def _with_timeframe(instrument: Instrument, timeframe: str | None) -> Instrument:
        return Instrument(
            ticker=instrument.ticker,
            quote=instrument.quote,
            display=instrument.display,
            timeframe=timeframe,
            asset_class=instrument.asset_class,
        )

    # -- bulk forms ---------------------------------------------------------------------------------

    def _read_bulk(self, tags: list[Tag], body_lines: list[tuple[int, str]]) -> None:
        body = "\n".join(line for _, line in body_lines)
        hit = self._first(v.BULK_EXIT_EXCEPT_DEALS, body)
        if hit is not None:
            self._facts.append(
                BulkExit(
                    kind="bulk_exit",
                    deal_id=None,
                    source=self._source,
                    side=self._side_of_wording(hit.group(1)),
                    scope="all_open_positions",
                    except_deals=tuple(tag.deal_id for tag in tags),
                )
            )
            return
        keep = self._first(v.KEEP_ONLY, body)
        if keep is not None:
            self._read_keep_only(keep)
            return
        if v.BULK_CLOSE_VERB.search(body) is not None:
            self._facts.append(BulkExit(kind="bulk_exit", deal_id=None, source=self._source, scope="all_open_positions", deals=tuple(tag.deal_id for tag in tags)))
            return
        if v.STATUS_LIST.search(body) is not None:
            for tag in tags:
                self._facts.append(self._no_signal(tag.deal_id, "status_statement", position=True))
            return
        if _BULK_CANCEL_WORDS.search(body) is not None and _PENDING_WORDS.search(body) is not None:
            self._facts.append(BulkCancel(kind="bulk_cancel", deal_id=None, source=self._source, scope="all_unfilled_pendings", deals=tuple(tag.deal_id for tag in tags)))
            return
        for tag in tags:
            self._facts.append(self._no_signal(tag.deal_id, "commentary"))


def _fraction_text(words: str) -> str | None:
    """``2/3``, ``75%``, ``треть``, ``половину`` as a fraction string in the contract's form."""
    words = words.strip()
    if re.fullmatch(r"\d+\s*/\s*\d+", words) is not None:
        return re.sub(r"\s+", "", words)
    percent = re.fullmatch(r"(\d+)\s*%", words)
    if percent is not None:
        return f"{percent.group(1)}/100"
    lowered = words.lower()
    if lowered.startswith("треть") or lowered.startswith("третью"):
        return "1/3"
    if lowered.startswith("половин") or lowered.startswith("пол "):
        return "1/2"
    if lowered.startswith("четверт"):
        return "1/4"
    return None
