"""The closed vocabularies of the result contract (contract §4, §5, §6).

Every name the engine may emit is one of these literals: the action classes (RES-2), the execution
types (RES-4), the support marks and wire notes (RES-7, READY-n), the divergence markers with their
predictions (RES-9), the ledger states, the importance a record is logged with (RES-8, LEDGER-12),
the provenance and uncertainty markers (§6.3) and the uncertainty kinds (§6.2). The vocabulary is
closed: a name outside it is drift, and the tests keep this module, the contract's table and the
corpus schema one list.
"""

from typing import Literal, get_args

Side = Literal["long", "short"]
Flag = Literal["hedge", "risk"]

SignalAction = Literal[
    "entry_market",
    "entry_deferred",
    "entry_change",
    "entry_cancel",
    "entry_filled",
    "add",
    "take",
    "take_plan_change",
    "stop_set",
    "stop_suppress",
    "exit",
    "stop_out",
]
NoSignalKind = Literal[
    "commentary",
    "unhandled",
    "voice_not_signal",
    "duplicate_announcement",
    "message_deleted",
    "unborn_deal",
]
"""``unborn_deal``: an action under a tag whose announce the engine never observed (NOSIG-8, LEDGER-8, O32)."""
RecordAction = SignalAction | Literal["retraction"]
ResultAction = SignalAction | NoSignalKind | Literal["retraction"]

ExecutionType = Literal["market", "limit", "unsettled"]
SupportMark = Literal["supported", "informational", "unsupported"]
LedgerState = Literal["open", "announced", "withdrawn", "closed", "unknown"]
Importance = Literal["important"]
"""The importance a record is logged with when the engine could not make an instruction or a close concrete, or
when the owner asked for a warning: ``important`` is his «в лог как важное» (O33) and his «ворнинг» (O39, O41,
O43, O44) — one warning log — and, by the task setter's decision under O46, a close the engine cannot size
(FACT-5); ``None`` is every other record (RES-8)."""

# The deal's life (LEDGER-1) and the states of its entries and takes.
DealStatus = Literal["announced", "open", "closed", "withdrawn"]
EntryState = Literal["pending", "filled", "cancelled"]
FillProvenance = Literal["reported", "inferred"]
TakeState = Literal["active", "cancelled", "filled"]
EntryKind = Literal["market", "deferred"]
TakePlanChangeKind = Literal["set", "split", "equal", "raise", "cancel"]

LevelRole = Literal["entry", "zone", "take", "stop"]
LevelOrigin = Literal["text", "chart"]
LevelColor = Literal["purple", "green", "red", "blue", "yellow"]
LevelStatus = Literal["active", "cancelled"]
ShareBasis = Literal["original", "remainder"]
StopKind = Literal["fixed", "candle_close"]
StopBasis = Literal["breakeven", "guaranteed_profit", "price"]
"""``guaranteed_profit``: ГП — a fixed stop with a basis of its own, which may stand above the entry and is never a
trigger stop (O42); it is never resolved at the entry as a БУ is."""
ScopeKind = Literal["all_open_pendings", "all_open_longs", "all_open_shorts", "listed_tags", "unclear"]
"""``all_open_longs`` and ``all_open_shorts``: every open position of that side minus the excluded tags — a
bulk exit carries the kind of its side (RES-12; 8940 «Из хэдж-шортов оставляю только #btc_s_6» is the shorts').
``unclear``: the text is a bulk instruction whose scope it leaves unclear (O33); the engine resolves
no target and logs the instruction as important."""

UncertaintyKind = Literal[
    "level_unresolved_chart",
    "timeframe_unresolved",
    "candidates_not_picked",
    "level_count_never_pick",
    "chart_doubt",
    "reading_contested",
    "panel_mapping_unsettled",
    "entry_kind_not_stated",
]

Marker = Literal[
    "context_before_window",
    "never_announced_deal",
    "ledger_no_open_position",
    "ledger_redundant_close",
    "late_report",
    "auto_bu_suppressed",
    "no_stop_in_channel",
    "share_above_free_remaining",
    "tag_of_closed_deal",
    "withdrawn",
    "reactivated",
    "timeframe_changed",
    "stop_price_unresolved",
    "level_unresolved_chart",
    "timeframe_unresolved",
    "candidates_not_picked",
    "level_count_never_pick",
    "chart_doubt",
    "chart_gives_no_level",
    "message_not_processed",
    "ignored_extra_text",
    "size_note",
    "reconciliation_note",
    "reference_price_approximate",
    "bulk_targets_outside_ledger",
    "manual_activation",
    "reading_contested",
    "panel_mapping_unsettled",
    "panel_mapping_by_order",
    "price_from_text_overrides_chart",
    "time_interpolated",
    "edit_time_unknown",
    "photo_file_missing",
    "source_message_deleted",
    "forward_origin_hidden",
]

WireNote = Literal[
    "level_change_cancel_place",
    "cancel_not_carryable",
    "candle_close_stop_not_carryable",
    "auto_bu_suppression_not_carryable",
    "stop_required_by_wire_input",
    "multi_level_single_price_slot",
    "source_relative_size_override_not_carryable",
    "execution_type_unsettled",
    "share_above_free_remaining",
    "stop_price_unresolved",
]

DivergenceMarker = Literal["broker_requires_stop", "auto_bu_will_be_applied_by_broker"]

# The runtime tuples, in the contract's order, for the tests that keep the lists equal.
MARKERS: tuple[Marker, ...] = get_args(Marker)
WIRE_NOTES: tuple[WireNote, ...] = get_args(WireNote)
SIGNAL_ACTIONS: tuple[SignalAction, ...] = get_args(SignalAction)
NO_SIGNAL_KINDS: tuple[NoSignalKind, ...] = get_args(NoSignalKind)
DIVERGENCE_MARKERS: tuple[DivergenceMarker, ...] = get_args(DivergenceMarker)
UNCERTAINTY_KINDS: tuple[UncertaintyKind, ...] = get_args(UncertaintyKind)
IMPORTANCES: tuple[Importance, ...] = get_args(Importance)
IMPORTANT: Importance = "important"

# The divergence predictions (RES-9): the engine mirrors the channel and names where the broker's
# law will differ; a default is never filled in by the engine (O19).
BROKER_REQUIRES_STOP: DivergenceMarker = "broker_requires_stop"
AUTO_BU_WILL_BE_APPLIED_BY_BROKER: DivergenceMarker = "auto_bu_will_be_applied_by_broker"
PREDICT_BROKER_REQUIRES_STOP = (
    "The entry is emitted as the channel gave it, without a stop; "
    "the broker's current input requires one, so the position will not be accepted as it stands."
)
PREDICT_AUTO_BU_WILL_BE_APPLIED_BY_BROKER = (
    "The broker moves the stop to breakeven after the first take although the channel asked not to."
)
