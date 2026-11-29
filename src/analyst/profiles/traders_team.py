"""Text profile of the «Traders team by Mozart» channel (002 backbone).

Turns channel text into channel-independent ``InterpretedFact`` records.
Grammar source: ``hermes/NOTES-text-grammar.md``; scope is the 002 spec —
ONE dominant action per message (survey §3 precedence: announcement →
correction → stop-out → bulk exit → partial exit → final exit → entry
change → size → TP change → breakeven → other stops → commentary).
Multi-fact emission happens only for messages carrying several deal
hashtags: announcements and bulk exits spawn one fact per deal.

Two passes (spec 002):
1. hashtag pass — ``#TICKER_{l|s}_{N}`` (case-insensitive) builds
   ``message_id -> deal ids`` in order of appearance;
2. parse pass — classify by the marker table and resolve the deal: the
   message's own hashtags first, else transitively up the reply chain
   (cycle-safe) to the nearest target carrying hashtags
   (``deal_by_reply_only=True``).

Readings the spec leaves open (documented; decided only where the grammar
notes settle them):
- The ``—`` divider line ends the action zone: text after it is
  commentary — it never reclassifies the action and never feeds price,
  share or size extraction. Evidence is the verbatim action-zone lines
  carrying the matched markers.
- Ticker case follows its source: the announcement header for standard
  single-deal headers (``ZEN``), the deal tag otherwise (``btc``). The
  engine joins by ``deal_id``, which is always lower-case.
- «без тейка» on an announcement becomes a take level carrying that note
  (the deal explicitly has no TP); the entry level carries the colour-zone
  note («по голубым линиям»).
- Exit prices stay in evidence only: the 002 contract has no exit-price
  slot, and no level role would be truthful for them.
- A bulk exit naming exceptions («кроме:») emits per-deal facts with
  ``negated=True`` (the listed deals do not close) plus
  ``bulk_target_unclear`` (the closed set is unnamed); close lists
  (message 8789) emit plain facts.
- «Стоп в БУ пока что НЕ» is STOP_SET with ``negated`` and
  ``negation_scope_unclear`` (survey §8.5 leaves the scope open).
- «Без БУ пока» negates the dominant fact it rides on (survey §3: the BU
  default explicitly not applied).
- «откуп» maps to EXIT_PARTIAL (buyback) per the marker table, even where
  the survey glossed a full buyback as final.
- Messages with several hashtags but a single non-announcement, non-bulk
  action attribute it to the first tag (the ``#tag - action`` update form
  puts the acting deal first); the other tags' actions are stacked and
  deferred to task 003.
- A negated exit verb («шорты пока не закрываю») is not an exit action:
  the line is skipped and the message falls through to other markers.
- Fractional sizes («на 1.5 СП») do not fit the int field: they stay
  ``None`` with the verbatim kept in evidence.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from analyst.domain.channel.facts import (
    AMBIGUOUS_TICKER,
    BULK_TARGET_UNCLEAR,
    LEVEL_ON_CHART,
    MODE_UNCLEAR,
    NEGATION_SCOPE_UNCLEAR,
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation

# Deal hashtags: #TICKER_{l|s}_{N} (spec 002, case-insensitive letters).
_TAG_RE = re.compile(r"#([A-Za-z0-9]+)_(l|s)_(\d+)", re.IGNORECASE)
_PIN_MARKERS = ("📌", "🔶")
_HEADER_TICKER_RE = re.compile(r"📌\s*([A-Za-z0-9]+)\s*/")
_NUMBERED_LINE_RE = re.compile(r"^\d\)\s*([A-Za-z0-9]+)\b")
_TIMEFRAME_RE = re.compile(r"(?<![0-9A-Za-z])(\d+[HDWM])(?![0-9A-Za-z])")
_HEDGE_RE = re.compile(r"хэдж", re.IGNORECASE)
_MODE_LINE_RE = re.compile(r"хэдж|отложк|с\s+текущ", re.IGNORECASE)
_NO_TP_RE = re.compile(r"\bбез\s+тейк\w*", re.IGNORECASE)
_ZONE_LINE_RE = re.compile(
    r"(?:по|на)\s+(?:голуб\w+|желт\w+)\s+лини\w*", re.IGNORECASE
)
_SIZE_SP_RE = re.compile(r"\bна\s+(\d+(?:\.\d+)?)\s?СП\b", re.IGNORECASE)
_CORRECTION_RE = re.compile(
    r"\b(?:исправил\w*|корректиро\w*|извиняюсь)\b", re.IGNORECASE
)
_STOP_OUT_RE = re.compile(r"\bвыбил\w*", re.IGNORECASE)
_NEG_EXIT_RE = re.compile(r"\bне\s+закр\w+", re.IGNORECASE)
_EXIT_VERB_RE = re.compile(
    r"\b(?:закры\w+|зафиксировал\w*|зафиксиру\w*|вышел\w*|вышла\w*|"
    r"выхож\w*|откуп\w*)\b",
    re.IGNORECASE,
)
_STRONG_FINAL_RE = re.compile(r"Well\s+Done|Готово|Сделка\s+закрыта", re.IGNORECASE)
_WEAK_FINAL_RE = re.compile(
    r"\b(?:финальн\w*|последн\w*\s+тейк\w*|все\s+цели|остатк\w*|оставш\w*|"
    r"вышел\s+из|в\s+ноль)\b",
    re.IGNORECASE,
)
# «ещё половину остатка» closes a share of the remainder (partial, 8948);
# a bare «остатки/оставшуюся» close is final (8741, 8797).
_REMAINDER_RE = re.compile(r"\b(?:остатк\w*|оставш\w*)\b", re.IGNORECASE)
_YET_RE = re.compile(r"\bещ[ёе]\b")
_TP_INDEX_RE = re.compile(r"\b(?:первый|второй)\s+тейк\w*", re.IGNORECASE)
_SHARE_WORD_RE = re.compile(r"\b(?:трет[ьиь]\w*|половин\w*|четверт\w*)\b")
_SHARE_FRACTION_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")
_SHARE_PERCENT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s?%\s*поз", re.IGNORECASE)
_TP_TOKEN_RE = re.compile(r"\bтейк\w*|\bТП\b", re.IGNORECASE)
_STOP_IN_BU_RE = re.compile(r"стоп\s+в\s+бу\b", re.IGNORECASE)
_NEG_STOP_IN_BU_RE = re.compile(
    r"стоп\s+в\s+бу\b[^\n]{0,30}?\bне\b", re.IGNORECASE
)
_NO_BU_RE = re.compile(r"\bбез\s+бу\b", re.IGNORECASE)
_BU_RE = re.compile(r"(?<!до\s)\bбу\b", re.IGNORECASE)
_TRIGGER_STOP_RE = re.compile(r"\b(?:СТ|ГП)\b", re.IGNORECASE)
_SIZE_ACTION_RE = re.compile(
    r"\b(?:добор\w*|добер\w*|добавл\w*|докуп\w*|увелич\w*\s+объем\w*|"
    r"сократ\w*)\b",
    re.IGNORECASE,
)
_ENTRY_ACTION_RE = re.compile(
    r"отложк|лимитк|\bактивир\w*|по\s+текущим", re.IGNORECASE
)
_KEEP_LIST_RE = re.compile(r"\bкроме\b|оставл\w*\s+только", re.IGNORECASE)
_BARE_TICKER_RE = re.compile(r"\b([A-Z]{2,10})\b")
_DIVIDER_LINES = frozenset({"—", "–"})
# Module-private sentinel: «take the message's resolved deal» in _fact.
_UNSET = "\x00message-deal"

# Price tokens, in priority order: $-suffixed («97000$»), bare decimals
# («0.0197»), or a preposition plus a 2+ digit integer («на 86230»).
_PRICE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?P<num>\d+(?:\.\d+)?)\$"),
    re.compile(r"(?P<num>\d+\.\d+)"),
    re.compile(r"(?:\b(?:по|на|от)\s*|~\s*)(?P<num>\d{2,})(?![HDWM%])"),
)


def _action_zone(text: str) -> str:
    """Text before the first ``—`` divider line; after it is commentary."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.strip() in _DIVIDER_LINES:
            return "\n".join(lines[:index])
    return text


def _stripped_lines(zone: str) -> tuple[str, ...]:
    return tuple(line.strip() for line in zone.split("\n") if line.strip())


def _marker_lines(
    lines: tuple[str, ...], *patterns: re.Pattern[str]
) -> tuple[str, ...]:
    """Verbatim lines carrying any of the markers, in text order."""
    return tuple(
        line
        for line in lines
        if any(pattern.search(line) for pattern in patterns)
    )


def _deal_ticker(deal_id: str) -> str:
    return deal_id.partition("_")[0]


def _deal_side(deal_id: str) -> Side:
    tail = deal_id.partition("_")[2]
    return Side.SHORT if tail.startswith("s_") else Side.LONG


def _first_timeframe(zone: str) -> str | None:
    match = _TIMEFRAME_RE.search(zone)
    return match.group(1) if match else None


def _first_price(zone: str) -> float | None:
    best: tuple[int, int, float] | None = None
    for order, pattern in enumerate(_PRICE_PATTERNS):
        match = pattern.search(zone)
        if match is None:
            continue
        key = (match.start(), order)
        if best is None or key < (best[0], best[1]):
            best = (match.start(), order, float(match.group("num")))
    return best[2] if best is not None else None


def _size_sp(zone: str) -> int | None:
    """«на N СП» — fractional sizes do not fit the int field (stay None)."""
    match = _SIZE_SP_RE.search(zone)
    if match is None:
        return None
    value = float(match.group(1))
    return int(value) if value.is_integer() else None


def _numbered_sizes(lines: tuple[str, ...]) -> dict[str, tuple[int | None, str]]:
    """Map lower-case tag ticker -> (size, line) from «N) TICKER - …» lines."""
    result: dict[str, tuple[int | None, str]] = {}
    for line in lines:
        header_match = _NUMBERED_LINE_RE.match(line)
        if header_match is None:
            continue
        ticker = header_match.group(1).lower()
        if ticker not in result:
            result[ticker] = (_size_sp(line), line)
    return result


def _share(zone: str) -> tuple[float, str] | None:
    """Share of the position as (fraction, verbatim token), text-stated only."""
    word = _SHARE_WORD_RE.search(zone)
    if word is not None:
        token = word.group(0)
        lowered = token.lower()
        if lowered.startswith("трет"):
            return 1 / 3, token
        if lowered.startswith("половин"):
            return 1 / 2, token
        return 1 / 4, token
    fraction = _SHARE_FRACTION_RE.search(zone)
    if fraction is not None:
        value = int(fraction.group(1)) / int(fraction.group(2))
        return value, fraction.group(0)
    percent = _SHARE_PERCENT_RE.search(zone)
    if percent is not None:
        return float(percent.group(1)) / 100, percent.group(1) + "%"
    return None


def _tp_marker(zone: str) -> re.Match[str] | None:
    """A тейк/ТП mention that is not «без тейка» (a TP negation)."""
    for match in _TP_TOKEN_RE.finditer(zone):
        before = zone[max(0, match.start() - 5) : match.start()]
        if before.strip().endswith("без"):
            continue
        return match
    return None


def _negation(zone: str) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """BU negation phrases riding the dominant fact: (negated, flags, lines)."""
    lines = _stripped_lines(zone)
    neg_stop_lines = _marker_lines(lines, _NEG_STOP_IN_BU_RE)
    if neg_stop_lines:
        return True, (NEGATION_SCOPE_UNCLEAR,), neg_stop_lines
    no_bu_lines = _marker_lines(lines, _NO_BU_RE)
    if no_bu_lines:
        return True, (), no_bu_lines
    return False, (), ()


def _bare_tickers(zone: str) -> tuple[str, ...]:
    """Upper-case standalone tokens (bulk exits by bare ticker names)."""
    return tuple(
        token
        for token in _BARE_TICKER_RE.findall(zone)
        if not _TAG_RE.search(token)
    )


def _exit_lines(lines: tuple[str, ...]) -> tuple[str, ...]:
    """Lines stating an exit; a negated verb («не закрываю») is not one."""
    return tuple(
        line
        for line in lines
        if not _NEG_EXIT_RE.search(line)
        and (_EXIT_VERB_RE.search(line) or _STRONG_FINAL_RE.search(line))
    )


@dataclass(frozen=True)
class _Message:
    """Per-message parse context shared by the classifier branches."""

    observation: SourceObservation
    zone: str
    lines: tuple[str, ...]
    own: tuple[str, ...]
    deal: str | None
    deal_by_reply: bool


class TradersTeamTextProfile:
    """Channel text profile for «Traders team by Mozart» (002 backbone)."""

    def parse_all(
        self, observations: Iterable[SourceObservation]
    ) -> Iterator[InterpretedFact]:
        tags: dict[int, tuple[str, ...]] = {}
        by_id: dict[int, SourceObservation] = {}
        observation_list = list(observations)
        for observation in observation_list:
            text = observation.text
            if text:
                found = tuple(
                    match.group(0)[1:].lower() for match in _TAG_RE.finditer(text)
                )
                if found:
                    tags[observation.message_id] = found
            by_id[observation.message_id] = observation
        for observation in observation_list:
            if not observation.text:
                continue
            yield from self._parse_message(observation, tags, by_id)

    def _parse_message(
        self,
        observation: SourceObservation,
        tags: dict[int, tuple[str, ...]],
        by_id: dict[int, SourceObservation],
    ) -> Iterator[InterpretedFact]:
        zone = _action_zone(observation.text or "")
        lines = _stripped_lines(zone)
        if not lines:
            return
        own = tags.get(observation.message_id, ())
        deal, by_reply = self._resolve_deal(observation, tags, by_id)
        message = _Message(
            observation=observation,
            zone=zone,
            lines=lines,
            own=own,
            deal=deal,
            deal_by_reply=by_reply,
        )
        first = lines[0]
        pinned = first.startswith(_PIN_MARKERS)
        if pinned and not own:
            # Pin marker without a deal tag: stream/course/dictionary post.
            yield self._fact(
                message,
                kind=FactKind.CHANNEL_META,
                deal_id=None,
                evidence=(first,),
            )
            return
        if pinned:
            yield from self._announcements(message)
            return
        if _CORRECTION_RE.search(zone):
            evidence = _marker_lines(lines, _CORRECTION_RE)
            yield self._fact(message, kind=FactKind.CORRECTION, evidence=evidence)
            return
        if _STOP_OUT_RE.search(zone):
            negated, flags, neg_lines = _negation(zone)
            evidence = _marker_lines(lines, _STOP_OUT_RE) + neg_lines
            yield self._fact(
                message,
                kind=FactKind.STOP_OUT,
                negated=negated,
                uncertainty=flags,
                evidence=evidence,
            )
            return
        if _exit_lines(lines):
            yield from self._exit_facts(message)
            return
        if _ENTRY_ACTION_RE.search(zone):
            yield self._entry_change(message)
            return
        if _SIZE_ACTION_RE.search(zone):
            yield self._size_override(message)
            return
        if _tp_marker(zone) is not None:
            price = _first_price(zone)
            level = Level(price, price is None, "take")
            evidence = tuple(
                line for line in lines if _tp_marker(line) is not None
            )
            yield self._fact(
                message, kind=FactKind.TP_CHANGE, levels=(level,), evidence=evidence
            )
            return
        neg_stop_lines = _marker_lines(lines, _NEG_STOP_IN_BU_RE)
        if neg_stop_lines:
            # «Стоп в БУ пока что НЕ» — scope open (survey §8.5): encoded,
            # not decided.
            yield self._fact(
                message,
                kind=FactKind.STOP_SET,
                negated=True,
                uncertainty=(NEGATION_SCOPE_UNCLEAR,),
                evidence=neg_stop_lines,
            )
            return
        stop_in_bu_lines = _marker_lines(lines, _STOP_IN_BU_RE)
        if stop_in_bu_lines:
            # «Стоп в БУ» — fixed (non-trigger) stop at the averaged entry,
            # per the channel dictionary (pinned message 9280).
            price = _first_price(zone)
            level = Level(
                price, price is None, "stop", note="fixed at averaged entry"
            )
            yield self._fact(
                message,
                kind=FactKind.STOP_SET,
                levels=(level,),
                evidence=stop_in_bu_lines,
            )
            return
        no_bu_lines = _marker_lines(lines, _NO_BU_RE)
        if no_bu_lines:
            # «Без БУ пока» — the default BU move explicitly not applied.
            yield self._fact(
                message, kind=FactKind.BREAKEVEN_MOVE, negated=True,
                evidence=no_bu_lines,
            )
            return
        bu_lines = _marker_lines(lines, _BU_RE)
        if bu_lines:
            price = _first_price(zone)
            level = Level(price, price is None, "stop")
            yield self._fact(
                message, kind=FactKind.BREAKEVEN_MOVE, levels=(level,),
                evidence=bu_lines,
            )
            return
        trigger = _TRIGGER_STOP_RE.search(zone)
        if trigger is not None:
            # СТ / ГП — trigger stops; the kind is kept in the level note.
            level = Level(None, True, "stop", note=trigger.group(0))
            evidence = _marker_lines(lines, _TRIGGER_STOP_RE)
            yield self._fact(
                message, kind=FactKind.STOP_SET, levels=(level,), evidence=evidence
            )
            return
        yield self._fact(message, kind=FactKind.COMMENTARY, evidence=(first,))

    def _resolve_deal(
        self,
        observation: SourceObservation,
        tags: dict[int, tuple[str, ...]],
        by_id: dict[int, SourceObservation],
    ) -> tuple[str | None, bool]:
        """Own first hashtag, else the reply chain (transitive, cycle-safe)."""
        own = tags.get(observation.message_id)
        if own:
            return own[0], False
        seen = {observation.message_id}
        target = observation.reply_to_message_id
        while target is not None and target not in seen:
            seen.add(target)
            target_observation = by_id.get(target)
            if target_observation is None:
                return None, False
            found = tags.get(target)
            if found:
                return found[0], True
            target = target_observation.reply_to_message_id
        return None, False

    def _announcements(self, message: _Message) -> Iterator[InterpretedFact]:
        zone, lines, own = message.zone, message.lines, message.own
        if _HEDGE_RE.search(zone):
            mode: str | None = "hedge_short"
        elif re.search(r"отложк", zone, re.IGNORECASE):
            mode = "pending"
        elif re.search(r"с\s+текущ", zone, re.IGNORECASE):
            mode = "current"
        else:
            mode = None
        uncertainty: tuple[str, ...] = () if mode else (MODE_UNCLEAR,)
        timeframe = _first_timeframe(zone)
        header = lines[0]
        header_match = _HEADER_TICKER_RE.search(header)
        header_ticker = header_match.group(1) if header_match else None
        sizes = _numbered_sizes(lines)
        zone_size = _size_sp(zone) if len(own) == 1 else None
        zone_match = _ZONE_LINE_RE.search(zone)
        zone_note = zone_match.group(0) if zone_match else None
        no_tp = _NO_TP_RE.search(zone)
        mode_line = next(
            (line for line in lines if _MODE_LINE_RE.search(line)), None
        )
        base_evidence = [header]
        if mode_line is not None and mode_line != header:
            base_evidence.append(mode_line)
        levels = [Level(None, True, "entry", note=zone_note)]
        if no_tp is not None:
            levels.append(Level(None, True, "take", note=no_tp.group(0)))
        for deal in own:
            tag_ticker = _deal_ticker(deal)
            ticker = (
                header_ticker
                if header_ticker is not None and len(own) == 1
                else tag_ticker
            )
            side = Side.SHORT if mode == "hedge_short" else _deal_side(deal)
            numbered = sizes.get(tag_ticker)
            size = numbered[0] if numbered is not None else zone_size
            evidence = list(base_evidence)
            if numbered is not None:
                evidence.append(numbered[1])
            yield self._fact(
                message,
                kind=FactKind.DEAL_ANNOUNCED,
                deal_id=deal,
                deal_by_reply_only=False,
                ticker=ticker,
                side=side,
                timeframe=timeframe,
                mode=mode,
                levels=tuple(levels),
                size_sp=size,
                uncertainty=uncertainty,
                evidence=tuple(evidence),
            )

    def _exit_facts(self, message: _Message) -> Iterator[InterpretedFact]:
        indicator_lines = _exit_lines(message.lines)
        indicator_text = " ".join(indicator_lines)
        weak_final = any(
            _WEAK_FINAL_RE.search(line) is not None
            and not (_REMAINDER_RE.search(line) and _YET_RE.search(line))
            for line in indicator_lines
        )
        share_pair = _share(indicator_text)
        buyback = re.search(r"\bоткуп\w*", indicator_text) is not None
        partial_index = _TP_INDEX_RE.search(indicator_text) is not None
        keep_list = _KEEP_LIST_RE.search(message.zone) is not None
        negated, neg_flags, neg_lines = _negation(message.zone)
        evidence = indicator_lines + tuple(
            line for line in neg_lines if line not in indicator_lines
        )
        if len(message.own) >= 2:
            flags = (BULK_TARGET_UNCLEAR,) if keep_list else ()
            for deal in message.own:
                yield self._fact(
                    message,
                    kind=FactKind.EXIT_BULK,
                    deal_id=deal,
                    deal_by_reply_only=False,
                    negated=keep_list,
                    uncertainty=flags,
                    evidence=evidence,
                )
            return
        bare = _bare_tickers(message.zone)
        if len(bare) >= 2:
            flags = (AMBIGUOUS_TICKER,) + (
                (BULK_TARGET_UNCLEAR,) if keep_list else ()
            )
            for ticker in bare:
                yield self._fact(
                    message,
                    kind=FactKind.EXIT_BULK,
                    deal_id=None,
                    deal_by_reply_only=False,
                    ticker=ticker,
                    negated=keep_list,
                    uncertainty=flags,
                    evidence=evidence,
                )
            return
        if weak_final:
            kind = FactKind.EXIT_FINAL
        elif buyback or share_pair is not None or partial_index:
            kind = FactKind.EXIT_PARTIAL
        else:
            kind = FactKind.EXIT_FINAL
        share_value = share_pair[0] if share_pair is not None else None
        share_verbatim = share_pair[1] if share_pair is not None else None
        yield self._fact(
            message,
            kind=kind,
            deal_id=message.deal,
            deal_by_reply_only=message.deal_by_reply,
            share=share_value,
            share_verbatim=share_verbatim,
            negated=negated,
            uncertainty=neg_flags,
            evidence=evidence,
        )

    def _entry_change(self, message: _Message) -> InterpretedFact:
        price = _first_price(message.zone)
        level = Level(price, price is None, "entry")
        negated, flags, neg_lines = _negation(message.zone)
        evidence = (
            _marker_lines(message.lines, _ENTRY_ACTION_RE) + neg_lines
        )
        return self._fact(
            message,
            kind=FactKind.ENTRY_CHANGE,
            deal_id=message.deal,
            deal_by_reply_only=message.deal_by_reply,
            levels=(level,),
            negated=negated,
            uncertainty=flags,
            evidence=evidence,
        )

    def _size_override(self, message: _Message) -> InterpretedFact:
        zone_match = _ZONE_LINE_RE.search(message.zone)
        levels: tuple[Level, ...] = (
            (
                Level(
                    None,
                    True,
                    "extra_buy",
                    note=zone_match.group(0) if zone_match else None,
                ),
            )
            if zone_match
            else ()
        )
        evidence = _marker_lines(message.lines, _SIZE_ACTION_RE)
        return self._fact(
            message,
            kind=FactKind.SIZE_OVERRIDE,
            deal_id=message.deal,
            deal_by_reply_only=message.deal_by_reply,
            levels=levels,
            size_sp=_size_sp(message.zone),
            evidence=evidence,
        )

    def _fact(
        self,
        message: _Message,
        *,
        kind: FactKind,
        deal_id: str | None = _UNSET,
        deal_by_reply_only: bool = False,
        ticker: str | None = None,
        side: Side | None = None,
        timeframe: str | None = None,
        mode: str | None = None,
        levels: tuple[Level, ...] = (),
        share: float | None = None,
        share_verbatim: str | None = None,
        size_sp: int | None = None,
        negated: bool = False,
        uncertainty: tuple[str, ...] = (),
        evidence: tuple[str, ...] = (),
    ) -> InterpretedFact:
        if deal_id == _UNSET:
            # Default: the message's resolved deal (own tag or reply chain).
            deal_id = message.deal
            deal_by_reply_only = message.deal_by_reply
        flags = list(uncertainty)
        if ticker is None and deal_id is not None:
            ticker = _deal_ticker(deal_id)
        if side is None and deal_id is not None:
            side = _deal_side(deal_id)
        if ticker is not None and len(ticker) <= 2 and AMBIGUOUS_TICKER not in flags:
            flags.append(AMBIGUOUS_TICKER)
        if any(level.price is None for level in levels) and LEVEL_ON_CHART not in flags:
            flags.append(LEVEL_ON_CHART)
        return InterpretedFact(
            message_id=message.observation.message_id,
            time=message.observation.time,
            continuation=message.observation.time is None,
            deal_id=deal_id,
            deal_by_reply_only=deal_by_reply_only,
            ticker=ticker,
            side=side,
            timeframe=timeframe,
            kind=kind,
            mode=mode,
            levels=levels,
            share=share,
            share_verbatim=share_verbatim,
            size_sp=size_sp,
            negated=negated,
            uncertainty=tuple(flags),
            evidence=evidence,
        )
