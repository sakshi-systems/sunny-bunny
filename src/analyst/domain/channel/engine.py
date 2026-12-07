"""The temporal deal engine: interpreted facts in, broker-shaped results or no signal out.

The engine is source-independent. It never sees message text and treats a ``deal_id`` as an
opaque string; what the channel's words and chart lines mean was settled by the profile before
the fact was built. What the engine owns is the deal's life: one tag is one deal life, every
announcement reaches it and it alone decides what a 📌 is (a new deal, a new life under a
closed or withdrawn tag, or an immediate re-post of a live one), activity under a closed deal's
tag routes to the single live deal of the same ticker and side (O14), a pending is a blueprint
rather than a position (O22), add-ons accumulate into the deal's size (O14), takes close equal
shares of the original position unless a share is stated (O13, O13a) and are indexed in
first-hit order, the stop moves to breakeven after the first take unless withheld (O3, O15),
exits carry both the source share and the broker's percentage of the free remainder, a take
named by no index is the one live take, and bulk facts resolve their targets from the ledger's
latest state (O7, O23).

The engine never invents. A share it cannot settle is ``null`` with a flag, a ratio above one is
emitted as is, a close on a deal the ledger holds closed goes out annotated (O16), and a stated
remainder the ledger disagrees with is applied literally and flagged. A later stop is a stop
change at its own message time, never a retro-patch of the entry (O26). A correction replays the
corrected history, message by message; the corrections already in that history settle their own
result again on the replay but never rebuild, so any number of corrections can follow each other.
An edited message (:meth:`DealEngine.amend`) takes the same path: its facts as now read replace
its earlier facts in the history, the ledger is replayed, and one ``correction`` result names the
message — never a second entry or exit.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import groupby
from typing import Literal

from analyst.domain.channel.facts import (
    AutoBuWithheld,
    BulkCancel,
    BulkExit,
    CloseConfirmed,
    Correction,
    DuplicateAnnouncement,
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
    StopHit,
    StopMoved,
    StopSpec,
    TakeLevel,
    TakeLevelCancelled,
    TakeLevelsSet,
    TakeSplit,
    Unprocessed,
)
from analyst.domain.channel.ledger import (
    ONE,
    DealState,
    DealSummary,
    LedgerSnapshot,
    PendingFill,
    StopState,
    TakeState,
    summarize,
)
from analyst.domain.format import format_decimal, format_fraction, parse_fraction
from analyst.domain.signals.results import (
    AddOnResult,
    CorrectionResult,
    EntryCancelResult,
    EntryResendResult,
    EntryResult,
    ExitResult,
    LevelView,
    NoSignalResult,
    PositionReportedResult,
    Result,
    ShareView,
    StopChangeResult,
    StopChangeView,
    TakeChangeResult,
    TakeView,
    UnprocessedResult,
    Wire,
    share_of_size,
)
from analyst.domain.vocabulary import (
    ACTIVATION_INFERRED,
    AUTO_BU_SUPPRESS,
    BULK_NO_TARGETS,
    BULK_SCOPE_IMPLIED,
    CANCEL,
    CANDLE_CLOSE_STOP,
    CLOSE_WITH_RESIDUAL,
    CORRECTION,
    EXCEEDS_REMAINING,
    EXEC_TYPE_UNSETTLED,
    LATE_REPORT,
    LEDGER_ONLY,
    LEDGER_REDUNDANT_CLOSE,
    LEVEL_ON_CHART,
    MULTI_LEVEL,
    NEVER_ANNOUNCED,
    NO_STOP,
    NO_STOP_NOTE,
    SHARE_UNKNOWN,
    SHARE_UNKNOWN_NOTE,
    SIZE_SOURCE_RELATIVE,
    STATED_REMAINDER_MISMATCH,
    TAG_REUSE,
    TAKE_CHANGE,
    TF_UNRESOLVED,
    WITHDRAWN_REFILLED,
    Execution,
    Finality,
    Flag,
    ShareBasis,
    Side,
    StopAction,
    StopKind,
    Trigger,
    WireNote,
    order_flags,
)

LIVE: frozenset[str] = frozenset({"announced", "open"})
_STOP_KIND: dict[StopAction, StopKind] = {
    "to_breakeven": "breakeven",
    "set_fixed": "fixed",
    "set_candle_close": "candle_close",
}
Activation = Literal["manual", "reported"]
_TRIGGER_OF: dict[str, Trigger] = {
    "limit": "take",
    "market": "manual",
    "manual": "manual",
    "stop": "stop",
}
HALF = Fraction(1, 2)


@dataclass(slots=True)
class _Observation:
    """What the facts of one message establish for each other, read in message order."""

    facts: Sequence[Fact]
    """The message's facts, in order."""

    closing: set[str]
    """Tags with an exit, a stop hit or a close confirmation somewhere in this message."""

    confirmed: set[str]
    """Tags whose message confirms the deal closed."""

    exited: set[str]
    """Deals, after routing, for which this message already produced an exit result."""

    auto_bu: list[tuple[DealState, StopState | None]]
    """Deals whose first take moved the stop to breakeven in this message, with the stop it replaced.

    A later fact of the same message may withhold the move (O3); the stop is then put back.
    """

    stated: list[tuple[str, Fraction]]
    """Remainders the message states are left, checked against the ledger once the message is applied."""

    def closes(self, tag: str, state: DealState) -> bool:
        """Whether the message's own exit for the tag closes the deal as the ledger holds it."""
        if tag in self.confirmed:
            return True
        for fact in self.facts:
            if fact.deal_id != tag:
                continue
            if isinstance(fact, StopHit | CloseConfirmed):
                return True
            if isinstance(fact, Exit):
                if fact.final:
                    return True
                _, fraction, _ = _resolve_share(fact, state, state.remaining, [])
                if fraction is not None and fraction >= state.remaining:
                    return True
        return False


class DealEngine:
    """Relates facts to the deals it holds and yields their results, one observation at a time."""

    def __init__(self) -> None:
        self._deals: dict[str, DealState] = {}
        self._aliases: dict[str, str] = {}
        self._history: list[Fact] = []
        self._replaying = False
        """True while a corrected history is replayed: its corrections are already applied and must not rebuild again."""

    def apply(self, facts: Sequence[Fact]) -> list[Result]:
        """Applies the facts of one observation in order and returns their results in order.

        Facts of one message see each other: an activation the same message's exit closes the deal
        for is carried by that exit, a close confirmation makes the message's exit final, and the
        automatic breakeven follows a first take only when the message did not withhold it.
        """
        results = self._apply_observation(facts)
        self._history.extend(facts)
        return results

    def snapshot(self) -> LedgerSnapshot:
        """The ledger now: open positions, unfilled pendings, closed deals and the withdrawn tally."""
        open_deals: list[DealSummary] = []
        announced: list[DealSummary] = []
        closed: list[DealSummary] = []
        withdrawn = 0
        for state in self._deals.values():
            if state.status == "open":
                open_deals.append(summarize(state))
            elif state.status == "announced":
                announced.append(summarize(state))
            elif state.status == "closed":
                closed.append(summarize(state))
            else:
                withdrawn += 1
        return LedgerSnapshot(
            open=tuple(open_deals),
            announced=tuple(announced),
            closed=tuple(closed),
            withdrawn=withdrawn,
        )

    # -- one observation -----------------------------------------------------------------------------

    def _apply_observation(self, facts: Sequence[Fact]) -> list[Result]:
        observation = _Observation(
            facts=facts,
            closing={
                fact.deal_id for fact in facts if isinstance(fact, Exit | StopHit | CloseConfirmed) and fact.deal_id
            },
            confirmed={fact.deal_id for fact in facts if isinstance(fact, CloseConfirmed) and fact.deal_id},
            exited=set(),
            auto_bu=[],
            stated=[],
        )
        results: list[Result] = []
        for fact in facts:
            results.extend(self._apply_fact(fact, observation))
        for index, result in enumerate(results):
            if isinstance(result, ExitResult) and result.deal_id is not None:
                for deal_id, stated in observation.stated:
                    if deal_id != result.deal_id:
                        continue
                    state = self._deals.get(deal_id)
                    if state is not None and not remainder_agrees(state.remaining, stated):
                        results[index] = replace(
                            result,
                            flags=order_flags([*result.flags, STATED_REMAINDER_MISMATCH]),
                        )
        return results

    def amend(self, message_id: int, facts: Sequence[Fact]) -> list[Result]:
        """Applies an edited message: its facts as now read replace the facts its earlier version gave.

        The ledger is replayed over the corrected history, as a correction replays it, so every
        deal stands as if the message had said this from the start; the results the earlier
        version yielded went out when it arrived and are not rewritten or retracted (O26: nothing
        already said is back-dated). One ``correction`` result naming the message (``amends``)
        goes out for each deal the edited or the earlier facts speak about, in that order, and
        one without a deal when neither names one — never a second entry, exit or change. A
        ``Correction`` the edited text reads and the earlier version did not is applied to the
        history before the replay, as a fresh correction is; a retarget the earlier version
        already made keeps its effect on the facts it moved, since the words it moved by are
        gone from the history. A message the engine never applied has nothing to amend and is
        applied as it stands.
        """
        start = self._message_start(message_id)
        if start is None:
            return self.apply(facts)
        end = start
        while end < len(self._history) and self._history[end].source.message_id == message_id:
            end += 1
        earlier = list(self._history[start:end])
        history = [*self._history[:start], *facts, *self._history[end:]]
        if not any(isinstance(old, Correction) for old in earlier):
            for fact in facts:
                if isinstance(fact, Correction):
                    rewritten = self._rewritten(fact, history)
                    if rewritten is not None:
                        history = rewritten[0]
        self._rebuild(history)
        deals: list[str] = []
        for fact in (*facts, *earlier):
            if fact.deal_id is not None and fact.deal_id not in deals:
                deals.append(fact.deal_id)
        source = (facts or earlier)[0].source
        if not deals:
            return [self._amendment(message_id, None, source)]
        return [self._amendment(message_id, deal_id, source) for deal_id in deals]

    def _message_start(self, message_id: int) -> int | None:
        """Where the facts of ``message_id`` begin in the history, or ``None`` when it was never applied."""
        return next((index for index, old in enumerate(self._history) if old.source.message_id == message_id), None)

    def _amendment(self, message_id: int, deal_id: str | None, source: FactSource) -> CorrectionResult:
        """The ``correction`` result of an edit: it names the amended message and the deal as the replay left it."""
        state = self._deals.get(deal_id) if deal_id is not None else None
        return CorrectionResult(
            deal_id=deal_id,
            side=state.side if state is not None else None,
            instrument=state.instrument if state is not None else Instrument(),
            flags=order_flags(self._identity_flags(state, False)) if state is not None else (),
            wire=Wire(support="uncarryable", notes=(CORRECTION,)),
            state_after=state.view() if state is not None else None,
            source=source,
            amends=message_id,
        )

    def _apply_fact(self, fact: Fact, observation: _Observation) -> list[Result]:
        match fact:
            case EntryReplacedWithMarket():
                return [self._announce(fact, market=True)]
            case EntryAnnounced():
                return [self._announce(fact)]
            case EntryChanged():
                return [self._change(fact)]
            case EntryCancelled():
                return [self._cancel(fact, bulk=False, implied=False)]
            case EntryActivated():
                return self._activate(fact, observation)
            case SizeAdded():
                return [self._size_added(fact)]
            case Exit():
                return self._exit_fact(fact, observation, residual=False, bulk=False)
            case StopHit():
                return self._stop_hit(fact, observation)
            case StopMoved():
                return [self._stop_moved(fact, observation)]
            case AutoBuWithheld():
                return [self._withhold(fact, observation)]
            case TakeSplit():
                return [self._take_split(fact)]
            case TakeLevelsSet():
                return [self._take_levels_set(fact)]
            case TakeLevelCancelled():
                return [self._take_level_cancelled(fact)]
            case BulkExit():
                return self._bulk_exit(fact, observation)
            case BulkCancel():
                return self._bulk_cancel(fact)
            case Correction():
                return [self._correction(fact)]
            case CloseConfirmed():
                return self._close_confirmed(fact, observation)
            case DuplicateAnnouncement():
                return self._no_signal(_no_signal_of(fact, "duplicate_announcement"), observation)
            case NoSignal():
                return self._no_signal(fact, observation)
            case Unprocessed():
                return [self._unprocessed(fact)]
            case _:
                return []

    # -- identity ------------------------------------------------------------------------------------

    @staticmethod
    def _tag(fact: Fact) -> str:
        if fact.deal_id is None:
            raise ValueError(f"{fact.kind} {fact.source.message_id}: the fact names no deal")
        return fact.deal_id

    def _route(self, fact: Fact) -> tuple[str, bool]:
        """The deal a fact applies to, and whether its tag was reused to reach it.

        Activity under a tag whose deal is closed is a tag reuse (O14): it goes to the single live
        deal with the same ticker and side, and later messages under the old tag follow. A tag
        whose own deal is live again (a new life under it, or a pending still unfilled) is not a
        reuse: the fact stays with that deal even if an earlier alias points elsewhere. A close on
        a deal the ledger already holds closed is that deal's redundant close (O16): unless an
        earlier reuse made the tag follow another deal, it does not reach for a live sibling. A
        deal the ledger cannot route in this way keeps its own tag.
        """
        tag = self._tag(fact)
        state = self._deals.get(tag)
        if state is None or state.status == "closed":
            alias = self._aliases.get(tag)
            if alias is not None:
                return alias, True
        if state is not None and state.status == "closed" and not _is_close(fact):
            siblings = self._live_siblings(fact, state)
            if len(siblings) == 1:
                self._aliases[tag] = siblings[0].deal_id
                return siblings[0].deal_id, True
        return tag, False

    def _live_siblings(self, fact: Fact, state: DealState) -> list[DealState]:
        ticker = (fact.instrument.ticker or state.instrument.ticker or "").upper()
        side = fact.side or state.side
        if not ticker or side is None:
            return []
        return [
            other
            for other in self._deals.values()
            if other.deal_id != state.deal_id
            and other.status in LIVE
            and other.side == side
            and (other.instrument.ticker or "").upper() == ticker
        ]

    def _deal(self, deal_id: str, fact: Fact, *, pending: bool = False) -> DealState:
        """The deal's state, created pre-existing when the ledger holds none.

        A never-announced deal starts open with one unknown unit and a remainder of one (O14);
        a cancelled pending the ledger never saw starts as announced, since the cancel says it
        was one. The fact's side and instrument settle what the ledger did not know.
        """
        state = self._deals.get(deal_id)
        if state is None:
            state = DealState(deal_id=deal_id, status="announced" if pending else "open")
            self._deals[deal_id] = state
        state.side = fact.side or state.side
        state.instrument = state.instrument.learned(fact.instrument)
        state.last_message = fact.source.message_id
        return state

    @staticmethod
    def _identity_flags(state: DealState, routed: bool) -> list[Flag]:
        flags: list[Flag] = []
        if not state.announced:
            flags.append(NEVER_ANNOUNCED)
        if routed:
            flags.append(TAG_REUSE)
        return flags

    @staticmethod
    def _fill_evidence(state: DealState) -> list[Flag]:
        """The sticky marks of a fill the ledger never saw reported (U-ACTIVATION-INFERRED, U-WITHDRAWN-REFILLED)."""
        flags: list[Flag] = []
        if state.fill_inferred:
            flags.append(ACTIVATION_INFERRED)
        if state.withdrawn_once:
            flags.append(WITHDRAWN_REFILLED)
        return flags

    # -- entries -------------------------------------------------------------------------------------

    def _announce(self, fact: EntryAnnounced, *, market: bool = False) -> Result:
        kind = "market" if market else fact.entry.kind
        deal_id = self._tag(fact)
        state = self._deals.get(deal_id)
        pinned = fact.pinned and not market
        if (
            state is not None
            and pinned
            and state.status in LIVE
            and state.announced_by != fact.source.message_id
            and state.last_message == state.announced_by
        ):
            # a 📌 re-posted while its deal is live and nothing has acted on the tag since its
            # announcement: an immediate re-post, not a second deal and not a re-reading of the same post
            return NoSignalResult(
                deal_id=state.deal_id,
                side=state.side,
                instrument=state.instrument,
                flags=order_flags(self._identity_flags(state, False)),
                wire=_ledger_only(),
                state_after=state.view(),
                source=fact.source,
                reason="duplicate_announcement",
            )
        tag_reused = state is not None and (state.status == "closed" or (pinned and state.status == "withdrawn"))
        if state is None or tag_reused:
            # a new deal, or a 📌 under a tag whose deal closed or was withdrawn: the earlier life
            # is over, and whatever deal the tag was routed to before no longer speaks for it
            state = DealState(
                deal_id=deal_id,
                side=fact.side,
                instrument=fact.instrument,
                announced=True,
                status="open" if kind == "market" else "announced",
                accumulated_size=_size_of(fact.entry),
            )
            self._deals[deal_id] = state
            self._aliases.pop(deal_id, None)
        else:
            state.side = fact.side or state.side
            state.instrument = state.instrument.learned(fact.instrument)
            if state.status == "withdrawn":
                # a pending placed again by its wording, or replaced by a market entry: nothing of it filled
                state.accumulated_size = _size_of(fact.entry)
                state.remaining = ONE
                state.withdrawn_once = False
                state.fill_inferred = False
                state.takes = []
                state.stop = None
                state.pending_fill = None
            elif state.status == "announced" and fact.entry.size is not None:
                state.accumulated_size = fact.entry.size.value
        levels = tuple(LevelView.of(level) for level in fact.entry.levels) or tuple(
            LevelView.of(level) for level in state.open_levels
        )
        state.open_levels = [] if kind == "market" else [Level(price=view.price, source=view.source) for view in levels]
        if fact.take_deferred:
            state.takes = []
        elif fact.takes is not None or fact.takes_count is not None:
            state.takes = _takes(fact.take_levels())
        if fact.stop is not None and state.stop is None:
            # a red level on the announcement's chart is the deal's stop while the ledger holds none — also on a 📌
            # that follows activity, or a pending replaced by a market entry; it never overrides one the text states
            state.stop = _stop(fact.stop)
        if kind == "market":
            state.status = "open"
            state.fill_inferred = False
        elif state.status != "open":
            state.status = "announced"
        if pinned:
            state.announced_by = fact.source.message_id
        state.last_message = fact.source.message_id
        execution: Execution | None = None if kind is None else "market" if kind == "market" else "limit"
        size = fact.entry.size.units if fact.entry.size is not None else format_decimal(state.accumulated_size)
        return self._entry_result(
            fact,
            state,
            execution=execution,
            activation=None,
            levels=share_of_size(size, levels),
            size=size,
            full=True,
            routed=False,
            extra_flags=[TAG_REUSE] if tag_reused else [],
        )

    def _entry_result(
        self,
        fact: Fact,
        state: DealState,
        *,
        execution: Execution | None,
        activation: Activation | None,
        levels: tuple[LevelView, ...],
        size: str,
        full: bool,
        routed: bool,
        extra_flags: Sequence[Flag] = (),
        filled_on: str | None = None,
    ) -> EntryResult:
        takes = tuple(take.view() for take in state.live_takes()) if full else ()
        stop = state.stop.view() if full and state.stop is not None else None
        flags: list[Flag] = [
            *fact.flags,
            *self._identity_flags(state, routed),
            *extra_flags,
        ]
        if (
            any(level.on_chart for level in levels)
            or any(take.on_chart for take in takes)
            or (stop is not None and stop.on_chart)
        ):
            flags.append(LEVEL_ON_CHART)
        if stop is not None and stop.kind == "candle_close" and state.instrument.timeframe is None:
            flags.append(TF_UNRESOLVED)
        notes: list[WireNote] = []
        if execution is None:
            notes.append(EXEC_TYPE_UNSETTLED)
        if len(levels) > 1:
            notes.append(MULTI_LEVEL)
        if not _is_one(size):
            notes.append(SIZE_SOURCE_RELATIVE)
        if NO_STOP in fact.flags:
            notes.append(NO_STOP_NOTE)
        if stop is not None and stop.kind == "candle_close":
            notes.append(CANDLE_CLOSE_STOP)
        return EntryResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=_carried(notes),
            state_after=state.view(),
            source=fact.source,
            execution=execution,
            activation=activation,
            levels=levels,
            size=size,
            takes=takes,
            stop=stop,
            risk_mark=fact.risk_mark if isinstance(fact, EntryAnnounced) else False,
            filled_on=filled_on,
        )

    def _activate(self, fact: EntryActivated, observation: _Observation) -> list[Result]:
        tag = self._tag(fact)
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        if tag in observation.closing and observation.closes(tag, state):
            # the message's own exit closes the deal and carries the fill's evidence: no entry goes out for it
            state.pending_fill = PendingFill(
                price=fact.price,
                manual=fact.manual,
                reported_late=fact.reported_late,
                filled_on=fact.filled_on,
            )
            return []
        if fact.price is not None:
            levels = (LevelView(price=fact.price, source="text"),)
        else:
            levels = tuple(LevelView.of(level) for level in state.open_levels) or (
                LevelView(price=None, source="chart"),
            )
        size = format_decimal(state.accumulated_size)
        extra: list[Flag] = []
        if state.status == "closed":
            # the ledger holds this deal closed; the reported fill goes out annotated and nothing changes
            extra.append(LEDGER_REDUNDANT_CLOSE)
            execution: Execution = "limit"
            activation: Activation = "reported"
        else:
            if state.withdrawn_once:
                extra.append(WITHDRAWN_REFILLED)
            if fact.reported_late:
                extra.append(LATE_REPORT)
            state.status = "open"
            state.fill_inferred = False
            state.withdrawn_once = False
            state.open_levels = []
            execution = "manual" if fact.manual else "limit"
            activation = "manual" if fact.manual else "reported"
        return [
            self._entry_result(
                fact,
                state,
                execution=execution,
                activation=activation,
                levels=levels,
                size=size,
                full=False,
                routed=routed,
                extra_flags=extra,
                filled_on=fact.filled_on,
            )
        ]

    def _change(self, fact: EntryChanged) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        if state.status == "closed":
            flags.append(LEDGER_REDUNDANT_CLOSE)
        else:
            if fact.levels:
                state.open_levels = list(fact.levels)
            if fact.size is not None:
                size = parse_fraction(fact.size)
                if fact.size_basis == "added":
                    state.remaining = (state.remaining * state.accumulated_size + size) / (
                        state.accumulated_size + size
                    )
                    state.accumulated_size += size
                else:
                    state.accumulated_size = size
            if fact.takes is not None:
                state.takes = _takes(fact.takes)
            if fact.stop is not None and state.stop is None:
                # a red level on the deal's chart is its stop while the ledger holds none; it never overrides one
                state.stop = _stop(fact.stop)
        levels = tuple(LevelView.of(level) for level in (fact.levels or state.open_levels)) or (
            LevelView(price=None, source="chart"),
        )
        if any(level.on_chart for level in levels):
            flags.append(LEVEL_ON_CHART)
        size = fact.size if fact.size is not None else format_decimal(state.accumulated_size)
        notes: list[WireNote] = [CANCEL]
        if len(levels) > 1:
            notes.append(MULTI_LEVEL)
        if not _is_one(size):
            notes.append(SIZE_SOURCE_RELATIVE)
        return EntryResendResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=_carried(notes),
            state_after=state.view(),
            source=fact.source,
            execution="limit",
            levels=share_of_size(size, levels),
            size=size,
            size_basis=fact.size_basis,
            takes=tuple(take.view() for take in state.live_takes()) if fact.takes is not None else None,
            zones=fact.zones,
        )

    def _size_added(self, fact: SizeAdded) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        if state.status == "closed":
            flags.append(LEDGER_REDUNDANT_CLOSE)
        else:
            size = fact.size_value
            # the add-on is new, unexited size: the remainder keeps its units over the larger position
            state.remaining = (state.remaining * state.accumulated_size + size) / (state.accumulated_size + size)
            state.accumulated_size += size
            if fact.levels:
                state.open_levels.extend(fact.levels)
            if fact.takes is not None:
                state.takes = _takes(fact.takes)
            if fact.take_deferred:
                state.takes = []
            if fact.stop is not None and state.stop is None:
                # a red level on the add-on's chart is the deal's stop while the ledger holds none; it never overrides one
                state.stop = _stop(fact.stop)
        levels = tuple(LevelView.of(level) for level in fact.levels)
        if any(level.on_chart for level in levels):
            flags.append(LEVEL_ON_CHART)
        notes: list[WireNote] = []
        if len(levels) > 1:
            notes.append(MULTI_LEVEL)
        if not _is_one(fact.size):
            notes.append(SIZE_SOURCE_RELATIVE)
        return AddOnResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=_carried(notes),
            state_after=state.view(),
            source=fact.source,
            levels=share_of_size(fact.size, levels),
            size=fact.size,
            zones=fact.zones,
            takes=tuple(take.view() for take in state.live_takes()),
        )

    def _cancel(self, fact: EntryCancelled, *, bulk: bool, implied: bool) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact, pending=True)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        if implied:
            flags.append(BULK_SCOPE_IMPLIED)
        # one slot per cancelled pending level; the cancel message itself names no price
        cancelled = [None] * max(1, len(state.open_levels))
        state.open_levels = []
        if state.status in {"closed", "withdrawn"}:
            flags.append(LEDGER_REDUNDANT_CLOSE)
        elif state.status == "open":
            # an unfilled add-on level of an open position: nothing to withdraw
            pass
        else:
            # every pending of a deal with no fill is gone: the deal is withdrawn (O22)
            state.status = "withdrawn"
            state.withdrawn_once = True
        return EntryCancelResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=Wire(support="uncarryable", notes=(CANCEL,)),
            state_after=state.view(),
            source=fact.source,
            cancelled_levels=tuple(cancelled),
            bulk=bulk,
        )

    # -- exits ---------------------------------------------------------------------------------------

    def _exit_fact(self, fact: Exit, observation: _Observation, *, residual: bool, bulk: bool) -> list[Result]:
        tag = self._tag(fact)
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        confirmed = tag in observation.confirmed
        observation.exited.add(target)

        flags: list[Flag] = [
            *fact.flags,
            *self._identity_flags(state, routed),
            *self._fill_evidence(state),
        ]
        pending = state.pending_fill
        if pending is not None and pending.reported_late:
            flags.append(LATE_REPORT)
        filled_on = pending.filled_on if pending is not None else None
        before = state.remaining
        results: list[Result] = []

        if state.status == "closed" or before == 0:
            # a close on a deal the ledger holds closed: emitted and annotated, never suppressed (O16)
            flags.append(LEDGER_REDUNDANT_CLOSE)
            view: ShareView | None = _redundant_share(fact, state)
            percent: str | None = None
            finality: Finality = "final"
        else:
            if residual:
                flags.append(CLOSE_WITH_RESIDUAL)
            was_open = state.status == "open"
            if fact.remainder_before is not None and not remainder_agrees(before, parse_fraction(fact.remainder_before)):
                # «закрыл оставшиеся 20%» on a ledger holding another remainder: closed as the remainder, flagged
                flags.append(STATED_REMAINDER_MISMATCH)
            basis, fraction, take_index = _resolve_share(fact, state, before, flags)
            if confirmed and (fraction is None or fraction < before):
                # the message says the deal closed: the exit is the whole remainder, whatever its stated share
                basis, fraction = "remainder", before
                if SHARE_UNKNOWN in flags:
                    flags.remove(SHARE_UNKNOWN)
            if fraction is None:
                percent = None
                after = before
                finality = "final" if fact.final or confirmed else "partial"
            else:
                ratio = fraction / before
                percent = format_decimal(ratio)
                if ratio > 1:
                    flags.append(EXCEEDS_REMAINING)
                after = before - fraction
                finality = "final" if fraction >= before or fact.final or confirmed or after <= 0 else "partial"
            view = (
                ShareView(
                    basis=basis,
                    fraction=format_fraction(fraction),
                    take_index=take_index,
                )
                if fraction is not None
                else None
            )
            # the fill: an exit on a deal the ledger held as a pending or as withdrawn proves one
            if not was_open and state.announced:
                state.fill_inferred = True
                flags.append(ACTIVATION_INFERRED)
            if state.withdrawn_once:
                flags.append(WITHDRAWN_REFILLED)
            state.status = "open"
            state.pending_fill = None
            if routed and not was_open:
                results.append(
                    PositionReportedResult(
                        deal_id=state.deal_id,
                        side=state.side,
                        instrument=state.instrument,
                        flags=order_flags(
                            [
                                *self._identity_flags(state, True),
                                *self._fill_evidence(state),
                            ]
                        ),
                        wire=Wire(support="uncarryable", notes=(LEDGER_ONLY,)),
                        state_after=state.view(),
                        source=fact.source,
                    )
                )
            state.remaining = after if after > 0 else Fraction(0)
            if finality == "final":
                state.remaining = Fraction(0)
                state.status = "closed"
                for take in state.takes:
                    take.filled = True
            if take_index is not None:
                take = state.take_at(take_index)
                if take is not None:
                    take.filled = True
            if fact.trigger != "stop" and not state.take_taken:
                # after the first take the stop moves to breakeven by itself unless withheld (O15)
                state.take_taken = True
                if not state.auto_bu_withheld and (state.stop is None or state.stop.kind != "breakeven"):
                    observation.auto_bu.append((state, state.stop))
                    state.stop = StopState(kind="breakeven", price=None, source=None)
            if fact.stated_remainder is not None and not remainder_agrees(
                state.remaining, parse_fraction(fact.stated_remainder)
            ):
                flags.append(STATED_REMAINDER_MISMATCH)

        # a take named by index is a limit order at its level unless the message says it was taken by hand
        at_level = fact.price is not None or fact.take_index is not None
        execution = fact.execution or ("limit" if at_level else "market")
        trigger = fact.trigger or _TRIGGER_OF[execution]
        notes: list[WireNote] = [SHARE_UNKNOWN_NOTE] if SHARE_UNKNOWN in flags else []
        results.append(
            ExitResult(
                deal_id=state.deal_id,
                side=state.side,
                instrument=state.instrument,
                flags=order_flags(flags),
                wire=_carried(notes),
                state_after=state.view(),
                source=fact.source,
                share=view,
                exit_percent_of_remaining=percent,
                price=fact.price,
                execution=execution,
                trigger=trigger,
                finality=finality,
                bulk=bulk,
                filled_on=filled_on,
            )
        )
        return results

    def _stop_hit(self, fact: StopHit, observation: _Observation) -> list[Result]:
        return self._exit_fact(
            _as_exit(fact, execution="stop", trigger="stop", final=True),
            observation,
            residual=False,
            bulk=False,
        )

    def _close_confirmed(self, fact: CloseConfirmed, observation: _Observation) -> list[Result]:
        target, _ = self._route(fact)
        if target in observation.exited:
            # the message's own exit already closed the remainder
            return []
        return self._exit_fact(
            _as_exit(fact, execution="market", trigger="manual", final=True),
            observation,
            residual=True,
            bulk=False,
        )

    # -- stops and takes -----------------------------------------------------------------------------

    def _stop_moved(self, fact: StopMoved, observation: _Observation) -> Result:
        if fact.action == "withhold_auto_bu":
            return self._withhold(
                AutoBuWithheld(
                    deal_id=fact.deal_id,
                    source=fact.source,
                    side=fact.side,
                    instrument=fact.instrument,
                    flags=fact.flags,
                ),
                observation,
            )
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        if fact.level_source == "chart":
            flags.append(LEVEL_ON_CHART)
        notes: list[WireNote] = []
        if state.status == "closed":
            flags.append(LEDGER_REDUNDANT_CLOSE)
        else:
            # a later stop is a stop change now, never a retro-patch of the entry (O26)
            state.stop = StopState(kind=_STOP_KIND[fact.action], price=fact.price, source=fact.level_source)
            if fact.action == "to_breakeven":
                state.auto_bu_withheld = False
        if fact.action == "set_candle_close":
            notes.append(CANDLE_CLOSE_STOP)
            if state.instrument.timeframe is None:
                flags.append(TF_UNRESOLVED)
        return StopChangeResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=_carried(notes),
            state_after=state.view(),
            source=fact.source,
            stop=StopChangeView(action=fact.action, price=fact.price, source=fact.level_source),
        )

    def _withhold(self, fact: AutoBuWithheld, observation: _Observation) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        if state.status == "closed":
            flags.append(LEDGER_REDUNDANT_CLOSE)
        else:
            # the withheld state persists until a later «Стоп в БУ» (O3); the request names the deal's stop (O19)
            state.auto_bu_withheld = True
            for index, (moved, before) in enumerate(observation.auto_bu):
                if moved is state:
                    # this message's own take moved the stop; the message withholds that move
                    state.stop = before
                    del observation.auto_bu[index]
                    break
            if state.stop is not None and state.stop.source == "chart":
                flags.append(LEVEL_ON_CHART)
        return StopChangeResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=Wire(support="uncarryable", notes=(AUTO_BU_SUPPRESS,)),
            state_after=state.view(),
            source=fact.source,
            stop=StopChangeView(action="withhold_auto_bu", price=None, source=None),
        )

    def _take_split(self, fact: TakeSplit) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [
            *fact.flags,
            *self._identity_flags(state, routed),
            LEVEL_ON_CHART,
        ]
        live = state.live_takes()
        notes: list[WireNote] = [TAKE_CHANGE]
        # the chart prices the parts only when it shows exactly that many greens (O24); else they stay unread
        priced = (
            fact.takes
            if fact.takes is not None and len(fact.takes) == fact.parts
            else tuple(TakeLevel(price=None, source="chart") for _ in range(fact.parts))
        )
        if len(live) > 1:
            # several live takes and no wording that picks one (O13a): nothing is split, the share stays unknown, the candidates are named
            flags.append(SHARE_UNKNOWN)
            notes.append(SHARE_UNKNOWN_NOTE)
            parts = list(live)
        elif live:
            # one existing take becomes parts of that take's size (O13a), in the order the price reaches them
            split = live[0]
            base = split.share if split.share is not None else state.remaining
            parts = [
                TakeState(index=0, price=level.price, share=base / fact.parts, source=level.source, on=split.on) for level in priced
            ]
            state.takes = [take for take in state.takes if take is not split] + parts
            for index, take in enumerate(state.takes, start=1):
                take.index = index
        else:
            # no live take names a size to split: the parts' shares are unknown, never invented
            flags.append(SHARE_UNKNOWN)
            notes.append(SHARE_UNKNOWN_NOTE)
            parts = [TakeState(index=0, price=level.price, share=None, source=level.source) for level in priced]
            state.takes = list(parts)
            for index, take in enumerate(state.takes, start=1):
                take.index = index
        return TakeChangeResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=Wire(support="partial", notes=tuple(notes)),
            state_after=state.view(),
            source=fact.source,
            change="split",
            takes=tuple(take.view() for take in parts),
        )

    def _take_levels_set(self, fact: TakeLevelsSet) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        levels = fact.levels()
        if any(level.source == "chart" for level in levels):
            flags.append(LEVEL_ON_CHART)
        # equal shares of the original position, or of the remainder when set on it (O13)
        base = state.remaining if fact.on == "remainder" else ONE
        shares = [parse_fraction(level.share) if level.share is not None else base / len(levels) for level in levels]
        state.takes = [
            TakeState(
                index=index,
                price=level.price,
                share=share,
                source=level.source,
                on=fact.on,
            )
            for index, (level, share) in enumerate(zip(levels, shares, strict=True), start=1)
        ]
        return TakeChangeResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=Wire(support="partial", notes=(TAKE_CHANGE,)),
            state_after=state.view(),
            source=fact.source,
            change=fact.change or "set",
            takes=tuple(
                TakeView(
                    price=level.price,
                    share_of_original=format_fraction(share),
                    source=level.source,
                    on=fact.on,
                )
                for level, share in zip(levels, shares, strict=True)
            ),
        )

    def _take_level_cancelled(self, fact: TakeLevelCancelled) -> Result:
        target, routed = self._route(fact)
        state = self._deal(target, fact)
        flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
        take = state.take_at(fact.take_index)
        if take is None:
            # the ledger never knew this take: its share stays unknown for the exit that follows
            take = TakeState(index=fact.take_index, price=None, share=None, source=None)
            state.takes.append(take)
            state.takes.sort(key=lambda item: item.index)
        take.cancelled = True
        return TakeChangeResult(
            deal_id=state.deal_id,
            side=state.side,
            instrument=state.instrument,
            flags=order_flags(flags),
            wire=Wire(support="partial", notes=(TAKE_CHANGE,)),
            state_after=state.view(),
            source=fact.source,
            change="cancel",
            takes=(
                TakeView(
                    price=take.price,
                    share_of_original=None,
                    source=None,
                    index=take.index,
                ),
            ),
        )

    # -- bulk facts ----------------------------------------------------------------------------------

    @staticmethod
    def _in_scope(state: DealState, fact: BulkExit | BulkCancel) -> bool:
        if fact.side is not None and state.side != fact.side:
            return False
        if state.deal_id in fact.except_deals:
            return False
        ticker = (state.instrument.ticker or "").upper()
        if ticker and ticker in {name.upper() for name in fact.except_tickers}:
            return False
        return state.instrument.asset_class not in fact.except_asset_classes

    def _bulk_exit(self, fact: BulkExit, observation: _Observation) -> list[Result]:
        if fact.deals is not None:
            targets = list(fact.deals)
        else:
            targets = [
                state.deal_id
                for state in self._deals.values()
                if state.status == "open" and self._in_scope(state, fact)
            ]
        if not targets:
            return [_no_target(fact, "exit")]
        results: list[Result] = []
        for deal_id in targets:
            exit_fact = _as_exit(
                fact,
                deal_id=deal_id,
                execution="market",
                trigger="manual",
                final=True,
                implied=fact.implied,
            )
            results.extend(self._exit_fact(exit_fact, observation, residual=False, bulk=True))
        return results

    def _bulk_cancel(self, fact: BulkCancel) -> list[Result]:
        if fact.deals is not None:
            targets = list(fact.deals)
        else:
            targets = [
                state.deal_id
                for state in self._deals.values()
                if state.status == "announced" and self._in_scope(state, fact)
            ]
        if not targets:
            return [_no_target(fact, "cancel")]
        results: list[Result] = []
        for deal_id in targets:
            flags = (*fact.flags, BULK_SCOPE_IMPLIED) if fact.implied else fact.flags
            cancel_fact = EntryCancelled(
                deal_id=deal_id,
                source=fact.source,
                side=self._side_of(deal_id, fact),
                instrument=self._instrument_of(deal_id),
                flags=flags,
            )
            results.append(self._cancel(cancel_fact, bulk=True, implied=False))
        return results

    # -- corrections and non-signals -----------------------------------------------------------------

    def _correction(self, fact: Correction) -> Result:
        deal_id = self._tag(fact)
        amends: int | None = None
        retargets: int | None = None
        from_deal: str | None = None
        stop: StopChangeView | None = None
        if fact.retargets is not None and fact.from_deal is not None:
            # the earlier message's facts move to the corrected deal; the ledger is replayed with them.
            # On a replay the history already carries the move: the correction is applied, not re-applied.
            if not self._replaying:
                rewritten = self._rewritten(fact, self._history)
                assert rewritten is not None  # a retarget always rewrites
                self._rebuild(rewritten[0])
            retargets, from_deal = fact.retargets, fact.from_deal
        elif fact.amends is not None and fact.stop is not None:
            amended = self._stop_change_in(self._history, fact.amends, deal_id)
            if amended is not None:
                if not self._replaying:
                    # the clarification names the price of that stop change; the ledger is replayed with it
                    rewritten = self._rewritten(fact, self._history)
                    assert rewritten is not None  # the stop change was found above, so it is rewritten
                    self._rebuild(rewritten[0])
                    fixed = rewritten[1]
                    assert fixed is not None
                    stop = StopChangeView(action=fixed.action, price=fixed.price, source=fixed.level_source)
                else:
                    stop = StopChangeView(action=amended.action, price=amended.price, source=amended.level_source)
            else:
                stop = StopChangeView(
                    action=fact.stop.action,
                    price=fact.stop.price,
                    source=fact.stop.source,
                )
                state = self._deal(deal_id, fact)
                if state.status != "closed":
                    state.stop = _stop(fact.stop)
            amends = fact.amends
        state = self._deals.get(deal_id)
        return CorrectionResult(
            deal_id=deal_id,
            side=state.side if state is not None else fact.side,
            instrument=state.instrument if state is not None else fact.instrument,
            flags=order_flags([*fact.flags, *(self._identity_flags(state, False) if state is not None else [])]),
            wire=Wire(support="uncarryable", notes=(CORRECTION,)),
            state_after=state.view() if state is not None else None,
            source=fact.source,
            amends=amends,
            retargets=retargets,
            from_deal=from_deal,
            stop=stop,
        )

    def _rebuild(self, history: list[Fact]) -> None:
        """Replays the corrected history, message by message, so the ledger reflects what the messages now say.

        The corrections already in that history were applied when they arrived: replayed, they
        settle their own result again but never rebuild, so a second correction after a first one
        does not re-enter the correction path.
        """
        self._history = history
        self._deals = {}
        self._aliases = {}
        self._replaying = True
        try:
            for _, message in groupby(history, key=lambda fact: fact.source.message_id):
                self._apply_observation(list(message))
        finally:
            self._replaying = False

    def _stop_change_in(self, history: Sequence[Fact], message_id: int, deal_id: str) -> StopMoved | None:
        """The stop change of ``deal_id`` the message ``message_id`` carries, as the history holds it."""
        return next(
            (old for old in history if isinstance(old, StopMoved) and old.source.message_id == message_id and old.deal_id == deal_id),
            None,
        )

    def _rewritten(self, fact: Correction, history: Sequence[Fact]) -> tuple[list[Fact], StopMoved | None] | None:
        """The history as a correction rewrites it before a replay, with the stop change it fixed when it fixed one.

        A retarget moves the corrected message's facts from the deal it named to the corrected
        deal; a stop clarification fixes the price of the stop change it names. ``None`` when the
        correction rewrites nothing of the history: its target is not there, and it applies as it
        stands.
        """
        deal_id = self._tag(fact)
        if fact.retargets is not None and fact.from_deal is not None:
            moved = [
                replace(old, deal_id=deal_id)
                if old.source.message_id == fact.retargets and old.deal_id == fact.from_deal
                else old
                for old in history
            ]
            return moved, None
        if fact.amends is not None and fact.stop is not None:
            amended = self._stop_change_in(history, fact.amends, deal_id)
            if amended is None:
                return None
            fixed = replace(
                amended,
                price=fact.stop.price,
                level_source=fact.stop.source or amended.level_source,
            )
            return [fixed if old is amended else old for old in history], fixed
        return None

    def _side_of(self, deal_id: str, fact: Fact) -> Side | None:
        state = self._deals.get(deal_id)
        return state.side if state is not None else fact.side

    def _instrument_of(self, deal_id: str) -> Instrument:
        state = self._deals.get(deal_id)
        return state.instrument if state is not None else Instrument()

    def _no_signal(self, fact: NoSignal, observation: _Observation) -> list[Result]:
        if fact.deal_id is not None and fact.stated_remainder is not None:
            observation.stated.append((fact.deal_id, parse_fraction(fact.stated_remainder)))
        if not fact.report:
            return []
        if fact.deal_id is None:
            return [
                NoSignalResult(
                    deal_id=None,
                    side=None,
                    instrument=Instrument(),
                    flags=order_flags(fact.flags),
                    wire=_ledger_only(),
                    state_after=None,
                    source=fact.source,
                    reason=fact.reason,
                )
            ]
        target, routed = self._route(fact)
        state = self._deals.get(target)
        if state is None:
            # the ledger knows no such deal and has nothing to learn from a non-signal
            return [
                NoSignalResult(
                    deal_id=fact.deal_id,
                    side=fact.side,
                    instrument=fact.instrument,
                    flags=order_flags(fact.flags),
                    wire=_ledger_only(),
                    state_after=None,
                    source=fact.source,
                    reason=fact.reason,
                )
            ]
        state.side = fact.side or state.side
        state.instrument = state.instrument.learned(fact.instrument)
        if fact.position:
            if state.status == "open":
                # the ledger already holds it as a position: nothing to learn
                return []
            flags: list[Flag] = [*fact.flags, *self._identity_flags(state, routed)]
            if state.announced:
                state.fill_inferred = True
                flags.append(ACTIVATION_INFERRED)
            if state.withdrawn_once:
                flags.append(WITHDRAWN_REFILLED)
            state.status = "open"
            return [
                PositionReportedResult(
                    deal_id=state.deal_id,
                    side=state.side,
                    instrument=state.instrument,
                    flags=order_flags(flags),
                    wire=_ledger_only(),
                    state_after=state.view(),
                    source=fact.source,
                )
            ]
        return [
            NoSignalResult(
                deal_id=state.deal_id,
                side=state.side,
                instrument=state.instrument,
                flags=order_flags([*fact.flags, *self._identity_flags(state, routed)]),
                wire=_ledger_only(),
                state_after=state.view(),
                source=fact.source,
                reason=fact.reason,
            )
        ]

    def _unprocessed(self, fact: Unprocessed) -> Result:
        state = self._deals.get(fact.deal_id) if fact.deal_id is not None else None
        return UnprocessedResult(
            deal_id=fact.deal_id,
            side=state.side if state is not None else fact.side,
            instrument=state.instrument if state is not None else fact.instrument,
            flags=order_flags(fact.flags),
            wire=_ledger_only(),
            state_after=state.view() if state is not None else None,
            source=fact.source,
            reason=fact.reason,
        )


# -- helpers -------------------------------------------------------------------------------------------


def _carried(notes: Sequence[WireNote]) -> Wire:
    """A result the wire carries: ``supported`` with no gap, ``partial`` with the gaps named."""
    return Wire(support="supported", notes=()) if not notes else Wire(support="partial", notes=tuple(notes))


def _ledger_only() -> Wire:
    return Wire(support="uncarryable", notes=(LEDGER_ONLY,))


def _is_one(text: str) -> bool:
    return parse_fraction(text) == 1


def _size_of(entry: EntrySpec) -> Fraction:
    return entry.size.value if entry.size is not None else ONE


def _takes(levels: tuple[TakeLevel, ...]) -> list[TakeState]:
    """Take levels as ledger takes: equal shares of the position unless a level states its share."""
    count = len(levels)
    return [
        TakeState(
            index=index,
            price=level.price,
            share=parse_fraction(level.share) if level.share is not None else Fraction(1, count),
            source=level.source,
        )
        for index, level in enumerate(levels, start=1)
    ]


def _stop(spec: StopSpec) -> StopState:
    return StopState(kind=_STOP_KIND[spec.action], price=spec.price, source=spec.source)


def _as_exit(
    fact: Fact,
    *,
    execution: Execution,
    trigger: Trigger,
    final: bool,
    deal_id: str | None = None,
    implied: bool = False,
) -> Exit:
    """The exit a stop hit, a close confirmation or a bulk fact stands for, on the fact's own source."""
    flags = (*fact.flags, BULK_SCOPE_IMPLIED) if implied else fact.flags
    return Exit(
        deal_id=deal_id if deal_id is not None else fact.deal_id,
        source=fact.source,
        side=fact.side,
        instrument=fact.instrument,
        flags=flags,
        share=Share(basis="remainder", fraction="1"),
        execution=execution,
        trigger=trigger,
        final=final,
    )


def _no_signal_of(fact: Fact, reason: str) -> NoSignal:
    return NoSignal(
        deal_id=fact.deal_id,
        source=fact.source,
        side=fact.side,
        instrument=fact.instrument,
        flags=fact.flags,
        reason=reason,
    )


def _is_close(fact: Fact) -> bool:
    """Whether the fact is a close: a stop hit, a close confirmation, or an exit stated as final or as the whole remainder.

    A close on an already-closed deal is that deal's redundant close (O16) and never reaches for a
    live sibling of the ticker; it is activity that continues a position (an add-on, a change, a
    partial exit, a stop or take change) under a closed tag that is the tag reuse of O14.
    """
    if isinstance(fact, StopHit | CloseConfirmed):
        return True
    if isinstance(fact, Exit):
        return fact.final or (fact.share is not None and fact.share.basis == "remainder" and fact.share.value == 1)
    return False


def _resolve_share(
    fact: Exit, state: DealState, before: Fraction, flags: list[Flag]
) -> tuple[ShareBasis, Fraction | None, int | None]:
    """The exit's basis, its fraction of the accumulated position and the take it names; ``None`` when the share is unknown."""
    if fact.take_index is not None:
        take = state.take_at(fact.take_index)
        return "original", _take_share(fact, take, flags), fact.take_index
    if fact.share is None and fact.trigger == "take" and fact.execution == "limit":
        # «ударил в тейк» names a take by no index: the one live take is it; with several live, the share stays unknown
        live = state.live_takes()
        if len(live) == 1:
            return "original", _take_share(fact, live[0], flags), live[0].index
        flags.append(SHARE_UNKNOWN)
        return "original", None, None
    share = fact.share
    if share is None:
        flags.append(SHARE_UNKNOWN)
        return "original", None, None
    if share.basis == "original":
        return "original", share.value, None
    portion = share.value
    basis: ShareBasis = "half_of_remainder" if portion == HALF else "remainder"
    return basis, before * portion, None


def _take_share(fact: Exit, take: TakeState | None, flags: list[Flag]) -> Fraction | None:
    """The share a named take closes: the ledger's, else the one the wording states beside the index (O9).

    «единственный тейк» is the deal's only take and closes the whole position; the wording
    stands in for a chart the ledger never read.
    """
    fraction = take.share if take is not None else None
    if fraction is None and fact.share is not None and fact.share.basis == "original":
        fraction = fact.share.value
    if fraction is None:
        flags.append(SHARE_UNKNOWN)
    return fraction


def _redundant_share(fact: Exit, state: DealState) -> ShareView | None:
    """The share a redundant close states, with no percentage to form."""
    if fact.share is not None and fact.share.basis == "original":
        return ShareView(basis="original", fraction=fact.share.fraction)
    if fact.take_index is not None:
        take = state.take_at(fact.take_index)
        if take is None or take.share is None:
            return None
        return ShareView(
            basis="original",
            fraction=format_fraction(take.share),
            take_index=fact.take_index,
        )
    return ShareView(basis="remainder", fraction="1")


def _no_target(fact: BulkExit | BulkCancel, kind: Literal["exit", "cancel"]) -> Result:
    """A bulk fact that found no target in the observed window (U-BULK-NO-TARGETS): nothing to send."""
    flags: list[Flag] = [*fact.flags, BULK_NO_TARGETS]
    if fact.implied:
        flags.append(BULK_SCOPE_IMPLIED)
    if kind == "exit":
        return ExitResult(
            deal_id=None,
            side=fact.side,
            instrument=Instrument(),
            flags=order_flags(flags),
            wire=_ledger_only(),
            state_after=None,
            source=fact.source,
            share=None,
            exit_percent_of_remaining=None,
            price=None,
            execution=None,
            trigger=None,
            finality=None,
            bulk=True,
            targets=(),
        )
    return EntryCancelResult(
        deal_id=None,
        side=fact.side,
        instrument=Instrument(),
        flags=order_flags(flags),
        wire=Wire(support="uncarryable", notes=(CANCEL, LEDGER_ONLY)),
        state_after=None,
        source=fact.source,
        cancelled_levels=(),
        bulk=True,
        targets=(),
    )


def remainder_agrees(ledger: Fraction, stated: Fraction) -> bool:
    """Whether a stated remainder agrees with the ledger's to within one hundredth of the position.

    «осталась половина» of 0.4967 is no mismatch under the contract's tolerance; 0.4899 against
    «половина» is.
    """
    return abs(ledger - stated) <= Fraction(1, 100)
