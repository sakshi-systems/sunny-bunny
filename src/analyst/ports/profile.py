"""The channel profile port: what varies per channel behind the domain's contracts (architecture, "What varies")."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol, Self

from analyst.domain.channel import Deal, Fact, Retraction, SourceObservation
from analyst.domain.signals.vocabulary import DealStatus

_FACT_MESSAGE = re.compile(r"^[a-z]+:(\d+)#")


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
    """What the profile may know of one deal the ledger holds: its life state (LEDGER-1) and the
    messages whose facts fed it (LEDGER-14)."""

    status: DealStatus
    fed_by: tuple[int, ...]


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
        return cls(
            {
                tag: LedgerDeal(
                    status=deal.status,
                    fed_by=tuple(dict.fromkeys(int(match.group(1)) for match in map(_FACT_MESSAGE.match, deal.fact_ids) if match)),
                )
                for tag, deal in deals.items()
            },
            {message_id: tuple(applied) for message_id, applied in facts.items()},
        )


__all__ = ["ChannelProfileProtocol", "InterpretationContext", "LedgerDeal"]
