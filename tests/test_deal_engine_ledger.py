"""The ledger's rules for messages under tags it knows partly: bulk scopes, tag reuse, relative deals (LEDGER-5, LEDGER-8, LEDGER-10, LEDGER-12; RES-1, RES-12; O7, O14, O16, O22, O23)."""

from __future__ import annotations

from fractions import Fraction

from fact_builder import Facts, cc, half, run, signal, signals, wire

from analyst.domain.channel import DealEngine, Stop


def fixed_bu() -> Stop:
    """БУ stated without a price: the engine resolves it at the entry (FACT-15)."""
    return Stop(kind="fixed", basis="breakeven", price=None, origin="text")


def three_pendings(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8987, "xag_l_2", entry_price="30", stop=cc("25"), symbol="XAG", commodity=True, timeframe="4H"),
        f.announce(9024, "enj_l_3", entry_price="0.2", stop=cc("0.15"), symbol="ENJ", timeframe="4H"),
        f.announce(9025, "theta_l_5", entry_price="1.5", stop=cc("1.2"), symbol="THETA", timeframe="4H"),
    )


def test_all_open_pendings_except_commodities_resolve_against_the_ledger_o23_9001() -> None:
    engine = DealEngine()
    f = Facts()
    three_pendings(f, engine)
    results = run(engine, f.cancel(9001, scope=f.scope("all_open_pendings", excludes=("commodities",)), minutes=10))
    record, *cancels = signals(results)
    projected = wire(results)
    assert record.action == "entry_cancel" and record.deal is None and record.scope is not None
    assert record.scope.kind == "all_open_pendings" and record.scope.excludes == ("commodities",)
    assert record.ledger_state == "unknown" and record.execution is None and projected[0]["wire_notes"] == ["cancel_not_carryable"]
    assert [cancel.deal for cancel in cancels] == ["enj_l_3", "theta_l_5"], "every pending the ledger holds open, minus the commodity deal (LEDGER-12, O23)"
    assert all("withdrawn" in cancel.markers and cancel.ledger_state == "announced" for cancel in cancels)
    assert engine.deals["xag_l_2"].status == "announced" and engine.deals["enj_l_3"].status == "withdrawn"
    assert "bulk_targets_outside_ledger" not in record.markers


def test_all_open_pendings_without_exception_cancels_everything_9046() -> None:
    engine = DealEngine()
    f = Facts()
    three_pendings(f, engine)
    results = run(engine, f.cancel(9046, scope=f.scope("all_open_pendings"), minutes=10))
    record, *cancels = signals(results)
    assert record.scope is not None and record.scope.excludes == () and [cancel.deal for cancel in cancels] == ["xag_l_2", "enj_l_3", "theta_l_5"]
    assert all(engine.deals[deal].status == "withdrawn" for deal in ("xag_l_2", "enj_l_3", "theta_l_5"))


def test_a_bulk_cancel_is_resolved_against_the_latest_state_per_deal_ledger12() -> None:
    engine = DealEngine()
    f = Facts()
    three_pendings(f, engine)
    run(engine, f.cancel(9030, "enj_l_3", minutes=5))
    results = run(engine, f.cancel(9046, scope=f.scope("all_open_pendings"), minutes=10))
    record, *cancels = signals(results)
    assert [cancel.deal for cancel in cancels] == ["xag_l_2", "theta_l_5"], "a pending already cancelled is not cancelled twice"
    assert record.event_id == "export:9046#0/1" and [c.event_id for c in cancels] == ["export:9046#0/2", "export:9046#0/3"], "numbered /n (RES-1)"


def test_all_open_longs_except_the_listed_tags_exits_the_rest_o7_8712() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"),
        f.announce(8705, "dash_l_5", entry_price="84.40", takes=["117.30"], stop=cc("51.29"), kind="market", symbol="DASH"),
    )
    results = run(engine, f.exit(8712, side="long", scope=f.scope("all_open_longs", excludes=("bnb_l_19", "zen_l_1")), minutes=10))
    record, *exits = signals(results)
    projected = wire(results)
    assert record.deal is None and record.side == "long" and record.execution == "market" and record.closes_deal and record.ledger_state == "unknown"
    assert record.scope is not None and record.scope.excludes == ("bnb_l_19", "zen_l_1")
    assert "bulk_targets_outside_ledger" in record.markers, "bnb_l_19 was never announced in the observations: flagged, never invented (LEDGER-12)"
    assert [exit_.deal for exit_ in exits] == ["dash_l_5"] and exits[0].closes_deal and projected[0]["support"] == "supported"
    assert engine.deals["zen_l_1"].status == "open" and engine.deals["dash_l_5"].status == "closed"


def test_a_bulk_exit_whose_open_longs_are_all_excepted_yields_the_scoped_record_only_8712() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"))
    results = run(engine, f.exit(8712, side="long", scope=f.scope("all_open_longs", excludes=("zen_l_1",)), minutes=10))
    (record,) = signals(results)
    assert record.event_id == "export:8712#0" and record.scope is not None and engine.deals["zen_l_1"].status == "open"


def test_listed_tags_exit_each_tag_with_the_ledgers_state_of_it_9164() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(9100, "icp_l_4", entry_price="5", stop=cc("4"), symbol="ICP", timeframe="4H"),
        f.announce(9101, "fil_l_4", entry_price="0.3", takes=["0.4"], stop=cc("0.25"), kind="market", symbol="FIL", timeframe="4H"),
        f.announce(9102, "atom_l_5", entry_price="2", takes=["3"], stop=cc("1.5"), kind="market", symbol="ATOM", timeframe="4H"),
    )
    run(engine, f.take(9162, "fil_l_4", price="0.4", share=half(), minutes=1))
    results = run(engine, f.exit(9164, scope=f.scope("listed_tags", tags=("icp_l_4", "fil_l_4", "atom_l_5")), minutes=2))
    record, icp, fil, atom = signals(results)
    assert record.scope is not None and record.scope.tags == ("icp_l_4", "fil_l_4", "atom_l_5") and record.deal is None
    assert "ledger_no_open_position" in icp.markers and icp.ledger_state == "announced", "a deferred announce never reported filled"
    assert fil.share is not None and fil.share.of_original == Fraction(1, 2) and fil.share.of_free_remaining == 1 and fil.ledger_state == "open"
    assert atom.share is not None and atom.share.of_original == 1 and atom.ledger_state == "open" and "ledger_no_open_position" not in atom.markers
    assert all(exit_.closes_deal for exit_ in (icp, fil, atom)) and all(engine.deals[tag].status == "closed" for tag in ("icp_l_4", "fil_l_4", "atom_l_5"))


def test_a_bulk_instruction_that_resolves_to_no_deal_still_yields_its_scoped_record_ledger10() -> None:
    engine = DealEngine()
    f = Facts()
    results = run(engine, f.cancel(9001, scope=f.scope("all_open_pendings", excludes=("commodities",))))
    (record,) = signals(results)
    assert record.event_id == "export:9001#0" and record.deal is None and record.ledger_state == "unknown"


def test_a_message_under_a_closed_tag_is_never_forbidden_and_is_flagged_ledger5() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(9010, "eth_l_19", entry_price="2500", takes=["3000"], stop=cc("2000"), kind="market", symbol="ETH"),
        f.exit(9011, "eth_l_19", minutes=1),
    )
    stop = signal(run(engine, f.stop_set(9020, "eth_l_19", stop=fixed_bu(), minutes=2)))
    assert stop.action == "stop_set" and "tag_of_closed_deal" in stop.markers and stop.ledger_state == "closed"
    exit_again = signal(run(engine, f.exit(9021, "eth_l_19", minutes=3)))
    assert "ledger_redundant_close" in exit_again.markers and "tag_of_closed_deal" not in exit_again.markers, "a close on the closed deal itself is the redundant close (LEDGER-6)"


def test_never_announced_deal_is_carried_and_the_first_close_marks_the_ledger_ledger8() -> None:
    engine = DealEngine()
    f = Facts()
    result = signal(run(engine, f.exit(8712, "sol_l_23", markers=("never_announced_deal",), side="long", symbol="SOL")))
    assert "never_announced_deal" in result.markers and "context_before_window" not in result.markers
    assert result.ledger_state == "announced" and "ledger_no_open_position" in result.markers and result.size_sp is None
    assert engine.deals["sol_l_23"].never_announced and not engine.deals["sol_l_23"].context_before_window


def test_context_before_window_is_derived_when_the_first_fact_evidences_a_live_deal_ledger8() -> None:
    engine = DealEngine()
    f = Facts()
    take_result = signal(run(engine, f.take(8702, "btc_l_22", price="97000", share=half(), side="long", symbol="BTC", quote="USDT", origin="text")))
    assert "context_before_window" in take_result.markers and take_result.ledger_state == "open" and take_result.size_sp is None
    assert take_result.position_size_sp is None and "ledger_no_open_position" not in take_result.markers
    assert engine.deals["btc_l_22"].remaining == Fraction(1, 2) and engine.deals["btc_l_22"].allocated is None, "a relative 1.0 of an unknown position"


def test_a_change_under_a_relative_deal_evidences_a_position_when_its_levels_are_zones_8774() -> None:
    engine = DealEngine()
    f = Facts()
    result = signal(run(engine, f.change(8774, "eth_l_19", prices=["2385", "1771"], roles="zone", size=3, side="long", symbol="ETH", quote="USDT", markers=("context_before_window",))))
    assert result.ledger_state == "open" and "context_before_window" in result.markers and "no_stop_in_channel" not in result.markers
    assert "broker_requires_stop" not in [d.marker for d in result.divergences], "an unknown stop is not a missing one (READY-7)"
    assert result.size_sp == 3 and [level.share for level in result.levels] == [Fraction(1, 2), Fraction(1, 2)]


def test_the_ledger_records_the_facts_applied_per_deal_and_the_messages_that_fed_them() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")),
        f.change(8701, "pepe_l_25", prices=["0.005999"], minutes=5),
    )
    deal = engine.deals["pepe_l_25"]
    assert deal.fact_ids == ["export:8700#0", "export:8701#0"]
    assert [fact.id for fact in engine.journal] == ["export:8700#0", "export:8701#0"]
    snapshot = engine.deals["pepe_l_25"]
    snapshot.entries[0].state = "filled"
    assert engine.deals["pepe_l_25"].entries[0].state == "cancelled", "a snapshot is a copy, not the ledger"


def test_an_announce_under_a_relatively_tracked_tag_clears_the_standing_markers_ledger8() -> None:
    """A tag tracked relatively until an announce arrives under it is announced from there on: neither
    standing marker of LEDGER-8 describes the deal any more — least of all on the announce itself."""
    engine = DealEngine()
    f = Facts()
    cancelled = signal(run(engine, f.cancel(8706, "wlfi_l_1", prices=[None], side="long", symbol="WLFI", quote="USDT", markers=("level_unresolved_chart",))))
    assert "context_before_window" in cancelled.markers and engine.deals["wlfi_l_1"].context_before_window
    never = signal(run(engine, f.exit(8712, "sol_l_23", markers=("never_announced_deal",), side="long", symbol="SOL")))
    assert "never_announced_deal" in never.markers
    announced = signal(run(engine, f.announce(8800, "wlfi_l_1", entry_price="0.2", takes=["0.3"], stop=cc("0.15"), symbol="WLFI", minutes=1)))
    assert "context_before_window" not in announced.markers and "reactivated" in announced.markers
    announced_sol = signal(run(engine, f.announce(8801, "sol_l_23", entry_price="120", takes=["140"], stop=cc("90"), symbol="SOL", minutes=2)))
    assert "never_announced_deal" not in announced_sol.markers and announced_sol.size_sp == 1
    assert not engine.deals["wlfi_l_1"].context_before_window and not engine.deals["sol_l_23"].never_announced
    after = signal(run(engine, f.cancel(8802, "wlfi_l_1", minutes=3)))
    assert "context_before_window" not in after.markers, "nor on the results that follow"


def test_an_entry_change_under_a_withdrawn_deal_reactivates_it_ledger1() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08"), symbol="DUSK"), f.cancel(8716, "dusk_l_4", minutes=1))
    assert engine.deals["dusk_l_4"].status == "withdrawn"
    changed = signal(run(engine, f.change(8720, "dusk_l_4", prices=["0.14"], minutes=2, symbol="DUSK")))
    assert changed.ledger_state == "announced" and "reactivated" in changed.markers and "withdrawn" not in changed.markers
    deal = engine.deals["dusk_l_4"]
    assert deal.status == "announced" and [entry.state for entry in deal.entries] == ["cancelled", "pending"]
    filled = signal(run(engine, f.fill(8721, "dusk_l_4", price="0.14", minutes=3)))
    assert filled.ledger_state == "open" and filled.size_sp == 1


def test_the_flags_belong_to_the_announce_results_and_no_close_carries_them_fact16() -> None:
    engine = DealEngine()
    f = Facts()
    announced = signal(run(engine, f.announce(8808, "hype_s_1", entry_price="26.42", takes=["21.17", "16.611"], stop=cc("36.21"), kind="market", side="short", symbol="HYPE", flags=["hedge"])))
    assert announced.flags == ("hedge",)
    closed = signal(run(engine, f.exit(8811, "hype_s_1", minutes=1)))
    assert closed.flags == () and closed.side == "short", "as the corpus's hedge-short exits (8811, 8937–8939), which carry no flags field"
