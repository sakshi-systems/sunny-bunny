"""The ledger's rules for messages under tags it knows partly: bulk scopes, tag reuse, unborn deals (LEDGER-5, LEDGER-8, LEDGER-10, LEDGER-12; RES-1, RES-12; NOSIG-8; O7, O14, O16, O22, O23, O32, O33)."""

from __future__ import annotations

from fractions import Fraction

from fact_builder import Facts, cc, half, no_signal, run, signal, signals, wire

from analyst.domain.channel import DealEngine, Scope, Stop
from analyst.domain.signals.results import NoSignal, SignalResult
from analyst.domain.signals.vocabulary import IMPORTANT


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
    assert record.quote == "USDT" and record.importance is None, "the ledger learned the channel's quote and every target was concrete (O33)"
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
    assert record.importance == IMPORTANT and projected[0]["importance"] == "important", "a named tag the engine never saw born: logged as important (O33)"
    assert [exit_.deal for exit_ in exits] == ["dash_l_5"] and exits[0].closes_deal and projected[0]["support"] == "supported"
    assert engine.deals["zen_l_1"].status == "open" and engine.deals["dash_l_5"].status == "closed"


def test_a_bulk_exit_whose_open_longs_are_all_excepted_yields_the_scoped_record_only_8712() -> None:
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"))
    results = run(engine, f.exit(8712, side="long", scope=f.scope("all_open_longs", excludes=("zen_l_1",)), minutes=10))
    (record,) = signals(results)
    assert record.event_id == "export:8712#0" and record.scope is not None and engine.deals["zen_l_1"].status == "open"
    assert record.importance == IMPORTANT and "bulk_targets_outside_ledger" not in record.markers, "the ledger holds none of the targets: logged as important (O33)"


def test_all_open_shorts_except_the_listed_tag_exits_the_other_open_shorts_8940() -> None:
    """MUSA-14, item 6 (RES-12): a short-side bulk exit carries the scope kind of its side — the side comes from
    the scope when the fact states none — and closes the open shorts while the excepted one and every long stay."""
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8930, "btc_s_6", entry_price="60000", takes=["55000"], stop=cc("64000"), side="short", symbol="BTC", kind="market"),
        f.announce(8931, "eth_s_5", entry_price="3000", takes=["2800"], stop=cc("3200"), side="short", symbol="ETH", kind="market"),
        f.announce(8932, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"),
    )
    results = run(engine, f.exit(8940, side=None, scope=f.scope("all_open_shorts", excludes=("btc_s_6",)), minutes=10))
    record, *exits = signals(results)
    assert record.deal is None and record.side == "short" and record.scope is not None and record.scope.kind == "all_open_shorts"
    assert [exit_.deal for exit_ in exits] == ["eth_s_5"] and engine.deals["eth_s_5"].status == "closed"
    assert engine.deals["btc_s_6"].status == "open" and engine.deals["zen_l_1"].status == "open", "the long is no target of the shorts' exit"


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
    assert record.importance == IMPORTANT and record.quote is None, "no target to process and no announce to learn a quote from (O33)"


# ---- bulk instructions under O33: the learned quote and the important log ------------------------------------------------


def test_a_scoped_record_carries_the_quote_the_ledger_learned_from_the_announces_it_saw_o33() -> None:
    """RES-12 under O33: the corpus's scoped records stand at USDT — the quote the ledger learned from the
    announces it has seen (FACT-13); none when none names a quote or they disagree. A scope invents none."""
    engine = DealEngine()
    f = Facts()
    three_pendings(f, engine)
    (record, *_) = signals(run(engine, f.cancel(9046, scope=f.scope("all_open_pendings"))))
    assert record.quote == "USDT", "enj and theta name USDT; the commodity's missing quote does not count against it"
    only_commodities = DealEngine()
    run(only_commodities, f.announce(8987, "xag_l_2", entry_price="30", stop=cc("25"), symbol="XAG", commodity=True, timeframe="4H", minutes=1))
    (record, *_) = signals(run(only_commodities, f.cancel(9046, scope=f.scope("all_open_pendings"), minutes=10)))
    assert record.quote is None, "nothing to learn from: no announce named a quote"
    disagreeing = DealEngine()
    run(
        disagreeing,
        f.announce(8987, "btc_l_9", entry_price="30", stop=cc("25"), symbol="BTC", quote="USDT", minutes=1),
        f.announce(8988, "eth_l_9", entry_price="30", stop=cc("25"), symbol="ETH", quote="BTC", minutes=2),
    )
    (record, *_) = signals(run(disagreeing, f.cancel(9046, scope=f.scope("all_open_pendings"), minutes=10)))
    assert record.quote is None, "two quotes, no single one to carry"


def test_a_bulk_scope_the_text_leaves_unclear_resolves_nothing_and_is_logged_as_important_o33() -> None:
    """«если не понятно - идёт в лог как важное»: a scope of kind ``unclear`` yields its record alone,
    marked important — visible in the stream and countable — and no per-deal result; nothing is dropped."""
    engine = DealEngine()
    f = Facts()
    three_pendings(f, engine)
    unclear = Scope(kind="unclear", note="A bulk cancel whose pendings the text does not say.")
    results = run(engine, f.cancel(9001, scope=unclear, minutes=10))
    (record,) = signals(results)
    projected = wire(results)[0]
    assert record.action == "entry_cancel" and record.scope is not None and record.scope.kind == "unclear"
    assert record.importance == IMPORTANT and projected["importance"] == "important"
    assert all(deal.status == "announced" for deal in engine.deals.values()), "no target was resolved, so nothing was cancelled"
    (exit_record,) = signals(run(engine, f.exit(9002, side="long", scope=unclear, minutes=11)))
    assert exit_record.importance == IMPORTANT and engine.deals["enj_l_3"].status == "announced"
    assert "importance" not in wire(signals(run(engine, f.cancel(9003, "enj_l_3", minutes=12))))[0], "an ordinary record carries no importance"


def test_a_bulk_instruction_with_a_named_tag_never_born_processes_the_born_ones_and_logs_the_rest_o33() -> None:
    """With concrete tags everything the ledger holds is processed; a named tag never born gets its unborn-deal
    record, and the scoped record is logged as important with ``bulk_targets_outside_ledger``."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN", minutes=1))
    results = run(engine, f.exit(8734, scope=f.scope("listed_tags", tags=("zen_l_1", "dash_l_5", "h_l_1")), minutes=2))
    record, zen, *rest = results
    assert isinstance(record, SignalResult) and isinstance(zen, SignalResult)
    assert record.action == "exit" and record.importance == IMPORTANT and "bulk_targets_outside_ledger" in record.markers
    assert zen.action == "exit" and zen.deal == "zen_l_1" and zen.closes_deal
    assert all(isinstance(r, NoSignal) for r in rest)
    assert [(r.kind, r.deal) for r in rest if isinstance(r, NoSignal)] == [("unborn_deal", "dash_l_5"), ("unborn_deal", "h_l_1")], "one unborn record per named tag never born (NOSIG-8)"
    assert all("context_before_window" in r.markers and r.ledger_state == "unknown" for r in rest if isinstance(r, NoSignal))
    assert [r.event_id for r in results] == ["export:8734#0/1", "export:8734#0/2", "export:8734#0/3", "export:8734#0/4"]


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


def test_an_action_under_a_never_announced_tag_is_the_unborn_record_naming_the_cause_o32() -> None:
    """«Позиция может вестись только если она с первого сообщения существует»: an action under a tag never born
    in the engine reconstructs no position — one record names the tag, the message and the cause (NOSIG-8)."""
    engine = DealEngine()
    f = Facts()
    result = no_signal(run(engine, f.exit(8712, "sol_l_23", markers=("never_announced_deal",), side="long", symbol="SOL")))
    assert result.kind == "unborn_deal" and result.deal == "sol_l_23" and result.ledger_state == "unknown"
    assert "never_announced_deal" in result.markers and "context_before_window" not in result.markers
    assert result.event_id == "export:8712#0" and "EXIT under sol_l_23" in result.notes[0] and "O32" in result.notes[0]
    assert "sol_l_23" not in engine.deals, "nothing is reconstructed under the tag: no deal, no size, no share"


def test_a_take_under_a_tag_never_announced_yields_the_unborn_record_and_no_position_o32() -> None:
    engine = DealEngine()
    f = Facts()
    take_result = no_signal(run(engine, f.take(8702, "btc_l_22", price="97000", share=half(), side="long", symbol="BTC", quote="USDT", origin="text")))
    assert "context_before_window" in take_result.markers, "an action under an unknown tag evidences a deal whose announce lies before the window"
    assert take_result.kind == "unborn_deal" and engine.deals == {}
    stop = no_signal(run(engine, f.stop_set(8702, "btc_l_22", stop=Stop(kind="fixed", basis="breakeven", origin="text"))))
    assert stop.kind == "unborn_deal" and stop.event_id == "export:8702#1" and engine.deals == {}, "each fact of the message gets its record; no БУ is resolved"
    assert wire([take_result])[0].get("size_sp") is None and wire([take_result])[0].get("stop") is None


def test_a_change_under_a_tag_never_born_is_not_processed_o32_8774() -> None:
    engine = DealEngine()
    f = Facts()
    result = no_signal(run(engine, f.change(8774, "eth_l_19", prices=["2385", "1771"], roles="zone", size=3, side="long", symbol="ETH", quote="USDT", markers=("context_before_window",))))
    assert result.kind == "unborn_deal" and tuple(result.markers) == ("context_before_window",) and engine.deals == {}
    record = wire([result])[0]
    assert "divergences" in record and record["divergences"] == [] and "support" not in record, "no entry change, so no stop is asked of the channel (READY-7 does not arise)"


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


def test_an_announce_under_a_tag_never_born_births_it_and_the_earlier_unborn_records_stand_ledger8() -> None:
    """A tag first met through an action is unborn until an announce arrives under it; from there on it is
    born and neither standing marker describes it — least of all on the announce itself. The unborn
    records already emitted stand (RES-10); nothing is reprocessed."""
    engine = DealEngine()
    f = Facts()
    cancelled = no_signal(run(engine, f.cancel(8706, "wlfi_l_1", prices=[None], side="long", symbol="WLFI", quote="USDT", markers=("level_unresolved_chart",))))
    assert cancelled.kind == "unborn_deal" and "context_before_window" in cancelled.markers and "wlfi_l_1" not in engine.deals
    never = no_signal(run(engine, f.exit(8712, "sol_l_23", markers=("never_announced_deal",), side="long", symbol="SOL")))
    assert "never_announced_deal" in never.markers
    announced = signal(run(engine, f.announce(8800, "wlfi_l_1", entry_price="0.2", takes=["0.3"], stop=cc("0.15"), symbol="WLFI", minutes=1)))
    assert "context_before_window" not in announced.markers and "reactivated" not in announced.markers, "born, not re-activated"
    announced_sol = signal(run(engine, f.announce(8801, "sol_l_23", entry_price="120", takes=["140"], stop=cc("90"), symbol="SOL", minutes=2)))
    assert "never_announced_deal" not in announced_sol.markers and announced_sol.size_sp == 1
    after = signal(run(engine, f.cancel(8802, "wlfi_l_1", minutes=3)))
    assert "context_before_window" not in after.markers and "withdrawn" in after.markers, "nor on the results that follow"
    assert set(engine.deals) == {"wlfi_l_1", "sol_l_23"}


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
