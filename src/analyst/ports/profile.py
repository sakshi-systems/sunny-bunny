"""The channel profile port: what varies per channel behind the domain's contracts (architecture, "What varies")."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol, Self

from analyst.domain.channel import Deal, Fact, Level, Retraction, SourceObservation
from analyst.domain.signals.vocabulary import DealStatus

_FACT_MESSAGE = re.compile(r"^[a-z]+:(\d+)#")


def _takes_in_force(tag: str, deals: Mapping[str, Deal]) -> tuple[tuple[Level, ...], tuple[Level, ...]]:
    """The deal's priced take levels as the ledger knows them — the lead's for a deal that extends a
    position — in the plan's order: first the plan's active takes, then those a close filled (a
    partial close fills the plan's take in the ledger while the channel keeps the line drawn, 9067);
    a cancelled take is no longer the plan's, and an unread chart is no level."""
    hop = deals[tag]
    seen = {tag}
    while hop.extends_deal is not None and hop.extends_deal in deals and hop.extends_deal not in seen:
        seen.add(hop.extends_deal)
        hop = deals[hop.extends_deal]
    active = tuple(take.level for take in hop.takes if take.state == "active" and take.level.price is not None)
    filled = tuple(take.level for take in hop.takes if take.state == "filled" and take.level.price is not None)
    return active, filled


class ChannelProfileProtocol(Protocol):
    """A channel profile: reads one source observation with the channel's own grammar and yields the
    interpreted facts of that observation and nothing else (FACT-1, FACT-18).

    The profile owns the channel's tags, language and abbreviations; the engine owns deal meaning.
    It never throws on arbitrary text — what it cannot read is an ``UNHANDLED`` fact with the text
    kept in the note — and it yields at least one fact for every observation. A delete observation
    is a tombstone: the profile emits ``MESSAGE_DELETED`` for it verbatim and interprets nothing
    (OBS-3); the engine applies the delete semantics (O29).

    ``context`` is what only the ledger can tell about deal identity when the text alone leaves it
    open — whether the tag's own deal is closed and which deals an earlier message fed (O14: 8804
    extends the open position of the message it replies to). It is transient: built from the
    ledger's state before each observation, never stored by the profile, never looked ahead.
    """

    def interpret(self, observation: SourceObservation, context: InterpretationContext) -> tuple[Fact, ...]: ...


@dataclass(frozen=True)
class LedgerDeal:
    """What the profile may know of one deal the ledger holds: its life state (LEDGER-1), the
    messages whose facts fed it (LEDGER-14) and the priced take levels of its plan as the ledger
    knows them — what a take in the standard form is limit at (RES-4) and what tells green lines on a
    message's chart apart (9067). ``takes`` are the plan's active takes; ``taken`` those a close
    filled — the channel keeps such a line drawn, so it still names a level of the plan."""

    status: DealStatus
    fed_by: tuple[int, ...]
    takes: tuple[Level, ...] = ()
    taken: tuple[Level, ...] = ()


@dataclass(frozen=True)
class InterpretationContext:
    """The ledger's answer to «which deal?»: every deal the ledger holds, by tag, in the order it
    first saw them, and the facts it applied per message — what only the ledger can tell when the
    text alone leaves it open. Empty when nothing is known — a window read without context, a fresh
    stream."""

    deals: Mapping[str, LedgerDeal] = field(default_factory=dict[str, LedgerDeal])
    facts: Mapping[int, tuple[Fact, ...]] = field(default_factory=dict[int, tuple[Fact, ...]])
    """The deal facts the engine applied for each message id: what a correction re-issues under the
    right tag (FACT-8: 8920 withdraws 8915's facts and carries them under ``vet_l_5``)."""

    def status(self, tag: str) -> DealStatus | None:
        """The life state of the tag's deal, or ``None`` when the ledger holds no such deal."""
        deal = self.deals.get(tag)
        return None if deal is None else deal.status

    def fed_by(self, message_id: int) -> tuple[str, ...]:
        """The deals whose facts came from the message, in the ledger's order."""
        return tuple(tag for tag, deal in self.deals.items() if message_id in deal.fed_by)

    def facts_of(self, message_id: int) -> tuple[Fact, ...]:
        """The facts the engine applied for the message, in application order; empty when the ledger
        saw none — the message lies before what the engine observed (O32)."""
        return self.facts.get(message_id, ())

    def takes(self, tag: str | None) -> tuple[Level, ...]:
        """The priced take levels of the tag's plan in force, in the plan's order; empty when the
        ledger holds no such deal or none of its takes was ever priced."""
        deal = self._held(tag)
        return () if deal is None else deal.takes

    def taken(self, tag: str | None) -> tuple[Level, ...]:
        """The priced take levels of the plan a close filled — still the plan's lines on the chart."""
        deal = self._held(tag)
        return () if deal is None else deal.taken

    def _held(self, tag: str | None) -> LedgerDeal | None:
        return None if tag is None else self.deals.get(tag)

    @classmethod
    def empty(cls) -> Self:
        return cls()

    @classmethod
    def from_ledger(cls, deals: Mapping[str, Deal], journal: Sequence[Fact] = ()) -> Self:
        """Build the context from the engine's public ledger snapshot and journal: each deal's state,
        the message ids behind its applied facts (``export:8742#0`` → 8742), and the facts per message."""
        facts: dict[int, list[Fact]] = {}
        for fact in journal:
            if not isinstance(fact, Retraction):
                facts.setdefault(fact.source.message_id, []).append(fact)
        ledger_deals: dict[str, LedgerDeal] = {}
        for tag, deal in deals.items():
            active, filled = _takes_in_force(tag, deals)
            ledger_deals[tag] = LedgerDeal(
                status=deal.status,
                fed_by=tuple(dict.fromkeys(int(match.group(1)) for match in map(_FACT_MESSAGE.match, deal.fact_ids) if match)),
                takes=active,
                taken=filled,
            )
        return cls(
            ledger_deals,
            {message_id: tuple(applied) for message_id, applied in facts.items()},
        )


__all__ = ["ChannelProfileProtocol", "InterpretationContext", "LedgerDeal"]
