"""Tombstones and retractions: what a deleted message closes and what a retraction rebuilds (OBS-3, OBS-4; FACT-8; LEDGER-6, LEDGER-14; NOSIG-7; RES-2, RES-10; O26, O29)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

from fact_builder import (
    T0,
    Facts,
    bu,
    cc,
    fixed,
    half,
    no_signal,
    run,
    signal,
    signals,
    third,
    wire,
)

from analyst.domain.channel import (
    DealAnnounce,
    DealEngine,
    Retraction,
    ShareOfRemainder,
    SourceReference,
    Take,
)
from analyst.domain.signals import NoSignal


def zen_open(f: Facts, engine: DealEngine) -> None:
    """The end state of ``announce-market-8704``: zen_l_1 holds an open market position of 1 СП."""
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN", timeframe="1D"))


def test_a_tombstone_closes_the_open_position_traced_to_the_message_o29_ledger14() -> None:
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    tombstone_at = T0 + timedelta(hours=1)
    results = run(engine, f.deleted(8704, at=tombstone_at))
    result = signals(results)[0]
    projected = wire(results)[0]
    assert result.action == "exit" and result.deal == "zen_l_1" and result.closes_deal
    assert result.execution == "unsettled" and projected["wire_notes"] == ["execution_type_unsettled"] and projected["support"] == "unsupported"
    assert "source_message_deleted" in result.markers and result.levels == () and projected["representative_price"] is None, "the source gives no price (O8)"
    assert result.share is not None and result.share.of_original == 1 and result.share.of_free_remaining == 1
    assert result.ledger_state == "open" and result.position_size_sp == 0 and result.size_sp == 1
    assert result.source.observed_at == tombstone_at and projected["observed_at"] == tombstone_at.strftime("%Y-%m-%dT%H:%M:%SZ"), "at the tombstone's time, never backdated (OBS-4, O26)"
    deal = engine.deals["zen_l_1"]
    assert deal.status == "closed" and deal.remaining == 0 and [take.state for take in deal.takes] == ["cancelled"], "the remaining take is cancelled"
    log = engine.delete_log
    assert len(log) == 1 and log[0].message_id == 8704 and log[0].deals == ("zen_l_1",) and log[0].closed == ("zen_l_1",)


def test_a_close_under_the_tag_after_the_delete_is_a_redundant_close_ledger6() -> None:
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    run(engine, f.deleted(8704, at=T0 + timedelta(hours=1)))
    later = signal(run(engine, f.exit(8734, "zen_l_1", minutes=60)))
    assert "ledger_redundant_close" in later.markers and later.ledger_state == "closed"


def test_a_tombstone_for_a_withdrawn_deal_is_logged_and_closes_nothing_nosig7() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8700, "wlfi_l_1", entry_price="1.0", takes=["1.5"], stop=cc("0.8"), symbol="WLFI", timeframe="4H"),
        f.cancel(8706, "wlfi_l_1", minutes=1),
    )
    logged = no_signal(run(engine, f.deleted(8706, at=T0 + timedelta(hours=2))))
    assert logged.kind == "message_deleted"
    assert logged.deal == "wlfi_l_1" and logged.ledger_state == "withdrawn"
    deal = engine.deals["wlfi_l_1"]
    assert deal.status == "withdrawn" and [entry.state for entry in deal.entries] == ["cancelled"], "nothing is restored: the cancelled pending is not revived (OBS-2, RES-10)"
    assert engine.delete_log[0].closed == () and wire([logged])[0].get("execution") is None


def test_a_tombstone_whose_deal_holds_only_pendings_withdraws_the_blueprint_o40() -> None:
    """«отложка, которая ещё не исполнилась - это блюпринт позиции. Про это писал.» (O40): a deleted message whose
    deal holds no open position but an unfilled pending has it withdrawn — the blueprint is deleted with the
    message — and the delete is logged on the cancel result (LEDGER-14). The pending carries no price on it, as
    on any cancel (O30)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")))
    results = run(engine, f.deleted(8700, at=T0 + timedelta(hours=1)))
    (withdrawal,) = signals(results)
    assert len(results) == 1 and withdrawal.action == "entry_cancel" and withdrawal.deal == "pepe_l_25" and withdrawal.ledger_state == "announced"
    assert {"withdrawn", "source_message_deleted"} <= set(withdrawal.markers) and not withdrawal.closes_deal, "the withdraw it causes, recorded at that instant"
    assert [(level.role, level.price, level.status) for level in withdrawal.levels] == [("entry", None, "cancelled")], "the pending, cancelled and unpriced (O30)"
    record = wire(results)[0]
    assert record["execution"] is None and record["representative_price"] is None and record["observed_at"] == (T0 + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    deal = engine.deals["pepe_l_25"]
    assert deal.status == "withdrawn" and [entry.state for entry in deal.entries] == ["cancelled"] and not deal.open_pendings
    log = engine.delete_log[0]
    assert log.message_id == 8700 and log.deals == ("pepe_l_25",) and log.closed == () and log.withdrawn == ("pepe_l_25",)
    again = no_signal(run(engine, f.deleted(8700, at=T0 + timedelta(hours=2))))
    assert again.kind == "message_deleted" and again.ledger_state == "withdrawn", "nothing is left to withdraw: the delete is logged and nothing else is emitted (NOSIG-7)"
    assert len(engine.delete_log) == 2 and engine.delete_log[1].withdrawn == ()


def test_a_delete_reaches_every_deal_the_message_fed_whatever_the_message_said_o40() -> None:
    """The reach of LEDGER-14 (the review's note on O40): the rule is asked of the deals a deleted message fed,
    whatever the message said. A deleted «снял отложку» of one of two pendings withdraws the one that still stood
    and restores nothing — the cancelled one stays cancelled; a deleted stop set before the fill withdraws the
    announce's pending. Each is one `entry_cancel` carrying `withdrawn` and `source_message_deleted` — the record
    a consumer cancels on."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8700, "pepe_l_25", zones=["0.006244", "0.006000"], takes=["0.008815"], stop=cc("0.00372"), size=2))
    (cancel,) = signals(run(engine, f.cancel(8701, "pepe_l_25", prices=["0.006000"], minutes=1)))
    assert cancel.action == "entry_cancel" and engine.deals["pepe_l_25"].status == "announced"
    assert {entry.level.price: entry.state for entry in engine.deals["pepe_l_25"].entries} == {Decimal("0.006244"): "pending", Decimal("0.006000"): "cancelled"}
    (withdrawal,) = signals(run(engine, f.deleted(8701, at=T0 + timedelta(hours=1))))
    assert withdrawal.action == "entry_cancel" and withdrawal.ledger_state == "announced" and {"withdrawn", "source_message_deleted"} <= set(withdrawal.markers)
    assert [(level.role, level.price, level.status) for level in withdrawal.levels] == [("zone", None, "cancelled")], "the pending that still stood, and only it, at no price (O30)"
    assert engine.deals["pepe_l_25"].status == "withdrawn" and [entry.state for entry in engine.deals["pepe_l_25"].entries] == ["cancelled", "cancelled"]

    engine = DealEngine()
    run(engine, f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")), f.stop_set(8702, "pepe_l_25", stop=bu(), minutes=1))
    assert engine.deals["pepe_l_25"].status == "announced", "a stop set before the fill leaves the pending standing"
    (withdrawal,) = signals(run(engine, f.deleted(8702, at=T0 + timedelta(hours=1))))
    assert withdrawal.action == "entry_cancel" and {"withdrawn", "source_message_deleted"} <= set(withdrawal.markers)
    assert engine.deals["pepe_l_25"].status == "withdrawn" and engine.delete_log[0].withdrawn == ("pepe_l_25",)


def test_a_delete_that_closes_an_open_position_leaves_the_unfilled_pending_standing_o46() -> None:
    """The owner gate's third reading, left standing under O46 («пусть остаётся как есть или сам реши.» — the team's
    reading, `derived`, not his ruling): a deleted message of a deal that already holds an open position and still
    an unfilled pending — here a second zone an add placed and nothing filled. O29 closes the position; the pending
    is not withdrawn with the message — O40 reaches a deal that holds no open position — it stays, as any final
    close leaves it. One `exit` carrying `source_message_deleted` and no `entry_cancel`, whether the tombstone
    falls on the announce or on the message that placed the pending itself; the delete's log names the close and
    no withdrawal."""
    standing = [(Decimal("0.006244"), "filled"), (Decimal("0.006000"), "pending")]

    def open_with_a_pending(f: Facts) -> DealEngine:
        engine = DealEngine()
        run(
            engine,
            f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")),
            f.fill(8703, "pepe_l_25", price="0.006244", minutes=1),
            f.add(8704, "pepe_l_25", zones=["0.006000"], minutes=2),
        )
        deal = engine.deals["pepe_l_25"]
        assert deal.status == "open" and [(entry.level.price, entry.state) for entry in deal.entries] == standing, "an open position, and a second zone not filled"
        return engine

    for deleted in (8700, 8704):
        f = Facts()
        engine = open_with_a_pending(f)
        results = run(engine, f.deleted(deleted, at=T0 + timedelta(hours=1)))
        (close,) = signals(results)
        assert len(results) == 1 and close.action == "exit" and close.closes_deal and close.execution == "unsettled"
        assert "source_message_deleted" in close.markers, "O29: the position closes at the tombstone, and the delete is logged on the close"
        deal = engine.deals["pepe_l_25"]
        assert deal.status == "closed" and [(entry.level.price, entry.state) for entry in deal.entries] == standing, "O46: the unfilled pending is not withdrawn with the message — it stays, as after any final close"
        assert [entry.level.price for entry in deal.open_pendings] == [Decimal("0.006000")] and [take.state for take in deal.takes] == ["cancelled"]
        assert engine.delete_log[0].closed == ("pepe_l_25",) and engine.delete_log[0].withdrawn == (), "logged on the close; nothing is withdrawn"

    f = Facts()
    engine = open_with_a_pending(f)
    (final_close,) = signals(run(engine, f.exit(8710, "pepe_l_25", minutes=3)))
    assert final_close.closes_deal and [(entry.level.price, entry.state) for entry in engine.deals["pepe_l_25"].entries] == standing, "as any final close leaves it"


def test_a_tombstone_for_a_deal_already_withdrawn_logs_and_withdraws_nothing_nosig7() -> None:
    """A deal whose pendings another message already cancelled holds none to withdraw: the delete is logged and
    nothing but the no-signal is emitted (NOSIG-7)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")), f.cancel(8701, "pepe_l_25", minutes=1))
    logged = no_signal(run(engine, f.deleted(8700, at=T0 + timedelta(hours=2))))
    assert logged.kind == "message_deleted" and logged.ledger_state == "withdrawn" and engine.delete_log[0].withdrawn == ()


def test_a_message_that_fed_several_deals_closes_each_open_one_as_its_own_result_o29() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8833, "btc_s_6", entry_price="68450", takes=["55100"], stop=cc("82100"), kind="market", side="short", symbol="BTC", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "eth_s_5", entry_price="2045", takes=["1410"], stop=cc("2690"), kind="market", side="short", symbol="ETH", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "xrp_s_2", entry_price="1.3466", takes=["0.9575"], stop=cc("1.7455"), kind="market", side="short", symbol="XRP", timeframe="1D", flags=["hedge"], size=1),
    )
    results = run(engine, f.deleted(8833, at=T0 + timedelta(hours=1)))
    closes = signals(results)
    assert [close.deal for close in closes] == ["btc_s_6", "eth_s_5", "xrp_s_2"], "one close per open position the deleted message fed, in the text's order (FACT-17)"
    assert [close.size_sp for close in closes] == [3, 3, 1] and [close.event_id for close in closes] == ["export:8833#3/1", "export:8833#3/2", "export:8833#3/3"]
    assert all(close.execution == "unsettled" and "source_message_deleted" in close.markers and close.closes_deal for close in closes)
    assert all(close.flags == () and close.side == "short" for close in closes), "the hedge flag belongs to the announce results, as the corpus's closes carry none (FACT-16)"
    assert engine.delete_log[0].closed == ("btc_s_6", "eth_s_5", "xrp_s_2")
    later = signals(run(engine, f.exit(8937, "btc_s_6", minutes=60)))[0]
    assert "ledger_redundant_close" in later.markers


def test_a_delete_of_a_message_whose_deals_are_partly_closed_closes_only_the_open_ones_nosig7() -> None:
    """The mixed shape of NOSIG-7: several deals fed by the deleted message, some already closed at
    the tombstone — each open one closes as its own result, the closed ones get neither a result nor
    a log of their own, and the delete is logged once, on the close results."""
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8705, "dash_l_5", entry_price="84.40", takes=["117.30"], stop=cc("51.29"), kind="market", symbol="DASH", minutes=1),
        f.announce(8734, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN", minutes=2),
        f.exit(8734, "dash_l_5", minutes=2),
    )
    assert engine.deals["dash_l_5"].status == "closed" and engine.deals["zen_l_1"].status == "open"
    results = run(engine, f.deleted(8734, at=T0 + timedelta(hours=1)))
    closes = signals(results)
    assert [close.deal for close in closes] == ["zen_l_1"] and "source_message_deleted" in closes[0].markers
    assert not [r for r in results if isinstance(r, NoSignal)], "no message_deleted no-signal accompanies a close"
    assert len(engine.delete_log) == 1 and engine.delete_log[0].deals == ("zen_l_1", "dash_l_5") and engine.delete_log[0].closed == ("zen_l_1",), "logged once"


def test_a_bulk_exit_that_fed_several_deals_is_traced_by_its_tombstone() -> None:
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        f.announce(8734, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"),
        f.announce(8735, "dash_l_5", entry_price="84.40", takes=["117.30"], stop=cc("51.29"), kind="market", symbol="DASH"),
    )
    run(engine, f.exit(8736, scope=f.scope("listed_tags", tags=("zen_l_1",)), minutes=1))
    run(engine, f.announce(8740, "h_l_1", entry_price="1", takes=["1.5"], stop=cc("0.8"), kind="market", symbol="H"))
    run(engine, f.exit(8741, scope=f.scope("all_open_longs", excludes=("dash_l_5",)), minutes=2))
    results = run(engine, f.deleted(8741, at=T0 + timedelta(hours=1)))
    assert signals(results) == [], "every deal the bulk exit fed was closed by it: nothing open traces to the message"
    logged = no_signal(results)
    assert logged.deal == "h_l_1" and logged.ledger_state == "closed"
    second = no_signal(run(engine, f.deleted(8741, at=T0 + timedelta(hours=2))))
    assert second.kind == "message_deleted" and len(engine.delete_log) == 2


def test_a_tombstone_for_a_message_that_fed_nothing_is_logged_and_yields_the_no_signal() -> None:
    engine = DealEngine()
    f = Facts()
    logged = no_signal(run(engine, f.deleted(9999, at=T0 + timedelta(hours=1))))
    assert logged.kind == "message_deleted" and logged.deal is None and logged.ledger_state is None
    assert engine.delete_log[0].deals == () and logged.event_id == "export:9999#0"
    run(engine, f.commentary(9000))
    again = no_signal(run(engine, f.deleted(9000, at=T0 + timedelta(hours=1))))
    assert again.kind == "message_deleted" and again.deal is None, "a non-deal message fed no deal"


def test_the_close_of_a_tombstone_is_emitted_at_its_own_time_and_never_backdated_o26() -> None:
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    at = T0 + timedelta(hours=1)
    (result,) = run(engine, f.deleted(8704, at=at))
    assert result.source.observed_at == at and result.source.sent_at is None and result.source.message_id == 8704


# ---- retractions (FACT-8) ----------------------------------------------------------------------------------


def vet_neo(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), symbol="VET", timeframe="4H"),
        f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), kind="market", symbol="NEO", timeframe="4H"),
        f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1),
        f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1),
    )


def test_a_retraction_drops_the_earlier_messages_facts_and_applies_the_replacements_8920() -> None:
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    emitted_before = [fact.id for fact in engine.journal]
    assert engine.deals["neo_l_3"].remaining == Fraction(1, 2)
    results = run(
        engine,
        f.retract(
            8920,
            withdraws=8915,
            withdraws_deal="neo_l_3",
            deal="vet_l_5",
            minutes=2,
            reply_to=8915,
            replacements=(
                f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=2),
                f.stop_set(8920, "vet_l_5", stop=bu(), minutes=2),
            ),
        ),
    )
    record = signal(results)
    assert record.action == "retraction" and record.ledger_state == "unknown" and wire(results)[0]["support"] == "informational"
    assert record.retraction is not None and record.retraction.withdraws_message_id == 8915 and record.retraction.withdraws_deal == "neo_l_3"
    replacements = record.retraction.replacement_results
    signals_only = signals(replacements)
    assert len(replacements) == 2 and len(signals_only) == 2, "both replacements are position results"
    assert [r.action for r in signals_only] == ["take", "stop_set"] and all(r.deal == "vet_l_5" for r in signals_only)
    assert signals_only[0].ledger_state == "announced" and "ledger_no_open_position" in signals_only[0].markers, "vet_l_5's deferred was never reported filled"
    assert signals_only[1].ledger_state == "open" and signals_only[1].stop is not None and float(signals_only[1].stop.price or 0) == 0.006809
    assert [r.event_id for r in signals_only] == ["export:8920#0.1", "export:8920#0.2"]
    assert engine.deals["neo_l_3"].remaining == 1 and engine.deals["neo_l_3"].status == "open", "8915's facts are gone from the ledger"
    assert engine.deals["vet_l_5"].remaining == Fraction(1, 2) and engine.deals["vet_l_5"].status == "open"
    assert [fact.id for fact in engine.journal][: len(emitted_before) - 2] == emitted_before[: len(emitted_before) - 2]
    assert "export:8915#0" not in engine.deals["neo_l_3"].fact_ids and engine.deals["neo_l_3"].fact_ids == ["export:8840#0"]


def test_a_retraction_keeps_the_facts_that_came_between_the_withdrawn_message_and_it_in_order_fact8() -> None:
    """The replacements take the withdrawn message's place: the ledger is rebuilt «as if the corrected
    message had been posted», and what the channel reported after it replays on top (the fill stands)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(1, "x_l_1", entry_price="10", takes=["12"], stop=cc("9", "1D"), symbol="X"))
    filled = signal(run(engine, f.fill(2, "x_l_1", price="10", minutes=1)))
    assert filled.ledger_state == "open" and engine.deals["x_l_1"].status == "open", "the fill report stands in the stream"
    record = signal(
        run(
            engine,
            f.retract(
                3,
                withdraws=1,
                withdraws_deal="x_l_1",
                deal="x_l_1",
                minutes=2,
                replacements=(f.announce(3, "x_l_1", entry_price="9.5", takes=["13"], stop=cc("8", "1D"), symbol="X", minutes=2),),
            ),
        )
    )
    deal = engine.deals["x_l_1"]
    assert deal.status == "open" and deal.allocated == 1 and deal.position_sp == 1, "the fill the channel reported is not lost"
    assert not deal.context_before_window and not deal.never_announced, "the corrected announce is the deal's first fact"
    assert [entry.price for entry in deal.entries if entry.level.price is not None][0] == Decimal("9.5") and deal.entries[0].state == "filled", "the corrected entry, filled by the reported fill"
    assert [take.level.price for take in deal.takes] == [Decimal("13")] and deal.stop is not None and deal.stop.price == Decimal("8"), "the corrected plan and stop"
    assert [fact.id for fact in engine.journal][:2] == ["export:3#0.1", "export:2#0"], "the replacement sits where the withdrawn announce sat"
    assert record.retraction is not None
    (replacement,) = signals(record.retraction.replacement_results)
    assert len(record.retraction.replacement_results) == 1
    assert replacement.action == "entry_deferred" and replacement.source.observed_at == T0 + timedelta(minutes=2), "the replacement result keeps the retraction's own time"
    later = signal(run(engine, f.take(4, "x_l_1", price="13", minutes=3)))
    assert later.ledger_state == "open" and "ledger_no_open_position" not in later.markers and later.closes_deal


def test_the_results_emitted_before_a_retraction_stand_res10() -> None:
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    run(
        engine,
        f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", minutes=2, replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=2),)),
    )
    assert engine.deals["neo_l_3"].remaining == 1
    later = signal(run(engine, f.exit(8930, "neo_l_3", minutes=3)))
    assert later.ledger_state == "open" and later.closes_deal


def test_a_retraction_of_a_message_that_fed_nothing_leaves_the_ledger_as_it_is() -> None:
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    record = signal(run(engine, f.retract(9000, withdraws=8710, withdraws_deal="zen_l_1", deal="zen_l_1", minutes=1, replacements=(f.stop_set(9000, "zen_l_1", stop=bu(), minutes=1),))))
    assert record.retraction is not None and len(record.retraction.replacement_results) == 1
    assert engine.deals["zen_l_1"].status == "open" and engine.deals["zen_l_1"].remaining == 1


def test_a_retraction_whose_replacement_falls_under_a_tag_never_born_carries_the_unborn_record_o32() -> None:
    """LEDGER-10 across a retraction: a replacement under a tag the engine never saw born yields its unborn-deal
    record, and the retraction carries it — nothing a replacement yields is dropped (FACT-8, NOSIG-8)."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], kind="market", symbol="NEO", timeframe="4H"), f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1))
    record = signal(
        run(
            engine,
            f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", minutes=2, reply_to=8915, replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=2),)),
        )
    )
    assert record.retraction is not None and len(record.retraction.replacement_results) == 1
    (replacement,) = record.retraction.replacement_results
    assert isinstance(replacement, NoSignal) and replacement.kind == "unborn_deal" and replacement.deal == "vet_l_5" and "context_before_window" in replacement.markers
    projected = wire([record])[0]
    assert projected["retraction"]["replacement_results"][0]["action"] == "unborn_deal" and projected["retraction"]["replacement_results"][0]["ledger_state"] == "unknown"
    assert engine.deals["neo_l_3"].remaining == 1 and "vet_l_5" not in engine.deals


def test_a_revision_of_an_edited_message_withdraws_its_own_message_and_replays_the_corrected_text_o39() -> None:
    """«по исправленной. и ворнинг лог» (O39): a later revision of a message the engine already applied is a
    retraction of its own message — what the first revision's facts did is withdrawn and the corrected facts are
    replayed in their place, so the ledger's end state equals acting once on the corrected text; and the record is
    logged as important, the warning log (RES-8). The results the first revision already emitted stand in the
    stream (RES-10): the record takes their event id and is told apart by its own observed time (RES-1)."""
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    first = signal(run(engine, f.take(8702, "zen_l_1", price="12.500", share=third(), minutes=1)))
    assert engine.deals["zen_l_1"].remaining == Fraction(2, 3)
    corrected_at = T0 + timedelta(minutes=5)
    revision = signal(run(engine, f.retract(8702, withdraws=8702, withdraws_deal=None, deal=None, minutes=5, replacements=(f.take(8702, "zen_l_1", price="12.600", share=half(), minutes=5),))))
    assert revision.action == "retraction" and revision.importance == "important", "the warning log"
    assert revision.event_id == first.event_id == "export:8702#0" and revision.source.observed_at == corrected_at
    assert revision.deal == "zen_l_1" and revision.ledger_state == "unknown" and wire([revision])[0]["support"] == "informational"
    assert revision.retraction is not None and revision.retraction.withdraws_message_id == 8702 and revision.retraction.withdraws_deal == "zen_l_1", "the revision names the one deal the withdrawn facts acted under"
    (replacement,) = signals(revision.retraction.replacement_results)
    assert replacement.action == "take" and replacement.event_id == "export:8702#0.1" and replacement.source.observed_at == corrected_at
    assert replacement.share is not None and replacement.share.of_original == Fraction(1, 2) and replacement.execution == "market", "the corrected close — unpriced, so at market (O37)"
    assert engine.deals["zen_l_1"].remaining == Fraction(1, 2), "acting once on the corrected text: a half, not a third and a half"
    assert [fact.id for fact in engine.journal][-1] == "export:8702#0.1" and "export:8702#0" not in engine.deals["zen_l_1"].fact_ids
    assert any("O39" in note for note in revision.notes), revision.notes


def test_a_revision_whose_earlier_reading_named_no_deal_names_none_and_is_still_logged_o39() -> None:
    """The withdrawn facts of a revision named no deal (nothing of the message was a deal fact), one tag never
    born, or several deals: the record is logged as important all the same. One tag names itself on the record
    though the record carries no deal; several are none; a replacement under a tag never born carries the
    unborn-deal record — itself a warning (O44) — and nothing is done under it."""
    engine = DealEngine()
    f = Facts()
    (first,) = run(engine, f.take(8702, "btc_l_22", price="97000", share=third(), minutes=1))
    assert isinstance(first, NoSignal) and first.kind == "unborn_deal" and first.importance == "important"
    record = signal(run(engine, f.retract(8702, withdraws=8702, withdraws_deal=None, deal=None, minutes=5, replacements=(f.take(8702, "btc_l_22", price="97100", share=half(), minutes=5),))))
    assert record.importance == "important" and record.deal is None and record.event_id == "export:8702#0"
    assert record.retraction is not None and record.retraction.withdraws_deal == "btc_l_22", "the one tag the withdrawn fact named; the record itself carries no deal, its replacement being no position result"
    (replacement,) = record.retraction.replacement_results
    assert isinstance(replacement, NoSignal) and replacement.kind == "unborn_deal" and replacement.importance == "important"
    assert engine.deals == {}

    several = DealEngine()
    f2 = Facts()
    run(
        several,
        f2.announce(8833, "btc_s_6", entry_price="68450", takes=["55100"], stop=cc("82100"), kind="market", side="short", symbol="BTC", size=3),
        f2.announce(8833, "eth_s_5", entry_price="2045", takes=["1410"], stop=cc("2690"), kind="market", side="short", symbol="ETH", size=3),
        f2.exit(8834, scope=f2.scope("listed_tags", tags=("btc_s_6", "eth_s_5")), minutes=1),
    )
    revision = signal(run(several, f2.retract(8834, withdraws=8834, withdraws_deal=None, deal=None, minutes=2, replacements=())))
    assert revision.importance == "important" and revision.deal is None, "two deals acted under: none is named"
    assert revision.retraction is not None and revision.retraction.withdraws_deal is None and revision.retraction.replacement_results == ()
    assert all(deal.status == "open" for deal in several.deals.values()), "the corrected message closes nothing: the exits are withdrawn"


def test_a_retraction_that_is_no_revision_keeps_its_plain_record() -> None:
    """Only a revision of an edited message is logged as important (O39): the channel's own correction of a
    wrong tag (8920, retracting 8915) carries the deal it names and no importance."""
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    record = signal(run(engine, f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", minutes=2, reply_to=8915, replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=2),))))
    assert record.importance is None and record.retraction is not None and record.retraction.withdraws_deal == "neo_l_3"
    assert not any("O39" in note for note in record.notes)


def test_a_correction_that_is_the_corrected_text_of_an_edit_withdraws_both_messages_and_is_logged_o39() -> None:
    """Review finding 1 of MUSA-15, at the engine: an edited message whose corrected text is itself a correction
    (FACT-8) is that correction and the revision in one. What the earlier revision's facts did is withdrawn, the
    corrected message's facts are re-issued under the right tag in their place, the ledger's end state equals
    acting once on the corrected text, and the one record is logged as important (O39). The record names the
    message the correction withdraws, as any correction's does; the one it revises is its own source."""
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    first = signal(run(engine, f.take(8920, "neo_l_3", price="0.007848", share=third(), minutes=2)))
    assert engine.deals["neo_l_3"].remaining == Fraction(1, 6), "8915's half, then the earlier revision's third of the original"
    corrected_at = T0 + timedelta(minutes=10)
    revision = signal(
        run(
            engine,
            f.retract(
                8920,
                withdraws=8915,
                withdraws_deal="neo_l_3",
                deal="vet_l_5",
                minutes=10,
                reply_to=8915,
                revises=8920,
                replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=10), f.stop_set(8920, "vet_l_5", stop=bu(), minutes=10)),
            ),
        )
    )
    assert revision.action == "retraction" and revision.importance == "important", "the warning log"
    assert revision.deal == "vet_l_5" and revision.event_id == first.event_id == "export:8920#0" and revision.source.observed_at == corrected_at
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8915, "neo_l_3"), "the correction names the message and the deal it withdraws"
    (take, stop) = signals(revision.retraction.replacement_results)
    assert [take.action, stop.action] == ["take", "stop_set"] and take.deal == stop.deal == "vet_l_5"
    assert [take.event_id, stop.event_id] == ["export:8920#0.1", "export:8920#0.2"], "the correction's own results, numbered under the revision (RES-1)"
    assert engine.deals["neo_l_3"].remaining == 1 and engine.deals["neo_l_3"].status == "open", "8915's half and the earlier revision's third are both gone"
    assert engine.deals["vet_l_5"].remaining == Fraction(1, 2) and engine.deals["vet_l_5"].status == "open"
    assert "export:8920#0" not in engine.deals["neo_l_3"].fact_ids and all(fact.source.message_id != 8920 or fact.id.startswith("export:8920#0.") for fact in engine.journal)
    assert any("O39" in note and "8920" in note for note in revision.notes), revision.notes

    alone = DealEngine()
    f2 = Facts()
    vet_neo(f2, alone)
    plain = signal(run(alone, f2.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", minutes=10, reply_to=8915, replacements=(f2.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=10), f2.stop_set(8920, "vet_l_5", stop=bu(), minutes=10)))))
    assert plain.importance is None and (alone.deals["neo_l_3"].remaining, alone.deals["vet_l_5"].remaining, alone.deals["vet_l_5"].status) == (1, Fraction(1, 2), "open"), "the same end state as the correction posted alone"
    assert alone.deals == engine.deals and [fact.id for fact in alone.journal] == [fact.id for fact in engine.journal]


def vet_correction(f: Facts, *, revises: int | None = None, minutes: int = 3) -> Retraction:
    """8920's text — «извиняюсь, это #vet_l_5, а не #neo_l_3» — as the profile reads it: a retraction of 8915
    carrying the take and the stop under the right tag. With ``revises`` it is the corrected text of an edit
    of message 8920, numbered as the profile numbers it — the message's own fact ``#0`` (RES-1)."""
    return f.retract(
        8920,
        withdraws=8915,
        withdraws_deal="neo_l_3",
        deal="vet_l_5",
        minutes=minutes,
        reply_to=8915,
        revises=revises,
        replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=minutes), f.stop_set(8920, "vet_l_5", stop=bu(), minutes=minutes)),
    )


def vet_two_announces(f: Facts) -> tuple[DealAnnounce, DealAnnounce]:
    """The two deals of the export's 8920: vet_l_5's deferred and neo_l_3's market position, one level each."""
    return (
        f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), symbol="VET", timeframe="4H"),
        f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763"), kind="market", symbol="NEO", timeframe="4H"),
    )


def journal_ids(engine: DealEngine) -> list[str]:
    return [fact.id for fact in engine.journal]


def vet_half_remainder(f: Facts, message_id: int, *, minutes: int) -> Take:
    """«закрыл половину» of what is left at the time the ledger reaches it — order-dependent by design."""
    return f.take(message_id, "vet_l_5", price="0.007848", share=ShareOfRemainder(fraction=Fraction(1, 2)), minutes=minutes)


def test_a_correction_edited_again_takes_its_earlier_revision_s_place_not_the_end_of_the_journal_o39() -> None:
    """Item 7 of the MUSA-15 review — the reviewer's corner. The channel's correction (8920) is posted, then
    edited: the correction is the revision of its own message (O39, FACT-8). On the first edit the corrected
    message's facts — 8915's — are already gone, withdrawn by the correction as it was posted, so the
    replacements have no place of the corrected message to take: they take the place of the revised
    message's earlier revision. Dropped at the end of the journal instead, they land after an
    order-dependent fact — 8918's half of the remainder — and the ledger ends as acting on the corrected
    text twice would: closed at 0, where the correction posted alone leaves a quarter open. The ledger and
    the journal are compared with that control, after each edit."""
    engine = DealEngine()
    f = Facts()
    run(engine, *vet_two_announces(f), f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1), f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1))
    run(engine, vet_half_remainder(f, 8918, minutes=2), vet_correction(f))
    for edit in (1, 2):
        revision = signal(run(engine, vet_correction(f, revises=8920, minutes=10)))
        assert revision.action == "retraction" and revision.importance == "important", "each edit is the revision, logged as important"
        alone = DealEngine()
        g = Facts()
        run(alone, *vet_two_announces(g), g.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1), g.stop_set(8915, "neo_l_3", stop=bu(), minutes=1))
        run(alone, vet_half_remainder(g, 8918, minutes=2), vet_correction(g))
        control = alone.deals["vet_l_5"]
        assert (control.status, control.remaining) == ("open", Fraction(1, 4)), "the control: the correction's half, then 8918's half of the remainder"
        assert engine.deals == alone.deals, f"after edit {edit}: the end state is the control's"
        assert journal_ids(engine) == journal_ids(alone), f"after edit {edit}: the corrected text sits where the correction as posted sat"
        assert journal_ids(engine)[-3:] == ["export:8920#0.1", "export:8920#0.2", "export:8918#0"]


def test_a_correction_edited_keeps_the_corrected_message_s_place_over_the_earlier_revision_s_o39() -> None:
    """Item 7 of the MUSA-15 review — the implementer's corner. Here the revised message's own earlier
    revision (8920's first text, a take under the wrong tag) sits in the journal *before* the corrected
    message, and a stop of the corrected deal (8914) came between them. The replacements take the
    corrected message's place — 8915's, after the stop — never the earlier revision's: anchored on the
    latter, they would precede 8914 and the stop would replay over the correction's БУ. The ledger and the
    journal are compared with the control — the correction posted alone."""
    engine = DealEngine()
    f = Facts()
    run(engine, *vet_two_announces(f), f.take(8920, "neo_l_3", price="0.007848", share=half(), minutes=1), f.stop_set(8914, "vet_l_5", stop=fixed("0.0065"), minutes=2), f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=3))
    run(engine, vet_correction(f, revises=8920, minutes=10))
    alone = DealEngine()
    g = Facts()
    run(alone, *vet_two_announces(g), g.stop_set(8914, "vet_l_5", stop=fixed("0.0065"), minutes=2), g.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=3))
    run(alone, vet_correction(g))
    assert alone.deals["vet_l_5"].stop is not None and alone.deals["vet_l_5"].stop.price == Decimal("0.006809"), "the control: the correction's БУ stands over 8914's stop"
    assert engine.deals == alone.deals, "the end state is the control's: 8914 replays before the replacements"
    assert journal_ids(engine) == journal_ids(alone) == ["export:8854#0", "export:8840#0", "export:8914#0", "export:8920#0.1", "export:8920#0.2"], "8920's earlier revision is gone, the replacements sit where 8915 sat"
    assert engine.deals["neo_l_3"].remaining == 1, "the earlier revision's take under the wrong tag is withdrawn too"


def test_a_message_corrected_by_another_message_before_the_edit_into_the_same_correction_applies_both_fact8() -> None:
    """A shape FACT-8's sentence does not reach by its letter (the review of MUSA-17; recorded as the acceptance
    report's item 8 — no rule moves): the corrected message's facts are gone because *another* message corrected
    them before the revised message is edited into the same correction. 8915 (half and БУ under the wrong tag) is
    corrected by 8921; 8920 — whose first text was a take under the wrong tag — is then edited into the same
    correction. The engine anchors the edit's replacements on 8920's earlier revision, the corrected message
    leaving no fact in the journal, and both corrections' replacements apply: `vet_l_5` is closed at 0 and
    `neo_l_3` stands whole. No test reached the shape before; this pins the end state as it stands."""
    engine = DealEngine()
    f = Facts()
    run(engine, *vet_two_announces(f), f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=1), f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1), f.take(8920, "neo_l_3", price="0.007848", share=third(), minutes=2))
    other = signal(
        run(
            engine,
            f.retract(
                8921,
                withdraws=8915,
                withdraws_deal="neo_l_3",
                deal="vet_l_5",
                minutes=3,
                reply_to=8915,
                replacements=(f.take(8921, "vet_l_5", price="0.007848", share=half(), minutes=3), f.stop_set(8921, "vet_l_5", stop=bu(), minutes=3)),
            ),
        )
    )
    assert other.importance is None, "a plain correction is not the warning log: O39 is the revision's"
    revision = signal(run(engine, vet_correction(f, revises=8920, minutes=10)))
    assert revision.importance == "important" and revision.retraction is not None
    assert (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8915, "neo_l_3"), "the edit is that correction: it names the message it corrects"
    assert journal_ids(engine) == ["export:8854#0", "export:8840#0", "export:8921#0.1", "export:8921#0.2", "export:8920#0.1", "export:8920#0.2"], "the other correction's at 8915's place, the edit's at 8920's earlier revision's"
    assert (engine.deals["vet_l_5"].status, engine.deals["vet_l_5"].remaining) == ("closed", Fraction(0)), "the two corrections' half-takes both apply"
    assert (engine.deals["neo_l_3"].status, engine.deals["neo_l_3"].remaining) == ("open", Fraction(1)), "nothing under the wrong tag stands"


def test_the_place_of_the_replacements_is_counted_in_the_rebuilt_journal_fact8() -> None:
    """The rule of item 7, where its one-token anchor does not reach: the corrected message's *place* is
    where its facts sat in the journal rebuilt without the withdrawn facts. The revised message's earlier
    revision sits before the corrected message and another fact — 8919's half of the remainder — after
    it. Taken for an index of the old journal, the corrected message's place overshoots by the withdrawn
    earlier revision: the replacements land after 8919 and the deal ends closed at 0, where the control
    — the correction posted alone — leaves a quarter open. Counted after the drop, they take 8915's
    place and 8919 replays on top of them, as the control has it."""
    engine = DealEngine()
    f = Facts()
    run(
        engine,
        *vet_two_announces(f),
        f.take(8920, "neo_l_3", price="0.007848", share=half(), minutes=1),
        f.stop_set(8914, "vet_l_5", stop=fixed("0.0065"), minutes=2),
        f.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=3),
        vet_half_remainder(f, 8919, minutes=4),
    )
    run(engine, vet_correction(f, revises=8920, minutes=10))
    alone = DealEngine()
    g = Facts()
    run(alone, *vet_two_announces(g), g.stop_set(8914, "vet_l_5", stop=fixed("0.0065"), minutes=2), g.take(8915, "neo_l_3", price="0.007848", share=half(), minutes=3), vet_half_remainder(g, 8919, minutes=4))
    run(alone, vet_correction(g))
    assert (alone.deals["vet_l_5"].status, alone.deals["vet_l_5"].remaining) == ("open", Fraction(1, 4))
    assert engine.deals == alone.deals, "the end state is the control's"
    assert journal_ids(engine) == journal_ids(alone) == ["export:8854#0", "export:8840#0", "export:8914#0", "export:8920#0.1", "export:8920#0.2", "export:8919#0"]


def test_replacements_with_neither_message_in_the_journal_take_the_end_of_it_fact8() -> None:
    """The third anchor of item 7: a retraction whose withdrawn message left no fact in the journal — a
    correction the engine meets without the message it corrects (OBS-2), or a message that fed nothing
    — has no place to give its replacements but the end of the journal: they act after everything the
    engine has seen, as a message posted then would. A stop the channel moved (8714) stands under the
    replacement that follows it; the same replacement set at the journal's start would come before the
    deal's announce and do nothing."""
    engine = DealEngine()
    f = Facts()
    zen_open(f, engine)
    run(engine, f.stop_set(8714, "zen_l_1", stop=fixed("12.000"), minutes=1))
    record = signal(run(engine, f.retract(9000, withdraws=8999, withdraws_deal="zen_l_1", deal="zen_l_1", minutes=5, replacements=(f.stop_set(9000, "zen_l_1", stop=fixed("12.500"), minutes=5),))))
    assert record.retraction is not None and len(record.retraction.replacement_results) == 1
    (replacement,) = signals(record.retraction.replacement_results)
    assert replacement.action == "stop_set" and replacement.ledger_state == "open", "the replacement meets the deal 8914's stop left open"
    assert engine.deals["zen_l_1"].stop is not None and engine.deals["zen_l_1"].stop.price == Decimal("12.500"), "the later stop stands over the earlier one"
    assert journal_ids(engine) == ["export:8704#0", "export:8714#0", "export:9000#0.1"], "the replacements follow the facts already in the journal"
    assert 8999 not in [fact.source.message_id for fact in engine.journal]


def test_a_correction_that_revises_a_message_the_engine_never_met_is_a_plain_correction_o39() -> None:
    """The engine applied no fact of the edited message — a live start after its original post: the correction
    is read as the message itself (OBS-2). It acts as any correction does and is not logged: nothing of an
    earlier revision was held, so nothing was withdrawn and nobody acted on the earlier text."""
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    record = signal(run(engine, f.retract(8920, withdraws=8915, withdraws_deal="neo_l_3", deal="vet_l_5", minutes=10, reply_to=8915, revises=8920, replacements=(f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=10),))))
    assert record.action == "retraction" and record.importance is None and not any("O39" in note for note in record.notes)
    assert record.retraction is not None and (record.retraction.withdraws_message_id, record.retraction.withdraws_deal) == (8915, "neo_l_3")
    assert engine.deals["neo_l_3"].remaining == 1 and engine.deals["vet_l_5"].remaining == Fraction(1, 2)


def test_a_revision_of_a_message_the_engine_never_met_is_read_as_the_message_itself_o39() -> None:
    """OBS-2 — review finding 2 of MUSA-15: a revision the engine meets first (a live start after the original
    post) is read as the message itself. Nothing is withdrawn, no retraction record is emitted and nothing is
    logged; the corrected facts act as a message's do, under their own ids. A later revision of the same message
    is met, and is handled as every revision is."""
    engine = DealEngine()
    f = Facts()
    announce = f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN", timeframe="1D")
    close = f.take(8702, "zen_l_1", price="12.600", share=half(), minutes=1)
    # Built as the profile numbers a corrected text, not as the builder numbers replacements: its facts keep
    # the ids a message's facts would have.
    first_edit = Retraction(
        id="export:8704#0",
        source=SourceReference(source="export", message_id=8704, observed_at=T0 + timedelta(minutes=5)),
        withdraws_message_id=8704,
        withdraws_deal=None,
        replacements=(announce.model_copy(update={"id": "export:8704#0"}), close.model_copy(update={"id": "export:8702#0"})),
    )
    results = run(engine, first_edit)
    assert [r.action for r in signals(results)] == ["entry_market", "take"], "the corrected text's results, and no retraction among them"
    assert [r.event_id for r in results] == ["export:8704#0", "export:8702#0"] and all(r.importance is None for r in results)
    assert engine.deals["zen_l_1"].status == "open" and engine.deals["zen_l_1"].remaining == Fraction(1, 2)
    assert [fact.id for fact in engine.journal] == ["export:8704#0", "export:8702#0"], "the corrected facts are the message's, as a message's are"

    revision = signal(run(engine, f.retract(8702, withdraws=8702, withdraws_deal=None, deal=None, minutes=5, replacements=(f.take(8702, "zen_l_1", price="12.700", share=third(), minutes=5),))))
    assert revision.action == "retraction" and revision.importance == "important" and revision.event_id == "export:8702#0"
    assert revision.retraction is not None and revision.retraction.withdraws_deal == "zen_l_1"
    assert engine.deals["zen_l_1"].remaining == Fraction(2, 3), "met now: the corrected close replaces the first"


def test_a_correction_cannot_revise_the_message_it_withdraws_by_two_fields_fact8() -> None:
    import pytest
    from pydantic import ValidationError

    f = Facts()
    with pytest.raises(ValidationError, match="revises"):
        f.retract(8920, withdraws=8920, withdraws_deal=None, deal=None, revises=8920, replacements=())


def test_a_tombstone_after_a_retraction_follows_the_rebuilt_ledger() -> None:
    engine = DealEngine()
    f = Facts()
    vet_neo(f, engine)
    run(
        engine,
        f.retract(
            8920,
            withdraws=8915,
            withdraws_deal="neo_l_3",
            deal="vet_l_5",
            minutes=2,
            replacements=(
                f.take(8920, "vet_l_5", price="0.007848", share=half(), minutes=2),
                f.stop_set(8920, "vet_l_5", stop=bu(), minutes=2),
            ),
        ),
    )
    of_withdrawn = no_signal(run(engine, f.deleted(8915, at=T0 + timedelta(hours=1))))
    assert of_withdrawn.kind == "message_deleted" and of_withdrawn.deal is None, "8915 feeds no fact any more: logged, nothing traced"
    close = signal(run(engine, f.deleted(8920, at=T0 + timedelta(hours=2))))
    assert close.action == "exit" and close.deal == "vet_l_5" and "source_message_deleted" in close.markers, "the replacement take opened vet_l_5: its tombstone closes it"
    assert close.share is not None and close.share.of_original == Fraction(1, 2), "all that remains after the replacement take"


def test_a_retraction_cannot_nest_another_retraction_fact8() -> None:
    import pytest
    from pydantic import ValidationError

    f = Facts()
    with pytest.raises(ValidationError, match="replacements"):
        f.retract(1, withdraws=0, withdraws_deal="a_l_1", deal="a_l_1", replacements=(f.retract(2, withdraws=0, withdraws_deal="a_l_1", deal="a_l_1", replacements=()),))


def test_a_tombstone_carries_the_message_id_and_the_time_and_nothing_else_obs3() -> None:
    import pytest
    from pydantic import ValidationError

    from analyst.domain.channel import MessageDeleted
    from analyst.domain.signals import SourceReference

    with pytest.raises(ValidationError, match="OBS-3"):
        MessageDeleted(id="export:5#0", source=SourceReference(source="export", message_id=5, observed_at=datetime(2026, 1, 14, tzinfo=UTC), sent_at=datetime(2026, 1, 14, tzinfo=UTC)))
    with pytest.raises(ValidationError, match="OBS-3"):
        MessageDeleted(id="export:5#0", source=SourceReference(source="export", message_id=5, observed_at=datetime(2026, 1, 14, tzinfo=UTC)), deal="a_l_1")
