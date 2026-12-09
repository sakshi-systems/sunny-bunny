"""The output adapter: the wire projection of the shared result (RES-3, RES-5, RES-7, RES-10; READY-1…READY-9)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest
from fact_builder import Facts, cc, half, no_signal, run, signal, wire
from pydantic import ValidationError

from analyst.adapters.output.json import (
    fraction,
    price,
    project,
    representative_price,
    support_mark,
    wire_notes,
)
from analyst.domain.channel import (
    DealAnnounce,
    DealEngine,
    Level,
    Scope,
    ShareOfOriginal,
    SourceReference,
    Stop,
    TakePlanChange,
)
from analyst.domain.signals.results import (
    ShareFields,
    SignalResult,
)

T = datetime(2026, 1, 14, 18, 55, 3, tzinfo=UTC)


def source(message_id: int = 1) -> SourceReference:
    return SourceReference(source="export", message_id=message_id, observed_at=T, sent_at=T)


def result(**overrides: object) -> SignalResult:
    """A bare supported limit entry, overridden field by field."""
    fields: dict[str, object] = {
        "event_id": "export:1#0",
        "action": "entry_deferred",
        "source": source(),
        "deal": "a_l_1",
        "side": "long",
        "symbol": "A",
        "quote": "USDT",
        "timeframe": "1D",
        "size_sp": Fraction(1),
        "levels": (Level(role="entry", price=Decimal("1.5"), share=Fraction(1), origin="chart", color="purple"),),
        "execution": "limit",
        "share": ShareFields(basis="original", of_original=None, of_free_remaining=None),
        "closes_deal": False,
        "stop": Stop(kind="fixed", basis="price", price=Decimal("1.4"), origin="text"),
        "ledger_state": "announced",
    }
    fields.update(overrides)
    return SignalResult(**fields)  # type: ignore[arg-type]


# ---- the representative price (RES-3, READY-8) ------------------------------------------------------------


def test_the_representative_price_is_the_first_level_ascending_for_a_long_res3() -> None:
    levels = (Level(role="zone", price=Decimal("84090"), share=Fraction(1, 2), origin="chart"), Level(role="zone", price=Decimal("71560"), share=Fraction(1, 2), origin="chart"))
    assert representative_price(result(levels=levels)) == Decimal("71560")


def test_the_representative_price_is_the_first_level_descending_for_a_short_res3() -> None:
    levels = (Level(role="entry", price=Decimal("68450"), share=Fraction(1), origin="chart"), Level(role="entry", price=Decimal("60100"), share=Fraction(1), origin="chart"))
    assert representative_price(result(action="entry_market", side="short", execution="market", levels=levels)) == Decimal("68450")


def test_only_the_role_the_action_concerns_is_looked_at_res3() -> None:
    levels = (
        Level(role="entry", price=Decimal("26.42"), share=Fraction(1), origin="chart"),
        Level(role="take", price=Decimal("21.17"), share=Fraction(1, 2), origin="chart"),
        Level(role="take", price=Decimal("16.611"), share=Fraction(1, 2), origin="chart"),
        Level(role="stop", price=Decimal("36.21"), origin="chart"),
    )
    assert representative_price(result(action="entry_market", side="short", execution="market", levels=levels)) == Decimal("26.42")
    assert representative_price(result(action="take_plan_change", plan_change="equal", levels=levels[1:3])) == Decimal("16.611")


def test_a_cancelled_level_never_stands_in_for_the_representative_price_res3() -> None:
    """The price is taken among *active* levels (RES-3). A cancelled level is the one the result removes or
    leaves behind: it stays on the record with its price and status, and never fills the one price slot —
    not for a cancel (O30: a cancelled pending carries no price anyway), not for a limit placement whose own
    levels are unread (8916, 8948, 8981, 9007: «поднял тейк повыше (см. скрин)» with no green picked), not
    for a take closed by hand, which is a market result (8776, O9, O21). With a priced active level beside
    it, that one is the price (8756's split: 0.5151)."""
    cancelled = Level(role="entry", price=Decimal("0.451"), share=Fraction(1), origin="chart", status="cancelled")
    unresolved_cancel = Level(role="entry", price=None, share=Fraction(1), origin="chart", status="cancelled")
    assert representative_price(result(action="entry_cancel", execution=None, levels=(cancelled,))) is None
    assert representative_price(result(action="entry_cancel", execution=None, levels=(unresolved_cancel,))) is None
    old_take = Level(role="take", price=Decimal("117.7"), share=Fraction(1), origin="chart", status="cancelled")
    unread = Level(role="take", price=None, share=Fraction(1, 3), origin="chart")
    assert representative_price(result(action="take_plan_change", plan_change="raise", execution="limit", levels=(old_take, unread))) is None, "a limit placement with unread active levels carries no representative price"
    assert representative_price(result(action="take_plan_change", plan_change="cancel", execution=None, levels=(old_take,))) is None, "a cancel-only record places no order and carries no price"
    assert representative_price(result(action="take", execution="market", levels=(old_take,))) is None, "a take closed by hand is a market result: the level's price is on the level, not in the slot"
    assert representative_price(result(action="take", execution="market", levels=(old_take,), reference_price=Decimal("117.9"))) == Decimal("117.9"), "a reference price the text states is the market result's price"
    placed = Level(role="take", price=Decimal("0.5151"), share=Fraction(1, 2), origin="chart")
    assert representative_price(result(action="take_plan_change", plan_change="split", execution="limit", levels=(old_take, placed))) == Decimal("0.5151")
    assert wire_notes(result(action="take_plan_change", plan_change="raise", execution="limit", levels=(old_take, unread))) == ("level_change_cancel_place",), "the multi-level note counts priced active levels, as before"


def test_a_market_result_without_a_level_carries_the_reference_price_or_nothing_res3() -> None:
    assert representative_price(result(action="exit", execution="market", levels=(), reference_price=Decimal("87900"))) == Decimal("87900")
    assert representative_price(result(action="exit", execution="market", levels=())) is None
    assert representative_price(result(action="exit", execution="limit", levels=(), reference_price=Decimal("87900"))) is None


# ---- support and wire notes (RES-7, READY-1…READY-9) --------------------------------------------------------


def test_support_is_derived_not_chosen_res7() -> None:
    assert support_mark(result()) == "supported"
    assert support_mark(result(stop=Stop(kind="candle_close", price=Decimal("1.4"), origin="chart"))) == "unsupported"
    assert support_mark(result(action="entry_filled", execution="limit", ledger_state="open")) == "informational"
    assert support_mark(result(action="stop_out", execution="market", ledger_state="open")) == "informational"
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), symbol="VET", timeframe="4H"))
    record = signal(run(engine, f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half()),))))
    assert support_mark(record) == "informational"


@pytest.mark.parametrize(
    ("changes", "note"),
    [
        ({"action": "entry_change"}, "level_change_cancel_place"),
        ({"action": "take_plan_change", "plan_change": "set"}, "level_change_cancel_place"),
        ({"action": "take_plan_change", "plan_change": "split"}, "level_change_cancel_place"),
        ({"action": "take_plan_change", "plan_change": "raise"}, "level_change_cancel_place"),
        ({"action": "take_plan_change", "plan_change": "cancel", "execution": None}, "cancel_not_carryable"),
        ({"action": "take_plan_change", "plan_change": "equal", "levels": (Level(role="take", price=Decimal("1"), share=None, origin="chart"),)}, None),
        ({"action": "entry_cancel", "execution": None}, "cancel_not_carryable"),
        ({"stop": Stop(kind="candle_close", price=Decimal("1.4"), origin="chart")}, "candle_close_stop_not_carryable"),
        ({"markers": ("auto_bu_suppressed",)}, "auto_bu_suppression_not_carryable"),
        ({"markers": ("no_stop_in_channel",), "stop": None}, "stop_required_by_wire_input"),
        ({"size_sp": Fraction(3)}, "source_relative_size_override_not_carryable"),
        ({"size_sp": Fraction(3, 2)}, "source_relative_size_override_not_carryable"),
        ({"execution": "unsettled"}, "execution_type_unsettled"),
        ({"share": ShareFields(basis="original", of_original=Fraction(4, 5), of_free_remaining=Fraction(12, 5))}, "share_above_free_remaining"),
        ({"markers": ("stop_price_unresolved",), "stop": Stop(kind="fixed", basis="breakeven", price=None, origin="text")}, "stop_price_unresolved"),
    ],
)
def test_each_wire_limit_is_named_on_the_result_that_meets_it(changes: dict[str, object], note: str | None) -> None:
    notes = wire_notes(result(**changes))
    assert (notes[-1] if notes else None) == note or (note is not None and note in notes)
    assert support_mark(result(**changes)) == ("unsupported" if notes else "supported")


def test_a_reference_stop_on_a_take_or_a_fill_does_not_make_it_unsupported_res7() -> None:
    candle = Stop(kind="candle_close", price=Decimal("1.4"), origin="chart")
    assert wire_notes(result(action="take", levels=(), execution="limit", share=ShareFields(basis="original", of_original=half().fraction, of_free_remaining=half().fraction), stop=candle)) == ()
    assert wire_notes(result(action="entry_filled", execution="limit", ledger_state="open", stop=candle)) == ()
    assert wire_notes(result(action="add", stop=candle)) == ()


def test_a_multi_level_pending_keeps_every_level_and_names_the_one_price_slot_ready8() -> None:
    levels = (Level(role="zone", price=Decimal("84090"), share=Fraction(1, 2), origin="chart"), Level(role="zone", price=Decimal("71560"), share=Fraction(1, 2), origin="chart"))
    record = project(result(levels=levels, stop=None, size_sp=Fraction(3), markers=("no_stop_in_channel",)))
    assert [level["price"] for level in record["levels"]] == [84090, 71560] and record["representative_price"] == 71560
    assert set(record["wire_notes"]) == {"multi_level_single_price_slot", "source_relative_size_override_not_carryable", "stop_required_by_wire_input"}
    assert record["support"] == "unsupported"


def test_an_announces_take_plan_is_not_a_pending_for_the_price_slot_ready8() -> None:
    levels = (
        Level(role="entry", price=Decimal("26.42"), share=Fraction(1), origin="chart"),
        Level(role="take", price=Decimal("21.17"), share=Fraction(1, 2), origin="chart"),
        Level(role="take", price=Decimal("16.611"), share=Fraction(1, 2), origin="chart"),
    )
    assert wire_notes(result(action="entry_market", side="short", execution="market", levels=levels, stop=None)) == ()


# ---- serialization (RES-5, RES-10) ------------------------------------------------------------------------


def test_shares_and_sizes_are_decimal_numbers_rounded_to_six_places_res5() -> None:
    assert fraction(Fraction(1, 3)) == 0.333333 and fraction(Fraction(2, 3)) == 0.666667
    assert fraction(Fraction(17, 100) / (Fraction(2, 3))) == 0.255 and fraction(Fraction(3, 2)) == 1.5
    assert fraction(None) is None and fraction(Fraction(0)) == 0.0
    record = project(result(share=ShareFields(basis="original", of_original=Fraction(2, 3), of_free_remaining=Fraction(2, 3)), size_sp=Fraction(3, 2)))
    assert record["share"] == {"basis": "original", "of_original": 0.666667, "of_free_remaining": 0.666667} and record["size_sp"] == 1.5


def test_prices_carry_exactly_as_far_as_json_goes() -> None:
    assert price(Decimal("0.006244")) == 0.006244 and price(Decimal("84090.0")) == 84090.0 and price(None) is None
    assert json.dumps(price(Decimal("0.006244"))) == "0.006244"


def test_times_are_rfc3339_utc_and_the_source_reference_is_kept_res10() -> None:
    record = project(result())
    assert record["observed_at"] == "2026-01-14T18:55:03Z" and record["sent_at"] == "2026-01-14T18:55:03Z"
    assert record["source"] == "export" and record["message_id"] == 1 and record["reply_to"] is None and record["event_id"] == "export:1#0"
    late = project(result(source=SourceReference(source="export", message_id=9056, observed_at=T + timedelta(days=3), sent_at=T + timedelta(days=3), reply_to=1)))
    assert late["observed_at"] == "2026-01-17T18:55:03Z" and late["reply_to"] == 1


def test_every_projection_is_json_and_keeps_the_meaning_unnarrowed() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True))
    results = run(engine, f.exit(8743, scope=f.scope("all_open_longs", excludes=("bnb_l_19",)), side="long"), f.commentary(8744), f.unhandled(8745), f.voice(8746))
    for record in wire(results):
        text = json.dumps(record, ensure_ascii=False)
        assert json.loads(text) == record
    scoped, commentary, unhandled, voiced = wire(results)
    assert scoped["deal"] is None and scoped["scope"] == {"kind": "all_open_longs", "except": ["bnb_l_19"]} and scoped["ledger_state"] == "unknown"
    assert "support" not in commentary and commentary["levels"] == [] and commentary["ledger_state"] is None
    assert "message_not_processed" in unhandled["markers"]
    assert voiced["action"] == "voice_not_signal" and "execution" not in voiced


def test_a_no_signal_is_projected_without_signal_fields() -> None:
    f = Facts()
    logged = no_signal(run(DealEngine(), f.deleted(5, at=T + timedelta(hours=1))))
    record = project(logged)
    assert record["action"] == "message_deleted" and record["deal"] is None and "support" not in record and "execution" not in record
    assert record["observed_at"] == "2026-01-14T19:55:03Z" and record["sent_at"] is None


def test_a_retraction_projects_its_replacements_nested() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), symbol="VET", timeframe="4H"))
    record = signal(run(engine, f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half()),))))
    projected = project(record)
    assert projected["support"] == "informational" and projected["retraction"]["withdraws_message_id"] == 8915
    assert [r["action"] for r in projected["retraction"]["replacement_results"]] == ["take"] and projected["retraction"]["replacement_results"][0]["event_id"] == "export:8920#0.1"
    assert json.dumps(projected)


# ---- exactness at the boundary ------------------------------------------------------------------------------


def test_a_float_is_refused_by_the_fact_and_result_types() -> None:
    with pytest.raises(ValidationError):
        Level(role="entry", price=1.5, origin="chart")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        Level(role="take", price=Decimal("1"), share=0.5, origin="chart")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ShareOfOriginal(fraction=1 / 3)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        DealAnnounce(id="export:1#0", source=source(), deal="a_l_1", entry_kind="market", size_sp=1.5)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ShareFields(basis="original", of_original=0.5, of_free_remaining=None)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        DealAnnounce(id="1", source=source(), deal="a_l_1", entry_kind="market")
    with pytest.raises(ValidationError):
        Stop(kind="candle_close", basis="breakeven", origin="chart")
    with pytest.raises(ValidationError):
        SignalResult(event_id="x", action="exit", source=source(), deal=None, ledger_state="open", execution="market")


def test_a_result_closing_the_deal_on_a_partial_free_share_needs_the_anomaly_marker() -> None:
    with pytest.raises(ValidationError, match="anomaly"):
        result(action="exit", execution="market", closes_deal=True, share=ShareFields(basis="original", of_original=Fraction(4, 5), of_free_remaining=Fraction(12, 5)))
    kept = result(action="exit", execution="market", closes_deal=True, share=ShareFields(basis="original", of_original=Fraction(4, 5), of_free_remaining=Fraction(12, 5)), markers=("share_above_free_remaining",))
    assert wire_notes(kept)[-1] == "share_above_free_remaining"


def test_a_take_plan_change_fact_is_discriminated_by_its_kind_and_change() -> None:
    f = Facts()
    fact = f.plan(1, "a_l_1", change="split", prices=["1"], replaces="2")
    assert isinstance(fact, TakePlanChange) and fact.change == "split" and fact.kind == "TAKE_PLAN_CHANGE"
    assert Scope(kind="listed_tags", tags=("a_l_1",)).tags == ("a_l_1",)
