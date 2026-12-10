"""``MozartProfile``: the first channel's reading of one observation into facts.

The profile is a pure function of the observation and the ledger context — no state, no clock, no
I/O of its own — so the same stream read twice yields the same facts. Order of reading:

1. A delete is a tombstone: ``MESSAGE_DELETED`` verbatim, nothing interpreted (OBS-3, FACT-20).
2. A voice message is ``VOICE``: not a trigger, accompanying information ignored (O11, NOSIG-3).
3. A 📌 message of an announce shape is one ``DEAL_ANNOUNCE`` per instrument (FACT-2).
4. Otherwise the message is split into its instruction segments (``text.structure``); each clause is
   scanned for the entry-lifecycle families (``lifecycle.scan``) and for the position families
   (``positions.scan``: takes, exits, stop-outs, take-plan changes, stops, BU suppression —
   Phase 4b). A clause that states none of them is a remark (``COMMENTARY``) or ``UNHANDLED``.
5. When a chart provider is composed with the profile (``MozartProfile(charts=…)``), every fact that
   left a level to the chart is resolved against the evidence the provider reads off the message's
   chart — the roles the text asked for, arbitrated under O18 and O24 (``charts.resolve``, Phase 5).
   Without a provider the levels stay unresolved for a later reader, as in Phase 4a. A take the text
   does not price takes the chart's current-price marker as its level: it is at market (O37).
6. An edit observation — a later revision of a message — is a retraction of its own message carrying
   the corrected reading (O39): the engine withdraws what the earlier revision's facts did and replays
   the corrected facts in their place, and logs the record as important. Where the corrected text is
   itself a correction of a wrong tag, that correction is the revision — it withdraws the earlier revision
   of its own message beside the message it corrects — and the other facts of the corrected text follow
   it as the message's own (FACT-8). The engine reads a revision it meets first as the message itself.

Within a segment the facts keep the text's reading: the entry first, then the closes, the plan
changes, the stops and the suppressions (scope item 7 — 8702, 8936, 9113). A take, an exit or a
stop-out is carried under the segment's tags, or under the one deal the replied-to message fed when
the text names none (8703 fixes the BU of 8702). The grammatical subject decides a stop-out from a
manual close (O15, O21); retrospective praise is commentary (O16).

Levels the text does not price are carried unresolved for the image phase (O8, UNC-1) — a cancelled
pending excepted: a cancel has no price to read (O30). A repeated announce is emitted as the same
announce again — the engine resolves the duplicate against the live deal (NOSIG-4). Nothing is
guessed: what the grammar does not recognize is ``UNHANDLED`` with the message kept in the note, and
an exception inside the profile becomes one too (scope item 8).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, cast

from analyst.domain.channel import (
    Add,
    Commentary,
    DealAnnounce,
    EntryCancel,
    EntryChange,
    EntryFill,
    Exit,
    Fact,
    FactBase,
    Level,
    MessageDeleted,
    Retraction,
    Scope,
    SourceObservation,
    SourceReference,
    Stop,
    StopOut,
    StopSet,
    StopSuppress,
    Take,
    TakePlanChange,
    Uncertainty,
    Unhandled,
    Voice,
    ZoneRequest,
)
from analyst.domain.signals.vocabulary import LevelColor, Marker, Side
from analyst.ports.extraction import SignalExtractionProtocol
from analyst.ports.profile import (
    ChannelProfileProtocol,
    InterpretationContext,
    LedgerTake,
)
from analyst.profiles.mozart import announces, charts, lifecycle, positions
from analyst.profiles.mozart.announces import AnnounceReading, Instrument, read_announce
from analyst.profiles.mozart.charts import CHART_GIVES_NO_LEVEL, CHART_NOTE
from analyst.profiles.mozart.lifecycle import Reading
from analyst.profiles.mozart.positions import PositionReading, Scan
from analyst.profiles.mozart.tags import Tag, find_tags, parse_tag, tag_token
from analyst.profiles.mozart.text import Segment, structure

PRAISE_NOTE = "praise or completion remark beside the action; commentary, never a second close (O16)"
BARE_BU_NOTE = "«без БУ» with no take in the message: nothing is suppressed, the message is not processed (O3)"
PANEL_MAPPING_BY_ORDER = "panel_mapping_by_order"
"""The evidence marker of a multi-panel chart mapped to the enumerated deals in text order (UNC-7)."""
ENTRY_KIND_NOT_STATED = (
    "The text names neither «С текущих» nor «Отложка»; the market kind is the reading FACT-14 pins "
    "and rests on the purple entry sitting at the chart's current price, which the image phase confirms (UNC-6)."
)
PANEL_MAPPING = (
    "One message names several deals over a chart of several panels without saying which panel is whose; "
    "the text's order is carried for the image phase to confirm (UNC-7)."
)
ONE_PANEL_NOTE = "several announces share one chart that gives no panel to each"
"""What an announce says when the message names several deals and the chart cannot give each its panel
(UNC-7): no panel is attributed by guesswork, and the levels stay unread with the reason beside them."""
CONTESTED_NOTE = (
    "«вышла в ноль» is read as the BU stop firing (O15: the position is the subject). The same message says "
    "the previously set takes remain actual, which a closed position contradicts (UNC-6)."
)
SCOPE_NOTE = "Resolved against the ledger's latest state per deal (O7)."
NOTE_TEXT_LIMIT = 300
_PLACEHOLDER_ID = "x:0#0"
"""A fact's id before the message's facts are numbered (FACT-1); replaced once they are in order."""

Role = Literal["entry", "zone", "take", "stop"]
Rank = Literal[0, 1, 2, 3, 4]
"""Where a family stands in a segment's reading order when positions tie: the entry the message reports
(0 — a fill precedes the close taken after it, 9056), the closes (1), the plan and an inline announce (2),
the stop (3), the suppression (4)."""

_CLOSES = (Take, Exit, StopOut)
"""The families that close a share of a position: praise and the closing markers attach to them alone."""

_RANK: dict[str, Rank] = {
    "entry": 0,
    "take": 1,
    "exit": 1,
    "stop_out": 1,
    "plan": 2,
    "stop_set": 3,
    "stop_suppress": 4,
}


class _Numbered:
    """The facts of one message, collected in reading order and numbered when complete (FACT-17)."""

    def __init__(self, observation: SourceObservation) -> None:
        self.observation = observation
        self.source = SourceReference(
            source=observation.source,
            message_id=observation.id,
            observed_at=observation.observed_at,
            sent_at=observation.sent_at,
            reply_to=observation.reply_to,
        )
        self._drafts: list[tuple[tuple[int, int, int, int, int], FactBase]] = []
        self._sequence = 0

    def add(self, order: tuple[int, int], fact: FactBase, *, sub: int = 0, rank: Rank = 0) -> None:
        """Place a fact by its segment and its family's rank — the entry the message reports, the closes, the
        plan and an inline announce, the stop, the suppression — then by its position in the clause; ``sub``
        orders facts that share both (the cancel before the market entry it precedes)."""
        self._drafts.append(((order[0], rank, order[1], sub, self._sequence), fact))
        self._sequence += 1

    @property
    def count(self) -> int:
        return len(self._drafts)

    def collapse(self) -> None:
        """A message that is one remark over several segments is one fact: the segments are the
        channel's layout, not several instructions."""
        facts = [fact for _, fact in self._drafts]
        if len(facts) < 2 or not all(isinstance(fact, Commentary) for fact in facts):
            return
        first = facts[0]
        deal = first.deal if all(fact.deal == first.deal for fact in facts) else None
        merged: FactBase = first.model_copy(update={"deal": deal})
        self._drafts = [(self._drafts[0][0], merged)]

    def facts(self) -> tuple[Fact, ...]:
        prefix = f"{self.observation.source}:{self.observation.id}#"
        ordered = [fact for _, fact in sorted(self._drafts, key=lambda draft: draft[0])]
        return tuple(cast(Fact, fact.model_copy(update={"id": f"{prefix}{index}"})) for index, fact in enumerate(ordered))


@dataclass(frozen=True)
class _Target:
    """The deal a position fact acts on: its tag as the segment states it, or as the replied-to
    message fed it — the deal id with the side and the symbol its tag spells."""

    deal: str
    side: Side
    symbol: str


class MozartProfile(ChannelProfileProtocol):
    """The profile of «Traders team by Mozart»: tags, announcements, the entry lifecycle and the
    position lifecycle. ``charts`` is the chart-evidence provider the composition selects — the one
    place a provider is chosen (architecture: a source or provider choice is resolved once at
    composition); ``None`` leaves every chart level unresolved, as a text-only composition does."""

    def __init__(self, charts: SignalExtractionProtocol | None = None) -> None:
        self._charts = charts

    def interpret(self, observation: SourceObservation, context: InterpretationContext) -> tuple[Fact, ...]:
        try:
            facts = self._read(observation, context)
            return self._revise(observation, facts) if observation.kind == "edit" else facts
        except Exception as error:  # noqa: BLE001 — the profile never throws on arbitrary text (scope 8)
            text = observation.text.strip()
            unread = (
                Unhandled(
                    id=f"{observation.source}:{observation.id}#0",
                    source=self._source(observation),
                    notes=(f"not read: {type(error).__name__}: {error}"[:NOTE_TEXT_LIMIT], text[:NOTE_TEXT_LIMIT]),
                ),
            )
            return self._revise(observation, unread) if observation.kind == "edit" else unread

    @staticmethod
    def _revise(observation: SourceObservation, facts: tuple[Fact, ...]) -> tuple[Fact, ...]:
        """An edit observation — a later revision of a message — as facts (O39: «по исправленной. и ворнинг
        лог»). The corrected text is the one the engine acts on. The revision is a retraction of its own message
        carrying the corrected reading as its replacements: what the earlier revision's facts did is withdrawn
        and the corrected facts are replayed in their place, so the ledger's end state equals acting once on the
        corrected text — the state the saved export, which holds the edited text alone, reaches. The engine logs
        the record as important. Where the corrected text is itself a correction of a wrong tag (FACT-8), a
        retraction cannot carry it as a replacement: the correction is the revision — it withdraws the earlier
        revision of its own message beside the message it corrects — and it leads the corrected text's other
        facts, which follow it as the message's own."""
        corrections = [fact for fact in facts if isinstance(fact, Retraction)]
        if corrections:
            first = corrections[0]
            return (first.model_copy(update={"revises_message_id": observation.id}), *(fact for fact in facts if fact is not first))
        return (
            Retraction(
                id=f"{observation.source}:{observation.id}#0",
                source=MozartProfile._source(observation),
                withdraws_message_id=observation.id,
                withdraws_deal=None,
                replacements=facts,
            ),
        )

    # ---- the reading ----------------------------------------------------------------------------------

    def _read(self, observation: SourceObservation, context: InterpretationContext) -> tuple[Fact, ...]:
        if observation.kind == "delete":
            return (
                MessageDeleted(
                    id=f"{observation.source}:{observation.id}#0",
                    source=SourceReference(source=observation.source, message_id=observation.id, observed_at=observation.observed_at),
                ),
            )
        numbered = _Numbered(observation)
        if observation.voice:
            numbered.add((0, 0), Voice(id=_PLACEHOLDER_ID, source=numbered.source, markers=_markers(observation, unresolved=False, extra_text=False)))
            return numbered.facts()
        text = observation.text
        if not text.strip():
            numbered.add((0, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, markers=_markers(observation, unresolved=False, extra_text=False), notes=("no text",)))
            return numbered.facts()
        announce = read_announce(text)
        if announce is not None:
            for instrument, tag in zip(announce.instruments, announce.tags, strict=True):
                numbered.add((0, 0), self._announce_fact(numbered, announce, instrument, tag))
        else:
            for index, segment in enumerate(structure(text)):
                self._segment(numbered, index, segment, context)
            numbered.collapse()
            if not numbered.count:
                numbered.add((0, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, markers=_markers(observation, unresolved=False, extra_text=False)))
        return self._with_chart(observation, numbered.facts(), context)

    # ---- the chart's evidence (Phase 5) -----------------------------------------------------------------

    def _with_chart(self, observation: SourceObservation, facts: tuple[Fact, ...], context: InterpretationContext) -> tuple[Fact, ...]:
        """Resolve what the text left to the chart against the provider's evidence of the message's
        first photo — once per message, for the facts that ask and only for them: a fact the text
        priced itself is compared with the chart's lines, never re-priced (8755), and a cancel is never
        asked (O30). A chart of several panels is mapped to the deals an announce enumerates, in the
        text's order, with the marker ``panel_mapping_by_order`` beside the standing
        ``panel_mapping_unsettled`` (UNC-7); a fact that cannot be mapped to a panel — several
        announces over one panel, a chart whose panels do not match the enumerated deals — keeps its
        levels unresolved. A take the text does not price asks the chart for one thing, the current-price
        marker — its level at market (O37); one the text prices is compared with the chart's greens, never
        re-priced; and the plan a plan change draws finds gone the takes the same message's own closes took
        (FACT-17, 9068). An entry change or an announce whose level a chart that was read gives none is
        marked ``chart_gives_no_level`` — the warning log (O41, O43; ``_no_level_warning``)."""
        if self._charts is None:
            return facts
        if not observation.photos:
            return facts
        if not any(charts.needs_chart(fact) for fact in facts):
            return facts
        evidence = self._charts.extract(observation.photos[0])
        panels = len(evidence.panels)
        read = panels > 0
        announces_ = [fact for fact in facts if isinstance(fact, DealAnnounce)]
        by_order = panels > 1 and len(announces_) == panels
        one_panel = panels == 1 and len(announces_) <= 1
        plan_changes = {fact.deal for fact in facts if isinstance(fact, TakePlanChange)}
        resolved: list[Fact] = []
        for fact in facts:
            panel: int | None = 0 if one_panel else None
            notes: tuple[str, ...] = ()
            uncertainties: tuple[Uncertainty, ...] = ()
            markers: tuple[Marker, ...] = ()
            if by_order and isinstance(fact, DealAnnounce):
                panel = announces_.index(fact)
                notes = (f"{PANEL_MAPPING_BY_ORDER}: {panels} panels read on the chart; panel {panel + 1} of {panels} is {fact.deal} ({fact.symbol}), by the text's order (UNC-7).",)
                markers = (PANEL_MAPPING_BY_ORDER,)
            elif isinstance(fact, DealAnnounce) and len(announces_) > 1 and not by_order:
                # Several announces and no panel each: nothing is attributed by guesswork, and each announce
                # says why its levels stay unread — one panel for two deals, or a chart with none (UNC-7).
                notes = (f"{ONE_PANEL_NOTE}: {panels} panel{'s' if panels != 1 else ''} read on the chart for {len(announces_)} announced deals; no panel is attributed to {fact.deal}, and its levels stay unresolved.",)
                uncertainties = (Uncertainty(kind="panel_mapping_unsettled", detail=f"{fact.deal}: {ONE_PANEL_NOTE}"),)
                markers = ("panel_mapping_unsettled",)
            if not charts.needs_chart(fact):
                resolved.append(_speak_mapping(fact, notes, uncertainties, markers) if notes else fact)
                continue
            held = context.plan(fact.deal) if isinstance(fact, TakePlanChange) else ()
            # A plan change applies after the message's own closes (FACT-17): the level such a take closed
            # is gone by then, as the ledger will hold it once the close is applied.
            if isinstance(fact, TakePlanChange):
                plan = context.plan(fact.deal)
                closed_now = [level for earlier in resolved if isinstance(earlier, Take) and earlier.deal == fact.deal for level in _takes_closed(earlier, plan)]
            else:
                closed_now = []
            new_fact = charts.resolve(
                fact,
                evidence,
                panel,
                entry_color=charts.entry_color(context, fact.deal) if isinstance(fact, EntryChange) else None,
                held=held,
                plan_changing=fact.deal in plan_changes,
                closed_now=closed_now,
            )
            new_fact = _no_level_warning(new_fact, read=read)
            if notes:
                new_fact = _speak_mapping(new_fact, notes, uncertainties, markers)
            resolved.append(new_fact)
        return tuple(resolved)

    @staticmethod
    def _source(observation: SourceObservation) -> SourceReference:
        return SourceReference(
            source=observation.source,
            message_id=observation.id,
            observed_at=observation.observed_at,
            sent_at=observation.sent_at,
            reply_to=observation.reply_to,
        )

    # ---- announcements (FACT-2) ----------------------------------------------------------------------

    def _announce_fact(self, numbered: _Numbered, announce: AnnounceReading, instrument: Instrument, tag: Tag) -> DealAnnounce:
        body = announce.body
        levels: list[Level] = []
        uncertainties: list[Uncertainty] = []
        zone_request: ZoneRequest | None = None
        if body.zone is not None:
            assert body.zone.color is not None, "an announce's zones are named by color (O18)"
            levels.append(_unresolved_level("zone", body.zone.color))
            uncertainties.append(_unresolved("zone"))
            zone_request = ZoneRequest(color=body.zone.color, plural=body.zone.plural, size_sp=body.size_sp)
        else:
            levels.append(_unresolved_level("entry", "purple"))
            uncertainties.append(_unresolved("entry"))
        if not body.take_deferred:
            levels.append(_unresolved_level("take", "green"))
            uncertainties.append(_unresolved("take"))
        uncertainties.append(_unresolved("stop"))
        if body.hedge:
            uncertainties.append(Uncertainty(kind="entry_kind_not_stated", detail=ENTRY_KIND_NOT_STATED))
        if announce.multi_panel:
            uncertainties.append(Uncertainty(kind="panel_mapping_unsettled", detail=PANEL_MAPPING))
        flags: tuple[Literal["hedge", "risk"], ...] = (("hedge",) if body.hedge else ()) + (("risk",) if body.risk else ())
        return DealAnnounce(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=instrument.symbol,
            quote=instrument.quote,
            timeframe=instrument.timeframe,
            size_sp=instrument.size_sp if instrument.size_sp is not None else body.size_sp,
            commodity=instrument.commodity,
            flags=flags,
            markers=_markers(numbered.observation, unresolved=True, extra_text=body.extra_text),
            uncertainties=tuple(uncertainties),
            entry_kind=body.entry_kind,
            take_deferred=body.take_deferred,
            levels=tuple(levels),
            stop=Stop(kind="candle_close", price=None, timeframe=instrument.timeframe, origin="chart"),
            zone_request=zone_request,
        )

    def _inline_announce(self, numbered: _Numbered, tag: Tag, reading: Reading, extra_text: bool) -> DealAnnounce:
        return DealAnnounce(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=tag.symbol,
            timeframe=reading.timeframe,
            markers=_markers(numbered.observation, unresolved=True, extra_text=extra_text),
            uncertainties=(_unresolved("entry"), _unresolved("take"), _unresolved("stop")),
            entry_kind="deferred",
            levels=(_unresolved_level("entry", "purple"), _unresolved_level("take", "green")),
            stop=Stop(kind="candle_close", price=None, timeframe=reading.timeframe, origin="chart"),
        )

    # ---- one instruction segment: the entry lifecycle and the position lifecycle -----------------------

    def _segment(self, numbered: _Numbered, index: int, segment: Segment, context: InterpretationContext) -> None:
        clause = segment.clause
        entry = lifecycle.scan(clause) if clause else lifecycle.Scan(readings=(), leftovers=())
        pos = positions.scan(clause) if clause else Scan()
        tagged = bool(segment.tags)
        correction = positions.retraction(clause) if clause and not segment.all_tags else None
        scope = next((reading for reading in pos.readings if reading.family == "bulk_exit"), None)
        inherited = None if tagged else self._inherited(segment, pos, numbered.observation, context)
        bare_suppression = pos.suppress_only and len(pos.readings) == 1
        if not entry.readings and not (tagged and pos.readings and not bare_suppression) and scope is None and correction is None and inherited is None:
            self._no_family(numbered, index, segment, pos)
            return
        spans = [(reading.start, reading.end) for reading in (*entry.readings, *pos.readings)]
        dropped = positions.dropped_prose(clause, spans) if clause else ""
        extra_text = bool(segment.prose) or positions.has_content(dropped)
        drafts: list[tuple[Rank, int, int, FactBase]] = []
        for reading in entry.readings:
            if reading.family == "bulk_cancel":
                excludes = ("commodities",) if any(pattern.search(clause) for pattern in lifecycle.COMMODITY_EXCLUSION) else ()
                drafts.append((0, reading.start, 0, self._bulk_cancel(numbered, excludes)))
                continue
            targets = segment.listed if reading.targets == "listed" and segment.listed else segment.tags
            if not targets:
                extra_text = True
                continue
            for tag in targets:
                for sub, fact in enumerate(self._reading(numbered, tag, reading, context, clause)):
                    drafts.append((2 if reading.family in ("new_pending", "restore") else 0, reading.start, sub, fact))
        if scope is not None:
            drafts.append((1, scope.start, 0, self._bulk_exit(numbered, scope, segment, context)))
        targets = [_Target(tag.deal, tag.side, tag.symbol) for tag in segment.tags] if tagged else [inherited] if inherited is not None else []
        for reading in pos.readings:
            if reading.family == "bulk_exit":
                continue
            for target in targets:
                drafts.append((_RANK[reading.family], reading.start, 0, self._position_fact(numbered, target, reading)))
        if correction is not None:
            retractions = self._retraction(numbered, correction, context, clause)
            drafts.append((1, 0, 0, retractions))
        praised = tuple(pos.praise) if any(isinstance(fact, _CLOSES) for _, _, _, fact in drafts) else ()
        first_close = True
        for rank, position, sub, fact in drafts:
            markers: list[Marker] = [cast(Marker, marker) for marker in pos.markers if marker not in pos.closing_markers]
            if isinstance(fact, _CLOSES):
                markers.extend(cast(Marker, marker) for marker in pos.closing_markers)
                if praised and first_close:
                    fact = fact.model_copy(update={"notes": (*fact.notes, f"{PRAISE_NOTE}: «{' », «'.join(praised)}»")})
                    first_close = False
            if extra_text:
                markers.append("ignored_extra_text")
            numbered.add((index, position), _with_markers(fact, *markers), sub=sub, rank=rank)

    def _no_family(self, numbered: _Numbered, index: int, segment: Segment, pos: Scan) -> None:
        """A clause that states no family: a remark, or an instruction the dictionary does not hold —
        never a guess (FACT-9, O4, O7)."""
        clause = segment.clause
        tagged = bool(segment.all_tags)
        # A remark names the deal its own clause's tag names, or — a tag in the prose is still a reference —
        # the one deal the message's text names by tag («по #neo_l_3 сделка открыта», 8921: NOSIG-1, O10).
        deal = segment.all_tags[0].deal if len(segment.all_tags) == 1 else _prose_deal(numbered.observation.text)
        own = segment.tags[0].deal if len(segment.tags) == 1 else None
        markers = _markers(numbered.observation, unresolved=False, extra_text=False)
        if not clause:
            numbered.add((index, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=markers, notes=("tag list without an instruction",)))
        elif lifecycle.is_praise(clause) or tagged and lifecycle.starts_with_praise(clause) or (pos.praise and not positions.has_content(positions.dropped_prose(clause, ()))):
            numbered.add((index, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=markers, notes=("praise or completion remark; no deal action (O16)",)))
        elif positions.is_result_figure(clause):
            numbered.add((index, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=markers, notes=("a result stated as a figure; commentary, never a close (O16, RES-11)",)))
        elif tagged and pos.suppress_only:
            numbered.add((index, 0), self._unhandled(numbered, own if own is not None else deal, (BARE_BU_NOTE, clause[:NOTE_TEXT_LIMIT])))
        elif positions.is_remark(clause):
            numbered.add((index, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=markers, notes=("status remark; no deal instruction (O10)",)))
        elif tagged and pos.unparsed:
            numbered.add((index, 0), self._unhandled(numbered, own if own is not None else deal, ("not in the standard dictionary; not processed (O4)", clause[:NOTE_TEXT_LIMIT])))
        elif not tagged and lifecycle.is_unhandled_instruction(clause):
            numbered.add((index, 0), self._unhandled(numbered, None, ("outside the standard set; not processed (O7)", clause[:NOTE_TEXT_LIMIT])))
        elif tagged:
            numbered.add((index, 0), self._unhandled(numbered, deal, ("not in the standard dictionary; not processed (O4)", clause[:NOTE_TEXT_LIMIT])))
        else:
            note = "📌 message of no announce shape (a pinned post, or no tag line matching the header); no instruction" if clause.startswith("📌") else "no deal instruction"
            numbered.add((index, 0), Commentary(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=markers, notes=(note,)))

    def _inherited(self, segment: Segment, pos: Scan, observation: SourceObservation, context: InterpretationContext) -> _Target | None:
        """The deal an untagged position instruction acts on: the one deal the replied-to message's
        facts named (8703 → 8702, both btc_l_22) — read off the journal, not the ledger, since the deal
        may never have been born (O32). No reply, or a reply that named several deals or none: nothing."""
        if observation.reply_to is None or segment.listed or not pos.readings or all(reading.family == "bulk_exit" for reading in pos.readings):
            return None
        clause = segment.clause
        assert clause is not None
        if pos.suppress_only and not clause.lower().startswith(("без б", "пока", "стоп в бу")):
            return None  # «по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ» (8921): a status remark, O10
        named = list(dict.fromkeys(fact.deal for fact in context.facts_of(observation.reply_to) if fact.deal is not None))
        if len(named) != 1:
            return None
        tag = parse_tag(f"#{named[0]}")
        return None if tag is None else _Target(tag.deal, tag.side, tag.symbol)

    # ---- the entry families (FACT-3, FACT-4) ---------------------------------------------------------

    def _reading(self, numbered: _Numbered, tag: Tag, reading: Reading, context: InterpretationContext, clause: str) -> list[FactBase]:
        """The facts one entry family states for one tag, in the text's order."""
        family = reading.family
        if family == "cancel_market":
            return [self._cancel(numbered, tag, timeframe=reading.timeframe), self._fill(numbered, tag, reading, manual=True)]
        if family in ("cancel", "cancel_bound"):
            return [self._cancel(numbered, tag)]
        if family == "fill":
            return [self._fill(numbered, tag, reading, manual=False)]
        if family == "market_entry":
            return [self._fill(numbered, tag, reading, manual=True)]
        if family == "change":
            return [self._change(numbered, tag, reading)]
        if family == "restore":
            # «вернул отложку с новыми параметрами» (8732): under a withdrawn deal — nothing left to
            # replace — the pending is the deal's announce again and the engine re-activates the deal
            # from it (LEDGER-1, RES-2); under a live deal it replaces the pendings like «поменял отложку».
            if context.status(tag.deal) == "withdrawn":
                return [self._inline_announce(numbered, tag, reading, extra_text=False)]
            return [self._change(numbered, tag, reading)]
        if family == "add":
            return [self._add(numbered, tag, reading, _extends(tag, numbered.observation, context), clause)]
        assert family == "new_pending", family
        return [self._inline_announce(numbered, tag, reading, extra_text=False)]

    def _change(self, numbered: _Numbered, tag: Tag, reading: Reading) -> EntryChange:
        if reading.zone is not None:
            levels = (_unresolved_level("zone", reading.zone.color),)
            role: Role = "zone"
            zone_request = None if reading.zone.color is None else ZoneRequest(color=reading.zone.color, plural=reading.zone.plural, size_sp=reading.size_sp)
        else:
            levels = (_unresolved_level("entry", "purple"),)
            role = "entry"
            zone_request = None
        # «поменял отложку» comes with a chart that shows which level changed to what (O41): a change the message
        # posts without one leaves its level unresolved, and the engine logs the record as important. The chart
        # is a photo: media that is no photo — a file, a voice message — is no chart (the chart phase asks for
        # the photos too).
        markers: tuple[Marker, ...] = _markers(numbered.observation, unresolved=True, extra_text=False)
        if not numbered.observation.photos:
            markers += (CHART_GIVES_NO_LEVEL,)
        return EntryChange(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=tag.symbol,
            timeframe=reading.timeframe,
            size_sp=reading.size_sp,
            markers=markers,
            uncertainties=(_unresolved(role),),
            levels=levels,
            zone_request=zone_request,
        )

    def _cancel(self, numbered: _Numbered, tag: Tag, *, timeframe: str | None = None) -> EntryCancel:
        """A cancelled pending carries no price and the chart is never asked for one (O30): a
        cancellation of a limit order has none. The level is carried cancelled, with no price and no
        unresolved-chart marker — the marker on the corpus's accepted cancel records is kept there as
        accepted, not raised by the profile. The cancel of a «поменял ТФ на 4H … и вошел по текущим» carries
        the text's timeframe: the message changes the deal's, and the engine says so on the cancel too (O34,
        8752)."""
        return EntryCancel(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=tag.symbol,
            timeframe=timeframe,
            markers=_markers(numbered.observation, unresolved=False, extra_text=False),
            levels=(_unresolved_level("entry", "purple", status="cancelled"),),
        )

    def _bulk_cancel(self, numbered: _Numbered, excludes: tuple[str, ...]) -> EntryCancel:
        note = "Every pending the ledger holds open at this message; the targets are the ledger's (O23, LEDGER-12)."
        return EntryCancel(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            markers=_markers(numbered.observation, unresolved=False, extra_text=False),
            scope=Scope(kind="all_open_pendings", excludes=excludes, note=note),
        )

    def _fill(self, numbered: _Numbered, tag: Tag, reading: Reading, *, manual: bool) -> EntryFill:
        if manual and reading.price is not None:
            levels = (Level(role="entry", price=reading.price, share=None, origin="text"),)
            uncertainties: tuple[Uncertainty, ...] = ()
            unresolved = False
        else:
            levels = (_unresolved_level("entry", "purple"),)
            uncertainties = (_unresolved("entry"),)
            unresolved = True
        return EntryFill(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=tag.symbol,
            timeframe=reading.timeframe,
            markers=_markers(numbered.observation, unresolved=unresolved, extra_text=False),
            uncertainties=uncertainties,
            levels=levels,
            manual=manual,
        )

    def _add(self, numbered: _Numbered, tag: Tag, reading: Reading, extends: str | None, clause: str) -> Add:
        assert reading.zone is not None and reading.zone.color is not None, "an add names its zones by color (FACT-4, O18)"
        return Add(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=tag.deal,
            side=tag.side,
            symbol=tag.symbol,
            size_sp=reading.size_sp,
            markers=_markers(numbered.observation, unresolved=True, extra_text=False),
            uncertainties=(_unresolved("zone"),),
            levels=(_unresolved_level("zone", reading.zone.color),),
            extends_deal=extends,
            take_deferred=any(pattern.search(clause) for pattern in announces.TAKE_DEFERRED_WORDS),
            zone_request=ZoneRequest(color=reading.zone.color, plural=reading.zone.plural, size_sp=reading.size_sp),
        )

    # ---- the position families (FACT-5, FACT-6, FACT-7, FACT-8) ------------------------------------

    def _position_fact(self, numbered: _Numbered, target: _Target, reading: PositionReading) -> FactBase:
        """One position family for one deal. A share closed at its level is a take — at the text's price
        when it names one, else the plan's level; a close by hand, by its result, or of all that
        remains is an exit at market (O9, O21); the position as the subject of «в БУ» / «в ноль» is a
        stop-out (O15). A level the text leaves to the chart is carried unresolved (O8)."""
        observation = numbered.observation
        own_markers = _markers(observation, unresolved=False, extra_text=False) + reading.markers
        family = reading.family
        if family == "take":
            # A price the text states is the close's own: the level of a limit close, or the price a close made by
            # hand names («по 12.5$ вручную»), carried beside as its reference too (O9) — never a plan level. A
            # take the text does not price is at market at the chart's current price, which the chart phase reads
            # into its level (O37) — so an unpriced take, by hand or not, leaves a level to the chart.
            priced = reading.price
            unresolved = priced is None
            level = Level(role="take", price=priced, share=None, origin="text") if priced is not None else _unresolved_level("take", None)
            return Take(
                id=_PLACEHOLDER_ID,
                source=numbered.source,
                deal=target.deal,
                side=target.side,
                symbol=target.symbol,
                markers=_markers(observation, unresolved=unresolved, extra_text=False) + reading.markers,
                uncertainties=() if not unresolved else (_unresolved("take"),),
                levels=(level,),
                share=reading.share,
                manual=reading.manual,
                take_index=reading.index,
                reference_price=reading.price if reading.manual else None,
                names_take=reading.names_take,
                notes=reading.notes,
            )
        if family == "exit":
            return Exit(
                id=_PLACEHOLDER_ID,
                source=numbered.source,
                deal=target.deal,
                side=target.side,
                symbol=target.symbol,
                markers=own_markers,
                share=reading.share,
                reference_price=reading.price,
                notes=reading.notes,
            )
        if family == "stop_out":
            contested = positions.contested(observation.text)
            return StopOut(
                id=_PLACEHOLDER_ID,
                source=numbered.source,
                deal=target.deal,
                side=target.side,
                symbol=target.symbol,
                markers=own_markers + (("reading_contested",) if contested else ()),
                uncertainties=(Uncertainty(kind="reading_contested", detail=CONTESTED_NOTE),) if contested else (),
                share=reading.share,
                notes=reading.notes,
            )
        if family == "plan":
            assert reading.change is not None, "a plan reading names its change"
            unresolved = reading.price is None
            levels: tuple[Level, ...] = (
                tuple(_unresolved_level("take", "green") for _ in range(reading.count)) if unresolved else (Level(role="take", price=reading.price, share=None, origin="text"),)
            )
            return TakePlanChange(
                id=_PLACEHOLDER_ID,
                source=numbered.source,
                deal=target.deal,
                side=target.side,
                symbol=target.symbol,
                markers=_markers(observation, unresolved=unresolved, extra_text=False) + reading.markers,
                uncertainties=(_unresolved("take"),) if unresolved else (),
                change=reading.change,
                levels=levels,
                notes=reading.notes,
            )
        if family == "stop_set":
            # «Стоп в БУ» is fixed at breakeven; «Стоп в БУ, на 64330$» and «БУ на 86230 имеется ввиду» state
            # that breakeven's price (FACT-15) — the basis stays breakeven, the origin the text. «Стоп в ГП» and
            # «гарантированный профит» are a fixed stop with a basis of its own (O42).
            fixed = reading.price is not None
            return StopSet(
                id=_PLACEHOLDER_ID,
                source=numbered.source,
                deal=target.deal,
                side=target.side,
                symbol=target.symbol,
                markers=own_markers,
                stop=Stop(kind="fixed", basis=reading.stop_basis or "breakeven", price=reading.price, timeframe=None, origin="text" if fixed else None),
                notes=reading.notes,
            )
        assert family == "stop_suppress", family
        return StopSuppress(id=_PLACEHOLDER_ID, source=numbered.source, deal=target.deal, side=target.side, symbol=target.symbol, markers=own_markers, notes=reading.notes)

    def _bulk_exit(self, numbered: _Numbered, scope: PositionReading, segment: Segment, context: InterpretationContext) -> Exit:
        """«Вышел из всех лонгов, кроме:» — every open long except the listed tags; «КРОМЕ: BTC, ETH, …»
        — except the latest open deal of each bare ticker (O7), the mapping recorded on the fact.
        «Из хэдж-шортов оставляю только #btc_s_6» (8940), «из последних лонгов оставил только ICP»
        (9025) state the same scope from the other side — only the listed stay open — and the scope
        carries the kind of its side and the reading's own notes (MUSA-14, on O7). A tag written whole
        is that deal; a bare ticker is the latest open deal the ledger holds under it."""
        assert scope.side is not None, "a bulk exit names its side"
        side = scope.side
        excludes: tuple[str, ...] = ()
        notes: tuple[str, ...] = ()
        if scope.scope_listed:
            excludes = tuple(tag.deal for tag in segment.listed)
        else:
            for name in scope.excludes:
                tag = parse_tag(name)
                if tag is not None:
                    excludes += (tag.deal,)
                    notes += (f"{tag.text} as written: that deal stays open; nothing is mapped (O7).",)
                    continue
                deal = _latest_open(name, context, side)
                excludes += (deal,) if deal is not None else (name,)
                notes += (f"Bare ticker {name} → the latest open deal the ledger holds under it: {deal} (O7)." if deal is not None else f"Bare ticker {name}: the ledger holds no open deal under it; the name is kept as written and excludes nothing (O7, O32).",)
        return Exit(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            side=side,
            markers=_markers(numbered.observation, unresolved=False, extra_text=False) + scope.markers,
            share=None,
            scope=Scope(kind="unclear" if scope.scope_unclear else ("all_open_shorts" if side == "short" else "all_open_longs"), excludes=excludes, note=" ".join(scope.notes) if scope.notes else SCOPE_NOTE),
            notes=notes,
        )

    def _retraction(self, numbered: _Numbered, correction: tuple[str, str], context: InterpretationContext, clause: str) -> FactBase:
        """«извиняюсь, это #new, а не #old»: the replied-to message's facts under the old tag are
        withdrawn and re-issued under the new one (FACT-8). A correction the ledger cannot back — no
        reply, or no fact of that message under the old tag — is not processed (O4)."""
        new, old = parse_tag(correction[0]), parse_tag(correction[1])
        reply_to = numbered.observation.reply_to
        withdrawn = () if new is None or old is None or reply_to is None else tuple(fact for fact in context.facts_of(reply_to) if fact.deal == old.deal)
        if new is None or old is None or reply_to is None or not withdrawn:
            return self._unhandled(numbered, new.deal if new is not None else None, ("a correction the ledger cannot back: no fact of the replied-to message under the tag it withdraws; not processed (O4)", clause[:NOTE_TEXT_LIMIT]))
        replacements = tuple(fact.model_copy(update={"deal": new.deal, "side": new.side, "symbol": new.symbol}) for fact in withdrawn)
        return Retraction(
            id=_PLACEHOLDER_ID,
            source=numbered.source,
            deal=new.deal,
            side=new.side,
            symbol=new.symbol,
            markers=_markers(numbered.observation, unresolved=False, extra_text=False),
            withdraws_message_id=reply_to,
            withdraws_deal=old.deal,
            replacements=replacements,
        )

    # ---- no deal action (FACT-9) ----------------------------------------------------------------------

    def _unhandled(self, numbered: _Numbered, deal: str | None, notes: tuple[str, ...]) -> Unhandled:
        return Unhandled(id=_PLACEHOLDER_ID, source=numbered.source, deal=deal, markers=_markers(numbered.observation, unresolved=False, extra_text=False), notes=notes)


def _takes_closed(take: Take, plan: Sequence[LedgerTake]) -> list[Level]:
    """The plan's takes a close of this message consumes, as the ledger holds them — what a plan change in the
    same message finds gone (FACT-17, O24): the take an index names, or the plan's one active take for a close
    that names none and still lands on it. A close by hand that names no take consumes none (O38)."""
    if take.manual and not (take.names_take or take.take_index is not None):
        return []
    if take.take_index is not None:
        return [plan[take.take_index - 1].level] if take.take_index <= len(plan) else []
    actives = [held.level for held in plan if held.state == "active"]
    return actives[:1] if len(actives) == 1 else []


def _no_level_warning(fact: Fact, *, read: bool) -> Fact:
    """Say on a fact that its chart gave no level the engine can read (O41, O43): an entry change whose new
    level stayed unresolved, or an announce over a chart that was read and shows it no entry or zone — a chart
    of another grammar (8795), or a panel that cannot be attributed to one of several announces (UNC-7). The
    engine logs the record as important — the warning log (RES-8). A chart that was not read — none on the
    message, or one the provider could not decode — says nothing here: an unreadable photo is the live loop's
    notice (MUSA-14)."""
    levelless = False
    if isinstance(fact, EntryChange):
        levelless = any(level.price is None for level in fact.levels if level.role in ("entry", "zone"))
    elif isinstance(fact, DealAnnounce) and read:
        levelless = any(level.price is None for level in fact.levels if level.role in ("entry", "zone"))
    if not levelless or CHART_GIVES_NO_LEVEL in fact.markers:
        return fact
    return fact.model_copy(update={"markers": (*fact.markers, CHART_GIVES_NO_LEVEL)})


def _prose_deal(text: str) -> str | None:
    """The one deal a message's text names by tag when it names exactly one — a tag in the prose is still a
    reference («по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ», 8921) — and nothing when it names
    several (a list of tags is no one deal, O5) or none."""
    deals = list(dict.fromkeys(tag.deal for tag in find_tags(text)))
    return deals[0] if len(deals) == 1 else None


def _speak_mapping(fact: Fact, notes: tuple[str, ...], uncertainties: tuple[Uncertainty, ...], markers: tuple[Marker, ...]) -> Fact:
    """Say on a fact what the chart phase found about its panels. The notes and markers are added, and an
    uncertainty entry the chart phase states takes the place of the text phase's entry of the same kind: on the
    no-panel path the entry that names the deal and its unread levels replaces the generic one, so the fact
    carries one marker, one note and one entry, not two of a kind (the MUSA-14 review). Where the chart phase
    states no entry of a kind — the panels mapped by order — the text phase's entry stands."""
    stated = {entry.kind for entry in uncertainties}
    kept = tuple(entry for entry in fact.uncertainties if entry.kind not in stated)
    return fact.model_copy(update={"notes": (*fact.notes, *notes), "markers": (*fact.markers, *markers), "uncertainties": (*kept, *uncertainties)})


def _latest_open(name: str, context: InterpretationContext, side: Side | None = None) -> str | None:
    """The latest open deal the ledger holds under a bare ticker — the one fed last (O7); nothing
    when the ledger holds none, the name then excluding nothing (O32). A bulk exit of one side looks
    among that side's deals only: «КРОМЕ: BTC» over the longs does not name the open BTC short."""
    token = tag_token(name)
    letter = None if side is None else ("l" if side == "long" else "s")
    latest: str | None = None
    latest_fed = -1
    for deal, held in context.deals.items():
        parts = deal.split("_")
        if len(parts) != 3 or parts[0] != token or held.status != "open" or (letter is not None and parts[1] != letter):
            continue
        fed = max(held.fed_by, default=-1)
        if fed > latest_fed:
            latest, latest_fed = deal, fed
    return latest


# ---- the unresolved chart evidence ------------------------------------------------------------------------


def _unresolved_level(role: Literal["entry", "zone", "take"], color: LevelColor | None, *, status: Literal["active", "cancelled"] = "active") -> Level:
    """A level the chart must supply: its role and the color the channel draws it in, its price not
    read (FACT-10, UNC-1)."""
    return Level(role=role, price=None, share=None, origin="chart", color=color, status=status)


def _unresolved(role: Role) -> Uncertainty:
    return Uncertainty(kind="level_unresolved_chart", detail=f"{role}: {CHART_NOTE}")


def _markers(observation: SourceObservation, *, unresolved: bool, extra_text: bool) -> tuple[Marker, ...]:
    markers: tuple[Marker, ...] = cast(tuple[Marker, ...], observation.markers)
    if unresolved:
        markers += ("level_unresolved_chart",)
    if extra_text:
        markers += ("ignored_extra_text",)
    return tuple(dict.fromkeys(markers))


def _with_markers(fact: FactBase, *markers: Marker) -> FactBase:
    return fact.model_copy(update={"markers": tuple(dict.fromkeys((*fact.markers, *markers)))})


def _extends(tag: Tag, observation: SourceObservation, context: InterpretationContext) -> str | None:
    """The open position an add extends (O14): when the tag's own deal is not alive in the ledger —
    closed, or never born there because its announce lies before what the engine saw (O32) — and the
    message replies to one that fed a single other deal still alive, that deal's tag; else nothing.
    A withdrawn tag is born and led under its own tag, and a deal never extends itself."""
    if observation.reply_to is None or context.status(tag.deal) not in (None, "closed"):
        return None
    alive = [deal for deal in context.fed_by(observation.reply_to) if deal != tag.deal and context.status(deal) not in (None, "closed")]
    return alive[0] if len(alive) == 1 else None


__all__ = ["MozartProfile"]
