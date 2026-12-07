"""Interpreted facts: what a channel profile hands to the temporal deal engine.

A fact is one atomic statement about one deal (or about the book, for bulk facts), already read
from the channel's text and charts. Facts carry the source observation's identity and original
time so that a result can always be traced to its message. The engine never sees message text
and treats ``deal_id`` as an opaque string: which words mean what, which chart line is which
level and whether a price is approximate are settled here, by the profile, before the fact is
built.

Quantities keep the contract's forms: prices and sizes are decimal strings, shares ``"2/3"``-style
fraction strings, and every class validates its strings on construction so a malformed fact is
rejected at the boundary rather than inside the ledger.
"""

from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from typing import Literal

from analyst.domain.format import parse_decimal, parse_fraction
from analyst.domain.vocabulary import (
    FACT_KINDS,
    AssetClass,
    BulkScope,
    EntryKind,
    Execution,
    FactKind,
    Flag,
    LevelSource,
    Side,
    SizeBasis,
    StopAction,
    TakeChange,
    Trigger,
    Zone,
    order_flags,
)

__all__ = [
    "AutoBuWithheld",
    "BulkCancel",
    "BulkExit",
    "CloseConfirmed",
    "Correction",
    "DuplicateAnnouncement",
    "EntryActivated",
    "EntryAnnounced",
    "EntryCancelled",
    "EntryChanged",
    "EntryReplacedWithMarket",
    "EntrySpec",
    "Exit",
    "Fact",
    "FactSource",
    "Instrument",
    "Level",
    "NoSignal",
    "Share",
    "SizeAdded",
    "SizeSpec",
    "StopHit",
    "StopMoved",
    "StopSpec",
    "TakeLevel",
    "TakeLevelCancelled",
    "TakeLevelsSet",
    "TakeSplit",
    "Unprocessed",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class FactSource:
    """The observation a fact was read from.

    ``time`` is the message's original time with its original UTC offset and is never converted;
    ``reply_to`` is the id of the message it replies to and ``photo`` the export-relative path of
    its chart, either ``None`` when the message has neither.
    """

    message_id: int
    time: datetime
    reply_to: int | None = None
    photo: str | None = None

    def __post_init__(self) -> None:
        if self.message_id <= 0:
            raise ValueError(f"fact source {self.message_id}: message_id must be positive")
        if self.time.tzinfo is None or self.time.utcoffset() is None:
            raise ValueError(f"fact source {self.message_id}: time must carry a UTC offset")

    def to_dict(self) -> dict[str, object]:
        """The source as a JSON-ready mapping; ``time`` keeps its original offset."""
        return {
            "message_id": self.message_id,
            "time": self.time.isoformat(),
            "reply_to": self.reply_to,
            "photo": self.photo,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class Instrument:
    """What is known of a deal's instrument; every field is ``None`` until a fact settles it."""

    ticker: str | None = None
    quote: str | None = None
    display: str | None = None
    timeframe: str | None = None
    asset_class: AssetClass | None = None

    def learned(self, later: "Instrument") -> "Instrument":
        """This instrument with every field a later fact settles taken from ``later``."""
        return Instrument(
            ticker=later.ticker or self.ticker,
            quote=later.quote or self.quote,
            display=later.display or self.display,
            timeframe=later.timeframe or self.timeframe,
            asset_class=later.asset_class or self.asset_class,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Level:
    """One entry or add-on level: its price, or ``None`` with the source that left it unread."""

    price: str | None
    source: LevelSource

    def __post_init__(self) -> None:
        if self.price is not None:
            parse_decimal(self.price)

    def to_dict(self) -> dict[str, object]:
        return {"price": self.price, "source": self.source}


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeLevel:
    """One take level; ``share`` is its share of the original position when the message states one."""

    price: str | None
    source: LevelSource
    share: str | None = None

    def __post_init__(self) -> None:
        if self.price is not None:
            parse_decimal(self.price)
        if self.share is not None:
            parse_fraction(self.share)


@dataclass(frozen=True, slots=True, kw_only=True)
class StopSpec:
    """A stop as a fact states it: an action, with the price and its source when known."""

    action: StopAction
    price: str | None = None
    source: LevelSource | None = None

    def __post_init__(self) -> None:
        if self.price is not None:
            parse_decimal(self.price)


@dataclass(frozen=True, slots=True, kw_only=True)
class SizeSpec:
    """A size in the channel's standard position units, with how the message gave it."""

    units: str
    basis: SizeBasis | None = None

    def __post_init__(self) -> None:
        parse_decimal(self.units)

    @property
    def value(self) -> Fraction:
        return parse_decimal(self.units)


@dataclass(frozen=True, slots=True, kw_only=True)
class EntrySpec:
    """An entry as announced: its kind, its levels, its size and the chart zones they came from."""

    kind: EntryKind | None = None
    levels: tuple[Level, ...] = ()
    size: SizeSpec | None = None
    zones: Zone | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Share:
    """An exit share: a fraction of the original allocated position or of the current remainder.

    ``fraction`` is ``"2/3"`` of the original position, or ``"1"`` (the whole remainder) or
    ``"1/2"`` (half of it) when the wording names the remainder.
    """

    basis: Literal["original", "remainder"]
    fraction: str

    def __post_init__(self) -> None:
        parse_fraction(self.fraction)

    @property
    def value(self) -> Fraction:
        return parse_fraction(self.fraction)


@dataclass(frozen=True, slots=True, kw_only=True)
class Fact:
    """Base of every fact: its kind, the deal it speaks about, the source it was read from.

    ``deal_id`` is the channel's deal identity as an opaque string, ``None`` for book-wide facts.
    ``flags`` carries the uncertainty the profile settled (an unread chart level, an approximate
    price, a late report); the ledger adds its own flags to the results.
    """

    kind: FactKind
    deal_id: str | None
    source: FactSource
    side: Side | None = None
    instrument: Instrument = Instrument()
    flags: tuple[Flag, ...] = ()

    def __post_init__(self) -> None:
        if self.kind not in FACT_KINDS:
            raise ValueError(f"unknown fact kind {self.kind!r}")
        if self.deal_id is not None and not self.deal_id.strip():
            raise ValueError(f"fact {self.source.message_id}: deal_id must be non-empty when given")
        object.__setattr__(self, "flags", order_flags(self.flags))


def _take_levels(
    takes: tuple[TakeLevel, ...] | None,
    count: int | None,
    source: LevelSource | None,
    where: str,
) -> tuple[TakeLevel, ...]:
    """The take levels a fact names: given in full, or as a count of levels on the chart."""
    if takes is not None:
        return takes
    if count is None:
        raise ValueError(f"{where}: give takes or takes_count")
    if count < 1:
        raise ValueError(f"{where}: takes_count must be at least 1")
    if source is None:
        raise ValueError(f"{where}: a take count needs the levels' source")
    return tuple(TakeLevel(price=None, source=source) for _ in range(count))


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryAnnounced(Fact):
    """A new deal: a market or deferred entry with its size, takes and stop.

    ``pinned`` marks a 📌 post, the channel's deal message. Every announcement reaches the
    engine, which alone decides what it is: a 📌 under a closed or withdrawn tag starts a new
    life, a 📌 re-posted while its deal is live and nothing happened under the tag is a
    duplicate, and any other announcement (a pending placed again by its wording, a listing)
    updates the deal it names.
    """

    kind: FactKind = "entry_announced"
    entry: EntrySpec = EntrySpec()
    takes: tuple[TakeLevel, ...] | None = None
    takes_count: int | None = None
    take_source: LevelSource | None = None
    take_deferred: bool = False
    stop: StopSpec | None = None
    risk_mark: bool = False
    pinned: bool = False

    def take_levels(self) -> tuple[TakeLevel, ...]:
        """The announced take levels; empty when the take is deferred or the announcement has none."""
        if self.takes is None and self.takes_count is None:
            return ()
        return _take_levels(self.takes, self.takes_count, self.take_source, "entry_announced")


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryReplacedWithMarket(EntryAnnounced):
    """A pending removed and replaced by a market entry under new chart parameters."""

    kind: FactKind = "entry_replaced_with_market"


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryChanged(Fact):
    """A pending's parameters changed: the broker's cancel plus place (O17).

    ``zones`` names the coloured chart zones the new levels came from, ``None`` when the message
    names no colour (an add-on's parameters changed without one).
    """

    kind: FactKind = "entry_changed"
    levels: tuple[Level, ...] = ()
    size: str | None = None
    size_basis: SizeBasis | None = None
    takes: tuple[TakeLevel, ...] | None = None
    stop: StopSpec | None = None
    zones: Zone | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.size is not None:
            parse_decimal(self.size)


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryCancelled(Fact):
    """A pending removed: cancel only (O17)."""

    kind: FactKind = "entry_cancelled"


@dataclass(frozen=True, slots=True, kw_only=True)
class EntryActivated(Fact):
    """A pending filled; a manual activation names its price.

    ``reported_late`` marks a fill the message reports after the fact (O26): the result carries the
    message's own time and is never back-dated; ``filled_on`` is the day the message says the fill
    happened, which the result names beside the ``U-LATE-REPORT`` flag.
    """

    kind: FactKind = "entry_activated"
    price: str | None = None
    manual: bool = False
    reported_late: bool = False
    filled_on: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.price is not None:
            parse_decimal(self.price)


@dataclass(frozen=True, slots=True, kw_only=True)
class SizeAdded(Fact):
    """More entry size at the colored add-on zones (O18); it counts toward the deal's size (O14)."""

    kind: FactKind = "size_added"
    size: str
    zones: Zone | None = None
    levels: tuple[Level, ...] = ()
    takes: tuple[TakeLevel, ...] | None = None
    take_deferred: bool = False
    stop: StopSpec | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        parse_decimal(self.size)

    @property
    def size_value(self) -> Fraction:
        return parse_decimal(self.size)


@dataclass(frozen=True, slots=True, kw_only=True)
class Exit(Fact):
    """A partial or final exit.

    ``share`` is the fraction of the original position or of the remainder the wording names;
    ``take_index`` names a take by its 1-based index, whose share the ledger may or may not know
    — ``None`` with ``trigger`` ``take`` when the wording names a take by no index («ударил в
    тейк»), which the ledger resolves to its one live take or leaves unknown. A share stated
    beside an index («единственный тейк» is the whole position) is what the wording says that
    take closes, used when the ledger does not know it. ``execution`` and ``trigger`` are the
    profile's reading (``limit`` at a take price, ``market`` by hand, ``stop`` when the stop
    fired); ``final`` states the message's own finality; ``stated_remainder`` is the remainder
    the message claims is left after the exit, and ``remainder_before`` the remainder its
    wording says the exit closes («оставшиеся 20%»: a fifth of the position) — the ledger
    checks both against its own, before and after the exit.
    """

    kind: FactKind = "exit"
    share: Share | None = None
    take_index: int | None = None
    price: str | None = None
    execution: Execution | None = None
    trigger: Trigger | None = None
    final: bool = False
    stated_remainder: str | None = None
    remainder_before: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.take_index is not None and self.take_index < 1:
            raise ValueError(f"exit {self.source.message_id}: take_index is 1-based")
        if self.price is not None:
            parse_decimal(self.price)
        if self.stated_remainder is not None:
            parse_fraction(self.stated_remainder)
        if self.remainder_before is not None:
            parse_fraction(self.remainder_before)


@dataclass(frozen=True, slots=True, kw_only=True)
class StopHit(Fact):
    """The stop fired (at breakeven when the position is the sentence's subject, O15)."""

    kind: FactKind = "stop_hit"


@dataclass(frozen=True, slots=True, kw_only=True)
class StopMoved(Fact):
    """The stop moved to breakeven, set, or the automatic breakeven withheld (O3, O26)."""

    kind: FactKind = "stop_moved"
    action: StopAction
    price: str | None = None
    level_source: LevelSource | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.price is not None:
            parse_decimal(self.price)


@dataclass(frozen=True, slots=True, kw_only=True)
class AutoBuWithheld(Fact):
    """The message withholds the automatic breakeven after its take (O3); the state persists."""

    kind: FactKind = "auto_bu_withheld"


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeSplit(Fact):
    """One existing take turned into ``parts`` equal parts of that take's size (O13a).

    ``takes`` carries the parts' prices when the split message's chart shows exactly ``parts``
    green labels (O24); ``None`` leaves them to the ledger, which knows none.
    """

    kind: FactKind = "take_split"
    parts: int = 2
    takes: tuple[TakeLevel, ...] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.parts < 2:
            raise ValueError(f"take_split {self.source.message_id}: parts must be at least 2")


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeLevelsSet(Fact):
    """Takes set, split or raised on the position or on the remainder (O13)."""

    kind: FactKind = "take_levels_set"
    takes: tuple[TakeLevel, ...] | None = None
    takes_count: int | None = None
    level_source: LevelSource | None = None
    on: Literal["remainder"] | None = None
    change: TakeChange | None = None

    def levels(self) -> tuple[TakeLevel, ...]:
        return _take_levels(self.takes, self.takes_count, self.level_source, "take_levels_set")


@dataclass(frozen=True, slots=True, kw_only=True)
class TakeLevelCancelled(Fact):
    """A take level cancelled and taken at market instead; its own share exits (O9)."""

    kind: FactKind = "take_level_cancelled"
    take_index: int

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.take_index < 1:
            raise ValueError(f"take_level_cancelled {self.source.message_id}: take_index is 1-based")


@dataclass(frozen=True, slots=True, kw_only=True)
class BulkExit(Fact):
    """Many deals exited at once: by tag, or every open position of the side minus the exceptions.

    Targets resolve from the ledger's latest state (O7); ``implied`` marks a scope the message
    implied («оставляю только …») rather than stated as a close.
    """

    kind: FactKind = "bulk_exit"
    scope: BulkScope | None = None
    deals: tuple[str, ...] | None = None
    except_deals: tuple[str, ...] = ()
    except_tickers: tuple[str, ...] = ()
    except_asset_classes: tuple[AssetClass, ...] = ()
    implied: bool = False

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.scope != "all_open_positions":
            raise ValueError(f"bulk_exit {self.source.message_id}: scope must be all_open_positions")


@dataclass(frozen=True, slots=True, kw_only=True)
class BulkCancel(Fact):
    """Every unfilled pending cancelled (O23); pendings are not positions and nothing is exited."""

    kind: FactKind = "bulk_cancel"
    scope: BulkScope | None = None
    deals: tuple[str, ...] | None = None
    except_deals: tuple[str, ...] = ()
    except_tickers: tuple[str, ...] = ()
    except_asset_classes: tuple[AssetClass, ...] = ()
    implied: bool = False

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.scope != "all_unfilled_pendings":
            raise ValueError(f"bulk_cancel {self.source.message_id}: scope must be all_unfilled_pendings")


@dataclass(frozen=True, slots=True, kw_only=True)
class Correction(Fact):
    """A re-targeting (``retargets`` the message ``from_deal`` spoke about) or an amendment.

    An amendment names the price of the stop change in message ``amends`` (``БУ на 86230
    имеется ввиду``); ``deal_id`` is the corrected deal.
    """

    kind: FactKind = "correction"
    retargets: int | None = None
    from_deal: str | None = None
    amends: int | None = None
    stop: StopSpec | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if (self.retargets is None) != (self.from_deal is None):
            raise ValueError(f"correction {self.source.message_id}: retargets and from_deal go together")
        if self.retargets is None and self.amends is None:
            raise ValueError(f"correction {self.source.message_id}: nothing is corrected")


@dataclass(frozen=True, slots=True, kw_only=True)
class CloseConfirmed(Fact):
    """The message states the deal closed; with a residual left the ledger closes it (O16)."""

    kind: FactKind = "close_confirmed"


@dataclass(frozen=True, slots=True, kw_only=True)
class DuplicateAnnouncement(Fact):
    """The same announcement posted twice: the second is a duplicate, not a second deal."""

    kind: FactKind = "duplicate_announcement"


@dataclass(frozen=True, slots=True, kw_only=True)
class NoSignal(Fact):
    """A message or phrase that is no signal: commentary, status, voice, pinned rules.

    ``report`` says whether the fact stands as a result of its own or only annotates the other
    facts of its message (a deferred take, a restated size). ``position`` marks a status statement
    that proves the deal is a position, which the ledger learns without an order going out.
    ``stated_remainder`` is the remainder a message claims is left after its exits, which the
    ledger checks against its own once the message is applied.
    """

    kind: FactKind = "no_signal"
    reason: str
    report: bool = True
    position: bool = False
    stated_remainder: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.reason.strip():
            raise ValueError(f"no_signal {self.source.message_id}: reason must be non-empty")
        if self.stated_remainder is not None:
            parse_fraction(self.stated_remainder)


@dataclass(frozen=True, slots=True, kw_only=True)
class Unprocessed(Fact):
    """A message outside the standard dictionary, ignored with an unprocessed mark (O4)."""

    kind: FactKind = "unprocessed"
    reason: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.reason.strip():
            raise ValueError(f"unprocessed {self.source.message_id}: reason must be non-empty")
