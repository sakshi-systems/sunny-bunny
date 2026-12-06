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

from .deals import DealLedger
from .facts import Fact, TagReference

ENTRY_CLASSES = ("entry", "market entry", "deferred entry")


class DealEngine:
    def __init__(self) -> None:
        self.ledger = DealLedger()

    def step(self, facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]:
        return tuple(self._step_one(fact) for fact in facts)

    def _step_one(self, fact: Fact) -> Result | Outcome:
        reference = fact.reference
        if not isinstance(reference, TagReference):
            raise NotImplementedError(
                f"reference {type(reference).__name__} is not handled yet"
            )
        if fact.action_class not in ENTRY_CLASSES:
            raise NotImplementedError(
                f"action class {fact.action_class!r} is not handled yet"
            )
        if self.ledger.get(reference.tag) is not None:
            raise NotImplementedError(
                f"entry under the already held tag {reference.tag!r} is not handled yet"
            )
        return self._open(fact, reference)

    def _open(self, fact: Fact, reference: TagReference) -> Result:
        for level in fact.levels:
            if level.role not in ("entry", "take"):
                raise NotImplementedError(
                    f"level role {level.role!r} is not handled on an entry"
                )

        size = fact.size if fact.size is not None else Decimal(1)

        raw_entries = [level for level in fact.levels if level.role == "entry"]
        entries = tuple(
            replace(level, share=Fraction(1, len(raw_entries)), share_base="size")
            for level in raw_entries
        )

        raw_takes = [level for level in fact.levels if level.role == "take"]
        takes = tuple(
            level
            if level.share is not None
            else replace(level, share=Fraction(1, len(raw_takes)), share_base="position")
            for level in raw_takes
        )

        execution_kind: ExecutionKind | None = (
            "limit" if fact.action_class == "deferred entry" else fact.execution_kind
        )

        own: list[Uncertainty] = []
        if fact.stop is None or fact.stop.kind == "none":
            stop = Stop("none", None, None)
            own.append(Uncertainty("stop", "the channel gave no stop"))
        elif fact.stop.kind == "triggered":
            stop = Stop("triggered", fact.timeframe, fact.stop.level)
            if fact.timeframe is None:
                own.append(Uncertainty("stop", "no stop timeframe was announced"))
        else:
            stop = Stop("breakeven", None, fact.stop.level)

        uncertainty: dict[str, Uncertainty] = {}
        for item in (*fact.gaps, *own):
            uncertainty.setdefault(item.element, item)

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
            uncertainty=tuple(uncertainty.values()),
            redundant_close=False,
        )
