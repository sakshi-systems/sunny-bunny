"""The output adapter: the shared result form as JSON-able dicts (contract §4, §5; architecture ``adapters/output/``).

``project`` serializes one result of the engine into a dict of plain values — lists, strings,
numbers, ``None`` — that ``json`` accepts, and in doing so projects it onto today's wire: it applies
the representative single-price-slot rule (RES-3, READY-8), derives the support mark and the wire
notes (RES-7, READY-1…READY-9), carries the importance the engine logged a record with (RES-8, O33)
and leaves every other value as the engine gave it. The result's meaning is never narrowed to the
wire: a second level is never dropped, an unsettled execution is not settled, a size override is not
normalized. No transport: the dict is the boundary.

Exact values leave exactly as far as JSON can carry them: prices are emitted as the shortest float
that round-trips the decimal, shares and sizes as decimal numbers rounded to six places (RES-5).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Any

from analyst.domain.signals.results import Divergence, NoSignal, Result, SignalResult
from analyst.domain.signals.values import Level, Scope, Stop
from analyst.domain.signals.vocabulary import (
    LevelRole,
    SupportMark,
    WireNote,
)

RFC3339_UTC = "%Y-%m-%dT%H:%M:%SZ"
_SIX_PLACES = Decimal("0.000001")

# The actions whose result places no order for the wire: it records what the channel reported or
# withdraws and replaces earlier results (RES-7).
_INFORMATIONAL = frozenset({"entry_filled", "stop_out", "retraction"})
# The actions that place or change a stop or enter a position: the candle-close wire note attaches to
# these (RES-7, READY-6), and to an add that moves the stop — its result carries the new stop among its
# levels (O36). A stop carried only as a reference — on a take, an exit, a fill report, a suppression,
# an add that only re-draws the position's stop — does not make the result unsupported.
_PLACES_STOP = frozenset({"entry_market", "entry_deferred", "entry_change", "stop_set"})
# The actions that allocate a size: an explicit N ≠ 1 СП is a size override the wire cannot request (READY-4).
_ALLOCATES = frozenset({"entry_market", "entry_deferred", "entry_change", "add"})
_CONCERNED_ROLES: dict[str, frozenset[LevelRole]] = {
    "entry_market": frozenset({"entry", "zone"}),
    "entry_deferred": frozenset({"entry", "zone"}),
    "entry_change": frozenset({"entry", "zone"}),
    "add": frozenset({"entry", "zone"}),
    "entry_cancel": frozenset({"entry", "zone"}),
    "entry_filled": frozenset({"entry", "zone"}),
    "take": frozenset({"take"}),
    "take_plan_change": frozenset({"take"}),
}


def fraction(value: Fraction | None) -> float | None:
    """A share or a size as a decimal number rounded to six places (RES-5); ``None`` stays ``None``."""
    if value is None:
        return None
    decimal = Decimal(value.numerator) / Decimal(value.denominator)
    return float(decimal.quantize(_SIX_PLACES, rounding=ROUND_HALF_UP))


def price(value: Decimal | None) -> float | None:
    """A price as JSON carries it: the shortest float that round-trips the decimal; never a guess."""
    return None if value is None else float(value)


def instant(value: datetime | None) -> str | None:
    """An aware time as RFC 3339 UTC — ``2026-01-14T19:55:03Z`` — the export's own convention (OBS-5)."""
    if value is None:
        return None
    moment = value.astimezone(timezone.utc)
    if moment.microsecond:
        return moment.isoformat().replace("+00:00", "Z")
    return moment.strftime(RFC3339_UTC)


def level_dict(level: Level) -> dict[str, Any]:
    record: dict[str, Any] = {
        "role": level.role,
        "price": price(level.price),
        "share": fraction(level.share),
        "origin": level.origin,
    }
    if level.color is not None:
        record["color"] = level.color
    if level.status != "active":
        record["status"] = level.status
    if level.note is not None:
        record["note"] = level.note
    return record


def stop_dict(stop: Stop | None) -> dict[str, Any] | None:
    if stop is None:
        return None
    return {
        "kind": stop.kind,
        "basis": stop.basis,
        "price": price(stop.price),
        "timeframe": stop.timeframe,
        "origin": stop.origin,
    }


def scope_dict(scope: Scope) -> dict[str, Any]:
    record: dict[str, Any] = {"kind": scope.kind}
    if scope.excludes:
        record["except"] = list(scope.excludes)
    if scope.tags:
        record["tags"] = list(scope.tags)
    if scope.note is not None:
        record["note"] = scope.note
    return record


def concerned_levels(result: SignalResult) -> list[Level]:
    """The levels of the role the action concerns (RES-3) that are active and priced — the only levels a
    representative price is taken from. A cancelled level never stands in: it is the level a result removes
    or leaves behind (a split's, a raise's, a plan set anew, a take closed by hand), not the price of an order
    the result places, and the slot would read «limit at the old take» for a placement whose own levels are
    unread. A cancel's is null (O30: a cancelled pending carries no price); a limit placement with no priced
    active level is null too; a manual close is a market result (O9, O21)."""
    roles = _CONCERNED_ROLES.get(result.action, frozenset())
    return [level for level in result.levels if level.role in roles and level.status == "active" and level.price is not None]


def representative_price(result: SignalResult) -> Decimal | None:
    """The single price today's one-slot wire can carry (RES-3): the first level ascending for a long,
    descending for a short, among the result's active priced levels of the role the action concerns. A market
    result with no resolved level takes the text's reference price, else nothing."""
    levels = concerned_levels(result)
    if levels:
        if result.side == "short":
            return max(level.price for level in levels if level.price is not None)
        return min(level.price for level in levels if level.price is not None)
    if result.reference_price is not None and result.execution == "market":
        return result.reference_price
    return None


def wire_notes(result: SignalResult) -> tuple[WireNote, ...]:
    """The limits of today's wire this result meets, each named (READY-1…READY-9, RES-4).

    A take plan that is set, split or raised replaces the plan before it (READY-1: cancel + place), as the
    corpus's records read it; an ``equal`` placement over active takes is the same change and is noted
    when the record carries the take it cancelled — a first placement cancels nothing (8793)."""
    notes: list[WireNote] = []
    markers = set(result.markers)
    if result.action == "entry_change":
        notes.append("level_change_cancel_place")
    if result.action == "take_plan_change":
        if result.plan_change in ("set", "split", "raise") or (result.plan_change == "equal" and any(level.status == "cancelled" for level in result.levels)):
            notes.append("level_change_cancel_place")
        elif result.plan_change == "cancel":
            notes.append("cancel_not_carryable")
    if result.action == "entry_cancel":
        notes.append("cancel_not_carryable")
    stop = result.stop
    places_stop = result.action in _PLACES_STOP or any(level.role == "stop" for level in result.levels)
    if stop is not None and stop.kind == "candle_close" and places_stop:
        notes.append("candle_close_stop_not_carryable")
    if "auto_bu_suppressed" in markers:
        notes.append("auto_bu_suppression_not_carryable")
    if len([level for level in concerned_levels(result) if level.status == "active"]) >= 2:
        notes.append("multi_level_single_price_slot")
    if result.action in _ALLOCATES and result.size_sp is not None and result.size_sp != Fraction(1):
        notes.append("source_relative_size_override_not_carryable")
    if "no_stop_in_channel" in markers:
        notes.append("stop_required_by_wire_input")
    if result.execution == "unsettled":
        notes.append("execution_type_unsettled")
    share = result.share
    if share is not None and share.of_free_remaining is not None and share.of_free_remaining > 1:
        notes.append("share_above_free_remaining")
    if "stop_price_unresolved" in markers:
        notes.append("stop_price_unresolved")
    return tuple(dict.fromkeys(notes))


def support_mark(result: SignalResult) -> SupportMark:
    """``informational`` when the result places no order; else ``unsupported`` when a wire note names
    what the wire cannot carry, ``supported`` when none does (RES-7). The mark is derived, not chosen."""
    if result.action in _INFORMATIONAL:
        return "informational"
    return "unsupported" if wire_notes(result) else "supported"


def _common(result: Result) -> dict[str, Any]:
    record: dict[str, Any] = {
        "event_id": result.event_id,
        "action": result.action if isinstance(result, SignalResult) else result.kind,
        "message_id": result.source.message_id,
        "source": result.source.source,
        "sent_at": instant(result.source.sent_at),
        "observed_at": instant(result.source.observed_at),
        "reply_to": result.source.reply_to,
        "deal": result.deal,
        "levels": [],
        "markers": list(result.markers),
        "divergences": [],
        "uncertainties": [{"kind": entry.kind, "detail": entry.detail} for entry in result.uncertainties],
        "notes": list(result.notes),
    }
    if result.importance is not None:
        # A record the engine logs as important — a bulk instruction whose targets it could not make
        # concrete (O33) — says so; every other record carries no importance (RES-8).
        record["importance"] = result.importance
    return record


def project(result: Result) -> dict[str, Any]:
    """One result as a JSON-able dict: the result's meaning, the wire projection and nothing else."""
    record = _common(result)
    if isinstance(result, NoSignal):
        record["ledger_state"] = result.ledger_state
        return record
    stop = stop_dict(result.stop)
    notes = wire_notes(result)
    record.update(
        {
            "extends_deal": result.extends_deal,
            "side": result.side,
            "symbol": result.symbol,
            "quote": result.quote,
            "timeframe": result.timeframe,
            "size_sp": fraction(result.size_sp),
            "position_size_sp": fraction(result.position_size_sp),
            "flags": list(result.flags),
            "commodity": result.commodity,
            "take_deferred": result.take_deferred,
            "levels": [level_dict(level) for level in result.levels],
            "representative_price": price(representative_price(result)),
            "reference_price": price(result.reference_price),
            "execution": result.execution,
            "share": None
            if result.share is None
            else {
                "basis": result.share.basis,
                "of_original": fraction(result.share.of_original),
                "of_free_remaining": fraction(result.share.of_free_remaining),
            },
            "closes_deal": result.closes_deal,
            "stop": stop,
            "support": support_mark(result),
            "wire_notes": list(notes),
            "divergences": [_divergence_dict(divergence) for divergence in result.divergences],
            "ledger_state": result.ledger_state,
            "scope": None if result.scope is None else scope_dict(result.scope),
        }
    )
    if result.plan_change is not None:
        record["plan_change"] = result.plan_change
    if result.retraction is not None:
        record["retraction"] = {
            "withdraws_message_id": result.retraction.withdraws_message_id,
            "withdraws_deal": result.retraction.withdraws_deal,
            "replacement_results": [project(replacement) for replacement in result.retraction.replacement_results],
        }
    return record


def _divergence_dict(divergence: Divergence) -> dict[str, str]:
    return {"marker": divergence.marker, "prediction": divergence.prediction}


def project_all(results: Iterable[Result]) -> list[dict[str, Any]]:
    return [project(result) for result in results]


def json_line(result: Result) -> str:
    """One projected result as one JSON line — the local inspection format; no transport."""
    return json.dumps(project(result), ensure_ascii=False, separators=(",", ":"))
