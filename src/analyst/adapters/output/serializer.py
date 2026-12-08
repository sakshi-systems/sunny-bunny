import json
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from typing import assert_never

from analyst.domain.signals import Level, Outcome, Result, Stop, Uncertainty

_ENTRY_ROLES = ("entry", "placed entry")


def _is_limit(result: Result) -> bool:
    return result.execution_kind == "limit" or result.action_class == "pending cancel"


def wire_support(result: Result) -> tuple[str, ...]:
    """Derive the wire-support marks a result's content earns, in a fixed order."""
    limit = _is_limit(result)
    marks: list[str] = []
    if result.size is not None and result.size > 1:
        marks.append("size override")
    if result.action_class == "breakeven suppression":
        marks.append("breakeven suppression")
    if result.stop is not None and result.stop.kind == "triggered":
        marks.append("candle-close stop")
    if limit:
        marks.append("limit orders")
    if result.stop is not None and result.stop.kind == "none":
        marks.append("deal without a stop")
    if limit and sum(level.role in _ENTRY_ROLES for level in result.levels) > 1:
        marks.append("single price slot")
    return tuple(marks)


def _decimal(value: Decimal | None) -> str | None:
    return None if value is None else format(value, "f")


def _fraction(value: Fraction | None) -> str | None:
    return None if value is None else str(value)


def _time(value: datetime) -> str:
    return value.isoformat()


def _level(level: Level) -> dict[str, object]:
    return {
        "role": level.role,
        "price": _decimal(level.price),
        "share": _fraction(level.share),
        "share_base": level.share_base,
    }


def _stop(stop: Stop | None) -> dict[str, object] | None:
    if stop is None:
        return None
    return {
        "kind": stop.kind,
        "timeframe": stop.timeframe,
        "level": _decimal(stop.level),
    }


def _uncertainty(item: Uncertainty) -> dict[str, object]:
    return {"element": item.element, "reason": item.reason}


def _result_line(result: Result) -> dict[str, object]:
    return {
        "type": "result",
        "message_id": result.message_id,
        "time": _time(result.time),
        "source": result.source,
        "deal": result.deal,
        "deals": list(result.deals),
        "action_class": result.action_class,
        "levels": [_level(level) for level in result.levels],
        "execution_kind": result.execution_kind,
        "stop": _stop(result.stop),
        "size": _decimal(result.size),
        "uncertainty": [_uncertainty(item) for item in result.uncertainty],
        "wire_support": list(wire_support(result)),
        "redundant_close": result.redundant_close,
    }


def _outcome_line(outcome: Outcome) -> dict[str, object]:
    return {
        "type": "outcome",
        "message_id": outcome.message_id,
        "time": _time(outcome.time),
        "source": outcome.source,
        "kind": outcome.kind,
        "reason_category": outcome.reason,
        "deals": list(outcome.deals),
    }


def serialize(entry: Result | Outcome) -> str:
    """Print a result or outcome as one JSON line without a newline."""
    match entry:
        case Result():
            line = _result_line(entry)
        case Outcome():
            line = _outcome_line(entry)
        case _:
            assert_never(entry)
    return json.dumps(line, ensure_ascii=False)
