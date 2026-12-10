"""The temporal deal engine: a pure fold over interpreted facts (contract §3, LEDGER-1…LEDGER-14).

``DealEngine.apply(fact)`` relates one fact to the deal it names and returns the broker-shaped
result or results it yields — never nothing (LEDGER-10). The engine is source-independent: it reads
facts and nothing else, holds no clock and does no I/O; a result is emitted at its fact's observed
time and never backdated (O26, RES-10); event ids derive from the fact's id (RES-1), so the same
fact sequence applied to a fresh engine yields identical results.

The state is the ledger: one ``Deal`` per tag born from an announce the engine saw, the message that
fed each one (so a tombstone finds the deals its message fed, LEDGER-14) and the delete log. The
ledger is rebuilt from its journal of applied facts — a ``RETRACTION`` drops the withdrawn message's
facts and replays the rest before the replacements are applied (FACT-8); results already emitted
stand.

Readings where the contract leaves room, taken closest to the cited rule and recorded in the
review comment:

- ``ledger_state`` is the state a close or a cancel finds, and the state an entry or a fill
  establishes (the corpus's convention); under a tag that is only a member of a position, it is the
  position's.
- ``no_stop_in_channel`` (READY-7) is raised only when the ledger saw the announce and the deal
  has no stop; a deal the engine never saw born gets no position result at all (LEDGER-8, O32).
- An action under a tag whose announce the engine never observed yields the ``unborn_deal`` record
  and touches no position — no size, no share, no state is reconstructed; an add that extends a
  born position is processed on it and registers its tag as a member of that position (O32).
- A take carries the position's stop as the channel last stated or drew it at the take's instant,
  never one presumed from the broker's law; a stop-out carries the БУ its message states or draws,
  else the one the channel last stated, else none (RES-6, O31).
- A cancelled pending carries no price on a cancel result, whatever the ledger holds or the fact names (RES-3, O30).
- A take the text does not price is at market (O37): its level is the chart's current price as the fact carries
  it, and it is never matched against the plan by that price — only the text's price or the take's index names
  a take of the plan. A close by hand cancels the take it names — by its index, or as the remaining one — and
  no other (O9, O38); a smaller close leaves the take it lands on active with its remainder.
- A close the engine cannot size is logged as important — the warning log (RES-8): where no take of the plan
  matches the message the share stays unresolved and nothing is closed (FACT-12); the task setter's decision
  under O46 on «последний тейк закрыл вручную» with two takes still active.
- A delete withdraws the blueprint (O40): a deleted message whose deal holds no open position but pendings has
  them cancelled, each on an ``entry_cancel`` result that is the delete's log.
- A revision of an edited message is a retraction of its own message (O39): it is logged as important.
- The unborn-deal record is a warning (O44), logged as important — as are an entry change whose chart gives no
  level (O41) and an announce over a chart of another grammar (O43), each by its fact's marker.
- A ГП is never resolved at the entry (O42): its price is the fact's, or unresolved.
- A bulk instruction's scoped record carries the quote the ledger learned from the announces it
  has seen, and is logged as important when its targets could not be made concrete (RES-12, O33).
- A second announce under a live tag with the same content is a ``duplicate_announcement``
  (NOSIG-4); the engine compares content, not minutes.
- A close whose share of the free remaining exceeds 1 closes the deal and is flagged
  ``share_above_free_remaining``, never clamped (LEDGER-4, O14).
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction
from typing import Literal, TypeVar

from analyst.domain.channel.deals import (
    Deal,
    DeletedMessage,
    Entry,
    TakeLevel,
    group_members,
)
from analyst.domain.channel.facts import (
    Add,
    Commentary,
    DealAnnounce,
    EntryCancel,
    EntryChange,
    EntryFill,
    Exit,
    Fact,
    FactBase,
    MessageDeleted,
    Retraction,
    StopOut,
    StopSet,
    StopSuppress,
    Take,
    TakePlanChange,
    Unhandled,
    Voice,
)
from analyst.domain.signals.results import (
    Divergence,
    NoSignal,
    Result,
    ShareFields,
    SignalResult,
)
from analyst.domain.signals.results import Retraction as RetractionRecord
from analyst.domain.signals.values import (
    Level,
    Scope,
    Share,
    ShareChartDefault,
    ShareOfOriginal,
    ShareOfRemainder,
    Stop,
    Uncertainty,
    WholeRemainder,
)
from analyst.domain.signals.vocabulary import (
    AUTO_BU_WILL_BE_APPLIED_BY_BROKER,
    BROKER_REQUIRES_STOP,
    IMPORTANT,
    PREDICT_AUTO_BU_WILL_BE_APPLIED_BY_BROKER,
    PREDICT_BROKER_REQUIRES_STOP,
    DealStatus,
    EntryState,
    ExecutionType,
    FillProvenance,
    Importance,
    LedgerState,
    Marker,
    NoSignalKind,
    RecordAction,
    Side,
    TakePlanChangeKind,
)

ONE = Fraction(1)
ZERO = Fraction(0)
DUPLICATE_NOTE = "The same announce under a live deal posted again: the first post is the signal (NOSIG-4)."
UNRESOLVED_TAKE_SHARE = "The take's share is unresolved: no take of the plan matches the message (FACT-12); nothing is closed."
UNRESOLVED_SPLIT = "The take to split, raise or cancel is not found in the plan; the plan is left as it is."
SCOPE_SIDE: dict[str, Side] = {"all_open_longs": "long", "all_open_shorts": "short"}
"""The side a bulk exit's scope kind names when the fact states none: the open positions of that side are the targets."""
MESSAGE_NOT_PROCESSED = "message not processed"
UNBORN_NOTE = (
    "The {kind} under {tag} is not processed as a position result: the engine never observed this deal's announce "
    "— its first message — so the ledger holds no position under the tag (LEDGER-8, O32)."
)
_NO_POSITION_MARKERS: tuple[Marker, ...] = (
    "level_unresolved_chart",
    "timeframe_unresolved",
    "candidates_not_picked",
    "level_count_never_pick",
    "chart_doubt",
    "price_from_text_overrides_chart",
    "panel_mapping_by_order",
    "stop_price_unresolved",
    "chart_gives_no_level",
)
"""The markers that describe a level or a stop of the fact: an unborn-deal record carries neither, so
they stay with the fact (NOSIG-8)."""
_NO_POSITION_UNCERTAINTY_KINDS = ("level_unresolved_chart", "timeframe_unresolved", "candidates_not_picked", "level_count_never_pick", "chart_doubt")
"""As the markers: the uncertainty entries about a level the record does not carry."""
WARNING_MARKERS: tuple[Marker, ...] = ("chart_gives_no_level",)
"""The markers of a fact whose record the engine logs as important — the warning log (RES-8): the profile raises
them where the owner asked for a warning (O41, O43); the unborn record (O44), the revision of an edit (O39),
an unclear bulk instruction (O33) and a close whose share stays unresolved (O46) are logged by the engine's own
rule."""
BY_HAND_NOTE = "the plan's take the message names, taken by hand: its level is cancelled (O9), and the plan's other takes stand (O38)"
REVISION_NOTE = (
    "The edited message's earlier revision is withdrawn and its corrected text replays in its place (O39): "
    "the ledger's end state equals acting once on the corrected text; the results the earlier revision already "
    "emitted stand in the stream (RES-10)."
)
REVISION_OF_NOTE = (
    "This correction is the corrected text of an edited message: the earlier revision of message {message_id} is "
    "withdrawn together with the facts of the message it corrects (O39, FACT-8), and the results that revision "
    "already emitted stand in the stream (RES-10)."
)
Closing = Literal["take", "exit", "stop_out"]


_T = TypeVar("_T")


def _unique(values: Sequence[_T]) -> list[_T]:
    return list(dict.fromkeys(values))


class DealEngine:
    """The fold. Construct one per stream; feed facts in original order (OBS-4)."""

    def __init__(self) -> None:
        self._journal: list[Fact] = []
        self._deals: dict[str, Deal] = {}
        self._fed_by: dict[int, dict[str, None]] = {}
        self._deletes: list[DeletedMessage] = []

    @property
    def deals(self) -> dict[str, Deal]:
        """A snapshot of the ledger: every deal the engine saw born, in the order it first saw them —
        a tag joined to a position by an add included, as a member with no life of its own (O32)."""
        return {tag: deal.snapshot() for tag, deal in self._deals.items()}

    @property
    def delete_log(self) -> tuple[DeletedMessage, ...]:
        """The deletes the engine has seen: the message, the deals it fed, the ones it closed (O29)."""
        return tuple(self._deletes)

    @property
    def journal(self) -> tuple[Fact, ...]:
        """The facts the ledger is rebuilt from, in application order."""
        return tuple(self._journal)

    def apply(self, fact: Fact) -> tuple[Result, ...]:
        """Apply one fact and return every result it yields — at least one (LEDGER-10)."""
        if isinstance(fact, Retraction):
            return self._retraction(fact)
        results = self._apply_one(fact)
        self._journal.append(fact)
        return results

    # ---- the fold -------------------------------------------------------------------------------------

    def _apply_one(self, fact: Fact) -> tuple[Result, ...]:
        if isinstance(fact, DealAnnounce):
            results: Sequence[Result] = self._announce(fact)
        elif isinstance(fact, EntryChange):
            results = self._entry_change(fact)
        elif isinstance(fact, EntryCancel):
            results = self._entry_cancel(fact)
        elif isinstance(fact, EntryFill):
            results = self._entry_fill(fact)
        elif isinstance(fact, Add):
            results = self._add(fact)
        elif isinstance(fact, Take):
            results = self._take(fact)
        elif isinstance(fact, TakePlanChange):
            results = self._plan_change(fact)
        elif isinstance(fact, StopSet):
            results = self._stop_set(fact)
        elif isinstance(fact, StopSuppress):
            results = self._stop_suppress(fact)
        elif isinstance(fact, Exit):
            results = self._exit(fact)
        elif isinstance(fact, StopOut):
            results = self._stop_out(fact)
        elif isinstance(fact, MessageDeleted):
            results = self._message_deleted(fact)
        elif isinstance(fact, Retraction):
            results = self._retraction(fact)
        else:
            results = self._no_signal(fact)
        return self._numbered(fact, results)

    def _numbered(self, fact: Fact, results: Sequence[Result]) -> tuple[Result, ...]:
        """The event id is the fact's id; several results are numbered ``/n`` (RES-1)."""
        if not results:
            raise AssertionError(f"fact {fact.id} yielded no result — the silent-result invariant (LEDGER-10)")
        if len(results) == 1:
            return (results[0].model_copy(update={"event_id": fact.id}),)
        return tuple(result.model_copy(update={"event_id": f"{fact.id}/{n}"}) for n, result in enumerate(results, start=1))

    # ---- the ledger -----------------------------------------------------------------------------------

    @staticmethod
    def _named(fact: FactBase) -> str:
        if fact.deal is None:
            raise ValueError(f"fact {fact.id} names no deal")
        return fact.deal

    def _deal(self, fact: FactBase) -> Deal | None:
        """The deal a fact names when the ledger holds it — born from an announce the engine saw
        (LEDGER-8, O32), or joined to a born position by an add. ``None`` when the tag was never born
        here: the fact then yields the unborn-deal record, and no position is reconstructed for it."""
        return self._deals.get(self._named(fact))

    def _unborn(self, fact: Fact) -> NoSignal:
        """The record of an action under a tag whose announce the engine never observed (NOSIG-8, O32):
        it names the tag, the message and the cause — ``never_announced_deal`` when the fact says no
        announce exists anywhere, else ``context_before_window`` — and is the log of the action that
        found no position to act on. It carries no position value (no size, no share, no level, no
        stop), so the markers and uncertainty entries that describe a level or a stop the fact read
        stay with the fact: there is nothing on the record for them to be true of. The record is a
        warning (O44): it is logged as important, and nothing is done under it."""
        tag = self._named(fact)
        markers: list[Marker] = [marker for marker in fact.markers if marker not in _NO_POSITION_MARKERS]
        markers.append("never_announced_deal" if "never_announced_deal" in fact.markers else "context_before_window")
        return NoSignal(
            event_id="",
            kind="unborn_deal",
            source=fact.source,
            deal=tag,
            markers=tuple(_unique(markers)),
            ledger_state="unknown",
            importance=IMPORTANT,
            uncertainties=tuple(entry for entry in fact.uncertainties if entry.kind not in _NO_POSITION_UNCERTAINTY_KINDS),
            notes=(UNBORN_NOTE.format(kind=fact.kind, tag=tag),) + fact.notes,
        )

    def _join(self, fact: Add, lead: Deal) -> Deal:
        """An add under a tag the engine never saw born, extending a born position (8804 under
        ``btc_l_22`` → ``btc_l_23``): the tag becomes a member of the position with no life of its own
        — the standing marker says it was never born, and its results act on the lead (O14, O32)."""
        tag = self._named(fact)
        never = "never_announced_deal" in fact.markers
        deal = Deal(
            tag=tag,
            status="announced",
            side=fact.side,
            symbol=fact.symbol,
            quote=fact.quote,
            timeframe=fact.timeframe,
            commodity=fact.commodity,
            flags=fact.flags,
            context_before_window=not never,
            never_announced=never,
            extends_deal=lead.tag,
            first_message_id=fact.source.message_id,
        )
        self._deals[tag] = deal
        return deal

    def _lead(self, deal: Deal) -> Deal:
        """The deal whose position this deal's actions act on: itself, or the position it extends (O14)."""
        hop = deal
        seen = {deal.tag}
        while hop.extends_deal is not None and hop.extends_deal in self._deals and hop.extends_deal not in seen:
            seen.add(hop.extends_deal)
            hop = self._deals[hop.extends_deal]
        return hop

    def _state_of(self, deal: Deal) -> DealStatus:
        """The life state the ledger reports for a result under the tag: the position's when the tag is
        only a member of a group, else the deal's own."""
        return self._lead(deal).status

    @staticmethod
    def _identify(deal: Deal, fact: FactBase) -> list[Marker]:
        """Fill what the deal lacks from the fact; the announce's own values stand. A fact that states
        another timeframe changes the deal's (8752: «поменял ТФ на 4H») and says so on its result."""
        markers: list[Marker] = []
        if deal.side is None:
            deal.side = fact.side
        if deal.symbol is None:
            deal.symbol = fact.symbol
        if deal.quote is None:
            deal.quote = fact.quote
        if fact.timeframe is not None and deal.timeframe != fact.timeframe:
            if deal.timeframe is not None:
                markers.append("timeframe_changed")
                # Every result of the message that changed the timeframe says so (8752's cancel, fill and plan).
                deal.timeframe_message = fact.source.message_id
            deal.timeframe = fact.timeframe
        if fact.commodity:
            deal.commodity = True
        deal.flags = tuple(dict.fromkeys(deal.flags + fact.flags))
        return markers

    def _touch(self, deal: Deal, fact: FactBase) -> None:
        """Record that the message fed this deal: the ledger of applied facts per deal and the
        message → deal trace a tombstone follows (LEDGER-14). A fact touches a deal once."""
        if not deal.fact_ids or deal.fact_ids[-1] != fact.id:
            deal.fact_ids.append(fact.id)
        self._fed_by.setdefault(fact.source.message_id, {})[deal.tag] = None

    def _markers(self, fact: FactBase, deal: Deal | None) -> list[Marker]:
        """The fact's markers and the deal's standing ones (a tag never born here, LEDGER-8)."""
        markers: list[Marker] = list(fact.markers)
        if deal is not None:
            if deal.context_before_window:
                markers.append("context_before_window")
            if deal.never_announced:
                markers.append("never_announced_deal")
            if deal.timeframe_message == fact.source.message_id:
                markers.append("timeframe_changed")
        return _unique(markers)

    def _group_entries(self, lead: Deal) -> list[Entry]:
        return [entry for member in group_members(self._deals, lead) for entry in member.entries]

    def _grow(self, lead: Deal, size: Fraction) -> None:
        """An add counts toward the accumulated position (LEDGER-3): the free fraction is of the new total."""
        if lead.allocated is None:
            return
        old = lead.allocated
        lead.allocated = old + size
        lead.remaining = (lead.remaining * old + size) / lead.allocated

    def _apply_close(self, lead: Deal, closed: Fraction | None) -> tuple[bool, Fraction | None]:
        """Apply a close: ``closed`` is the share of the original allocated position it takes
        (RES-5 ``of_original``); the free remaining shrinks by it and the deal closes at 0."""
        if closed is None:
            return lead.status == "closed", lead.position_sp
        after = lead.remaining - closed
        if after < 0:
            after = ZERO  # physically nothing below zero remains; the anomaly is flagged, never clamped silently
        lead.remaining = after
        closes = after == 0
        if closes:
            lead.status = "closed"
            for take in lead.active_takes:
                take.state = "cancelled"
        return closes, lead.position_sp

    def _infer_fill(self, lead: Deal) -> None:
        """A close proves the deal entered (LEDGER-13): the pendings leave the open-pending set with
        that provenance; no level is asserted filled and no fill result is emitted."""
        for member in group_members(self._deals, lead):
            for entry in member.open_pendings:
                entry.state = "filled"
                entry.fill_provenance = "inferred"
        if lead.status != "closed":
            lead.status = "open"

    def _entry_average(self, lead: Deal) -> Stop | None:
        """БУ is the entry point, or the average of several entries (PIN-4, FACT-15)."""
        entries = self._group_entries(lead)
        filled = [entry for entry in entries if entry.state == "filled" and entry.price is not None]
        candidates = filled or [entry for entry in entries if entry.state == "pending" and entry.price is not None]
        if not candidates:
            # A withdrawn deal's pendings are cancelled, yet the level the channel drew is still the entry
            # point a later close refers to (9255, 9274): it is the only price the source gave.
            candidates = [entry for entry in entries if entry.price is not None]
        if not candidates:
            return None
        total = Decimal(0)
        weighted = Decimal(0)
        for entry in candidates:
            share = entry.level.share or ONE
            weight = Decimal(share.numerator) / Decimal(share.denominator)
            price = entry.price
            assert price is not None
            total += weight
            weighted += price * weight
        return Stop(kind="fixed", basis="breakeven", price=weighted / total, timeframe=None, origin=candidates[0].level.origin)

    def _bu_stop(self, lead: Deal, fact: StopOut) -> tuple[Stop | None, list[Marker]]:
        """The БУ a stop-out carries (RES-6, O31): the one its own message states or draws, else the
        fixed breakeven the channel last stated, else none — never one presumed from the broker's law."""
        if fact.stop is not None:
            return self._resolve_stop(fact.stop, lead, lead)
        stop = lead.stop
        if stop is not None and stop.kind == "fixed" and stop.basis == "breakeven":
            return stop, []
        return None, []

    def _resolve_stop(self, stop: Stop | None, deal: Deal, lead: Deal) -> tuple[Stop | None, list[Marker]]:
        """A candle-close stop needs its timeframe (FACT-15): the fact's, the deal's, or unresolved (UNC-2)."""
        if stop is None:
            return None, []
        if stop.kind == "candle_close" and stop.timeframe is None:
            timeframe = deal.timeframe or lead.timeframe
            if timeframe is None:
                return stop, ["timeframe_unresolved"]
            return stop.model_copy(update={"timeframe": timeframe}), []
        return stop, []

    @staticmethod
    def _stop_level(stop: Stop | None) -> Level | None:
        if stop is None or stop.origin is None:
            return None
        return Level(role="stop", price=stop.price, share=None, origin=stop.origin, color="red")

    @staticmethod
    def _equal_shares(levels: Sequence[Level]) -> list[Fraction]:
        """Several entries or zones split the size equally; takes follow the chart default (FACT-12)."""
        if not levels:
            return []
        default = Fraction(1, len(levels))
        return [level.share if level.share is not None else default for level in levels]

    @staticmethod
    def _placed(levels: Sequence[Level], shares: Sequence[Fraction], fact_id: str, *, state: EntryState, provenance: FillProvenance | None) -> list[Entry]:
        return [
            Entry(level=level.model_copy(update={"share": share}), state=state, fact_id=fact_id, fill_provenance=provenance)
            for level, share in zip(levels, shares, strict=True)
        ]

    def _no_stop(self, lead: Deal, markers: list[Marker], divergences: list[Divergence]) -> None:
        """A deal announced without any stop is emitted as it is and the divergence is named (READY-7, O19-B)."""
        if lead.announced and lead.stop is None:
            markers.append("no_stop_in_channel")
            divergences.append(Divergence(marker=BROKER_REQUIRES_STOP, prediction=PREDICT_BROKER_REQUIRES_STOP))

    def _record(
        self,
        fact: FactBase,
        deal: Deal,
        lead: Deal,
        *,
        action: RecordAction,
        ledger_state: LedgerState,
        markers: Sequence[Marker],
        levels: Sequence[Level] = (),
        execution: ExecutionType | None = None,
        size_sp: Fraction | None = None,
        position_size_sp: Fraction | None = None,
        share: ShareFields | None = None,
        closes_deal: bool = False,
        stop: Stop | None = None,
        extends_deal: str | None = None,
        reference_price: Decimal | None = None,
        plan_change: TakePlanChangeKind | None = None,
        divergences: Sequence[Divergence] = (),
        notes: Sequence[str] = (),
        uncertainties: Sequence[Uncertainty] | None = None,
        importance: Importance | None = None,
    ) -> SignalResult:
        return SignalResult(
            event_id="",
            action=action,
            source=fact.source,
            deal=deal.tag,
            extends_deal=extends_deal,
            side=deal.side or lead.side,
            symbol=deal.symbol or lead.symbol,
            quote=deal.quote if deal.quote is not None else lead.quote,
            timeframe=deal.timeframe or lead.timeframe,
            size_sp=size_sp,
            position_size_sp=position_size_sp,
            flags=(deal.flags or lead.flags) if action in ("entry_market", "entry_deferred") else (),
            commodity=deal.commodity or lead.commodity,
            take_deferred=deal.take_deferred,
            levels=tuple(levels),
            reference_price=reference_price,
            execution=execution,
            share=share if share is not None else ShareFields(basis="original", of_original=None, of_free_remaining=None),
            closes_deal=closes_deal,
            stop=stop,
            plan_change=plan_change,
            markers=tuple(_unique(markers)),
            divergences=tuple(divergences),
            ledger_state=ledger_state,
            importance=importance,
            uncertainties=fact.uncertainties if uncertainties is None else tuple(uncertainties),
            notes=tuple(notes) + fact.notes,
        )

    @staticmethod
    def _warning(fact: FactBase) -> Importance | None:
        """A fact that carries a warning marker is logged as important (RES-8, O41, O43)."""
        return IMPORTANT if any(marker in fact.markers for marker in WARNING_MARKERS) else None

    def _position_after(self, lead: Deal, action: RecordAction, *, always: bool = False) -> Fraction | None:
        """The accumulated position the ledger holds after the result (RES-11): null while the deal is
        only announced — nothing is held."""
        if always or lead.status in ("open", "closed"):
            return lead.position_sp
        return None

    # ---- entries --------------------------------------------------------------------------------------

    @staticmethod
    def _fingerprint(fact: DealAnnounce) -> tuple[object, ...]:
        stop: object = None if fact.stop is None else (fact.stop.kind, fact.stop.basis, fact.stop.price, fact.stop.timeframe, fact.stop.origin)
        return (
            fact.side, fact.symbol, fact.quote, fact.timeframe, fact.entry_kind, fact.size_sp, fact.take_deferred,
            fact.flags, fact.commodity, tuple((level.role, level.price, level.share, level.origin) for level in fact.levels), stop,
        )

    def _announce(self, fact: DealAnnounce) -> list[Result]:
        deal = self._deals.get(fact.deal) if fact.deal is not None else None
        fingerprint = self._fingerprint(fact)
        if deal is not None and deal.status in ("announced", "open") and deal.announce_fingerprint == fingerprint:
            duplicates: list[Result] = [
                NoSignal(
                    event_id="",
                    kind="duplicate_announcement",
                    source=fact.source,
                    deal=deal.tag,
                    markers=fact.markers,
                    ledger_state=deal.status,
                    uncertainties=fact.uncertainties,
                    notes=fact.notes + (DUPLICATE_NOTE,),
                )
            ]
            return duplicates
        reactivated = deal is not None and deal.status in ("withdrawn", "closed")
        if deal is None:
            # The announce is the only way a deal is born (O32).
            deal = Deal(tag=self._named(fact), status="announced", first_message_id=fact.source.message_id)
            self._deals[deal.tag] = deal
        market = fact.entry_kind == "market"
        # The announce fixes the deal's identity (FACT-2); what it leaves out stays as the ledger had it.
        # A tag the engine never saw born until now is born from here on: neither standing marker of
        # LEDGER-8 describes it any more, on this result or the next (the earlier records keep theirs).
        deal.context_before_window = False
        deal.never_announced = False
        if fact.side is not None:
            deal.side = fact.side
        if fact.symbol is not None:
            deal.symbol = fact.symbol
        if fact.quote is not None:
            deal.quote = fact.quote
        if fact.timeframe is not None:
            deal.timeframe = fact.timeframe
        deal.flags = fact.flags
        deal.commodity = fact.commodity
        deal.announced = True
        deal.status = "open" if market else "announced"
        deal.take_deferred = fact.take_deferred
        size = fact.size_sp if fact.size_sp is not None else ONE
        deal.allocated = size
        deal.remaining = ONE
        deal.extends_deal = None
        deal.contributes = None
        deal.stop = None
        deal.auto_bu_suppressed = False
        deal.announce_fingerprint = fingerprint
        entries = [level for level in fact.levels if level.role in ("entry", "zone")]
        takes = [level for level in fact.levels if level.role == "take"]
        deal.entries = self._placed(entries, self._equal_shares(entries), fact.id, state="filled" if market else "pending", provenance="reported" if market else None)
        deal.takes = [
            TakeLevel(level=level.model_copy(update={"share": share}), share=share, fact_id=fact.id)
            for level, share in zip(takes, self._equal_shares(takes), strict=True)
        ]
        stop, stop_markers = self._resolve_stop(fact.stop, deal, deal)
        deal.stop = stop
        self._touch(deal, fact)
        markers = self._markers(fact, deal) + stop_markers
        divergences: list[Divergence] = []
        self._no_stop(deal, markers, divergences)
        if reactivated:
            markers.append("reactivated")
        levels = [entry.level for entry in deal.entries] + [take.level for take in deal.takes]
        stop_level = self._stop_level(stop)
        if stop_level is not None:
            levels.append(stop_level)
        return [
            self._record(
                fact, deal, deal,
                action="entry_market" if market else "entry_deferred",
                ledger_state=deal.status,
                markers=markers,
                levels=levels,
                execution="market" if market else "limit",
                size_sp=size,
                position_size_sp=self._position_after(deal, "entry_market" if market else "entry_deferred"),
                stop=stop,
                divergences=divergences,
                importance=self._warning(fact),
            )
        ]

    def _entry_change(self, fact: EntryChange) -> list[Result]:
        deal = self._deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        elif deal.status == "withdrawn":
            # A later message under the tag re-activates a withdrawn deal (LEDGER-1): the re-placed
            # pendings are announced again, nothing of it is filled.
            deal.status = "announced"
            deal.remaining = ONE
            markers.append("reactivated")
        markers.extend(self._identify(deal, fact))
        replaced = deal.open_pendings
        for entry in replaced:
            entry.state = "cancelled"
        new = [level for level in fact.levels if level.role in ("entry", "zone")]
        shares = self._equal_shares(new)
        deal.entries.extend(self._placed(new, shares, fact.id, state="pending", provenance=None))
        if fact.size_sp is not None and deal is lead and deal.allocated is not None and fact.size_sp != deal.allocated:
            held = deal.position_sp
            deal.allocated = fact.size_sp
            deal.remaining = ONE if held is None else held / deal.allocated
        if fact.stop is not None:
            stop, stop_markers = self._resolve_stop(fact.stop, deal, lead)
            lead.stop = stop
            markers.extend(stop_markers)
        divergences: list[Divergence] = []
        self._no_stop(lead, markers, divergences)
        self._touch(deal, fact)
        self._touch(lead, fact)
        levels = [entry.level.model_copy(update={"status": "cancelled"}) for entry in replaced]
        levels += [entry.level for entry in deal.entries if entry.fact_id == fact.id]
        levels += self._replan(lead, fact)
        stop_level = self._stop_level(lead.stop)
        if stop_level is not None:
            levels.append(stop_level)
        return [
            self._record(
                fact, deal, lead,
                action="entry_change",
                ledger_state=lead.status,
                markers=markers,
                levels=levels,
                execution="limit",
                size_sp=fact.size_sp if fact.size_sp is not None else lead.allocated,
                position_size_sp=self._position_after(lead, "entry_change"),
                stop=lead.stop,
                divergences=divergences,
                importance=self._warning(fact),
            )
        ]

    def _replan(self, lead: Deal, fact: EntryChange | Add) -> list[Level]:
        """An entry change or an add that draws takes re-draws the plan (FACT-4): the takes the message
        shows become the plan, split equally unless the levels carry their own shares."""
        takes = [level for level in fact.levels if level.role == "take"]
        if not takes:
            return []
        for take in lead.active_takes:
            take.state = "cancelled"
        lead.takes.extend(
            TakeLevel(level=level.model_copy(update={"share": share}), share=share, fact_id=fact.id)
            for level, share in zip(takes, self._equal_shares(takes), strict=True)
        )
        return [take.level for take in lead.takes if take.fact_id == fact.id]

    def _entry_cancel(self, fact: EntryCancel) -> list[Result]:
        if fact.scope is not None:
            return self._scoped_cancel(fact)
        deal = self._deal(fact)
        if deal is None:
            # A cancel of a pending the engine never saw is an action under a tag never born (O32).
            return [self._unborn(fact)]
        return self._cancel_deal(fact, deal)

    def _cancel_deal(self, fact: EntryCancel, deal: Deal) -> list[Result]:
        lead = self._lead(deal)
        before = deal.status if deal is lead else lead.status
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        markers.extend(self._identify(deal, fact))
        self._touch(deal, fact)
        self._touch(lead, fact)
        named = [level.price for level in fact.levels if level.price is not None]
        replaced = [entry for entry in deal.open_pendings if not named or entry.price in named]
        for entry in replaced:
            entry.state = "cancelled"
        if replaced:
            # A cancelled pending stands for no price on a cancel result, whatever the ledger holds or the fact
            # names: a cancellation of a limit order has none (O30). The chart is never asked for it.
            levels: list[Level] = [entry.level.model_copy(update={"status": "cancelled", "price": None}) for entry in replaced]
        else:
            # No open pending matches: the levels the fact names are still a cancellation, and a cancellation
            # has no price whether the ledger or the fact holds one (O30).
            levels = [level.model_copy(update={"status": "cancelled", "price": None}) for level in fact.levels]
        if deal is lead and deal.status == "announced" and not deal.open_pendings and not any(entry.state == "filled" for entry in deal.entries):
            deal.status = "withdrawn"
            markers.append("withdrawn")
        # The pendings go; the plan the channel last drew stays known, so a later close under the tag
        # still names the take it closed (9255: a withdrawn deal's first take closes half).
        sized = deal if deal is lead else lead
        return [
            self._record(
                fact, deal, lead,
                action="entry_cancel",
                ledger_state=before,
                markers=markers,
                levels=levels,
                size_sp=sized.allocated,
                position_size_sp=self._position_after(sized, "entry_cancel"),
            )
        ]

    def _entry_fill(self, fact: EntryFill) -> list[Result]:
        deal = self._deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        if fact.manual:
            markers.append("manual_activation")
        markers.extend(self._identify(deal, fact))
        prices = [level.price for level in fact.levels if level.price is not None]
        pendings = [entry for member in group_members(self._deals, lead) for entry in member.open_pendings]
        for entry in pendings:
            entry.state = "filled"
            entry.fill_provenance = "reported"
            if fact.manual and prices:
                entry.fill_price = prices[0]
        filled_now = [entry for entry in pendings]
        if prices and not any(entry.price == prices[0] and entry.state == "filled" for entry in self._group_entries(lead)):
            level = next(level for level in fact.levels if level.price == prices[0]).model_copy(update={"role": "entry"})
            entry = Entry(level=level, state="filled", fact_id=fact.id, fill_provenance="reported", fill_price=prices[0])
            deal.entries.append(entry)
            filled_now.append(entry)
        if fact.stop is not None:
            stop, stop_markers = self._resolve_stop(fact.stop, deal, lead)
            lead.stop = stop
            markers.extend(stop_markers)
        if lead.status != "closed":
            lead.status = "open"
        self._touch(deal, fact)
        self._touch(lead, fact)
        priced = [level for level in fact.levels if level.role in ("entry", "zone") and level.price is not None]
        resolved = fact.uncertainties
        notes: tuple[str, ...] = ()
        if priced:
            levels: list[Level] = [
                level.model_copy(update={"role": "entry", "share": next((entry.level.share for entry in filled_now if entry.level.price == level.price), ONE) or ONE})
                for level in priced
            ]
        elif len(filled_now) == 1:
            # A fill that names no price is the pending's fill at the ledger's level (RES-4: a pending's fill
            # is limit at the pending level) — 8803's «этот откупился» carries no chart to read, and the one
            # pending it filled is the ledger's own. The unresolved level gives way to it, and the marker and
            # the entry that said a price was not read go with it.
            levels = [entry.level for entry in filled_now]
            kept: list[Marker] = [marker for marker in markers if marker != "level_unresolved_chart"]
            markers = kept
            resolved = tuple(entry for entry in fact.uncertainties if entry.kind != "level_unresolved_chart")
        elif filled_now:
            # Several open pendings and no price named: which of them filled is not said, and the ledger
            # does not choose — the level stays unresolved with its marker and entry, as the fact carried it
            # (RES-4's reading: one open pending names the level; several do not). The pendings are filled
            # all the same: a fill report on a deferred deal opens the position (LEDGER-2).
            levels = [level.model_copy(update={"role": "entry", "share": ONE}) for level in fact.levels if level.role in ("entry", "zone")]
            markers.append("level_unresolved_chart")
            resolved = fact.uncertainties or (Uncertainty(kind="level_unresolved_chart", detail=f"entry: the fill names no price and the ledger holds {len(filled_now)} open pendings for the deal — none is chosen"),)
            notes = (f"The ledger holds {len(filled_now)} open pendings for the deal and the fill names no price: the level stays unresolved.",)
        else:
            # The ledger names no pending the fill could be (a cancel-and-enter cancelled it first): the
            # fact's level stands as it is — unresolved when no chart priced it.
            levels = [level.model_copy(update={"role": "entry", "share": ONE}) for level in fact.levels if level.role in ("entry", "zone")]
        return [
            self._record(
                fact, deal, lead,
                action="entry_filled",
                ledger_state=lead.status,
                markers=markers,
                levels=levels,
                execution="market" if fact.manual else "limit",
                size_sp=lead.allocated,
                position_size_sp=self._position_after(lead, "entry_filled"),
                stop=lead.stop,
                uncertainties=resolved,
                notes=notes,
            )
        ]

    def _add(self, fact: Add) -> list[Result]:
        size = fact.size_sp if fact.size_sp is not None else ONE
        deal = self._deal(fact)
        if fact.extends_deal is not None:
            # The add joins the deal to the open position it extends (O14): the tag's own life stands. A
            # tag the engine never saw born becomes a member of the position (O32); a position it claims
            # to extend that was never born gives the add nothing to act on.
            lead = self._deals.get(fact.extends_deal)
            if lead is None:
                return [self._unborn(fact)]
            if deal is None:
                deal = self._join(fact, lead)
            deal.extends_deal = lead.tag
            deal.contributes = size
            markers = self._markers(fact, deal)
            if deal.status == "closed":
                markers.append("tag_of_closed_deal")
        else:
            if deal is None:
                return [self._unborn(fact)]
            markers = self._markers(fact, deal)
            deal.contributes = size
            if deal.status == "closed":
                # The tag starts a new life at this add: nothing is held, and the add is its whole size
                # (the growth below adds it — it must not be counted twice).
                deal.status = "announced"
                deal.remaining = ONE
                deal.allocated = ZERO
                deal.entries = []
                deal.takes = []
                deal.stop = None
                deal.auto_bu_suppressed = False
                deal.extends_deal = None
                deal.contributes = None
                markers.append("tag_of_closed_deal")
                markers.append("reactivated")
            lead = self._lead(deal)
            if lead is deal:
                deal.contributes = size
        markers.extend(self._identify(deal, fact))
        new = [level for level in fact.levels if level.role in ("entry", "zone")]
        deal.entries.extend(self._placed(new, self._equal_shares(new), fact.id, state="pending", provenance=None))
        self._grow(lead, size)
        if fact.take_deferred:
            deal.take_deferred = True
            lead.take_deferred = True
        stop_level: Level | None = None
        if fact.stop is not None:
            stop, stop_markers = self._resolve_stop(fact.stop, deal, lead)
            # An add that draws another stop than the position's places or changes it, and its result carries
            # the new stop among its levels (RES-7, O36); one that only re-draws the position's stop
            # carries it as a reference and takes no wire note.
            moves = lead.stop is None or stop != lead.stop
            lead.stop = stop
            markers.extend(stop_markers)
            if moves:
                stop_level = self._stop_level(stop)
        divergences: list[Divergence] = []
        self._no_stop(lead, markers, divergences)
        self._touch(deal, fact)
        self._touch(lead, fact)
        levels = [entry.level for entry in deal.entries if entry.fact_id == fact.id]
        levels += self._replan(lead, fact)
        if stop_level is not None:
            levels.append(stop_level)
        return [
            self._record(
                fact, deal, lead,
                action="add",
                ledger_state=lead.status,
                markers=markers,
                levels=levels,
                execution="limit",
                size_sp=size,
                position_size_sp=self._position_after(lead, "add", always=True),
                stop=lead.stop,
                extends_deal=fact.extends_deal,
                divergences=divergences,
            )
        ]

    # ---- the plan and the stop ------------------------------------------------------------------------

    def _find_take(self, lead: Deal, prices: Sequence[Decimal | None], index: int | None, *, anywhere: bool = False) -> TakeLevel | None:
        """The take of the plan a message names, by its level or its 1-based index. ``anywhere`` also
        looks among takes no longer active — a raise or a split may name the take it just took (9068)."""
        actives = lead.active_takes
        for price in prices:
            if price is not None:
                for take in actives:
                    if take.level.price == price:
                        return take
        if index is not None and 1 <= index <= len(actives):
            return actives[index - 1]
        if anywhere:
            for price in prices:
                if price is not None:
                    for take in reversed(lead.takes):
                        if take.level.price == price:
                            return take
            if index is not None and 1 <= index <= len(lead.takes):
                return lead.takes[index - 1]
        return None

    def _plan_change(self, fact: TakePlanChange) -> list[Result]:
        deal = self._deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        markers.extend(self._identify(deal, fact))
        self._touch(deal, fact)
        self._touch(lead, fact)
        new = [level for level in fact.levels if level.role == "take"]
        replaced: TakeLevel | None = None
        if fact.change in ("split", "raise", "cancel"):
            actives = lead.active_takes
            replaced = self._find_take(lead, [fact.replaces.price] if fact.replaces is not None else [], fact.take_index, anywhere=True)
            if replaced is None and fact.replaces is None and fact.take_index is None and len(actives) == 1:
                replaced = actives[0]
            elif replaced is None and fact.replaces is None and fact.take_index is None and len(lead.takes) == 1:
                replaced = lead.takes[0]  # the plan's one take, just filled by the same message (9068: «поднял тейк» after 80%)
        problem: str | None = None
        cancelled_levels: list[Level] = []
        levels: list[Level] = []
        execution: ExecutionType | None = "limit"
        if fact.change == "cancel":
            if replaced is not None:
                replaced.state = "cancelled"
                cancelled_levels.append(replaced.level.model_copy(update={"status": "cancelled"}))
            execution = None
            if replaced is None:
                problem = UNRESOLVED_SPLIT
        elif fact.change in ("split", "raise") and replaced is None:
            problem = UNRESOLVED_SPLIT
        else:
            if fact.change in ("split", "raise"):
                assert replaced is not None
                replaced.state = "cancelled"
                cancelled_levels.append(replaced.level.model_copy(update={"status": "cancelled", "share": replaced.share}))
            if fact.change == "split":
                assert replaced is not None
                total: Fraction = replaced.remaining_share
            else:
                # Set, raised or equal: the shares are of the position as it is — «на остаток сделал 2 тейка»
                # after half was closed gives two takes of the remainder (FACT-12, O13: 8981).
                total = lead.remaining
            default = total / len(new) if new else ZERO
            shares = [level.share if level.share is not None else default for level in new]
            if fact.change in ("set", "equal"):
                # The plan is set anew: every active take gives way (READY-1 — cancel + place), and the
                # record lists what it cancelled as the split and raise records do (8752 «на равных 2 тейка»
                # over the announce's take; 8981 «на остаток сделал 2 тейка» over the plan's).
                for take in lead.active_takes:
                    take.state = "cancelled"
                    cancelled_levels.append(take.level.model_copy(update={"status": "cancelled", "share": take.share}))
            lead.takes.extend(
                TakeLevel(level=level.model_copy(update={"share": share}), share=share, fact_id=fact.id)
                for level, share in zip(new, shares, strict=True)
            )
            placed = [take.level for take in lead.takes if take.fact_id == fact.id]
            levels = cancelled_levels + placed
        if fact.change == "cancel" or problem is not None:
            levels = cancelled_levels if fact.change == "cancel" else list(new)
        notes = [problem] if problem else []
        return [
            self._record(
                fact, deal, lead,
                action="take_plan_change",
                ledger_state=lead.status,
                markers=markers,
                levels=levels,
                execution=execution,
                size_sp=lead.allocated,
                position_size_sp=self._position_after(lead, "take_plan_change"),
                stop=lead.stop,
                plan_change=fact.change,
                notes=notes,
            )
        ]

    def _stop_set(self, fact: StopSet) -> list[Result]:
        deal = self._deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        markers.extend(self._identify(deal, fact))
        self._touch(deal, fact)
        self._touch(lead, fact)
        stop = fact.stop
        if stop.kind == "fixed" and stop.price is None:
            if stop.basis == "breakeven":
                entry = self._entry_average(lead)
                if entry is None:
                    markers.append("stop_price_unresolved")
                else:
                    stop = stop.model_copy(update={"price": entry.price, "origin": entry.origin})
            else:
                # A ГП is never resolved at the entry (O42): it may stand above it. Its price is the text's or the
                # chart's, as the fact carries it; unresolved until the source fixes it.
                markers.append("stop_price_unresolved")
        stop, stop_markers = self._resolve_stop(stop, deal, lead)
        assert stop is not None
        lead.stop = stop
        markers.extend(stop_markers)
        return [
            self._record(
                fact, deal, lead,
                action="stop_set",
                ledger_state=lead.status,
                markers=markers,
                size_sp=lead.allocated,
                position_size_sp=self._position_after(lead, "stop_set"),
                stop=stop,
            )
        ]

    def _stop_suppress(self, fact: StopSuppress) -> list[Result]:
        deal = self._deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        markers = self._markers(fact, deal)
        if deal.status == "closed":
            markers.append("tag_of_closed_deal")
        markers.extend(self._identify(deal, fact))
        self._touch(deal, fact)
        self._touch(lead, fact)
        lead.auto_bu_suppressed = True
        reference: Stop | None = fact.stop if fact.stop is not None else lead.stop
        reference, stop_markers = self._resolve_stop(reference, deal, lead)
        markers += stop_markers
        markers.append("auto_bu_suppressed")
        return [
            self._record(
                fact, deal, lead,
                action="stop_suppress",
                ledger_state=lead.status,
                markers=markers,
                size_sp=lead.allocated,
                position_size_sp=self._position_after(lead, "stop_suppress"),
                stop=reference,
                divergences=[Divergence(marker=AUTO_BU_WILL_BE_APPLIED_BY_BROKER, prediction=PREDICT_AUTO_BU_WILL_BE_APPLIED_BY_BROKER)],
            )
        ]

    # ---- closes ---------------------------------------------------------------------------------------

    def _closing_deal(self, fact: FactBase) -> Deal | None:
        return self._deal(fact)

    def _resolve_share(self, share: Share | None, lead: Deal, plan_take: TakeLevel | None) -> tuple[ShareFields, str | None]:
        """The share fields (RES-5): the source share of the original and the same close as a share of
        the free remaining volume (LEDGER-4) — null where the ledger holds no position or no free volume."""
        remaining = lead.remaining
        if lead.status == "closed":
            explicit: Fraction = ONE
            if isinstance(share, ShareOfOriginal) or isinstance(share, ShareOfRemainder):
                explicit = share.fraction
            return ShareFields(basis="original", of_original=explicit, of_free_remaining=None), None
        if isinstance(share, ShareOfOriginal):
            return ShareFields(basis="original", of_original=share.fraction, of_free_remaining=share.fraction / remaining if remaining else None), None
        if isinstance(share, ShareOfRemainder):
            return ShareFields(basis="remainder", of_original=share.fraction * remaining, of_free_remaining=share.fraction), None
        if isinstance(share, WholeRemainder) or share is None:
            return ShareFields(basis="original", of_original=remaining, of_free_remaining=ONE), None
        if plan_take is None:
            return ShareFields(basis="original", of_original=None, of_free_remaining=None), UNRESOLVED_TAKE_SHARE
        return ShareFields(basis="original", of_original=plan_take.remaining_share, of_free_remaining=plan_take.remaining_share / remaining if remaining else None), None

    def _closing(self, fact: FactBase, deal: Deal, action: Closing, *, share: Share | None, plan_take: TakeLevel | None, levels: Sequence[Level], execution: ExecutionType, stop: Stop | None, reference_price: Decimal | None = None, extra_markers: Sequence[Marker] = (), extra_notes: Sequence[str] = ()) -> list[Result]:
        lead = self._lead(deal)
        before = lead.status
        markers = self._markers(fact, deal) + list(extra_markers)
        if deal is not lead and deal.status == "closed":
            markers.append("tag_of_closed_deal")
        markers.extend(self._identify(deal, fact))
        self._touch(deal, fact)
        self._touch(lead, fact)
        fields, problem = self._resolve_share(share, lead, plan_take)
        redundant = before == "closed"
        if redundant:
            markers.append("ledger_redundant_close")
        elif before in ("announced", "withdrawn"):
            markers.append("ledger_no_open_position")
        if fields.of_free_remaining is not None and fields.of_free_remaining > 1:
            markers.append("share_above_free_remaining")
        notes = list(extra_notes)
        if problem is None:
            if not redundant and before in ("announced", "withdrawn"):
                self._infer_fill(lead)
            if action == "stop_out" and isinstance(fact, StopOut):
                # The БУ that fired is the one the channel stated, never one presumed (O31).
                stop, stop_markers = self._bu_stop(lead, fact)
                markers.extend(stop_markers)
            closes, position = self._apply_close(lead, fields.of_original)
        else:
            closes = False
            position = self._position_after(lead, action)
            notes.append(problem)
        if action == "take" and plan_take is not None and problem is None:
            by_hand = isinstance(fact, Take) and fact.manual and (fact.names_take or fact.take_index is not None)
            if by_hand:
                # The plan's take the message names, taken by hand: its level is cancelled (O9) — and no other
                # take is (O38): a close by hand that names no take leaves the plan standing.
                plan_take.state = "cancelled"
            elif fields.of_original is not None and fields.of_original < plan_take.remaining_share:
                # A close smaller than the take's share leaves the take active with its remainder: the
                # channel keeps the line drawn and what remains of the level is still a take (9175 —
                # «закрыл половину» at the plan's one take, then «закрыл второй тейк» at what is left).
                plan_take.filled += fields.of_original
            else:
                plan_take.state = "filled"
        if action == "take" and fields.of_original is not None:
            levels = [level.model_copy(update={"share": fields.of_original}) for level in levels]
        # A close the engine cannot size does not pass silently: where no take of the plan matches the
        # message, the share stays unresolved and nothing is closed (FACT-12), and the record is logged
        # as important — the warning log (RES-8). The task setter's decision under O46 on «последний тейк
        # закрыл вручную» with two takes still active; a close the plan sizes carries no importance.
        result = self._record(
            fact, deal, lead,
            action=action,
            ledger_state=before,
            markers=markers,
            levels=levels,
            execution=execution,
            size_sp=lead.allocated,
            position_size_sp=position,
            share=fields,
            closes_deal=closes,
            stop=None if redundant else stop,
            reference_price=reference_price,
            notes=notes,
            importance=IMPORTANT if problem is not None else None,
        )
        return [result]

    def _take(self, fact: Take) -> list[Result]:
        deal = self._closing_deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        lead = self._lead(deal)
        # The plan's take the message names is found by the text's price or by its index. A take at market (O37)
        # carries the chart's current price, which is no plan level, and a close by hand carries its own price
        # outside the plan (O9): neither is ever matched against the plan.
        prices = [] if fact.manual else [level.price for level in fact.levels if level.role == "take" and level.origin == "text" and level.price is not None]
        plan_take = self._find_take(lead, prices, fact.take_index)
        if plan_take is None and fact.take_index is not None:
            # The plan's numbering counts the takes already filled: «закрыл второй тейк» after the first is the
            # plan's second — the one take still active (9175).
            named = self._find_take(lead, [], fact.take_index, anywhere=True)
            plan_take = named if named is not None and named.state == "active" else None
        if plan_take is None and fact.take_index is None and len(lead.active_takes) == 1:
            # A close that names no take still lands on the plan's one take (9056: the message's chart is drawn
            # on another scale than the announce's); the level stays the message's. A close by hand lands there
            # too (O38): the take is not cancelled — it stands, sized to what remains of the position, as any
            # close smaller than its share leaves it (9175).
            plan_take = lead.active_takes[0]
        share: Share | None = fact.share if fact.share is not None else ShareChartDefault()
        levels = list(fact.levels)
        if fact.manual and plan_take is not None and (fact.names_take or fact.take_index is not None):
            # «первый тейк закрыл вручную» (O9): the plan's take the message names is cancelled, carried as the
            # ledger knows it, before the close's own level — the market price the fact carries (O37). A close
            # by hand that names no take cancels nothing (O38).
            levels.insert(0, plan_take.level.model_copy(update={"role": "take", "share": None, "status": "cancelled", "note": BY_HAND_NOTE}))
        # The take carries the position's stop as the channel last stated or drew it at this instant — the
        # same message's «без БУ» reference, an earlier STOP_SET, or the announce's while nothing replaced
        # it; never one presumed from the broker's law (RES-6, O31). Where the same message sets the stop,
        # that new stop lives on its own result and reaches the results that follow.
        return self._closing(
            fact, deal, "take",
            share=share, plan_take=plan_take, levels=levels,
            execution="limit" if prices else "market",
            stop=lead.stop, reference_price=fact.reference_price,
        )

    def _stop_out(self, fact: StopOut) -> list[Result]:
        deal = self._closing_deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        return self._closing(fact, deal, "stop_out", share=fact.share, plan_take=None, levels=(), execution="market", stop=None)

    def _exit(self, fact: Exit) -> list[Result]:
        if fact.scope is not None:
            return self._scoped_exit(fact)
        deal = self._closing_deal(fact)
        if deal is None:
            return [self._unborn(fact)]
        return self._exit_deal(fact, deal)

    def _exit_deal(self, fact: Exit, deal: Deal) -> list[Result]:
        return self._closing(
            fact, deal, "exit",
            share=fact.share, plan_take=None, levels=(),
            execution="market", stop=None, reference_price=fact.reference_price,
        )

    # ---- bulk scopes ----------------------------------------------------------------------------------

    def _learned_quote(self) -> str | None:
        """The quote the ledger has learned from the announces it has seen (FACT-13) when they name one
        and agree on it — USDT in this channel; none when none names a quote or they disagree (RES-12, O33)."""
        quotes = {deal.quote for deal in self._deals.values() if deal.announced and deal.quote is not None}
        return quotes.pop() if len(quotes) == 1 else None

    def _scope_markers(self, fact: FactBase, scope: Scope) -> list[Marker]:
        """The named tags the ledger does not hold were never born (O32): flagged, never invented."""
        markers: list[Marker] = list(fact.markers)
        unknown = [tag for tag in scope.excludes if tag != "commodities" and tag not in self._deals]
        unknown += [tag for tag in scope.tags if tag not in self._deals]
        if unknown:
            markers.append("bulk_targets_outside_ledger")
        return _unique(markers)

    @staticmethod
    def _importance(scope: Scope, targets: Sequence[Deal], markers: Sequence[Marker]) -> Importance | None:
        """A bulk instruction is logged as important when its targets could not be made concrete (O33):
        the text leaves the scope unclear, a named tag was never born in the ledger, or the ledger holds
        none of the targets."""
        if scope.kind == "unclear" or not targets or "bulk_targets_outside_ledger" in markers:
            return IMPORTANT
        return None

    def _scoped_record(
        self,
        fact: FactBase,
        scope: Scope,
        *,
        action: RecordAction,
        side: Side | None,
        execution: ExecutionType | None,
        closes_deal: bool,
        markers: Sequence[Marker],
        importance: Importance | None,
    ) -> SignalResult:
        return SignalResult(
            event_id="",
            action=action,
            source=fact.source,
            deal=None,
            side=side,
            quote=self._learned_quote(),
            levels=(),
            execution=execution,
            share=ShareFields(basis="original", of_original=None, of_free_remaining=None),
            closes_deal=closes_deal,
            stop=None,
            scope=scope,
            markers=tuple(markers),
            ledger_state="unknown",
            importance=importance,
            uncertainties=fact.uncertainties,
            notes=fact.notes,
        )

    def _scoped_cancel(self, fact: EntryCancel) -> list[Result]:
        scope = fact.scope
        assert scope is not None
        markers = self._scope_markers(fact, scope)
        if scope.kind == "unclear":
            # The text leaves the scope unclear: no target is resolved, the instruction is logged as important (O33).
            return [self._scoped_record(fact, scope, action="entry_cancel", side=None, execution=None, closes_deal=False, markers=markers, importance=IMPORTANT)]
        if scope.kind == "listed_tags":
            born = [self._deals[tag] for tag in scope.tags if tag in self._deals]
            unborn = [self._unborn(fact.model_copy(update={"deal": tag})) for tag in scope.tags if tag not in self._deals]
        else:
            born = [
                deal
                for deal in self._deals.values()
                if deal.open_pendings and deal.tag not in scope.excludes and not ("commodities" in scope.excludes and deal.commodity)
            ]
            unborn = []
        record = self._scoped_record(fact, scope, action="entry_cancel", side=None, execution=None, closes_deal=False, markers=markers, importance=self._importance(scope, born, markers))
        return [record] + [result for deal in born for result in self._cancel_deal(fact, deal)] + unborn

    def _scoped_exit(self, fact: Exit) -> list[Result]:
        scope = fact.scope
        assert scope is not None
        side: Side | None = fact.side if fact.side is not None else SCOPE_SIDE.get(scope.kind)
        markers = self._scope_markers(fact, scope)
        if scope.kind == "unclear":
            return [self._scoped_record(fact, scope, action="exit", side=side, execution="market", closes_deal=True, markers=markers, importance=IMPORTANT)]
        if scope.kind == "listed_tags":
            born = [self._deals[tag] for tag in scope.tags if tag in self._deals]
            unborn = [self._unborn(fact.model_copy(update={"deal": tag})) for tag in scope.tags if tag not in self._deals]
        else:
            born = [
                deal
                for deal in self._deals.values()
                if deal.extends_deal is None
                and deal.status == "open"
                and deal.remaining > 0
                and (deal.side or side) == side
                and deal.tag not in scope.excludes
            ]
            unborn = []
        record = self._scoped_record(fact, scope, action="exit", side=side, execution="market", closes_deal=True, markers=markers, importance=self._importance(scope, born, markers))
        return [record] + [result for deal in born for result in self._exit_deal(fact, deal)] + unborn

    # ---- tombstones, retractions, no-signals ---------------------------------------------------------

    def _message_deleted(self, fact: MessageDeleted) -> list[Result]:
        message_id = fact.source.message_id
        tags = list(self._fed_by.get(message_id, {}))
        traced = [self._deals[tag] for tag in tags if tag in self._deals]
        results: list[Result] = []
        closed: list[str] = []
        withdrawn: list[str] = []
        used: set[str] = set()
        for deal in traced:
            lead = self._lead(deal)
            if lead.status != "open" or lead.remaining <= 0 or lead.tag in used:
                continue
            used.add(lead.tag)
            before = lead.status
            remaining = lead.remaining
            _, position = self._apply_close(lead, remaining)
            closed.append(deal.tag)
            results.append(
                self._record(
                    fact, deal, lead,
                    action="exit",
                    ledger_state=before,
                    markers=self._markers(fact, deal) + ["source_message_deleted"],
                    execution="unsettled",
                    size_sp=lead.allocated,
                    position_size_sp=position,
                    share=ShareFields(basis="original", of_original=remaining, of_free_remaining=ONE),
                    closes_deal=True,
                )
            )
        for deal in traced:
            # A delete withdraws the blueprint (O40): a deal the message fed that holds no open position but
            # pendings has them cancelled — an unfilled pending is the position's blueprint, and the blueprint
            # is deleted with the message. A deal nothing of which ever filled is withdrawn; one already closed
            # keeps its state. A delete that closed the position leaves the pendings that remain, as any final
            # close does (LEDGER-14 — the team's reading under O46).
            lead = self._lead(deal)
            if lead.status == "open" or lead.tag in used:
                continue
            pendings = [entry for entry in self._group_entries(lead) if entry.state == "pending"]
            if not pendings:
                continue
            used.add(lead.tag)
            before = lead.status
            for entry in pendings:
                entry.state = "cancelled"
            markers = self._markers(fact, deal) + ["source_message_deleted"]
            if before == "announced":
                lead.status = "withdrawn"
                markers.append("withdrawn")
            withdrawn.append(deal.tag)
            results.append(
                self._record(
                    fact, deal, lead,
                    action="entry_cancel",
                    ledger_state=before,
                    markers=markers,
                    levels=[entry.level.model_copy(update={"status": "cancelled", "price": None}) for entry in pendings],
                    size_sp=lead.allocated,
                    position_size_sp=self._position_after(lead, "entry_cancel"),
                )
            )
        self._deletes.append(DeletedMessage(message_id=message_id, observed_at=fact.source.observed_at, deals=tuple(tags), closed=tuple(closed), withdrawn=tuple(withdrawn)))
        if results:
            return results
        deal = traced[0] if traced else None
        logged: list[Result] = [
            NoSignal(
                event_id="",
                kind="message_deleted",
                source=fact.source,
                deal=tags[0] if tags else None,
                markers=tuple(self._markers(fact, deal)),
                ledger_state=self._state_of(deal) if deal is not None else None,
                notes=fact.notes,
            )
        ]
        return logged

    def _retraction(self, fact: Retraction) -> tuple[Result, ...]:
        """Drop the withdrawn message's facts, replay the ledger, apply the replacements (FACT-8).

        The replacements take the withdrawn message's place in the journal, so the rebuild is «as if the
        corrected message had been posted»: the facts that came between it and the retraction replay on
        top of the replacements, not under them. The replacement results keep the retraction's own time —
        every result a replacement yields, the unborn-deal record of one under a tag never born included.

        A revision of an edited message (O39) either withdraws its own message — the carrier of a corrected
        text — or, where that text is itself a correction, it is that correction and withdraws its own
        message's earlier revision beside the message corrected (FACT-8): the replacements then take the
        corrected message's place, or that of the revised message's earlier revision where the corrected
        message's facts are already gone. The end state equals acting once on the corrected text, and the
        record is logged as important — the warning log. A revision the engine meets first, no fact of the
        edited message being in its journal, is read as the message itself (OBS-2): nothing is withdrawn and
        nothing is logged, the corrected text's facts act as a message's do, and a correction acts as any
        correction does."""

        def held(message_id: int | None) -> list[int]:
            return [] if message_id is None else [index for index, entry in enumerate(self._journal) if entry.source.message_id == message_id and entry.source.source == fact.source.source]

        corrected = held(fact.withdraws_message_id)
        earlier = held(fact.revises_message_id)
        revising = fact.revises_message_id is not None or fact.withdraws_message_id == fact.source.message_id
        met = bool(earlier if fact.revises_message_id is not None else corrected)
        if revising and not met:
            if fact.revises_message_id is None and fact.replacements:
                return tuple(result for replacement in fact.replacements for result in self.apply(replacement))
            revising = False
        revision = revising
        withdrawn = sorted(set(corrected) | set(earlier))
        withdrawn_deals = list(dict.fromkeys(self._journal[index].deal for index in withdrawn if self._journal[index].deal is not None))
        withdraws_deal = fact.withdraws_deal if fact.withdraws_deal is not None else (withdrawn_deals[0] if len(withdrawn_deals) == 1 else None)
        # The replacements take the corrected message's place in the journal; where its facts are already
        # gone — withdrawn by an earlier revision —, the place of the revised message's earlier revision;
        # where there is neither, the end of the journal (FACT-8). The place is counted in the rebuilt
        # journal, after the withdrawn facts are dropped: an earlier revision sitting before the corrected
        # message must not push the replacements past the facts that came after it.
        place = (corrected or earlier or [len(self._journal)])[0]
        dropped = set(withdrawn)
        at = sum(1 for index in range(place) if index not in dropped)
        kept = [entry for index, entry in enumerate(self._journal) if index not in dropped]
        replacements = [
            replacement.model_copy(update={"id": f"{fact.id}.{n}", "source": fact.source})
            for n, replacement in enumerate(fact.replacements, start=1)
        ]
        self._journal = kept[:at] + replacements + kept[at:]
        self._deals = {}
        self._fed_by = {}
        self._deletes = []
        # The replacements' results, recomputed against the rebuilt ledger, are what the retraction
        # carries (FACT-8). Everything replayed around them stands as it was emitted.
        steps = [self._apply_one(entry) for entry in self._journal]
        tail = [result for step in steps[at:at + len(replacements)] for result in step]
        first = next((result for result in tail if isinstance(result, SignalResult)), None)
        deal = self._deals.get(fact.deal) if fact.deal is not None else None
        if deal is None and first is not None and first.deal is not None:
            deal = self._deals.get(first.deal)
        lead = self._lead(deal) if deal is not None else None
        record = SignalResult(
            event_id=fact.id,
            action="retraction",
            source=fact.source,
            deal=fact.deal if fact.deal is not None else (first.deal if first is not None else None),
            side=(deal.side if deal is not None else None) or (first.side if first is not None else None),
            symbol=(deal.symbol if deal is not None else None) or (first.symbol if first is not None else None),
            quote=deal.quote if deal is not None else (first.quote if first is not None else None),
            timeframe=(deal.timeframe if deal is not None else None) or (first.timeframe if first is not None else None),
            size_sp=lead.allocated if lead is not None else (first.size_sp if first is not None else None),
            levels=(),
            ledger_state="unknown",
            importance=IMPORTANT if revision else None,
            markers=fact.markers,
            uncertainties=fact.uncertainties,
            notes=tuple(fact.notes)
            + ((REVISION_NOTE,) if revision else ())
            + ((REVISION_OF_NOTE.format(message_id=fact.revises_message_id),) if revision and fact.revises_message_id is not None else ()),
            retraction=RetractionRecord(
                withdraws_message_id=fact.withdraws_message_id,
                withdraws_deal=withdraws_deal,
                replacement_results=tuple(tail),
            ),
        )
        return self._numbered(fact, [record])

    def _no_signal(self, fact: Commentary | Unhandled | Voice) -> list[Result]:
        """A fact with no deal action still yields its record (LEDGER-10): commentary, unhandled text
        with the note that it was not processed (NOSIG-2), or a voice message (NOSIG-3)."""
        markers: list[Marker] = list(fact.markers)
        notes = list(fact.notes)
        if isinstance(fact, Unhandled):
            markers.append("message_not_processed")
            if MESSAGE_NOT_PROCESSED not in notes:
                notes.append(MESSAGE_NOT_PROCESSED)
            kind: NoSignalKind = "unhandled"
        elif isinstance(fact, Voice):
            kind = "voice_not_signal"
        else:
            kind = "commentary"
        deal = self._deals.get(fact.deal) if fact.deal is not None else None
        records: list[Result] = [
            NoSignal(
                event_id="",
                kind=kind,
                source=fact.source,
                deal=fact.deal,
                markers=tuple(_unique(markers)),
                ledger_state=self._state_of(deal) if deal is not None else None,
                uncertainties=fact.uncertainties,
                notes=tuple(notes),
            )
        ]
        return records


__all__ = ["DealEngine"]
