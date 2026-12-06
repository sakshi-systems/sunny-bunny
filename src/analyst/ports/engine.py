"""Typed engine port: the temporal deal engine as the application flow and profiles see it."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from analyst.domain.channel.facts import Fact
from analyst.domain.channel.ledger import LedgerSnapshot
from analyst.domain.signals.results import Result


@runtime_checkable
class DealEngineProtocol(Protocol):
    """Relates interpreted facts to the deals it holds and yields broker-shaped results.

    ``apply`` takes the facts of one observation in message order and returns their results in
    order; the engine keeps the deal context between calls. ``snapshot`` reports the ledger as it
    stands: open positions, unfilled pendings, closed deals and the withdrawn tally. The protocol
    is structural, so the concrete engine satisfies it without either module importing the other's
    dependents: composition knows the implementation, the flow knows only this contract.
    """

    def apply(self, facts: Sequence[Fact]) -> list[Result]: ...

    def snapshot(self) -> LedgerSnapshot: ...
