from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

from analyst.domain.signals import (
    ExecutionKind,
    Level,
    Outcome,
    Result,
    Stop,
    Uncertainty,
)

from .deals import Deal, DealLedger
from .facts import Fact, FactStop, TagReference

ENTRY_CLASSES = ("entry", "market entry", "deferred entry")
PENDING_CLASSES = ("pending change", "pending cancel")
TAKE_CLASSES = ("partial take", "take-level change")
STOP_CLASSES = ("stop set", "stop move to breakeven", "breakeven suppression")
EXIT_CLASSES = ("final exit", "stop-out")
REDUNDANT_CLOSE_CLASSES = ("partial take", "final exit", "stop-out")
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
        self._taken_before = {
            deal.serial for deal in self.ledger.deals() if deal.first_take_made
        }
        results = tuple(self._step_one(fact) for fact in facts)
        for deal in self.ledger.deals():
            if self._first_take_this_step(deal):
                deal.move_after_first_take()
        return results

    def _first_take_this_step(self, deal: Deal) -> bool:
        return deal.first_take_made and deal.serial not in self._taken_before

    def _step_one(self, fact: Fact) -> Result | Outcome:
        reference = fact.reference
        if not isinstance(reference, TagReference):
            raise NotImplementedError(
                f"reference {type(reference).__name__} is not handled yet"
            )
        if fact.action_class not in HANDLED_CLASSES:
            raise NotImplementedError(
                f"action class {fact.action_class!r} is not handled yet"
            )
        routed = self._route(fact, reference)
        if isinstance(routed, Result) and routed.deal != reference.tag:
            return replace(routed, deal=reference.tag)
        return routed

    def _route(self, fact: Fact, reference: TagReference) -> Result | Outcome:
        deal = self.ledger.get(reference.tag)
        if deal is None:
            if fact.action_class in ENTRY_CLASSES:
                return self._open(fact, reference)
            deal = self.ledger.create_unknown(
                reference.tag, reference.ticker, reference.direction, fact.timeframe
            )
            return self._dispatch(fact, deal)
        if deal.state == "open":
            return self._dispatch(fact, deal)
        joined = self.ledger.latest_open(reference.ticker, reference.direction)
        if joined is not None:
            return self._dispatch(fact, joined)
        if fact.action_class in ENTRY_CLASSES:
            return self._open(fact, reference)
        if fact.action_class in REDUNDANT_CLOSE_CLASSES:
            return replace(self._dispatch(fact, deal), redundant_close=True)
        return Outcome(
            kind="not processed",
            reason="unresolved deal",
            source=fact.source,
            message_id=fact.message_id,
            time=fact.time,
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
            f"action class {fact.action_class!r} is not handled yet"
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
        else:
            levels = _split_takes(fact.levels)
            deal.make_take()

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
        own: list[Uncertainty] = []
        stop = deal.stop
        if stop is None:
            stop = Stop("none", None, None)
            own.append(Uncertainty("stop", "the deal holds no known stop"))
        elif stop.kind == "triggered" and stop.timeframe is None:
            own.append(Uncertainty("stop", "no stop timeframe was announced"))
        return self._exit_result(fact, deal, stop, own)
