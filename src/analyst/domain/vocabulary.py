"""The shared vocabulary of the interpreted-fact and result contracts.

Kinds, uncertainty flags and wire-gap notes are Literals here so that facts and results are
typed against one source of truth. The engine orders the flags it emits by ``FLAG_ORDER``, the
order the representative cases write them in: the deal's identity first, then what the fact
carried, then what the ledger concluded, then the level and stop uncertainty.
"""

from collections.abc import Iterable, Mapping
from typing import Literal, get_args

FactKind = Literal[
    "entry_announced",
    "entry_changed",
    "entry_cancelled",
    "entry_activated",
    "entry_replaced_with_market",
    "size_added",
    "exit",
    "stop_hit",
    "stop_moved",
    "auto_bu_withheld",
    "take_split",
    "take_levels_set",
    "take_level_cancelled",
    "bulk_exit",
    "bulk_cancel",
    "correction",
    "close_confirmed",
    "duplicate_announcement",
    "no_signal",
    "unprocessed",
]
"""Every fact kind the contract's fact table names."""

ResultKind = Literal[
    "entry",
    "entry_resend",
    "entry_cancel",
    "add_on",
    "exit",
    "stop_change",
    "take_change",
    "correction",
    "position_reported",
    "no_signal",
    "unprocessed",
]
"""Every result kind the result contract names."""

Side = Literal["long", "short"]

DealStatus = Literal["announced", "open", "closed", "withdrawn"]

LevelSource = Literal["text", "chart", "unresolved"]

AssetClass = Literal["crypto", "commodity", "stock"]

EntryKind = Literal["market", "deferred"]

Execution = Literal["market", "limit", "manual", "stop"]

Trigger = Literal["take", "manual", "stop"]

Finality = Literal["partial", "final"]

ShareBasis = Literal["original", "remainder", "half_of_remainder"]

TakeChange = Literal["split", "set", "raise", "cancel"]

StopAction = Literal["to_breakeven", "set_fixed", "set_candle_close", "withhold_auto_bu"]

StopKind = Literal["candle_close", "fixed", "breakeven"]

Zone = Literal["cyan", "yellow", "purple"]

SizeBasis = Literal["explicit", "default", "added"]

Support = Literal["supported", "partial", "uncarryable"]

BulkScope = Literal["all_open_positions", "all_unfilled_pendings"]

Flag = Literal[
    "U-NEVER-ANNOUNCED",
    "U-TAG-REUSE",
    "U-LATE-REPORT",
    "U-PRICE-APPROXIMATE",
    "U-ACTIVATION-INFERRED",
    "U-WITHDRAWN-REFILLED",
    "U-EXCEEDS-REMAINING",
    "U-LEDGER-REDUNDANT-CLOSE",
    "U-STATED-REMAINING-MISMATCH",
    "U-CLOSE-WITH-RESIDUAL",
    "U-SHARE-UNKNOWN",
    "U-BULK-NO-TARGETS",
    "U-BULK-SCOPE-IMPLIED",
    "U-LEVEL-ON-CHART",
    "U-CHART-UNREAD",
    "U-CHART-AMBIGUOUS",
    "U-CHART-DOUBT",
    "U-TF-UNRESOLVED",
    "U-NO-STOP",
]
"""The uncertainty flags of the contract's vocabulary; a result carries no other."""

WireNote = Literal[
    "W-CANCEL",
    "W-MULTI-LEVEL",
    "W-EXEC-TYPE-UNSETTLED",
    "W-SIZE-SOURCE-RELATIVE",
    "W-NO-STOP",
    "W-CANDLE-CLOSE-STOP",
    "W-AUTO-BU-SUPPRESS",
    "W-TAKE-CHANGE",
    "W-CORRECTION",
    "W-SHARE-UNKNOWN",
    "W-LEDGER-ONLY",
]
"""The wire-gap notes of the contract's readiness table."""

FACT_KINDS: frozenset[str] = frozenset(get_args(FactKind))
RESULT_KINDS: frozenset[str] = frozenset(get_args(ResultKind))
FLAGS: frozenset[str] = frozenset(get_args(Flag))
WIRE_NOTES: frozenset[str] = frozenset(get_args(WireNote))

FLAG_ORDER: Mapping[str, int] = {flag: index for index, flag in enumerate(get_args(Flag))}
NOTE_ORDER: Mapping[str, int] = {note: index for index, note in enumerate(get_args(WireNote))}

NEVER_ANNOUNCED: Flag = "U-NEVER-ANNOUNCED"
TAG_REUSE: Flag = "U-TAG-REUSE"
LATE_REPORT: Flag = "U-LATE-REPORT"
ACTIVATION_INFERRED: Flag = "U-ACTIVATION-INFERRED"
WITHDRAWN_REFILLED: Flag = "U-WITHDRAWN-REFILLED"
EXCEEDS_REMAINING: Flag = "U-EXCEEDS-REMAINING"
LEDGER_REDUNDANT_CLOSE: Flag = "U-LEDGER-REDUNDANT-CLOSE"
STATED_REMAINDER_MISMATCH: Flag = "U-STATED-REMAINING-MISMATCH"
CLOSE_WITH_RESIDUAL: Flag = "U-CLOSE-WITH-RESIDUAL"
SHARE_UNKNOWN: Flag = "U-SHARE-UNKNOWN"
BULK_NO_TARGETS: Flag = "U-BULK-NO-TARGETS"
BULK_SCOPE_IMPLIED: Flag = "U-BULK-SCOPE-IMPLIED"
LEVEL_ON_CHART: Flag = "U-LEVEL-ON-CHART"
CHART_UNREAD: Flag = "U-CHART-UNREAD"
CHART_AMBIGUOUS: Flag = "U-CHART-AMBIGUOUS"
CHART_DOUBT: Flag = "U-CHART-DOUBT"
TF_UNRESOLVED: Flag = "U-TF-UNRESOLVED"
NO_STOP: Flag = "U-NO-STOP"

CANCEL: WireNote = "W-CANCEL"
MULTI_LEVEL: WireNote = "W-MULTI-LEVEL"
EXEC_TYPE_UNSETTLED: WireNote = "W-EXEC-TYPE-UNSETTLED"
SIZE_SOURCE_RELATIVE: WireNote = "W-SIZE-SOURCE-RELATIVE"
NO_STOP_NOTE: WireNote = "W-NO-STOP"
CANDLE_CLOSE_STOP: WireNote = "W-CANDLE-CLOSE-STOP"
AUTO_BU_SUPPRESS: WireNote = "W-AUTO-BU-SUPPRESS"
TAKE_CHANGE: WireNote = "W-TAKE-CHANGE"
CORRECTION: WireNote = "W-CORRECTION"
SHARE_UNKNOWN_NOTE: WireNote = "W-SHARE-UNKNOWN"
LEDGER_ONLY: WireNote = "W-LEDGER-ONLY"


def order_flags(flags: Iterable[Flag]) -> tuple[Flag, ...]:
    """The flags deduplicated in the contract's emission order.

    Raises ``ValueError`` for a name outside the vocabulary, so no result can carry a flag the
    contract does not define.
    """
    seen = set(flags)
    unknown = sorted(seen - FLAGS)
    if unknown:
        raise ValueError(f"flags outside the vocabulary: {', '.join(unknown)}")
    return tuple(sorted(seen, key=FLAG_ORDER.__getitem__))


def order_notes(notes: Iterable[WireNote]) -> tuple[WireNote, ...]:
    """The notes deduplicated in the readiness table's order; unknown names are rejected."""
    seen = set(notes)
    unknown = sorted(seen - WIRE_NOTES)
    if unknown:
        raise ValueError(f"wire notes outside the vocabulary: {', '.join(unknown)}")
    return tuple(sorted(seen, key=NOTE_ORDER.__getitem__))
