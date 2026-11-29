"""Serialization of ``MessageResult`` to a JSON-lines dict (007 Part D).

``serialize`` renders ONE MessageResult — one JSON line per observed
message on the wire-adapter CLI. The envelope carries the observation's
identity (``message_id``, ISO ``time`` — the provenance form the
observations CLI already uses); every event carries the pinned proto's
field NAMES with its field TYPES:

- proto string fields render as strings via ``repr`` — the shortest
  round-trip form, so NO silent rounding ever happens (2/3 renders as
  ``"0.6666666666666666"``, 2.4 as ``"2.4"``, 1.0 as ``"1.0"``);
- ``direction`` renders as the proto enum names ``LONG``/``SHORT``;
- ``created_at`` is the int64 Unix-seconds wire form;
- ``execution_type`` stays in the producer vocabulary (``market`` /
  ``limit`` / the triggered pair) and is ALWAYS an explicit key: the
  proto comment says an absent value must be read as market — never
  rely on that default, a missing value renders as an explicit null
  plus a wire_note naming it.

The channel's own extensions (share, scopes, sizes, stop kinds, levels
and notes — the source's verbatim semantics the wire cannot narrow)
ride under ``local``, prices there in the channel's numeric form.
"""

from __future__ import annotations

from datetime import datetime

from analyst.adapters.output.matrix import classify, wire_notes
from analyst.domain.channel.facts import Level, Side
from analyst.domain.signals.result import MessageResult, SignalEvent

type JsonValue = (
    str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]
)


def serialize(result: MessageResult) -> dict[str, JsonValue]:
    """One MessageResult as a JSON-lines record (events or no_signal)."""
    return {
        "message_id": result.message_id,
        "time": _render_time(result.time),
        "no_signal": result.no_signal,
        "events": [_serialize_event(event) for event in result.events],
    }


def _serialize_event(event: SignalEvent) -> dict[str, JsonValue]:
    row = classify(event)
    return {
        "kind": event.kind.value,
        "wire_support": row.support.value,
        "wire_notes": list(wire_notes(event, row)),
        "strategy_source_id": event.strategy_source_id,
        "direction": _render_direction(event.direction),
        "stop_percent": _render_decimal(event.stop_percent),
        "stop_price": _render_decimal(event.stop_price),
        "percent": _render_decimal(event.percent),
        "created_at": event.created_at,
        "signal_price": _render_decimal(event.signal_price),
        "execution_type": event.execution_type,
        "local": _serialize_local(event),
    }


def _serialize_local(event: SignalEvent) -> dict[str, JsonValue]:
    return {
        "share": event.share,
        "share_scope": event.share_scope,
        "size_sp": event.size_sp,
        "stop_kind": event.stop_kind,
        "levels": [_serialize_level(level) for level in event.levels],
        "notes": list(event.notes),
    }


def _serialize_level(level: Level) -> dict[str, JsonValue]:
    return {
        "price": level.price,
        "on_chart": level.on_chart,
        "role": level.role,
        "note": level.note,
    }


def _render_time(time: datetime | None) -> str | None:
    return time.isoformat() if time is not None else None


def _render_direction(side: Side | None) -> str | None:
    return None if side is None else side.value.upper()


def _render_decimal(value: float | None) -> str | None:
    """Proto string fields: repr — exact round-trip, never rounded."""
    return None if value is None else repr(value)
