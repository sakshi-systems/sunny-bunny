"""Broker-shaped results: the shared form every engine output takes.

One observation yields zero or more results. Each carries the source it was read from, its kind,
the deal it speaks about, the deal's instrument as far as the ledger knows it, the uncertainty
flags, the wire support mark and the deal's state after the result. A result may be complete as
a product result and ``uncarryable`` on the wire at the same time: the mark never removes
meaning. :meth:`Result.to_dict` is the JSON shape the representative cases are written in, so the
output adapter has only to print it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from analyst.domain.format import format_fraction, parse_decimal
from analyst.domain.vocabulary import (
    RESULT_KINDS,
    DealStatus,
    Execution,
    Finality,
    Flag,
    LevelSource,
    ResultKind,
    ShareBasis,
    Side,
    SizeBasis,
    StopAction,
    StopKind,
    Support,
    TakeChange,
    Trigger,
    WireNote,
    Zone,
    order_flags,
    order_notes,
)

if TYPE_CHECKING:
    # annotations only: the channel package imports this module back for its views, so importing
    # it here at run time would make the two packages depend on the order they are first loaded in
    from analyst.domain.channel.facts import FactSource, Instrument, Level

__all__ = [
    "AddOnResult",
    "CorrectionResult",
    "DealStateView",
    "EntryCancelResult",
    "EntryResendResult",
    "EntryResult",
    "ExitResult",
    "LevelView",
    "NoSignalResult",
    "PositionReportedResult",
    "Result",
    "ShareView",
    "StopChangeResult",
    "StopChangeView",
    "StopKindView",
    "TakeChangeResult",
    "TakeView",
    "UnprocessedResult",
    "Wire",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class LevelView:
    """An entry level in a result; ``share_of_size`` is its part of the size when there are several."""

    price: str | None
    source: LevelSource
    share_of_size: str | None = None

    @classmethod
    def of(cls, level: Level) -> "LevelView":
        return cls(price=level.price, source=level.source)

    @property
    def on_chart(self) -> bool:
        return self.source == "chart"

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {"price": self.price, "source": self.source}
        if self.share_of_size is not None:
            data["share_of_size"] = self.share_of_size
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeView:
    """A take level in a result.

    A live take carries its price, its share of the original position (``None`` when the ledger
    cannot settle it) and the level's source; a cancelled one carries only the index and the price
    it had, which is all the cancel says.
    """

    price: str | None
    share_of_original: str | None
    source: LevelSource | None = None
    on: Literal["remainder"] | None = None
    index: int | None = None

    @property
    def on_chart(self) -> bool:
        return self.source == "chart"

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {}
        if self.index is not None:
            data["index"] = self.index
        data["price"] = self.price
        if self.source is not None or self.share_of_original is not None:
            # a live take names its share of the position, null when the ledger cannot settle it
            data["share_of_original"] = self.share_of_original
        if self.source is not None:
            data["source"] = self.source
        if self.on is not None:
            data["on"] = self.on
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class ShareView:
    """An exit's share: its basis, its fraction of the accumulated position, and the take it names."""

    basis: ShareBasis
    fraction: str
    take_index: int | None = None

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {"basis": self.basis, "fraction": self.fraction}
        if self.take_index is not None:
            data["take_index"] = self.take_index
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class StopKindView:
    """A deal's stop as an entry result carries it: how it acts, its price, where the price is from."""

    kind: StopKind
    price: str | None
    source: LevelSource | None

    @property
    def on_chart(self) -> bool:
        return self.source == "chart"

    def to_dict(self) -> dict[str, object]:
        return {"kind": self.kind, "price": self.price, "source": self.source}


@dataclass(frozen=True, slots=True, kw_only=True)
class StopChangeView:
    """A stop change: the action, with the price and its source when the message states one."""

    action: StopAction
    price: str | None
    source: LevelSource | None = None

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {"action": self.action, "price": self.price}
        if self.price is not None:
            data["source"] = self.source
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class Wire:
    """The current wire's support mark and the gap notes that explain it.

    ``supported`` has no notes; ``partial`` and ``uncarryable`` name their gaps.
    """

    support: Support
    notes: tuple[WireNote, ...] = ()

    def __post_init__(self) -> None:
        notes = order_notes(self.notes)
        if self.support == "supported" and notes:
            raise ValueError("a supported result carries no wire notes")
        if self.support != "supported" and not notes:
            raise ValueError(f"a {self.support} result names its wire gap")
        object.__setattr__(self, "notes", notes)

    def to_dict(self) -> dict[str, object]:
        return {"support": self.support, "notes": list(self.notes)}


@dataclass(frozen=True, slots=True, kw_only=True)
class DealStateView:
    """The deal's state after a result: status, remainder, size, pending levels, takes and stop."""

    status: DealStatus
    remaining: str
    accumulated_size: str
    open_levels: tuple[LevelView, ...] = ()
    takes: tuple[TakeView, ...] = ()
    stop: StopKindView | None = None

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "status": self.status,
            "remaining": self.remaining,
            "accumulated_size": self.accumulated_size,
            "open_levels": [level.to_dict() for level in self.open_levels],
            "takes": [take.to_dict() for take in self.takes],
        }
        if self.stop is not None:
            data["stop"] = self.stop.to_dict()
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class Result:
    """The shared result form; each kind adds its own fields and serialises them in ``_specific``."""

    kind: ResultKind
    deal_id: str | None
    side: Side | None
    instrument: Instrument
    flags: tuple[Flag, ...]
    wire: Wire
    state_after: DealStateView | None
    source: FactSource

    def __post_init__(self) -> None:
        if self.kind not in RESULT_KINDS:
            raise ValueError(f"unknown result kind {self.kind!r}")
        object.__setattr__(self, "flags", order_flags(self.flags))

    def _specific(self) -> dict[str, object]:
        return {}

    def to_dict(self) -> dict[str, object]:
        """The result as a JSON-ready mapping in the representative cases' shape."""
        data: dict[str, object] = {
            "source": self.source.to_dict(),
            "kind": self.kind,
            "deal": self.deal_id,
            "side": self.side,
        }
        if self.instrument.ticker is not None:
            data["ticker"] = self.instrument.ticker
        if self.instrument.timeframe is not None:
            data["timeframe"] = self.instrument.timeframe
        if self.instrument.asset_class is not None:
            data["asset_class"] = self.instrument.asset_class
        data.update(self._specific())
        data["flags"] = list(self.flags)
        data["wire"] = self.wire.to_dict()
        if self.state_after is not None:
            data["after"] = self.state_after.to_dict()
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryResult(Result):
    """A market or deferred entry, a re-placed pending, or an activation.

    ``filled_on`` is the day a late-reported fill happened, when the message names it (O26).
    """

    kind: ResultKind = "entry"
    execution: Execution | None = None
    activation: Literal["manual", "reported"] | None = None
    levels: tuple[LevelView, ...] = ()
    size: str | None = None
    takes: tuple[TakeView, ...] = ()
    stop: StopKindView | None = None
    risk_mark: bool = False
    filled_on: str | None = None

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {
            "execution": self.execution,
            "levels": [level.to_dict() for level in self.levels],
            "size": self.size,
            "takes": [take.to_dict() for take in self.takes],
            "risk_mark": self.risk_mark,
        }
        if self.activation is not None:
            data["activation"] = self.activation
        if self.stop is not None:
            data["stop"] = self.stop.to_dict()
        if self.filled_on is not None:
            data["filled_on"] = self.filled_on
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryResendResult(Result):
    """A deferred level changed: cancel plus place, limit (O17). ``zones`` names the coloured chart zones the levels came from."""

    kind: ResultKind = "entry_resend"
    execution: Execution = "limit"
    levels: tuple[LevelView, ...] = ()
    size: str | None = None
    size_basis: SizeBasis | None = None
    takes: tuple[TakeView, ...] | None = None
    zones: Zone | None = None

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {
            "execution": self.execution,
            "levels": [level.to_dict() for level in self.levels],
            "size": self.size,
        }
        if self.size_basis is not None:
            data["size_basis"] = self.size_basis
        if self.takes is not None:
            data["takes"] = [take.to_dict() for take in self.takes]
        if self.zones is not None:
            data["zones"] = self.zones
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryCancelResult(Result):
    """A pending removed: cancel only (O17). A bulk cancel with no target names none."""

    kind: ResultKind = "entry_cancel"
    cancelled_levels: tuple[str | None, ...] = ()
    bulk: bool = False
    targets: tuple[str, ...] | None = None

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {"cancelled_levels": list(self.cancelled_levels)}
        if self.bulk:
            data["bulk"] = True
        if self.targets is not None:
            data["targets"] = list(self.targets)
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class AddOnResult(Result):
    """More size at the colored add-on zones (O18)."""

    kind: ResultKind = "add_on"
    levels: tuple[LevelView, ...] = ()
    size: str | None = None
    zones: Zone | None = None
    takes: tuple[TakeView, ...] = ()

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {
            "levels": [level.to_dict() for level in self.levels],
            "size": self.size,
            "takes": [take.to_dict() for take in self.takes],
        }
        if self.zones is not None:
            data["zones"] = self.zones
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class ExitResult(Result):
    """Any partial or final exit, including a stop hit; a bulk exit with no target names none.

    ``filled_on`` is the day a late-reported fill happened when the message reports that fill and
    closes the deal in one breath (O26).
    """

    kind: ResultKind = "exit"
    share: ShareView | None = None
    exit_percent_of_remaining: str | None = None
    price: str | None = None
    execution: Execution | None = None
    trigger: Trigger | None = None
    finality: Finality | None = None
    bulk: bool = False
    targets: tuple[str, ...] | None = None
    filled_on: str | None = None

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {
            "share": self.share.to_dict() if self.share is not None else None,
            "exit_percent_of_remaining": self.exit_percent_of_remaining,
            "price": self.price,
            "execution": self.execution,
            "trigger": self.trigger,
            "finality": self.finality,
        }
        if self.bulk:
            data["bulk"] = True
        if self.targets is not None:
            data["targets"] = list(self.targets)
        if self.filled_on is not None:
            data["filled_on"] = self.filled_on
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class StopChangeResult(Result):
    """The stop moved to breakeven (with its price if stated), set, or the automatic move withheld."""

    kind: ResultKind = "stop_change"
    stop: StopChangeView

    def _specific(self) -> dict[str, object]:
        return {"stop": self.stop.to_dict()}


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeChangeResult(Result):
    """The take structure split, set, raised or cancelled."""

    kind: ResultKind = "take_change"
    change: TakeChange
    takes: tuple[TakeView, ...] = ()

    def _specific(self) -> dict[str, object]:
        return {"change": self.change, "takes": [take.to_dict() for take in self.takes]}


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrectionResult(Result):
    """A re-targeting (``retargets``, ``from_deal``) or an amendment (``amends``) of an earlier message."""

    kind: ResultKind = "correction"
    amends: int | None = None
    retargets: int | None = None
    from_deal: str | None = None
    stop: StopChangeView | None = None

    def _specific(self) -> dict[str, object]:
        data: dict[str, object] = {}
        if self.amends is not None:
            data["amends"] = self.amends
        if self.retargets is not None:
            data["retargets"] = self.retargets
        if self.from_deal is not None:
            data["from_deal"] = self.from_deal
        if self.stop is not None:
            data["stop"] = self.stop.to_dict()
        return data


@dataclass(frozen=True, slots=True, kw_only=True)
class PositionReportedResult(Result):
    """A status statement proves a deal is a position; the ledger learns it and no order goes out."""

    kind: ResultKind = "position_reported"


@dataclass(frozen=True, slots=True, kw_only=True)
class NoSignalResult(Result):
    """Commentary, status, voice, pinned rules: nothing to act on."""

    kind: ResultKind = "no_signal"
    reason: str

    def _specific(self) -> dict[str, object]:
        return {"reason": self.reason}


@dataclass(frozen=True, slots=True, kw_only=True)
class UnprocessedResult(Result):
    """A message outside the standard dictionary, marked unprocessed."""

    kind: ResultKind = "unprocessed"
    reason: str

    def _specific(self) -> dict[str, object]:
        return {"reason": self.reason}


def share_of_size(size: str | None, levels: tuple[LevelView, ...]) -> tuple[LevelView, ...]:
    """The levels with an equal split of ``size`` marked on each, when there are several.

    «по голубым линиям» splits the stated size equally between the chart's lines of that color
    (O18); one level carries the whole size and needs no split.
    """
    if size is None or len(levels) < 2:
        return levels
    each = parse_decimal(size) / len(levels)
    return tuple(
        LevelView(price=level.price, source=level.source, share_of_size=format_fraction(each)) for level in levels
    )
