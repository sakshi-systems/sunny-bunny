from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

from analyst.domain.signals import (
    ENTRY_CLASSES,
    ExecutionKind,
    Level,
    Outcome,
    Result,
    Stop,
    Uncertainty,
)

from .deals import Deal, DealLedger
from .facts import (
    BulkReference,
    Fact,
    FactStop,
    MissedMessage,
    ReplyReference,
    TagReference,
)

PENDING_CLASSES = ("pending change", "pending cancel")
TAKE_CLASSES = ("partial take", "take-level change")
STOP_CLASSES = ("stop set", "stop move to breakeven", "breakeven suppression")
EXIT_CLASSES = ("final exit", "stop-out")
REDUNDANT_CLOSE_CLASSES = ("partial take", "final exit", "stop-out")
HOLE_STOP_CLASSES = ("stop-out", "pending change")
HOLE_REASON = "an earlier message of this deal was not processed"
HANDLED_CLASSES = (
    *ENTRY_CLASSES,
    "add-on",
    *PENDING_CLASSES,
    *TAKE_CLASSES,
    *STOP_CLASSES,
    *EXIT_CLASSES,
)


def _split_takes(levels: Sequence[Level]) -> tuple[Level, ...]:
    return tuple(
        level
        if level.share is not None
        else replace(level, share=Fraction(1, len(levels)), share_base="position")
        for level in levels
    )


def _split_entries(levels: Sequence[Level]) -> tuple[Level, ...]:
    raw_entries = [level for level in levels if level.role == "entry"]
    return tuple(
        replace(level, share=Fraction(1, len(raw_entries)), share_base="size")
        for level in raw_entries
    )


def _resolve_stop(
    fact_stop: FactStop | None, timeframe: str | None
) -> tuple[Stop, list[Uncertainty]]:
    if fact_stop is None or fact_stop.kind == "none":
        return Stop("none", None, None), [
            Uncertainty("stop", "the channel gave no stop")
        ]
    if fact_stop.kind == "triggered":
        own: list[Uncertainty] = []
        if timeframe is None:
            own.append(Uncertainty("stop", "no stop timeframe was announced"))
        return Stop("triggered", timeframe, fact_stop.level), own
    return Stop("breakeven", None, fact_stop.level), []


def _merge_uncertainty(
    gaps: Sequence[Uncertainty], own: Sequence[Uncertainty]
) -> tuple[Uncertainty, ...]:
    merged: dict[str, Uncertainty] = {}
    for item in (*gaps, *own):
        merged.setdefault(item.element, item)
    return tuple(merged.values())


class DealEngine:
    def __init__(self) -> None:
        self.ledger = DealLedger()
        self._taken_before: set[int] = set()

    def step(self, facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]:
        self._refresh_taken_before()
        results: list[Result | Outcome] = []
        previous: int | None = None
        for fact in facts:
            if previous is not None and fact.message_id != previous:
                self._close_message()
            previous = fact.message_id
            results.append(self._step_one(fact))
        if previous is not None:
            self._close_message()
        return tuple(results)

    def step_missed(self, missed: MissedMessage) -> Outcome:
        """Mark each deal the missed message reaches as holed and record the message against them."""
        resolved: list[Deal] = []
        for reference in missed.references:
            deal = self._resolve_missed(reference)
            if deal is not None and all(held.serial != deal.serial for held in resolved):
                resolved.append(deal)
        return self._hole(missed.outcome, resolved)

    def step_revised(self, outcome: Outcome) -> Outcome:
        """Mark each deal the revised message concerned as holed and name them on the outcome."""
        return self._hole(outcome, self.ledger.concerned(outcome.message_id))

    def _hole(self, outcome: Outcome, deals: Sequence[Deal]) -> Outcome:
        for deal in deals:
            deal.record_hole()
        self.ledger.record(outcome.message_id, deals)
        return replace(outcome, deals=tuple(deal.tag for deal in deals))

    def _resolve_missed(self, reference: TagReference | ReplyReference) -> Deal | None:
        if isinstance(reference, TagReference):
            deal = self.ledger.get(reference.tag)
            if deal is None or deal.state == "open":
                return deal
            joined = self.ledger.latest_open(reference.ticker, reference.direction)
            return deal if joined is None else joined
        concerned = self.ledger.concerned(reference.message_id)
        return concerned[0] if len(concerned) == 1 else None

    def _refresh_taken_before(self) -> None:
        self._taken_before = {
            deal.serial for deal in self.ledger.deals() if deal.first_take_made
        }

    def _close_message(self) -> None:
        # The move closes each message, so replay at any message boundary yields the same ledger.
        for deal in self.ledger.deals():
            if self._first_take_this_step(deal):
                deal.move_after_first_take()
        self._refresh_taken_before()

    def _first_take_this_step(self, deal: Deal) -> bool:
        return deal.first_take_made and deal.serial not in self._taken_before

    def _step_one(self, fact: Fact) -> Result | Outcome:
        reference = fact.reference
        concerned: tuple[Deal, ...]
        if isinstance(reference, BulkReference):
            routed, concerned = self._route_bulk(fact, reference)
        else:
            if fact.action_class not in HANDLED_CLASSES:
                raise NotImplementedError(
                    f"action class {fact.action_class!r} is not part of the fact contract"
                )
            if isinstance(reference, TagReference):
                routed, concerned = self._route(fact, reference)
                if isinstance(routed, Result) and routed.deal != reference.tag:
                    routed = replace(routed, deal=reference.tag)
            else:
                routed, concerned = self._route_reply(fact, reference)
        self.ledger.record(fact.message_id, concerned)
        return self._mark_hole(fact, routed, concerned)

    def _mark_hole(
        self, fact: Fact, routed: Result | Outcome, concerned: Sequence[Deal]
    ) -> Result | Outcome:
        """Flag the elements the ledger supplied when the deal's chain has a gap."""
        if isinstance(routed, Outcome) or not any(deal.hole for deal in concerned):
            return routed
        marks: list[Uncertainty] = []
        if routed.redundant_close:
            marks.append(Uncertainty("deal", HOLE_REASON))
        if (
            routed.stop is not None
            and fact.stop is None
            and routed.action_class in HOLE_STOP_CLASSES
        ):
            marks.append(Uncertainty("stop", HOLE_REASON))
        if any(level.share_base == "remainder" for level in routed.levels):
            marks.append(Uncertainty("levels", HOLE_REASON))
        if not marks:
            return routed
        return replace(
            routed, uncertainty=_merge_uncertainty(routed.uncertainty, marks)
        )

    def _unresolved(self, fact: Fact) -> Outcome:
        return Outcome(
            kind="not processed",
            reason="unresolved deal",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
        )

    def _route(
        self, fact: Fact, reference: TagReference
    ) -> tuple[Result | Outcome, tuple[Deal, ...]]:
        deal = self.ledger.get(reference.tag)
        if deal is None:
            if fact.action_class in ENTRY_CLASSES:
                return self._open_routed(fact, reference)
            deal = self.ledger.create_unknown(
                reference.tag, reference.ticker, reference.direction, fact.timeframe
            )
            return self._dispatch(fact, deal), (deal,)
        if deal.state == "open":
            if fact.action_class in ENTRY_CLASSES:
                return (
                    Outcome(
                        kind="not processed",
                        reason="repeated announcement",
                        source=fact.source,
                        message_id=fact.message_id,
                        time=fact.time,
                        deals=(deal.tag,),
                    ),
                    (deal,),
                )
            return self._dispatch(fact, deal), (deal,)
        joined = self.ledger.latest_open(reference.ticker, reference.direction)
        if joined is not None:
            return self._dispatch(fact, joined), (joined,)
        if fact.action_class in ENTRY_CLASSES:
            return self._open_routed(fact, reference)
        if fact.action_class in REDUNDANT_CLOSE_CLASSES:
            return replace(self._dispatch(fact, deal), redundant_close=True), (deal,)
        return self._unresolved(fact), ()

    def _open_routed(
        self, fact: Fact, reference: TagReference
    ) -> tuple[Result, tuple[Deal, ...]]:
        result = self._open(fact, reference)
        opened = self.ledger.get(reference.tag)
        assert opened is not None
        return result, (opened,)

    def _route_reply(
        self, fact: Fact, reference: ReplyReference
    ) -> tuple[Result | Outcome, tuple[Deal, ...]]:
        concerned = self.ledger.concerned(reference.message_id)
        if len(concerned) != 1:
            return self._unresolved(fact), ()
        (deal,) = concerned
        if deal.state == "open":
            return self._dispatch(fact, deal), (deal,)
        if fact.action_class in REDUNDANT_CLOSE_CLASSES:
            return replace(self._dispatch(fact, deal), redundant_close=True), (deal,)
        return self._unresolved(fact), ()

    def _select(self, reference: BulkReference) -> tuple[Deal, ...]:
        open_deals = self.ledger.open_deals()
        if reference.selector == "all remaining pendings":
            return tuple(deal for deal in open_deals if deal.pendings)
        side = [
            deal
            for deal in open_deals
            if reference.direction is None or deal.direction == reference.direction
        ]
        if reference.selector == "tickers by exception":
            return tuple(
                deal
                for deal in side
                if deal.ticker not in reference.tickers and not deal.prior_unknown
            )
        chosen: dict[int, Deal] = {}
        for ticker in reference.tickers:
            matching = [deal for deal in side if deal.ticker == ticker]
            if matching:
                latest = matching[-1]
                chosen[latest.serial] = latest
        return tuple(chosen[serial] for serial in sorted(chosen))

    def _route_bulk(
        self, fact: Fact, reference: BulkReference
    ) -> tuple[Result, tuple[Deal, ...]]:
        if fact.action_class == "bulk exit":
            self._reject_levels(fact)
            selected = self._select(reference)
            for deal in selected:
                deal.close()
            return (
                Result(
                    deal=None,
                    deals=tuple(deal.tag for deal in selected),
                    action_class="bulk exit",
                    source=fact.source,
                    message_id=fact.message_id,
                    time=fact.time,
                    levels=(),
                    execution_kind=fact.execution_kind,
                    stop=None,
                    size=None,
                    uncertainty=_merge_uncertainty(fact.gaps, ()),
                    redundant_close=not selected,
                ),
                selected,
            )
        if fact.action_class == "pending cancel":
            self._reject_levels(fact)
            selected = self._select(reference)
            own: list[Uncertainty] = []
            if any(deal.prior_unknown and not deal.pendings for deal in selected):
                own.append(
                    Uncertainty("levels", "a selected deal holds no known pending to cancel")
                )
            for deal in selected:
                removed = deal.cancel_pendings(None)
                if removed:
                    deal.close_if_spent()
            return (
                Result(
                    deal=None,
                    deals=tuple(deal.tag for deal in selected),
                    action_class="pending cancel",
                    source=fact.source,
                    message_id=fact.message_id,
                    time=fact.time,
                    levels=(),
                    execution_kind="limit",
                    stop=None,
                    size=None,
                    uncertainty=_merge_uncertainty(fact.gaps, own),
                    redundant_close=False,
                ),
                selected,
            )
        raise NotImplementedError(
            f"action class {fact.action_class!r} is not handled on a bulk reference"
        )

    def _dispatch(self, fact: Fact, deal: Deal) -> Result:
        if fact.action_class in (*ENTRY_CLASSES, "add-on"):
            return self._add_on(fact, deal)
        if fact.action_class == "pending change":
            return self._change(fact, deal)
        if fact.action_class == "pending cancel":
            return self._cancel(fact, deal)
        if fact.action_class == "partial take":
            return self._take(fact, deal)
        if fact.action_class == "take-level change":
            return self._move_takes(fact, deal)
        if fact.action_class == "stop set":
            return self._set_stop(fact, deal)
        if fact.action_class == "stop move to breakeven":
            return self._move_to_breakeven(fact, deal)
        if fact.action_class == "final exit":
            return self._final_exit(fact, deal)
        if fact.action_class == "stop-out":
            return self._stop_out(fact, deal)
        if fact.action_class == "breakeven suppression":
            return self._suppress_breakeven(fact, deal)
        raise NotImplementedError(
            f"action class {fact.action_class!r} is not part of the fact contract"
        )

    def _open(self, fact: Fact, reference: TagReference) -> Result:
        for level in fact.levels:
            if level.role not in ("entry", "take"):
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on an entry"
                )

        size = fact.size if fact.size is not None else Decimal(1)

        entries = _split_entries(fact.levels)

        takes = _split_takes([level for level in fact.levels if level.role == "take"])

        execution_kind: ExecutionKind | None = (
            "limit" if fact.action_class == "deferred entry" else fact.execution_kind
        )

        stop, own = _resolve_stop(fact.stop, fact.timeframe)

        levels: tuple[Level, ...] = entries + takes
        if fact.action_class == "deferred entry":
            pendings, held_entries = entries, ()
        else:
            pendings, held_entries = (), entries

        self.ledger.open(
            tag=reference.tag,
            ticker=reference.ticker,
            direction=reference.direction,
            timeframe=fact.timeframe,
            position=size,
            stop=stop,
            pendings=pendings,
            entries=held_entries,
            takes=takes,
            entered=fact.action_class != "deferred entry",
        )
        return Result(
            deal=reference.tag,
            deals=(),
            action_class=fact.action_class,
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=levels,
            execution_kind=execution_kind,
            stop=stop,
            size=size,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _add_on(self, fact: Fact, deal: Deal) -> Result:
        for level in fact.levels:
            if level.role != "entry":
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on an add-on"
                )

        entries = _split_entries(fact.levels)
        execution_kind: ExecutionKind | None = (
            "limit" if fact.action_class == "deferred entry" else fact.execution_kind
        )
        size = fact.size if fact.size is not None else Decimal(1)
        deal.add_steps(entries, size, pending=execution_kind == "limit")

        stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
        if stop.kind != "none":
            deal.restate(None, stop)

        return Result(
            deal=deal.tag,
            deals=(),
            action_class=fact.action_class,
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=entries,
            execution_kind=execution_kind,
            stop=stop,
            size=size,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _change(self, fact: Fact, deal: Deal) -> Result:
        for level in fact.levels:
            if level.role not in ("entry", "placed entry", "take"):
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on a pending change"
                )

        own: list[Uncertainty] = []

        had_none = not deal.pendings
        removed = deal.cancel_pendings(None)
        cancelled = [Level("cancelled entry", p.price, None, None) for p in removed]
        if had_none and deal.prior_unknown:
            cancelled = [Level("cancelled entry", None, None, None)]
            own.append(
                Uncertainty("levels", "the cancelled pendings are not known")
            )

        raw_placed = [
            level for level in fact.levels if level.role in ("entry", "placed entry")
        ]
        placed = [
            Level("placed entry", level.price, Fraction(1, len(raw_placed)), "size")
            for level in raw_placed
        ]
        deal.replace_pendings(placed)

        takes = _split_takes([level for level in fact.levels if level.role == "take"])

        stop: Stop | None = None
        if fact.stop is not None:
            stop, own_stop = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
            own.extend(own_stop)

        deal.restate(takes if takes else None, stop)

        if stop is None:
            stop = deal.stop
            if stop is not None and stop.kind == "none":
                own.append(Uncertainty("stop", "the channel gave no stop"))
            elif (
                stop is not None
                and stop.kind == "triggered"
                and stop.timeframe is None
            ):
                own.append(Uncertainty("stop", "no stop timeframe was announced"))

        size = fact.size if fact.size is not None else deal.position
        if size is None:
            own.append(Uncertainty("size", "the channel gave no size and the deal holds none"))

        return Result(
            deal=deal.tag,
            deals=(),
            action_class="pending change",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=(*cancelled, *placed, *takes),
            execution_kind="limit",
            stop=stop,
            size=size,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _cancel(self, fact: Fact, deal: Deal) -> Result:
        for level in fact.levels:
            if level.role not in ("entry", "cancelled entry"):
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on a pending cancel"
                )

        own: list[Uncertainty] = []

        prices: list[Decimal] | None = None
        if fact.levels:
            prices = [level.price for level in fact.levels if level.price is not None]
            if len(prices) != len(fact.levels):
                own.append(Uncertainty("levels", "a named pending has no price"))

        if deal.prior_unknown and not deal.pendings:
            own.append(Uncertainty("levels", "the deal holds no known pending to cancel"))

        removed = deal.cancel_pendings(prices)
        if removed:
            deal.close_if_spent()

        return Result(
            deal=deal.tag,
            deals=(),
            action_class="pending cancel",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=(),
            execution_kind="limit",
            stop=None,
            size=None,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _take(self, fact: Fact, deal: Deal) -> Result:
        for level in fact.levels:
            if level.role != "take":
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on a partial take"
                )

        own: list[Uncertainty] = []

        if fact.execution_kind == "market" and not fact.levels:
            consumed = deal.make_take()
            if consumed is not None:
                levels: tuple[Level, ...] = (
                    Level(
                        "cancelled take",
                        consumed.price,
                        consumed.share,
                        consumed.share_base,
                    ),
                    Level("take", None, consumed.share, consumed.share_base),
                )
            else:
                levels = (Level("take", None, None, None),)
                own.append(
                    Uncertainty("levels", "the deal holds no known take to cancel")
                )
        elif not fact.levels:
            deal.make_take()
            levels = ()
        else:
            paired: list[Level | None] = []
            beyond: list[Level] = []
            for level in fact.levels:
                consumed = deal.make_take()
                if consumed is None:
                    beyond.append(level)
                    paired.append(None)
                elif level.share is not None:
                    paired.append(level)
                else:
                    paired.append(
                        replace(
                            level,
                            share=consumed.share,
                            share_base=consumed.share_base,
                        )
                    )
            split = iter(_split_takes(beyond))
            levels = tuple(
                next(split) if level is None else level for level in paired
            )

        return Result(
            deal=deal.tag,
            deals=(),
            action_class="partial take",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=levels,
            execution_kind=fact.execution_kind,
            stop=None,
            size=fact.size,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _move_takes(self, fact: Fact, deal: Deal) -> Result:
        for level in fact.levels:
            if level.role != "take":
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on a take-level change"
                )

        takes = _split_takes(fact.levels)
        deal.restate(takes, None)

        return Result(
            deal=deal.tag,
            deals=(),
            action_class="take-level change",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=takes,
            execution_kind=None,
            stop=None,
            size=None,
            uncertainty=_merge_uncertainty(fact.gaps, ()),
            redundant_close=False,
        )

    def _stop_result(
        self,
        fact: Fact,
        deal: Deal,
        stop: Stop | None,
        own: Sequence[Uncertainty],
    ) -> Result:
        return Result(
            deal=deal.tag,
            deals=(),
            action_class=fact.action_class,
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=(),
            execution_kind=None,
            stop=stop,
            size=None,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )

    def _reject_levels(self, fact: Fact) -> None:
        for level in fact.levels:
            raise NotImplementedError(
                f"level role {level.role!r} is not handled on a {fact.action_class}"
            )

    def _set_stop(self, fact: Fact, deal: Deal) -> Result:
        self._reject_levels(fact)
        stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
        deal.set_stop(stop)
        return self._stop_result(fact, deal, stop, own)

    def _move_to_breakeven(self, fact: Fact, deal: Deal) -> Result:
        self._reject_levels(fact)
        deal.move_to_breakeven(fact.stop.level if fact.stop is not None else None)
        return self._stop_result(fact, deal, deal.stop, ())

    def _suppress_breakeven(self, fact: Fact, deal: Deal) -> Result:
        self._reject_levels(fact)
        deal.suppress_breakeven()
        if fact.stop is None:
            return self._stop_result(fact, deal, None, ())
        stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
        deal.set_stop(stop)
        return self._stop_result(fact, deal, stop, own)

    def _exit_levels(self, fact: Fact) -> tuple[Level, ...]:
        for level in fact.levels:
            if level.role != "exit":
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on a {fact.action_class}"
                )
        return fact.levels

    def _exit_result(
        self,
        fact: Fact,
        deal: Deal,
        stop: Stop | None,
        own: Sequence[Uncertainty],
    ) -> Result:
        result = Result(
            deal=deal.tag,
            deals=(),
            action_class=fact.action_class,
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
            levels=self._exit_levels(fact),
            execution_kind=fact.execution_kind,
            stop=stop,
            size=fact.size,
            uncertainty=_merge_uncertainty(fact.gaps, own),
            redundant_close=False,
        )
        if deal.state == "open":
            deal.close()
        return result

    def _final_exit(self, fact: Fact, deal: Deal) -> Result:
        return self._exit_result(fact, deal, None, ())

    def _stop_out(self, fact: Fact, deal: Deal) -> Result:
        self._exit_levels(fact)
        if self._first_take_this_step(deal):
            deal.move_after_first_take()
        if fact.stop is not None:
            stated, stated_own = _resolve_stop(
                fact.stop, fact.timeframe or deal.timeframe
            )
            return self._exit_result(fact, deal, stated, stated_own)
        own: list[Uncertainty] = []
        stop = deal.stop
        if stop is None:
            stop = Stop("none", None, None)
            own.append(Uncertainty("stop", "the deal holds no known stop"))
        elif stop.kind == "triggered" and stop.timeframe is None:
            own.append(Uncertainty("stop", "no stop timeframe was announced"))
        return self._exit_result(fact, deal, stop, own)
