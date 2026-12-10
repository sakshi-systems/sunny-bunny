"""The broker-shaped result record (contract §4, RES-1…RES-12).

``SignalResult`` is one record per signal; ``NoSignal`` is the record of a fact that yields no
signal (§6.1). Both carry the source reference of the observation that produced them (RES-10) and
the closed marker vocabulary (RES-8). What the engine decides — deal meaning, the ledger's state,
the exact shares, the stop as the channel gave it, the divergence predictions (RES-9) — is here;
what today's wire can carry — the representative price (RES-3), the support mark and the wire notes
(RES-7, READY-n) — is the output adapter's projection of this record.

``ledger_state`` is the ledger's state of the deal when the result is emitted: a close or a cancel
that ends or withdraws the deal is emitted in the state it found (``open``, ``announced``,
``withdrawn``) and the ledger shows the deal ``closed`` or ``withdrawn`` from that result on; a
result that establishes the state (an entry, a fill) carries the state it establishes. ``unknown``
is the bulk instruction's scoped record, the retraction and the unborn-deal record: each acts on no
one deal the ledger holds.

``importance`` is set only on a record the engine logs as important — the warning log (RES-8): a bulk
instruction whose targets it could not make concrete (RES-12, O33), a record the owner asked a warning
for (O39, O41, O43, O44), and a close the engine cannot size (O46); every other record carries none.

Shares are ``Fraction`` and prices ``Decimal``; strict validation refuses a float.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from analyst.domain.signals.vocabulary import (
    DivergenceMarker,
    ExecutionType,
    Flag,
    Importance,
    LedgerState,
    Marker,
    NoSignalKind,
    RecordAction,
    ShareBasis,
    Side,
    TakePlanChangeKind,
)

from .values import Level, Scope, SourceReference, Stop, Uncertainty


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True)


class Divergence(_Record):
    """A divergence marker and its prediction (RES-9): where the broker's law will differ."""

    marker: DivergenceMarker
    prediction: str


class ShareFields(_Record):
    """The share fields (RES-5): the basis, the source share of the original allocated position and
    the same close as a share of the free remaining volume (LEDGER-4) — null, never 0 or 1, where
    the ledger holds no position or no free volume."""

    basis: ShareBasis
    of_original: Fraction | None
    of_free_remaining: Fraction | None


class Retraction(_Record):
    """The retraction record (FACT-8, RES-2): the message and deal it withdraws — no deal when the withdrawn
    facts named none or several (a revision of an edited message, O39) — and the replacement results at the
    retraction's own time: signal records, and the no-signal of a replacement that falls under a deal the
    engine never saw born (NOSIG-8): nothing a replacement yields is dropped."""

    withdraws_message_id: int
    withdraws_deal: str | None
    replacement_results: tuple[SignalResult | NoSignal, ...]


class SignalResult(_Record):
    """One record per signal (RES-1). ``event_id`` is the fact's id, numbered ``/n`` when the fact
    yields several results; ``position_size_sp`` is the position the ledger holds after the result
    (RES-11); ``plan_change`` names the kind of a take-plan change; ``reference_price`` is a price
    the text states for a manual close (RES-3)."""

    event_id: str
    action: RecordAction
    source: SourceReference
    deal: str | None
    extends_deal: str | None = None
    side: Side | None = None
    symbol: str | None = None
    quote: str | None = None
    timeframe: str | None = None
    size_sp: Fraction | None = None
    position_size_sp: Fraction | None = None
    flags: tuple[Flag, ...] = ()
    commodity: bool = False
    take_deferred: bool = False
    levels: tuple[Level, ...] = ()
    reference_price: Decimal | None = None
    execution: ExecutionType | None = None
    share: ShareFields | None = None
    closes_deal: bool = False
    stop: Stop | None = None
    scope: Scope | None = None
    plan_change: TakePlanChangeKind | None = None
    markers: tuple[Marker, ...] = ()
    divergences: tuple[Divergence, ...] = ()
    ledger_state: LedgerState
    importance: Importance | None = None
    uncertainties: tuple[Uncertainty, ...] = ()
    notes: tuple[str, ...] = ()
    retraction: Retraction | None = None

    @model_validator(mode="after")
    def the_record_is_consistent(self) -> Self:
        if self.deal is None and self.scope is None and self.retraction is None:
            raise ValueError(f"{self.action} names no deal and no scope (RES-12)")
        if self.deal is None and self.scope is not None and self.ledger_state != "unknown":
            raise ValueError("a scoped record's ledger state is unknown: it acts on no one deal")
        if self.retraction is not None and self.action != "retraction" or self.action == "retraction" and self.retraction is None:
            raise ValueError("the retraction record and only it carries the retraction")
        if self.closes_deal and self.share is None:
            raise ValueError("a result that closes the deal carries its share")
        if self.closes_deal and self.share is not None and self.share.of_free_remaining not in (None, Fraction(1)):
            if "share_above_free_remaining" not in self.markers:
                raise ValueError("a result closes the deal on a partial free share without the anomaly marker")
        if self.action in ("take", "exit", "stop_out") and self.share is None:
            raise ValueError(f"{self.action} carries its share fields")
        return self


class NoSignal(_Record):
    """The record of a fact that yields no signal (§6.1): the kind, the deal it names when it names
    one, and the ledger's state of that deal when the ledger knows it. The ``unborn_deal`` record names
    the tag and says ``unknown``: the ledger holds no deal under it to have a state (NOSIG-8)."""

    event_id: str
    kind: NoSignalKind
    source: SourceReference
    deal: str | None = None
    markers: tuple[Marker, ...] = ()
    ledger_state: LedgerState | None = None
    importance: Importance | None = None
    uncertainties: tuple[Uncertainty, ...] = ()
    notes: tuple[str, ...] = ()


Result = SignalResult | NoSignal
"""What the engine yields: a signal record or a no-signal record (LEDGER-10)."""


SignalResult.model_rebuild()

__all__ = ["Divergence", "NoSignal", "Result", "Retraction", "ShareFields", "SignalResult"]
