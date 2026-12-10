"""Entries: announce, change, cancel, fill, re-activation, duplicates and no-signals (FACT-2, FACT-3; LEDGER-1, LEDGER-2; NOSIG-1…4)."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from fact_builder import (
    Facts,
    bu,
    cc,
    entry,
    fnum,
    half,
    no_signal,
    percent,
    run,
    signal,
    signals,
    take,
    wire,
    zone,
)

from analyst.domain.channel import DealEngine, Scope, ShareOfOriginal
from analyst.domain.signals import Uncertainty

# ---- announces (FACT-2, FACT-11, FACT-12, FACT-15) ------------------------------------------------------


def test_deferred_announce_one_level_defaults_to_one_sp_and_closes_all_at_one_take_fact11_fact12() -> None:
    f = Facts()
    result = signal(run(DealEngine(), f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372"))))
    projected = wire([result])[0]
    assert result.action == "entry_deferred" and result.execution == "limit" and result.ledger_state == "announced"
    assert result.size_sp == Fraction(1), "no size in the text: 1 СП by default (FACT-11, O12)"
    assert [(level.role, fnum(level.price), level.share) for level in result.levels if level.role == "take"] == [("take", 0.008815, Fraction(1))]
    assert result.stop is not None and result.stop.kind == "candle_close" and result.stop.timeframe == "1D"
    assert projected["wire_notes"] == ["candle_close_stop_not_carryable"] and projected["support"] == "unsupported"
    assert projected["representative_price"] == 0.006244


def test_market_announce_opens_the_deal_and_fills_its_entry_ledger1() -> None:
    engine = DealEngine()
    f = Facts()
    result = signal(run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market")))
    assert result.action == "entry_market" and result.execution == "market" and result.ledger_state == "open"
    deal = engine.deals["zen_l_1"]
    assert deal.status == "open" and [entry_.state for entry_ in deal.entries] == ["filled"]
    assert deal.entries[0].fill_provenance == "reported" and deal.allocated == 1 and deal.remaining == 1


def test_several_zones_split_the_size_equally_and_the_first_ascending_is_the_representative_o18_o25_res3() -> None:
    f = Facts()
    result = signal(run(DealEngine(), f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True)))
    projected = wire([result])[0]
    assert result.size_sp == 3 and [level.share for level in result.levels] == [Fraction(1, 2), Fraction(1, 2)]
    assert projected["representative_price"] == 71560, "the first level ascending for a long (RES-3, O25)"
    assert result.take_deferred and not [level for level in result.levels if level.role == "take"], "«без тейка» stays an empty plan (O3)"
    assert set(projected["wire_notes"]) == {"multi_level_single_price_slot", "source_relative_size_override_not_carryable", "stop_required_by_wire_input"}
    assert "no_stop_in_channel" in projected["markers"]
    assert [d.marker for d in result.divergences] == ["broker_requires_stop"], "the engine never invents a stop (READY-7, O19-B)"


def test_a_short_announce_takes_the_first_level_descending_as_its_representative_res3() -> None:
    f = Facts()
    result = signal(run(DealEngine(), f.announce(8833, "btc_s_6", zones=["68450", "60100"], side="short", symbol="BTC", size=3, takes=["55100"], stop=cc("82100"))))
    assert wire([result])[0]["representative_price"] == 68450
    assert result.side == "short" and result.size_sp == 3


def test_two_takes_close_half_each_and_three_a_third_fact12() -> None:
    f = Facts()
    two = signal(run(DealEngine(), f.announce(8808, "hype_s_1", entry_price="26.42", takes=["21.17", "16.611"], stop=cc("36.21"), kind="market", side="short", symbol="HYPE", flags=["hedge"])))
    three = signal(run(DealEngine(), f.announce(8809, "xrp_s_1", entry_price="1.33", takes=["1.2", "1.1", "1.0"], stop=cc("1.7111"), kind="market", side="short", symbol="XRP")))
    assert [level.share for level in two.levels if level.role == "take"] == [Fraction(1, 2)] * 2
    assert [level.share for level in three.levels if level.role == "take"] == [Fraction(1, 3)] * 3
    assert two.flags == ("hedge",) and "candle_close_stop_not_carryable" in wire([two])[0]["wire_notes"]


def test_a_candle_close_stop_without_a_timeframe_is_carried_unresolved_unc2() -> None:
    f = Facts()
    # 8779's shape on a deal the engine saw born: the ledger knows no timeframe (the announce gives none) and the
    # add's chart gives none — under O32 the corpus's own 8779 is an unborn-deal record, its tag never born.
    engine = DealEngine()
    run(engine, f.announce(8770, "bnb_l_19", entry_price="950.80", takes=["1200"], kind="market", symbol="BNB", timeframe=None))
    result = signal(run(engine, f.add(8779, "bnb_l_19", zones=["706.70", "510.80"], size=2, stop=cc("715.10"), take_deferred=True, minutes=1)))
    assert result.stop is not None and result.stop.kind == "candle_close" and result.stop.timeframe is None
    assert "timeframe_unresolved" in result.markers and "context_before_window" not in result.markers
    assert result.ledger_state == "open", "the add grows a position the engine saw born (LEDGER-3)"


def test_a_stated_size_is_kept_as_a_fraction_fact11() -> None:
    f = Facts()
    result = signal(run(DealEngine(), f.announce(8835, "bnb_s_6", entry_price="588.0", takes=["457.0"], stop=cc("721.0"), kind="market", side="short", symbol="BNB", size="1.5")))
    assert result.size_sp == Fraction(3, 2) and wire([result])[0]["size_sp"] == 1.5
    assert "source_relative_size_override_not_carryable" in wire([result])[0]["wire_notes"]


# ---- changes and cancels (FACT-3, O17; LEDGER-1, O22; READY-1, READY-2) ----------------------------------


def test_entry_change_is_cancel_and_place_with_limit_o17_ready1() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")))
    result = signal(run(engine, f.change(8701, "pepe_l_25", prices=["0.005999"], minutes=5, takes=["0.00857"], stop=cc("0.003475"))))
    projected = wire([result])[0]
    assert result.action == "entry_change" and result.execution == "limit" and result.ledger_state == "announced"
    assert [(fnum(level.price), level.status) for level in result.levels if level.role == "entry"] == [(0.006244, "cancelled"), (0.005999, "active")]
    assert [level.role for level in result.levels] == ["entry", "entry", "take", "stop"], "the chart's re-drawn take and stop ride as references (8701)"
    assert projected["representative_price"] == 0.005999 and set(projected["wire_notes"]) == {"level_change_cancel_place", "candle_close_stop_not_carryable"}
    assert result.stop is not None and fnum(result.stop.price) == 0.003475, "the stop as the channel last drew it (RES-6)"
    deal = engine.deals["pepe_l_25"]
    assert [entry_.state for entry_ in deal.entries] == ["cancelled", "pending"] and deal.status == "announced"


def test_entry_change_replaces_every_pending_zone_8768() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True))
    result = signal(run(engine, f.change(8768, "btc_l_23", prices=["81770", "69240"], roles="zone", size=3, minutes=30)))
    assert [level.status for level in result.levels] == ["cancelled", "cancelled", "active", "active"]
    assert wire([result])[0]["representative_price"] == 69240 and result.size_sp == 3
    assert "no_stop_in_channel" in result.markers and "level_change_cancel_place" in wire([result])[0]["wire_notes"]


def test_entry_cancel_is_cancel_only_and_withdraws_a_deal_never_filled_o17_o22_ledger1_ready2() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08")))
    result = signal(run(engine, f.cancel(8716, "dusk_l_4", minutes=10)))
    projected = wire([result])[0]
    assert result.action == "entry_cancel" and result.execution is None
    assert [level.status for level in result.levels] == ["cancelled"] and projected["representative_price"] is None
    assert set(projected["wire_notes"]) == {"cancel_not_carryable"}, "nothing is re-placed (READY-2)"
    assert "withdrawn" in result.markers and result.ledger_state == "announced"
    assert engine.deals["dusk_l_4"].status == "withdrawn", "a pending is a blueprint; cancelling it cancels the deal (O22)"


def test_a_cancel_puts_no_price_on_the_cancelled_pending_whatever_the_ledger_holds_o30() -> None:
    """«У отмены лимитного ордера не может быть цены»: on a cancel result the cancelled level keeps its role, share
    and origin and carries no price — whether the ledger holds one or the fact names it; the chart is never asked (O30)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08")))
    result = signal(run(engine, f.cancel(8716, "dusk_l_4", minutes=10, prices=["0.15"])))
    (level, *_) = result.levels
    assert (level.role, level.price, level.share, level.origin, level.status) == ("entry", None, Fraction(1), "chart", "cancelled")
    assert wire([result])[0]["representative_price"] is None
    assert "level_unresolved_chart" not in result.markers, "the null price is the ruling, not an unread chart (UNC-1)"
    # the cancel half of a cancel-and-enter too (8755): the pending is cancelled, not priced
    run(engine, f.announce(8748, "jto_l_3", entry_price="0.451", takes=["0.5054"], stop=cc("0.3517", "4H"), timeframe="4H", minutes=1))
    cancel, filled = signals(run(engine, f.cancel(8755, "jto_l_3", minutes=2), f.fill(8755, "jto_l_3", price="0.4515", manual=True, origin="text", minutes=2)))
    assert cancel.levels[0].price is None and wire([cancel])[0]["representative_price"] is None and fnum(filled.levels[0].price) == 0.4515
    # the ledger holds no open pending and the fact alone names the level (a market entry, or a closed deal):
    # the cancel still carries no price — the ledger's side of «whatever the ledger holds» is not what decides
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market"))
    open_cancel = signal(run(engine, f.cancel(8710, "zen_l_1", minutes=1, prices=["12.160"])))
    assert open_cancel.levels[0].price is None and wire([open_cancel])[0]["representative_price"] is None
    run(engine, f.take(8711, "zen_l_1", price="16.380", minutes=2))
    closed_cancel = signal(run(engine, f.cancel(8712, "zen_l_1", minutes=3, prices=["16.380"])))
    assert closed_cancel.levels[0].price is None and "tag_of_closed_deal" in closed_cancel.markers and wire([closed_cancel])[0]["representative_price"] is None


def test_a_cancel_of_a_pending_the_engine_never_saw_is_the_unborn_record_o32() -> None:
    """A cancel under a tag never born in the engine: the blueprint is not in its ledger, so there is nothing to
    cancel — one record names the tag and the cause (O30's deleted blueprint is one the engine holds). The record
    carries no position value, so a level marker the fact raised stays with the fact (NOSIG-8)."""
    engine = DealEngine()
    f = Facts()
    result = no_signal(run(engine, f.cancel(8706, "wlfi_l_1", prices=[None], side="long", symbol="WLFI", quote="USDT", markers=("level_unresolved_chart", "reference_price_approximate"))))
    assert set(result.markers) == {"context_before_window", "reference_price_approximate"}, "the level marker goes; a marker about the text's own price stays"
    assert result.kind == "unborn_deal" and result.deal == "wlfi_l_1" and result.ledger_state == "unknown"
    assert wire([result])[0].get("levels") == [] and "wlfi_l_1" not in engine.deals and engine.delete_log == ()


def test_cancelling_one_of_two_zones_leaves_the_deal_announced() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True))
    result = signal(run(engine, f.cancel(8760, "btc_l_23", prices=["84090"], minutes=1)))
    assert "withdrawn" not in result.markers and engine.deals["btc_l_23"].status == "announced"
    assert [entry_.state for entry_ in engine.deals["btc_l_23"].entries] == ["cancelled", "pending"]


def test_a_later_announce_under_the_tag_reactivates_a_withdrawn_deal_ledger1() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08")),
        f.cancel(8716, "dusk_l_4", minutes=10),
    )
    result = signal(run(engine, f.announce(8732, "dusk_l_4", entry_price="0.14489", takes=["0.2098"], stop=cc("0.07888"), minutes=20)))
    assert "reactivated" in result.markers and result.ledger_state == "announced" and engine.deals["dusk_l_4"].status == "announced"
    assert result.size_sp == 1 and wire([result])[0]["wire_notes"] == ["candle_close_stop_not_carryable"]


def test_a_fill_report_on_a_withdrawn_deal_teaches_the_ledger_the_fill_ledger2() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8946, "uko_l_1", entry_price="81.84", takes=["96.079"], stop=cc("67.649", "24H"), timeframe="24H", commodity=True),
        f.cancel(9046, "uko_l_1", minutes=60),
    )
    result = signal(run(engine, f.fill(9056, "uko_l_1", price="81.84", minutes=120, markers=("late_report",))))
    assert engine.deals["uko_l_1"].status == "open" and result.ledger_state == "open"
    assert "late_report" in result.markers and result.execution == "limit" and wire([result])[0]["support"] == "informational"


# ---- fills (FACT-3, LEDGER-2; RES-4, RES-7) ---------------------------------------------------------------


def test_entry_fill_at_a_price_opens_the_deal_and_is_informational_ledger2_res7() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8799, "link_l_11", entry_price="8.526", takes=["12.34", "10.36"], stop=cc("4.677"), size=2))
    result = signal(run(engine, f.fill(8803, "link_l_11", price="8.526", minutes=5)))
    projected = wire([result])[0]
    assert result.action == "entry_filled" and result.execution == "limit" and projected["support"] == "informational"
    assert result.ledger_state == "open" and projected["stop"] == {"kind": "candle_close", "basis": None, "price": 4.677, "timeframe": "1D", "origin": "chart"}
    deal = engine.deals["link_l_11"]
    assert deal.status == "open" and deal.entries[0].state == "filled" and deal.entries[0].fill_provenance == "reported"
    assert not deal.open_pendings, "the filled pending leaves the open-pending set (LEDGER-13)"


def test_a_manual_activation_is_a_market_fill_with_its_marker_8755_res4() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8748, "jto_l_3", entry_price="0.451", takes=["0.5054"], stop=cc("0.3517"), timeframe="4H"))
    results = run(engine, f.cancel(8755, "jto_l_3", minutes=1), f.fill(8755, "jto_l_3", price="0.4515", manual=True, origin="text", minutes=1))
    cancel, filled = signals(results)
    assert cancel.action == "entry_cancel" and filled.action == "entry_filled"
    assert filled.execution == "market" and "manual_activation" in filled.markers and filled.ledger_state == "open"
    assert fnum(filled.levels[0].price) == 0.4515 and filled.levels[0].origin == "text"
    assert cancel.levels[0].price is None and wire(results)[0]["representative_price"] is None, "a cancelled pending carries no price (O30)"


def test_a_fill_that_names_no_price_is_the_pendings_fill_at_the_ledger_s_level_8803_res4() -> None:
    """«этот откупился» (8803) carries no chart to read: the fill is limit at the pending's level as the
    ledger holds it (RES-4) — the one open pending of the position — and the unresolved level, its marker
    and its uncertainty entry give way to it: nothing on the result says a price was not read."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8797, "link_l_11", entry_price="8.526", takes=["12.34"], stop=cc("4.677"), size=2))
    result = signal(
        run(
            engine,
            f.fill(8803, "link_l_11", price=None, minutes=5, markers=("level_unresolved_chart",), uncertainties=(Uncertainty(kind="level_unresolved_chart", detail="entry: not read"),)),
        )
    )
    projected = wire([result])[0]
    assert result.execution == "limit" and projected["support"] == "informational" and projected["representative_price"] == 8.526
    assert [(level["price"], level["share"], level["origin"]) for level in projected["levels"]] == [(8.526, 1.0, "chart")]
    assert "level_unresolved_chart" not in result.markers and result.uncertainties == ()
    deal = engine.deals["link_l_11"]
    assert deal.status == "open" and deal.entries[0].state == "filled" and deal.entries[0].fill_provenance == "reported"


def test_a_fill_that_names_no_price_over_several_open_pendings_leaves_the_level_unresolved() -> None:
    """The setter's reading of RES-4 (MUSA-14): one open pending names the level a price-less fill filled;
    several do not — which of them filled is not said and the ledger does not choose. The level stays
    unresolved with its marker and an entry that says why, while every pending is filled all the same
    (LEDGER-2: a fill report on a deferred deal opens the position) and the next message acts on it."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True))
    unffactored = f.fill(8743, "btc_l_23", price=None, minutes=7)
    unfactored = unffactored.model_copy(update={"levels": (entry(None),), "markers": ("level_unresolved_chart",), "uncertainties": (Uncertainty(kind="level_unresolved_chart", detail="entry: not read"),)})
    result = signal(run(engine, unfactored))

    projected = wire([result])[0]
    assert result.execution == "limit" and result.ledger_state == "open"
    assert [(level["price"], level["role"], level["origin"]) for level in projected["levels"]] == [(None, "entry", "chart")], "no pending is chosen: the level stays unresolved"
    assert "level_unresolved_chart" in result.markers and [entry.kind for entry in result.uncertainties] == ["level_unresolved_chart"]
    assert any("2 open pendings" in note for note in result.notes), result.notes
    assert projected["representative_price"] is None and projected["support"] == "informational"  # type: ignore[comparison-overlap]
    deal = engine.deals["btc_l_23"]
    assert deal.status == "open" and [entry_.state for entry_ in deal.entries] == ["filled", "filled"], "the pendings are filled all the same"
    take = signal(run(engine, f.plan(8744, "btc_l_23", change="set", prices=["97000"], minutes=8)))
    assert take.ledger_state == "open", "the next message acts on the open position"


def test_cancel_and_market_entry_in_one_message_keep_the_order_cancel_entry_plan_8752() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8714, "chz_l_4", entry_price="0.06", takes=["0.07"], stop=cc("0.04")))
    results = run(
        engine,
        f.cancel(8752, "chz_l_4", prices=[None], minutes=1, timeframe="4H", markers=("level_unresolved_chart",)),
        f.fill(8752, "chz_l_4", price="0.0564", minutes=1, timeframe="4H"),
        f.plan(8752, "chz_l_4", change="set", prices=["0.0679", "0.0728"], minutes=1, timeframe="4H"),
    )
    projected = wire(results)
    assert [record["action"] for record in projected] == ["entry_cancel", "entry_filled", "take_plan_change"]
    assert all(record["timeframe"] == "4H" for record in projected)
    assert "timeframe_changed" in projected[0]["markers"], "«поменял ТФ на 4H» changes the deal's timeframe on every result of the message"
    assert [record["ledger_state"] for record in projected] == ["announced", "open", "open"]
    plan = signals(results)[2]
    assert [(fnum(level.price), level.status, level.share) for level in plan.levels] == [(0.07, "cancelled", Fraction(1)), (0.0679, "active", Fraction(1, 2)), (0.0728, "active", Fraction(1, 2))], "the plan set anew lists the take it replaced, cancelled (READY-1)"
    assert set(projected[2]["wire_notes"]) == {"level_change_cancel_place", "multi_level_single_price_slot"}


def test_a_message_whose_facts_state_another_timeframe_marks_every_result_of_it_o34() -> None:
    """O34: the timeframe change is the channel's engine's — a message whose facts are drawn on another
    timeframe than the announce's changes the deal's, and every result of the message carries
    ``timeframe_changed``, a late fill report and its take included (9056: 4H against the announce's 24H)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(9050, "xcu_l_1", entry_price="5.7971", takes=["6.0838"], stop=cc("5.5106", "24H"), timeframe="24H"))
    results = run(
        engine,
        f.fill(9056, "xcu_l_1", price="5.7971", minutes=60, stop=cc("5.5106", "4H"), timeframe="4H"),
        f.take(9056, "xcu_l_1", price="6.0838", share=half(), minutes=60, timeframe="4H"),
    )
    records = signals(results)
    assert [record.action for record in records] == ["entry_filled", "take"]
    assert all("timeframe_changed" in record.markers and record.timeframe == "4H" for record in records), "every result of the message says so"
    assert engine.deals["xcu_l_1"].timeframe == "4H"
    later = signal(run(engine, f.exit(9060, "xcu_l_1", minutes=90)))
    assert "timeframe_changed" not in later.markers and later.timeframe == "4H", "the marker belongs to the message that changed it"


# ---- duplicates and no-signals (NOSIG-1…4; LEDGER-10) -------------------------------------------------------


def test_a_duplicate_announcement_is_a_no_signal_naming_the_deal_nosig4() -> None:
    engine = DealEngine()
    f = Facts()
    first = f.announce(8865, "ton_l_9", entry_price="1.329", takes=["1.522"], stop=cc("1.135"), timeframe="4H")
    first_result = signal(run(engine, first))
    second = no_signal(run(engine, f.announce(8866, "ton_l_9", entry_price="1.329", takes=["1.522"], stop=cc("1.135"), timeframe="4H", minutes=1)))
    assert first_result.action == "entry_deferred" and second.kind == "duplicate_announcement"
    assert second.deal == "ton_l_9" and second.ledger_state == "announced"
    assert second.event_id == "export:8866#0" and engine.deals["ton_l_9"].status == "announced", "the duplicate changes nothing"


def test_an_announce_with_other_levels_under_a_live_tag_is_not_a_duplicate() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8865, "ton_l_9", entry_price="1.329", takes=["1.522"], stop=cc("1.135"), timeframe="4H"))
    result = signal(run(engine, f.announce(8866, "ton_l_9", entry_price="1.300", takes=["1.522"], stop=cc("1.135"), timeframe="4H", minutes=1)))
    assert result.action == "entry_deferred"


def test_commentary_unhandled_and_voice_yield_no_signals_carrying_the_note_nosig1_nosig2_nosig3() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005"), kind="market", timeframe="4H"))
    results = run(
        engine,
        f.commentary(8921, "neo_l_3", minutes=1, notes=("a state remark",)),
        f.unhandled(9165, minutes=2),
        f.voice(8787, minutes=3),
    )
    commentary, unhandled, voiced = (no_signal([result]) for result in results)
    assert commentary.kind == "commentary" and commentary.deal == "neo_l_3" and commentary.ledger_state == "open"
    assert unhandled.kind == "unhandled"
    assert "message_not_processed" in unhandled.markers and "message not processed" in unhandled.notes, "ignored with the note (NOSIG-2, O4)"
    assert voiced.kind == "voice_not_signal" and voiced.deal is None


def test_every_fact_of_a_message_leaves_at_least_one_record_ledger10() -> None:
    f = Facts()
    results = run(DealEngine(), f.commentary(8710), f.unhandled(8996, deal="xag_l_2"), f.voice(9284), f.commentary(9280))
    assert [result.event_id for result in results] == ["export:8710#0", "export:8996#0", "export:9284#0", "export:9280#0"]


# ---- markers pass through (FACT-19) ----------------------------------------------------------------------


def test_fact_markers_and_uncertainties_are_carried_onto_the_results_of_the_fact_fact19() -> None:
    engine = DealEngine()
    f = Facts()
    result = signal(
        run(
            engine,
            f.announce(
                8808,
                "hype_s_1",
                entry_price="26.42",
                takes=["21.17", "16.611"],
                stop=cc("36.21"),
                kind="market",
                side="short",
                symbol="HYPE",
                flags=["hedge"],
                uncertainties=(Uncertainty(kind="entry_kind_not_stated", detail="«Хэдж-шорт» names no entry word"),),
            ),
        )
    )
    assert result.uncertainties[0].kind == "entry_kind_not_stated" and result.flags == ("hedge",)
    run(engine, f.announce(9086, "x_l_1", entry_price="1.0", takes=["1.5"], stop=cc("0.9"), kind="market", symbol="X"))
    take_result = signal(run(engine, f.take(9087, "x_l_1", price="1.5", share=percent("50"), minutes=1)))
    assert take_result.share is not None and take_result.share.of_original == Fraction(1, 2), "«50%» is an explicit share of the original (FACT-12)"


def test_the_builder_makes_what_the_contract_names() -> None:
    assert Scope(kind="all_open_pendings", excludes=("commodities",)).excludes == ("commodities",)
    assert ShareOfOriginal(fraction=Fraction(1, 3)).fraction == Fraction(1, 3)
    assert entry("1.0").role == "entry" and zone("1.0").role == "zone" and take("1.0").role == "take" and bu().basis == "breakeven"
    assert fnum(Decimal("0.5")) == 0.5 and fnum(Fraction(1, 4)) == 0.25
