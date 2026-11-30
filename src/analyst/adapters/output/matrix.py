"""Wire-support classification matrix (spec 007 Part D, delivered as 008).

The classification is DATA: a table of rows ``kind × field-condition →
support class + wire gaps`` that ``classify`` walks in order; the tests
walk the same table. No scattered ifs decide a class.

Row decisions (the corpus census behind them: 291 carried / 288
degraded / 103 uncarryable was the pre-019 truth; O19 flips the
stop-less placements — 210 carried / 142 degraded / 330 uncarryable,
exactly the O19 integrator expectation):

O17 surface story: today's broker can neither reprice levels in place
nor place limit orders at all — the signal side still builds and
exposes the FULL surface (LIMIT entries, cancel+place resends,
cancel-only), marked as unsupported on today's wire, so the
capability manifests explicitly; the product is never narrowed to
the wire.

O19 surface story (mirror-and-law): the broker is the law of
execution — a stop-less placement is REJECTED on today's wire
(``broker_requires_stop``), so the STOP_LESS rows classify it
uncarryable BEFORE the kind's own rows (first match wins; the kind's
existing gaps keep their positions, the new gap is appended). The
engine never invents a stop; the naming is the surface, not a fix.

- ``entry`` with a stated execution_type rides carried (all 108 corpus
  entries state ``market``). An entry with ``execution_type=None``
  (mode-less announcement, 0 corpus cases) DEGRADES: the proto comment
  says an absent value MUST be read as market — sending one as-is would
  lean on exactly that default, which the spec forbids. The blocker
  note names the field instead. O19: a STOP-LESS entry (any
  execution_type) is UNCARRYABLE with ``broker_requires_stop`` —
  the broker rejects the placement; the None-blocker stands beside it.
- ``deferred_entry`` is degraded wholesale: a отложка-class pending
  entry lands as limit semantics on this door (§6.2); the projection
  already renders ``limit`` + the degrading note. O19: stop-less →
  UNCARRYABLE, the §6.2 gap keeping its position with
  ``broker_requires_stop`` appended.
- ``entry_resend``'s class splits by the O17 derivation: a STATED
  execution_type (``limit``, the отложка family's cancel+place)
  DEGRADES with the §6.2 mark — limit semantics on this door, the
  same treatment as ``deferred_entry`` (the 6.4/
  ``execution_type_none`` notes fall away for the отложка resends per
  the ruling); a ``None`` execution_type (family C — the
  market-companion composites and the manual activation) rides
  CARRIED with the §6.4 gap: stateless correlation (§3) matches on
  (source_id, direction) and the new signal_price, the missing value
  renders explicitly with a wire_note and does NOT degrade the class.
  O19: stop-less → UNCARRYABLE, the §6.4 gap ahead of
  ``broker_requires_stop``.
- ``entry_cancel`` (O17) is UNCARRYABLE with the §6.4 gap: a
  pending-cancel maps to NEITHER re-send (edit) NOR exit
  (delete-of-position) — the pending was never a position; the pin
  has no cancel carrier. Its ``execution_type`` is not a missing
  field (nothing is placed), so no blocker note names it.
- ``exit`` carries only when percent resolves to 100 (181 corpus
  events); fractional (95) and unknown (12) percents degrade with the
  §6.1 mark — the pinned ``StrategyExitSignal`` has no percent field.
- ``stop_out``/``take_level``/``stop_statement``/``size``/``correction``
  are uncarryable per the Part A table (91 corpus events): a
  broker-side execution report, no per-level carrier (§6.5), the stop
  declaration gaps (§6.5/§6.7), source-relative size and the local
  correction note. §6.3 (no symbol) and §6.6 (no receipts) are
  channel/setup-level gaps — never event-level rows.

Wire notes (three data-driven families, in this order):

1. The row's ``gaps`` — §6 numbers where the pin has one, a short
   contract-readiness token where it does not.
2. None-blockers naming the missing wire field: ``created_at`` on any
   kind, ``signal_price`` on a deferred entry (the limit price is
   load-bearing there — and only there; a carried entry's chart-side
   price gap rides the local ``level_on_chart`` note), and
   ``execution_type`` on entries and resends (the proto's
   read-absent-as-market default must never be leaned on). A missing
   ``strategy_source_id`` is named by the projection's own
   ``no_source_binding`` note (see 3).
3. The projection's contract-readiness notes: the §3 two-step full
   close, the auto-BU suppression conflict, O19's divergence marker
   (``divergence_channel_no_bu_broker_auto_bu`` — a behavior
   prediction about the broker, the same §6-family honesty), the
   unknown/oversold fraction guards, never-announced stub sources
   and the absent source binding. The remaining domain notes stay
   LOCAL — hedge meaning (the wire carries the direction), chart
   price authority (data completeness, Phase 5 OCR), the size report
   kind, the correction locality, the producer-side cancel-plus-place
   mechanics and O19's stop references (``stop_ref_*`` — the wire's
   stop slots belong to entries, the value is informational).
   The 9274 reading-point marker is RETIRED (O15: the
   phrase became a stop_out, and the standard stop_out row carries
   ``broker_side_execution_report`` only).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from analyst.domain.signals.projection import (
    NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE,
    NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU,
    NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
    NOTE_NEVER_ANNOUNCED_DEAL,
    NOTE_NO_SOURCE_BINDING,
    NOTE_NO_STOP_IN_CHANNEL,
    NOTE_OVERCLOSE,
    NOTE_UNKNOWN_FRACTION,
)
from analyst.domain.signals.result import EventKind, SignalEvent


class WireSupport(StrEnum):
    """How much of the event the pinned wire can carry."""

    CARRIED = "carried"
    DEGRADED = "degraded"
    UNCARRYABLE = "uncarryable"


class MatrixCondition(StrEnum):
    """The closed set of field conditions the matrix keys on."""

    ALWAYS = "always"
    PERCENT_FULL = "percent_full"  # percent == 1.0
    PERCENT_FRACTIONAL = "percent_fractional"  # percent set, != 1.0
    PERCENT_NONE = "percent_none"  # percent is None
    EXECUTION_TYPE_STATED = "execution_type_stated"
    EXECUTION_TYPE_NONE = "execution_type_none"
    # O19 (019): событие placement-класса сделки без единого стопа
    # (``no_stop_in_channel`` в notes).
    STOP_LESS = "stop_less"


# §6 gap numbers of the pinned proto (CONTRACTS §6), and the
# contract-readiness tokens for gaps the pin does not number.
GAP_PARTIAL_EXIT_FRACTIONS: Final = "6.1"
GAP_TRIGGERED_EXECUTION_TYPES: Final = "6.2"
GAP_NO_EDIT_DELETE_EVENTS: Final = "6.4"
GAP_NO_DECLARATION_VARIANT: Final = "6.5"
GAP_NO_EXIT_EXECUTION_TYPE: Final = "6.7"
GAP_BROKER_SIDE_EXECUTION_REPORT: Final = "broker_side_execution_report"
GAP_SOURCE_RELATIVE_SIZE: Final = "source_relative_size"
GAP_LOCAL_NOTE: Final = "local_note"
# O19 (019): закон брокера требует стоп — безстоповое размещение
# отвергается (имя провода дословно из правления).
GAP_BROKER_REQUIRES_STOP: Final = "broker_requires_stop"


@dataclass(frozen=True)
class MatrixRow:
    """One row of the classification table (first match wins)."""

    kind: EventKind
    condition: MatrixCondition
    support: WireSupport
    gaps: tuple[str, ...] = ()


#: The classification matrix — data, walked in order. O19 (019): три
#: строки STOP_LESS стоят ДО строк своего kind'а (first match wins);
#: существующие gap'ы kind'ов сохраняют позиции, новый
#: ``broker_requires_stop`` аппендится.
MATRIX: Final = (
    MatrixRow(
        EventKind.ENTRY,
        MatrixCondition.STOP_LESS,
        WireSupport.UNCARRYABLE,
        (GAP_BROKER_REQUIRES_STOP,),
    ),
    MatrixRow(
        EventKind.ENTRY,
        MatrixCondition.EXECUTION_TYPE_STATED,
        WireSupport.CARRIED,
    ),
    MatrixRow(
        EventKind.ENTRY,
        MatrixCondition.EXECUTION_TYPE_NONE,
        WireSupport.DEGRADED,
    ),
    MatrixRow(
        EventKind.DEFERRED_ENTRY,
        MatrixCondition.STOP_LESS,
        WireSupport.UNCARRYABLE,
        (GAP_TRIGGERED_EXECUTION_TYPES, GAP_BROKER_REQUIRES_STOP),
    ),
    MatrixRow(
        EventKind.DEFERRED_ENTRY,
        MatrixCondition.ALWAYS,
        WireSupport.DEGRADED,
        (GAP_TRIGGERED_EXECUTION_TYPES,),
    ),
    MatrixRow(
        EventKind.ENTRY_RESEND,
        MatrixCondition.STOP_LESS,
        WireSupport.UNCARRYABLE,
        (GAP_NO_EDIT_DELETE_EVENTS, GAP_BROKER_REQUIRES_STOP),
    ),
    MatrixRow(
        EventKind.ENTRY_RESEND,
        MatrixCondition.EXECUTION_TYPE_STATED,
        WireSupport.DEGRADED,
        (GAP_TRIGGERED_EXECUTION_TYPES,),
    ),
    MatrixRow(
        EventKind.ENTRY_RESEND,
        MatrixCondition.EXECUTION_TYPE_NONE,
        WireSupport.CARRIED,
        (GAP_NO_EDIT_DELETE_EVENTS,),
    ),
    MatrixRow(
        EventKind.ENTRY_CANCEL,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_NO_EDIT_DELETE_EVENTS,),
    ),
    MatrixRow(
        EventKind.EXIT,
        MatrixCondition.PERCENT_FULL,
        WireSupport.CARRIED,
    ),
    MatrixRow(
        EventKind.EXIT,
        MatrixCondition.PERCENT_FRACTIONAL,
        WireSupport.DEGRADED,
        (GAP_PARTIAL_EXIT_FRACTIONS,),
    ),
    MatrixRow(
        EventKind.EXIT,
        MatrixCondition.PERCENT_NONE,
        WireSupport.DEGRADED,
        (GAP_PARTIAL_EXIT_FRACTIONS,),
    ),
    MatrixRow(
        EventKind.STOP_OUT,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_BROKER_SIDE_EXECUTION_REPORT,),
    ),
    MatrixRow(
        EventKind.TAKE_LEVEL,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_NO_DECLARATION_VARIANT,),
    ),
    MatrixRow(
        EventKind.STOP_STATEMENT,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_NO_DECLARATION_VARIANT, GAP_NO_EXIT_EXECUTION_TYPE),
    ),
    MatrixRow(
        EventKind.SIZE,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_SOURCE_RELATIVE_SIZE,),
    ),
    MatrixRow(
        EventKind.CORRECTION,
        MatrixCondition.ALWAYS,
        WireSupport.UNCARRYABLE,
        (GAP_LOCAL_NOTE,),
    ),
)


class BlockedField(StrEnum):
    """A wire-blocking field whose None the adapter must name."""

    CREATED_AT = "created_at"
    SIGNAL_PRICE = "signal_price"
    EXECUTION_TYPE = "execution_type"


@dataclass(frozen=True)
class NoneBlocker:
    """Kinds on which a None of the field must be named in wire_notes.

    The note is ``<field>_none`` by construction — it names the field.
    """

    field: BlockedField
    kinds: frozenset[EventKind]

    @property
    def note(self) -> str:
        return f"{self.field.value}_none"


#: created_at blocks every wire message (§4); signal_price blocks the
#: deferred entry (its limit/trigger price — CONTRACTS §2); execution_type
#: blocks entries and resends (the read-absent-as-market default must
#: never be leaned on — the task-008 note pins the resend case). O17:
#: entry_cancel is NOT in the execution_type set — its None is not a
#: missing field (not applicable: nothing is placed), no blocker note.
#: A None strategy_source_id is named by the projection's
#: no_source_binding note, which the domain-note mapping below carries
#: into wire_notes.
_NONE_BLOCKERS: Final = (
    NoneBlocker(BlockedField.CREATED_AT, frozenset(EventKind)),
    NoneBlocker(
        BlockedField.SIGNAL_PRICE, frozenset({EventKind.DEFERRED_ENTRY})
    ),
    NoneBlocker(
        BlockedField.EXECUTION_TYPE,
        frozenset({EventKind.ENTRY, EventKind.ENTRY_RESEND}),
    ),
)


#: The projection notes that ride wire_notes as contract-readiness
#: carriers; every other domain note stays in local.notes (module
#: docstring, family 3). O19 (019): маркер расхождения канала и
#: закона брокера — предсказание поведения, счётная поверхность.
WIRE_DOMAIN_NOTES: Final = frozenset(
    {
        NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE,
        NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU,
        NOTE_UNKNOWN_FRACTION,
        NOTE_OVERCLOSE,
        NOTE_NEVER_ANNOUNCED_DEAL,
        NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
        NOTE_NO_SOURCE_BINDING,
    }
)


def classify(event: SignalEvent) -> MatrixRow:
    """The first matrix row whose kind and condition hold for the event.

    The matrix covers every kind (the entry and exit conditions
    partition their kind's field states), so an uncovered event is a
    matrix bug, not a data case — it raises.
    """
    for row in MATRIX:
        if row.kind is event.kind and _condition_holds(event, row.condition):
            return row
    raise ValueError(f"wire matrix does not cover {event.kind!r}")


def wire_notes(event: SignalEvent, row: MatrixRow) -> tuple[str, ...]:
    """Row gaps, None-blockers, contract-readiness domain notes."""
    notes: list[str] = list(row.gaps)
    for blocker in _NONE_BLOCKERS:
        if event.kind in blocker.kinds and _field_value(
            event, blocker.field
        ) is None:
            notes.append(blocker.note)
    notes.extend(note for note in event.notes if note in WIRE_DOMAIN_NOTES)
    return tuple(dict.fromkeys(notes))  # stable dedup


def _condition_holds(event: SignalEvent, condition: MatrixCondition) -> bool:
    match condition:
        case MatrixCondition.ALWAYS:
            return True
        case MatrixCondition.PERCENT_FULL:
            return event.percent == 1.0
        case MatrixCondition.PERCENT_FRACTIONAL:
            return event.percent is not None and event.percent != 1.0
        case MatrixCondition.PERCENT_NONE:
            return event.percent is None
        case MatrixCondition.EXECUTION_TYPE_STATED:
            return event.execution_type is not None
        case MatrixCondition.EXECUTION_TYPE_NONE:
            return event.execution_type is None
        case MatrixCondition.STOP_LESS:
            # O19 (019): placement-класс без единого стопа в канале.
            return NOTE_NO_STOP_IN_CHANNEL in event.notes


def _field_value(event: SignalEvent, field: BlockedField) -> object:
    match field:
        case BlockedField.CREATED_AT:
            return event.created_at
        case BlockedField.SIGNAL_PRICE:
            return event.signal_price
        case BlockedField.EXECUTION_TYPE:
            return event.execution_type
