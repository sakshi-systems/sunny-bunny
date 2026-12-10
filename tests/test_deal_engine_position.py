"""The position: adds, takes, the plan, the stop, exits and stop-outs (FACT-4…FACT-7; LEDGER-3…LEDGER-6, LEDGER-11, LEDGER-13; RES-3…RES-6)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from fractions import Fraction

from fact_builder import (
    T0,
    Facts,
    bu,
    cc,
    fixed,
    fnum,
    gp,
    half,
    percent,
    run,
    signal,
    signals,
    third,
    wire,
)

from analyst.domain.channel import (
    DealEngine,
    ShareOfOriginal,
    ShareOfRemainder,
    WholeRemainder,
)
from analyst.domain.signals.results import NoSignal, SignalResult


def two_thirds() -> ShareOfOriginal:
    """«закрыл 2/3 позы» (8702): two thirds of the original position."""
    return ShareOfOriginal(fraction=Fraction(2, 3))


def btc_series(f: Facts) -> DealEngine:
    """The btc_l_22 / btc_l_23 series of the corpus: 8702 → 8703 → 8741 → 8742 → 8768 → 8804, as facts."""
    engine = DealEngine()
    run(
        engine,
        f.take(8702, "btc_l_22", price="97000", share=two_thirds(), minutes=0, side="long", symbol="BTC", quote="USDT", origin="text"),
        f.plan(8702, "btc_l_22", change="set", prices=["103890"], minutes=0, origin="text"),
        f.stop_set(8702, "btc_l_22", stop=bu(), minutes=0),
        f.stop_set(8703, "btc_l_22", stop=fixed("86230").model_copy(update={"basis": "breakeven"}), minutes=30),
        f.exit(8741, "btc_l_22", share=None, minutes=60, reference="87900", markers=("reference_price_approximate",)),
        f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True, minutes=61, side="long", symbol="BTC", quote="USDT", timeframe="1D"),
        f.change(8768, "btc_l_23", prices=["81770", "69240"], roles="zone", size=3, minutes=90),
        f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, minutes=120, side="long", symbol="BTC", quote="USDT", timeframe="1D", markers=("ignored_extra_text",)),
    )
    return engine


def test_add_under_reused_tag_counts_toward_the_position_o14() -> None:
    f = Facts()
    engine = btc_series(f)
    add = engine.deals["btc_l_22"]
    assert add.extends_deal == "btc_l_23" and engine.deals["btc_l_23"].allocated == 6, "3 + 3 = 6 СП (O14)"
    assert not add.announced and add.context_before_window, "under O32 the tag was never born in the engine (8702–8741 yield the unborn record): the add made it a member of the position, its own life closed or not (LEDGER-8)"
    results = run(
        engine,
        f.exit(8936, "btc_l_22", share=percent("80"), minutes=200, side="long", symbol="BTC", quote="USDT", timeframe="1D"),
        f.plan(8936, "btc_l_22", change="set", prices=["77690"], minutes=200, origin="text"),
        f.stop_set(8936, "btc_l_22", stop=fixed("64330").model_copy(update={"basis": "breakeven"}), minutes=200),
    )
    exit_result, plan, stop = signals(results)
    projected = wire(results)
    assert exit_result.deal == "btc_l_22" and exit_result.size_sp == 6 and exit_result.position_size_sp == Fraction(6, 5), "4.8 СП close, 1.2 remain"
    assert exit_result.share is not None and exit_result.share.of_original == Fraction(4, 5) and exit_result.share.of_free_remaining == Fraction(4, 5)
    assert exit_result.ledger_state == "announced" and {"ledger_no_open_position", "context_before_window"} <= set(exit_result.markers)
    assert "tag_of_closed_deal" not in exit_result.markers, "the tag has no life of its own in the engine: never born, not closed"
    assert projected[0]["execution"] == "market" and projected[0]["support"] == "supported"
    assert plan.ledger_state == "open" and plan.levels[0].share == Fraction(1, 5), "the take takes all that remains (0.2)"
    assert stop.ledger_state == "open" and stop.stop is not None and fnum(stop.stop.price) == 64330
    assert engine.deals["btc_l_23"].status == "open" and engine.deals["btc_l_23"].remaining == Fraction(1, 5)


def test_an_add_extending_a_position_that_was_never_born_yields_the_unborn_record_o32() -> None:
    """The add's claim to extend a position is worth nothing when that position was never born in the engine either."""
    f = Facts()
    (result,) = run(DealEngine(), f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, side="long", symbol="BTC", quote="USDT", timeframe="1D"))
    assert isinstance(result, NoSignal) and result.kind == "unborn_deal" and result.deal == "btc_l_22"


def test_an_add_under_a_never_born_tag_extending_a_born_position_lets_later_facts_through_o32() -> None:
    """Once the add has joined the never-born tag to a born position, a cancel or a close under the tag acts on that
    position, and the ledger reports the position's state for it; a tombstone for the add finds the position."""
    f = Facts()
    engine = DealEngine()
    announce, add = signals(
        run(
            engine,
            f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True, side="long", symbol="BTC", quote="USDT", timeframe="1D"),
            f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, minutes=10, side="long", symbol="BTC", quote="USDT", timeframe="1D"),
        )
    )
    assert announce.ledger_state == "announced" and add.ledger_state == "announced" and "tag_of_closed_deal" not in add.markers
    cancelled = signal(run(engine, f.cancel(8810, "btc_l_22", minutes=20)))
    assert cancelled.ledger_state == "announced" and cancelled.size_sp == 6 and "withdrawn" not in cancelled.markers, "the position's state and size, and the member's own cancel withdraws nothing"
    assert [(level.role, level.price, level.status) for level in cancelled.levels] == [("zone", None, "cancelled"), ("zone", None, "cancelled")], "the member's own pendings, cancelled and unpriced (O30)"
    assert engine.deals["btc_l_23"].status == "announced" and engine.deals["btc_l_23"].open_pendings, "the blue zones stay pending"
    logged = run(engine, f.deleted(8804, at=T0 + timedelta(minutes=30)))
    (withdrawal,) = signals(logged)
    assert withdrawal.action == "entry_cancel" and len(logged) == 1, "the position holds no open trade: its pendings are withdrawn with the deleted message's blueprint, and the cancel result is the delete's log (O40)"
    assert {"withdrawn", "source_message_deleted"} <= set(withdrawal.markers) and withdrawal.ledger_state == "announced" and withdrawal.deal == "btc_l_22"
    assert [(level.role, level.price, level.status) for level in withdrawal.levels] == [("zone", None, "cancelled")] * 2, "the two pendings still pending — the add's own were cancelled at 8810 — withdrawn and unpriced (O30)"
    assert engine.delete_log[-1].withdrawn == ("btc_l_22",) and not engine.deals["btc_l_23"].open_pendings, "the delete's log names the deal whose pendings it withdrew; none is left"
    announced = signal(run(engine, f.announce(8820, "btc_l_22", entry_price="1", takes=["2"], stop=cc("0.9"), minutes=40)))
    assert "context_before_window" not in announced.markers and engine.deals["btc_l_22"].announced and engine.deals["btc_l_22"].extends_deal is None, "an announce under the tag births it as its own deal"


def test_an_add_result_reports_the_accumulated_position_and_the_markers_of_both_deals() -> None:
    f = Facts()
    engine = DealEngine()
    results = run(
        engine,
        f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True),
        f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, minutes=10, side="long", symbol="BTC", quote="USDT", timeframe="1D", markers=("ignored_extra_text",)),
    )
    add = signals(results)[1]
    projected = wire(results)[1]
    assert add.action == "add" and add.deal == "btc_l_22" and add.extends_deal == "btc_l_23"
    assert add.size_sp == 3 and add.position_size_sp == 6 and add.ledger_state == "announced", "the extended position's state, announced (no fill seen)"
    assert {"context_before_window", "no_stop_in_channel", "ignored_extra_text"} <= set(add.markers)
    assert add.timeframe == "1D" and add.symbol == "BTC", "the timeframe is the extended deal's"
    assert [d.marker for d in add.divergences] == ["broker_requires_stop"]
    assert set(projected["wire_notes"]) == {"multi_level_single_price_slot", "source_relative_size_override_not_carryable", "stop_required_by_wire_input"}
    assert engine.deals["btc_l_23"].allocated == 6


def test_add_to_the_tags_own_deal_accumulates_the_position_ledger3() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8770, "bnb_l_19", entry_price="950.80", takes=["1200"], stop=cc("715.10"), kind="market", size=1))
    add = signal(run(engine, f.add(8779, "bnb_l_19", zones=["706.70", "510.80"], size=2, minutes=10, take_deferred=True)))
    deal = engine.deals["bnb_l_19"]
    assert deal.allocated == 3 and deal.remaining == 1 and add.position_size_sp == 3
    assert add.extends_deal is None and add.take_deferred and deal.take_deferred
    assert [level.share for level in add.levels] == [Fraction(1, 2), Fraction(1, 2)] and add.execution == "limit"


def test_take_by_the_chart_default_by_take_index_fact12() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8841, "zec_l_11", entry_price="310.19", takes=["386.70"], stop=cc("234.50"), timeframe="4H"))
    run(engine, f.fill(8843, "zec_l_11", price="310.19", minutes=1))
    (single,) = signals(run(engine, f.take(8843, "zec_l_11", price="386.70", minutes=1, origin="text")))
    assert single.share is not None and single.share.of_original == 1 and single.closes_deal and single.ledger_state == "open"
    assert single.execution == "limit" and engine.deals["zec_l_11"].status == "closed"

    f2 = Facts()
    engine2 = DealEngine()
    run(engine2, f2.announce(8769, "sol_l_24", entry_price="106.80", stop=cc("72.80"), size=2, take_deferred=True))
    run(engine2, f2.plan(8793, "sol_l_24", change="equal", prices=["140.30", "121.49"], minutes=1))
    first = signal(run(engine2, f2.take(9255, "sol_l_24", price="121.49", minutes=2, origin="text")))
    second = signal(run(engine2, f2.take(9300, "sol_l_24", price="140.30", minutes=3, origin="text")))
    assert first.share is not None and first.share.of_original == half().fraction and first.share.of_free_remaining == half().fraction
    assert second.share is not None and second.share.of_original == half().fraction and second.share.of_free_remaining == 1 and second.closes_deal


def test_take_by_index_when_the_chart_is_not_read() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8749, "jto_l_3", entry_price="0.451", takes=["0.5151", "0.5451"], stop=cc("0.3517"), kind="market", timeframe="4H"))
    first = signal(run(engine, f.take(9300, "jto_l_3", price="0.5451", index=1, minutes=1)))
    assert first.share is not None and first.share.of_original == half().fraction, "the first of two takes closes half, whichever level the fact echoes"


def test_take_with_an_explicit_fraction_or_percent_of_the_original_o2() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9027, "chr_l_7", entry_price="0.02469", takes=["0.03029"], stop=cc("0.01899"), kind="market", timeframe="4H"))
    half_take = signal(run(engine, f.take(9032, "chr_l_7", price="0.03029", share=half(), minutes=1)))
    assert half_take.share is not None and half_take.share.basis == "original" and half_take.share.of_original == Fraction(1, 2)

    f2 = Facts()
    engine2 = DealEngine()
    run(engine2, f2.announce(9034, "inj_l_5", entry_price="3.604", takes=["4.329"], stop=cc("2.858"), kind="market", timeframe="4H"))
    run(engine2, f2.take(9050, "inj_l_5", price="4.329", share=third(), minutes=1))
    run(engine2, f2.stop_set(9066, "inj_l_5", stop=bu(), minutes=2))
    seventeen = signal(run(engine2, f2.take(9067, "inj_l_5", price="4.329", share=percent("17"), minutes=3, markers=("reconciliation_note",))))
    assert seventeen.share is not None and seventeen.share.of_original == Fraction(17, 100)
    assert seventeen.share.of_free_remaining == Fraction(17, 100) / (Fraction(2, 3)), "17% of the original is 0.255 of the free remaining (LEDGER-4)"
    assert seventeen.position_size_sp == Fraction(2, 3) - Fraction(17, 100)
    assert wire([seventeen])[0]["position_size_sp"] == 0.496667, "sizes leave rounded to six places, as shares do (RES-5)"
    assert fnum(wire([seventeen])[0]["share"]["of_free_remaining"]) == 0.255


def test_take_of_the_remainder_records_the_basis_o2() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8948, "vet_l_5", entry_price="0.006809", takes=["0.007848", "0.009"], stop=cc("0.005763"), kind="market", timeframe="4H"))
    run(engine, f.take(8950, "vet_l_5", price="0.007848", index=1, minutes=1))
    half_left = signal(run(engine, f.take(8960, "vet_l_5", price="0.009", share=ShareOfRemainder(fraction=Fraction(1, 2)), minutes=2)))
    assert half_left.share is not None and half_left.share.basis == "remainder"
    assert half_left.share.of_original == Fraction(1, 4) and half_left.share.of_free_remaining == Fraction(1, 2)


def test_a_manual_take_naming_a_take_is_market_and_cancels_that_take_alone_o9() -> None:
    """«первый тейк закрыл вручную» (O9): the close is at market, the plan's take it names is cancelled — and no
    other take is (O38). The record carries the cancelled plan level first, then the close's own level: the
    current price the message's chart shows (O37)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8753, "cc_l_1", entry_price="0.1677", takes=["0.19780", "0.21390"], stop=cc("0.12040"), kind="market", timeframe="4H"))
    manual = signal(run(engine, f.take(8776, "cc_l_1", price="0.19000", manual=True, index=1, minutes=1)))
    assert manual.execution == "market" and manual.levels[0].status == "cancelled" and fnum(manual.levels[0].price) == 0.1978, "the plan's take it names, cancelled"
    assert manual.levels[1].price == Decimal("0.19000") and manual.levels[1].origin == "chart" and manual.levels[1].status == "active", "the close's own level: the market price"
    assert manual.share is not None and manual.share.of_original == Fraction(1, 2) and wire([manual])[0]["support"] == "supported"
    assert {(fnum(take.level.price), take.state) for take in engine.deals["cc_l_1"].takes} == {(0.1978, "cancelled"), (0.2139, "active")}, "the named take is cancelled (O9); the other stands (O38)"


def test_a_manual_close_by_hand_that_names_no_take_leaves_the_plan_standing_o38() -> None:
    """«Закрыл еще половину остатка по текущей цене» (8947, chr_l_5): the close is at market, at the current price
    the chart shows (O37), of the share the text states — and no take of the plan is cancelled by it: nothing is
    said of the remaining takes, so they stand as they stood (O38: «если ничего про оставшиеся тэйки не
    говорится - да»). A later message that names the take («закрыл последний тейк прямо у цели», 8951) takes
    that one by hand and cancels its level (O9) — and nothing else."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8879, "chr_l_5", entry_price="0.0162", takes=["0.02335"], stop=cc("0.0146"), kind="market", timeframe="4H"))
    run(engine, f.take(8931, "chr_l_5", price="0.0195", share=third(), minutes=1))
    half = signal(run(engine, f.take(8947, "chr_l_5", price="0.02335", share=ShareOfRemainder(fraction=Fraction(1, 2)), manual=True, minutes=2)))
    assert half.execution == "market" and [(fnum(level.price), level.status) for level in half.levels] == [(0.02335, "active")], "no plan level is cancelled"
    assert half.share is not None and half.share.basis == "remainder" and half.share.of_original == Fraction(1, 3) and not half.closes_deal
    (take,) = engine.deals["chr_l_5"].takes
    assert (take.state, take.filled, take.remaining_share) == ("active", Fraction(2, 3), Fraction(1, 3)), "the take stands — not cancelled — sized to what remains, as any close smaller than its share leaves it (9175)"
    assert engine.deals["chr_l_5"].remaining == Fraction(1, 3)

    named = signal(run(engine, f.take(8951, "chr_l_5", price="0.02452", manual=True, names_take=True, minutes=3)))
    assert named.closes_deal and named.execution == "market" and named.levels[0].status == "cancelled" and fnum(named.levels[0].price) == 0.02335
    assert named.share is not None and named.share.of_original == Fraction(1, 3) and named.share.of_free_remaining == 1, "what remained of the take it names: the position is closed clean"
    assert "share_above_free_remaining" not in named.markers and engine.deals["chr_l_5"].status == "closed"


def test_an_unpriced_take_is_a_market_close_at_the_current_price_never_a_limit_at_the_plan_s_level_o37() -> None:
    """«такая формулировка - это по маркету, по текущей цене. Маркет тэйк на указанный размер» (O37): «закрыл
    третий» names no price — the close is market, its level the current price the message's chart shows, never
    a limit fill at the plan's take level. The plan's take it consumes is found by the index or as the plan's
    one take; a close named with a price («по 0.1978$») stays limit at that price."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8770, "cc_l_1", entry_price="0.1677", takes=["0.19780"], stop=cc("0.12040"), kind="market", timeframe="4H"))
    third_close = signal(run(engine, f.take(8771, "cc_l_1", price="0.18120", share=third(), minutes=1)))
    assert third_close.execution == "market" and fnum(third_close.levels[0].price) == 0.1812 and third_close.levels[0].origin == "chart"
    assert third_close.share is not None and third_close.share.of_original == Fraction(1, 3) and "size_note" not in third_close.markers
    take = engine.deals["cc_l_1"].takes[0]
    assert take.state == "active" and take.filled == Fraction(1, 3) and fnum(take.level.price) == 0.1978, "the plan's level is not rewritten to the market price"
    priced = signal(run(engine, f.take(8772, "cc_l_1", price="0.1978", minutes=2, origin="text")))
    assert priced.execution == "limit" and priced.closes_deal and fnum(priced.levels[0].price) == 0.1978 and priced.levels[0].origin == "text"


def test_an_unpriced_take_whose_chart_gives_no_current_price_is_market_and_unresolved_o37() -> None:
    """The current-price marker is not read (9049 posts no chart): the close is still at market (O37) and its
    level stays unresolved with the marker and the entry — the uncertainty is carried, never a price invented."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8770, "cc_l_1", entry_price="0.1677", takes=["0.19780"], stop=cc("0.12040"), kind="market", timeframe="4H"))
    record = wire(run(engine, f.take(8771, "cc_l_1", price=None, share=half(), minutes=1, markers=("level_unresolved_chart",))))[0]
    assert record["execution"] == "market" and record["levels"][0]["price"] is None and record["representative_price"] is None
    assert "level_unresolved_chart" in record["markers"] and record["share"]["of_original"] == 0.5


def test_a_take_closed_for_less_than_its_share_stays_active_with_its_remainder_9175() -> None:
    """«закрыл половину» at the plan's one take, then «закрыл второй тейк» at what is left of it (link_l_11,
    9071 → 9175): a close smaller than the take's share does not fill the take — it stays active with its
    remainder, as the channel keeps the line drawn, and the next close at it takes the rest and closes the deal."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(8778, "link_l_11", entry_price="8.924", takes=["12.34"], stop=cc("4.715"), size=2))
    first = signal(run(engine, f.take(9071, "link_l_11", price="10.353", share=half(), minutes=1)))
    assert first.share is not None and first.share.of_original == Fraction(1, 2) and first.share.of_free_remaining == Fraction(1, 2) and not first.closes_deal
    assert first.execution == "market" and fnum(first.levels[0].price) == 10.353, "«закрыл половину» names no price: market, at the current price (O37)"
    take = engine.deals["link_l_11"].takes[0]
    assert take.state == "active" and take.share == Fraction(1) and take.filled == Fraction(1, 2) and take.remaining_share == Fraction(1, 2)
    second = signal(run(engine, f.take(9175, "link_l_11", price="11.748", index=1, minutes=2)))
    assert second.share is not None and second.share.of_original == Fraction(1, 2) and second.share.of_free_remaining == 1 and second.closes_deal
    assert second.execution == "market" and fnum(second.levels[0].price) == 11.748, "«закрыл второй тейк»: the index names the plan's take, the close is at market (O37)"
    assert engine.deals["link_l_11"].status == "closed" and engine.deals["link_l_11"].takes[0].state == "filled"
    assert [level["share"] for level in wire([second])[0]["levels"]] == [0.5], "the level carries the share this close took of the original"


def test_a_close_above_the_free_remaining_is_kept_and_flagged_never_clamped_ledger4() -> None:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8700, "btc_l_22", entry_price="80000", takes=["90000"], stop=cc("70000"), kind="market", size=1),
        f.take(8702, "btc_l_22", price="90000", share=two_thirds(), minutes=1),
    )
    above = signal(run(engine, f.exit(8936, "btc_l_22", share=percent("80"), minutes=2)))
    projected = wire([above])[0]
    assert above.share is not None and above.share.of_free_remaining == Fraction(12, 5), "0.8 ÷ 1/3 = 2.4, as is"
    assert "share_above_free_remaining" in above.markers and "share_above_free_remaining" in projected["wire_notes"]
    assert above.closes_deal and above.position_size_sp == 0 and engine.deals["btc_l_22"].status == "closed"


def test_an_action_under_a_tag_never_born_is_a_warning_and_nothing_is_done_under_it_o44() -> None:
    """«это тоже уже разбирали - если начало за пределами видимой области сообщений - это ворнинг и игнор.»
    (O44): the record of a deal the engine never saw announced is logged as important — the warning log
    (RES-8) — and nothing is done under it: no deal is born, no position is led, whatever the action."""
    f = Facts()
    engine = DealEngine()
    (first, *rest) = run(engine, f.take(8713, "zen_l_1", price="646.46", share=third(), minutes=1))
    assert rest == [] and isinstance(first, NoSignal) and first.kind == "unborn_deal"
    assert first.deal == "zen_l_1" and first.importance == "important" and "context_before_window" in first.markers
    assert engine.deals == {}, "nothing is done under it"
    (again, *rest) = run(engine, f.exit(8714, "zen_l_1", minutes=2))
    assert rest == [] and isinstance(again, NoSignal) and again.kind == "unborn_deal" and again.importance == "important"
    (still, *rest) = run(engine, f.announce(8715, "zen_l_99", entry_price="1", takes=["2"], stop=cc("0.9"), kind="market"))
    assert rest == [] and isinstance(still, SignalResult) and still.importance is None, "an announce is never an unborn record: the deal is born"
    projected = wire([first])[0]
    assert projected["importance"] == "important" and projected["ledger_state"] == "unknown" and "execution" not in projected


def test_o42_a_guaranteed_profit_stop_is_fixed_with_its_own_basis_and_is_never_resolved_at_the_entry() -> None:
    """«гп (гарантированный профит) отличается от бу (безубыток) тем что стоп может стоять выше точки входа. гп и
    бу - никогда не триггерные.» (O42): a ГП is a fixed stop of a basis of its own — never resolved at the entry
    as a БУ is (FACT-15), since it may stand above it. It becomes the position's stop as the channel stated it:
    unpriced by the text and the chart, carried unresolved with the marker (READY-6), never pulled to the entry."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8840, "neo_l_3", entry_price="2.835", takes=["3.25"], stop=cc("2.40", "4H"), kind="market", symbol="NEO", timeframe="4H"))
    unresolved = signal(run(engine, f.stop_set(8841, "neo_l_3", stop=gp(), minutes=1)))
    assert unresolved.stop is not None and unresolved.stop.kind == "fixed" and unresolved.stop.basis == "guaranteed_profit" and unresolved.stop.price is None
    assert "stop_price_unresolved" in unresolved.markers and wire([unresolved])[0]["support"] == "unsupported"
    held = engine.deals["neo_l_3"].stop
    assert held is not None and held.basis == "guaranteed_profit" and held.price is None, "not the entry's 2.835 and not the old 2.40: the ГП, unresolved until the source fixes it"
    above = signal(run(engine, f.stop_set(8842, "neo_l_3", stop=gp("3.10"), minutes=2)))
    assert above.stop is not None and fnum(above.stop.price) == 3.1 and above.stop.origin == "text" and "stop_price_unresolved" not in above.markers
    assert engine.deals["neo_l_3"].stop is not None and fnum(engine.deals["neo_l_3"].stop.price) == 3.1, "a ГП above the entry 2.835: carried as it stands"
    entry_known = DealEngine()
    f2 = Facts()
    run(entry_known, f2.announce(8845, "jto_l_3", entry_price="0.451", takes=["0.5151"], stop=cc("0.3517", "4H"), kind="market", symbol="JTO", timeframe="4H"))
    breakeven = signal(run(entry_known, f2.stop_set(8846, "jto_l_3", stop=bu(), minutes=3)))
    assert breakeven.stop is not None and fnum(breakeven.stop.price) == 0.451, "the same shape under a БУ resolves at the entry (FACT-15): the difference is the ruling's (O42)"


def test_a_close_on_a_deal_never_reported_filled_is_emitted_and_marks_the_ledger_ledger13() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8707, "xmr_l_2", entry_price="566.77", takes=["712.30"], stop=cc("400")))
    results = run(
        engine,
        f.take(8713, "xmr_l_2", price="712.30", share=percent("75"), minutes=1),
        f.stop_set(8713, "xmr_l_2", stop=bu(), minutes=1),
    )
    take_result, stop = signals(results)
    assert "ledger_no_open_position" in take_result.markers and take_result.ledger_state == "announced"
    assert take_result.share is not None and take_result.share.of_free_remaining == Fraction(3, 4)
    assert stop.ledger_state == "open", "the close proves the deal entered; the ledger tracks it as open from then"
    deal = engine.deals["xmr_l_2"]
    assert deal.status == "open" and deal.entries[0].state == "filled" and deal.entries[0].fill_provenance == "inferred"
    assert not deal.open_pendings and deal.allocated == 1, "no filled size is asserted: the announce's allocation stands"
    assert stop.stop is not None and fnum(stop.stop.price) == 566.77 and stop.stop.origin == "chart", "БУ is the entry point (PIN-4)"


def test_a_withdrawn_deal_closed_by_a_message_is_marked_and_then_tracked_open_ledger13() -> None:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8777, "ada_l_18", entry_price="0.2715", takes=["0.4088"], stop=cc("0.1387"), size=2),
        f.cancel(9001, "ada_l_18", minutes=1),
    )
    result = signal(run(engine, f.stop_out(9274, "ada_l_18", minutes=2)))
    assert result.ledger_state == "withdrawn" and "ledger_no_open_position" in result.markers and result.closes_deal
    assert result.share is not None and result.share.of_original == 1 and result.share.of_free_remaining == 1
    assert result.stop is None, "no БУ was ever stated for the deal and the message draws none: none is presumed (O31; 9274 in the corpus)"
    assert wire([result])[0]["support"] == "informational" and engine.deals["ada_l_18"].status == "closed"


# ---- the plan (FACT-5, FACT-12; O9, O13, O13a; RES-3) -------------------------------------------------------


def test_split_one_take_into_two_halves_of_its_share_o13a() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8749, "jto_l_3", entry_price="0.451", takes=["0.5054"], stop=cc("0.3517"), kind="market", timeframe="4H"))
    run(engine, f.cancel(8755, "jto_l_3", minutes=1))
    run(engine, f.fill(8755, "jto_l_3", price="0.4515", manual=True, origin="text", minutes=1))
    split = signal(run(engine, f.plan(8756, "jto_l_3", change="split", prices=["0.5151", "0.5451"], minutes=2)))
    projected = wire([split])[0]
    assert [(fnum(level.price), level.status, level.share) for level in split.levels] == [
        (0.5054, "cancelled", Fraction(1)),
        (0.5151, "active", Fraction(1, 2)),
        (0.5451, "active", Fraction(1, 2)),
    ], "each new take takes half of the split take's own share (O13a)"
    assert projected["representative_price"] == 0.5151 and set(projected["wire_notes"]) == {"level_change_cancel_place", "multi_level_single_price_slot"}
    assert split.execution == "limit" and split.ledger_state == "open"
    assert [str(take.share) for take in engine.deals["jto_l_3"].active_takes] == ["1/2", "1/2"]


def test_a_split_of_a_third_of_the_original_gives_two_sixths_o13a() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8777, "ada_l_18", entry_price="0.2715", takes=["0.4088", "0.5", "0.6"], stop=cc("0.1387"), size=2))
    split = signal(run(engine, f.plan(8791, "ada_l_18", change="split", prices=["0.3455", "0.4088"], replaces="0.4088", minutes=1)))
    assert [level.share for level in split.levels] == [Fraction(1, 3), Fraction(1, 6), Fraction(1, 6)], "a third split in two is a sixth each"


def test_two_equal_takes_of_the_position_o13() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8769, "sol_l_24", entry_price="106.80", stop=cc("72.80"), size=2, take_deferred=True))
    equal = signal(run(engine, f.plan(8793, "sol_l_24", change="equal", prices=["140.30", "121.49"], minutes=1)))
    projected = wire([equal])[0]
    assert [level.share for level in equal.levels] == [Fraction(1, 2), Fraction(1, 2)] and equal.ledger_state == "announced"
    assert projected["wire_notes"] == ["multi_level_single_price_slot"], "nothing was cancelled: the take was deferred (O3)"
    assert projected["representative_price"] == 121.49 and projected["support"] == "unsupported"


def test_an_equal_change_over_an_active_take_lists_the_cancel_and_carries_the_note_ready_1() -> None:
    """8752 «на равных 2 тейка» over the announce's take: the plan is set anew, the take before it gives
    way, the record lists it cancelled with its original share (as the split records do), and the wire
    cannot send that cancel half (READY-1)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8708, "chz_l_4", entry_price="0.04955", takes=["0.06195"], stop=cc("0.03204"), size=1))
    (record,) = signals(run(engine, f.plan(8752, "chz_l_4", change="equal", prices=["0.0679", "0.0728"], minutes=1)))
    assert [(fnum(level.price), level.status, level.share) for level in record.levels] == [(0.06195, "cancelled", Fraction(1)), (0.0679, "active", Fraction(1, 2)), (0.0728, "active", Fraction(1, 2))]
    projected = wire([record])[0]
    assert projected["wire_notes"] == ["level_change_cancel_place", "multi_level_single_price_slot"] and projected["representative_price"] == 0.0679
    assert [take.state for take in engine.deals["chz_l_4"].takes] == ["cancelled", "active", "active"]


def test_two_equal_takes_on_the_remainder_are_shares_of_what_is_left() -> None:
    """8981 «закрыл половину, на остаток сделал 2 тейка»: half closed, the two takes split what remains —
    a quarter of the original each (FACT-12, O13) — and the half-closed take they replace is listed
    cancelled at its original share; the next exit takes 100 % of the free remainder (8994)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8901, "ordi_l_4", entry_price="2.881", takes=["5.83"], stop=cc("2.361"), size=1))
    results = run(
        engine,
        f.take(8981, "ordi_l_4", price="5.83", share=half(), minutes=1),
        f.plan(8981, "ordi_l_4", change="equal", prices=["6.0", "6.5"], minutes=1),
    )
    take, plan = signals(results)
    assert take.position_size_sp == Fraction(1, 2)
    assert [(fnum(level.price), level.status, level.share) for level in plan.levels] == [(5.83, "cancelled", Fraction(1)), (6.0, "active", Fraction(1, 4)), (6.5, "active", Fraction(1, 4))]
    assert wire(results)[1]["wire_notes"] == ["level_change_cancel_place", "multi_level_single_price_slot"]
    (closed,) = signals(run(engine, f.exit(8994, "ordi_l_4", share=None, minutes=2)))
    assert closed.closes_deal and closed.share is not None and closed.share.of_free_remaining == Fraction(1)


def test_a_plan_change_whose_new_takes_are_unread_carries_no_representative_price_res3() -> None:
    """8916, 8948, 9007: «поднял тейк повыше (см. скрин)» with no green picked — the raise cancels the priced
    take and places one the chart did not settle. The one price slot stays empty (RES-3: active levels):
    the cancelled take's price names the level being removed, not a limit to place."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8901, "ordi_l_4", entry_price="2.881", takes=["5.83"], stop=cc("2.361"), size=1))
    (raised,) = signals(run(engine, f.plan(8916, "ordi_l_4", change="raise", prices=[None], replaces="5.83", minutes=1)))
    assert [(level.price, level.status) for level in raised.levels] == [(Decimal("5.83"), "cancelled"), (None, "active")] and raised.execution == "limit"
    projected = wire([raised])[0]
    assert projected["representative_price"] is None and projected["wire_notes"] == ["level_change_cancel_place"]


def test_set_a_take_on_the_remainder_at_a_price_and_raise_it() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9058, "fil_l_3", entry_price="1.067", takes=["1.289"], stop=cc("0.844"), kind="market", timeframe="4H"))
    results = run(
        engine,
        f.take(9068, "fil_l_3", price="1.289", share=percent("80"), minutes=1),
        f.plan(9068, "fil_l_3", change="raise", prices=["1.341"], replaces="1.289", minutes=1),
        f.stop_set(9068, "fil_l_3", stop=bu(), minutes=1),
    )
    take_result, raised, stop = signals(results)
    assert take_result.position_size_sp == Fraction(1, 5) and take_result.share is not None and take_result.share.of_free_remaining == Fraction(4, 5)
    assert [(fnum(level.price), level.status, level.share) for level in raised.levels] == [(1.289, "cancelled", Fraction(1)), (1.341, "active", Fraction(1, 5))]
    assert wire(results)[1]["representative_price"] == 1.341 and wire(results)[1]["wire_notes"] == ["level_change_cancel_place"]
    assert stop.stop is not None and fnum(stop.stop.price) == 1.067


def test_cancel_a_take_level_leaves_a_cancel_only_record() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8777, "ada_l_18", entry_price="0.2715", takes=["0.4088", "0.5"], stop=cc("0.1387"), size=2))
    cancelled = signal(run(engine, f.plan(8795, "ada_l_18", change="cancel", replaces="0.5", minutes=1)))
    projected = wire([cancelled])[0]
    assert [(fnum(level.price), level.status) for level in cancelled.levels] == [(0.5, "cancelled")]
    assert cancelled.execution is None and projected["wire_notes"] == ["cancel_not_carryable"] and projected["support"] == "unsupported"
    assert len(engine.deals["ada_l_18"].active_takes) == 1


def test_the_representative_price_follows_the_contract_rule_res3() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8808, "hype_s_1", entry_price="26.42", takes=["21.17", "16.611"], stop=cc("36.21"), kind="market", side="short", symbol="HYPE"))
    lowered = signal(run(engine, f.plan(8810, "hype_s_1", change="set", prices=["20", "18"], minutes=1, side="short")))
    assert wire([lowered])[0]["representative_price"] == 20, "descending for a short"
    exit_result = signal(run(engine, f.exit(8811, "hype_s_1", minutes=2, reference="22")))
    assert wire([exit_result])[0]["representative_price"] == 22, "a market result with no level carries the text's reference price"


def test_a_chart_default_take_no_plan_level_matches_closes_nothing_and_says_so() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8769, "sol_l_24", entry_price="106.80", stop=cc("72.80"), size=2, take_deferred=True))
    take_result = signal(run(engine, f.take(9255, "sol_l_24", price="121.49", minutes=1)))
    assert take_result.share is not None and take_result.share.of_original is None and take_result.share.of_free_remaining is None
    assert not take_result.closes_deal and engine.deals["sol_l_24"].remaining == 1
    assert any("unresolved" in note for note in take_result.notes)
    # The task setter's decision under O46 (MUSA-20): a close the engine cannot size does not pass silently —
    # the record is the warning log (RES-8); a take the plan matches is sized and carries no importance.
    assert take_result.importance == "important" and wire([take_result])[0]["importance"] == "important"
    run(engine, f.plan(8793, "sol_l_24", change="equal", prices=["140.30", "121.49"], minutes=2))
    (sized,) = signals(run(engine, f.take(9256, "sol_l_24", price="121.49", minutes=3, origin="text")))
    assert sized.share is not None and sized.share.of_original == half().fraction and sized.importance is None


# ---- the stop (FACT-6, FACT-15; LEDGER-11; O3, O15, O19; READY-5, READY-6) ------------------------------


def test_a_bu_stop_whose_entry_price_is_unread_is_unresolved_until_the_source_fixes_it_fact15() -> None:
    """8702 → 8703's shape on a deal the engine saw born with its entry price left unread (the corpus's own 8702
    and 8703 are unborn records under O32): a stated БУ resolves at the entry, or is carried unresolved until a
    follow-up fixes the price."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8700, "wlfi_l_1", entry_price=None, takes=["1.5"], stop=cc("0.8"), symbol="WLFI"))
    results = run(
        engine,
        f.stop_set(8702, "wlfi_l_1", stop=bu(), minutes=1),
        f.stop_set(8703, "wlfi_l_1", stop=fixed("86230").model_copy(update={"basis": "breakeven"}), minutes=30),
    )
    unresolved, resolved = signals(results)
    assert unresolved.stop is not None and unresolved.stop.price is None and "stop_price_unresolved" in unresolved.markers
    assert wire([unresolved])[0]["wire_notes"] == ["stop_price_unresolved"] and wire([unresolved])[0]["support"] == "unsupported"
    assert resolved.stop is not None and fnum(resolved.stop.price) == 86230 and wire([resolved])[0]["support"] == "supported"


def test_a_candle_close_stop_change_is_unsupported_and_a_fixed_one_supported_ready6() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8884, "aave_l_17", entry_price="100", kind="market", symbol="AAVE"))
    candle = signal(run(engine, f.stop_set(8885, "aave_l_17", stop=cc("90"), minutes=1)))
    fixed_stop = signal(run(engine, f.stop_set(8886, "aave_l_17", stop=fixed("95"), minutes=2)))
    assert wire([candle])[0]["wire_notes"] == ["candle_close_stop_not_carryable"] and wire([candle])[0]["support"] == "unsupported"
    assert wire([fixed_stop])[0]["wire_notes"] == [] and wire([fixed_stop])[0]["support"] == "supported"
    assert candle.execution is None and candle.stop is not None and candle.stop.timeframe == "1D"


def test_stop_suppress_carries_the_stop_reference_and_the_o19a_divergence() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8986, "rune_l_11", entry_price="0.4525", takes=["0.5525"], stop=cc("0.3513"), kind="market", timeframe="4H", symbol="RUNE"))
    results = run(
        engine,
        f.take(8991, "rune_l_11", price="0.5525", share=third(), minutes=1),
        f.suppress(8991, "rune_l_11", minutes=1),
    )
    take_result, suppress = signals(results)
    projected = wire(results)
    assert suppress.action == "stop_suppress" and suppress.execution is None and suppress.ledger_state == "open"
    assert suppress.stop is not None and fnum(suppress.stop.price) == 0.3513 and suppress.stop.kind == "candle_close"
    assert "auto_bu_suppressed" in suppress.markers and projected[1]["wire_notes"] == ["auto_bu_suppression_not_carryable"]
    assert [d.marker for d in suppress.divergences] == ["auto_bu_will_be_applied_by_broker"]
    assert take_result.stop is not None and fnum(take_result.stop.price) == 0.3513, "a take carries the position's stop as the channel last drew it (RES-6, O31)"
    assert projected[1]["support"] == "unsupported" and projected[0]["support"] == "supported"
    assert engine.deals["rune_l_11"].auto_bu_suppressed and engine.deals["rune_l_11"].stop is not None and fnum(engine.deals["rune_l_11"].stop.price) == 0.3513, "the suppression moves nothing: the stop stays the channel's"


def test_a_take_presumes_no_bu_and_a_stop_out_carries_the_stated_bu_or_none_o31() -> None:
    """«странный вопрос. Нет.»: the broker's automatic move to БУ after a first take is not the channel's statement,
    and the engine records none of it. A stop-out carries the БУ its message states or draws, else the one the
    channel last stated, else none — never one presumed (LEDGER-11, O31)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9006, "rsr_l_7", entry_price="1.0", takes=["1.5", "2.0"], stop=cc("0.8"), kind="market", symbol="RSR", timeframe="4H"))
    results = run(engine, f.take(9010, "rsr_l_7", price="1.5", minutes=1))
    assert len(results) == 1, "silence after a first take produces no stop fact (LEDGER-11)"
    deal = engine.deals["rsr_l_7"]
    assert deal.stop is not None and fnum(deal.stop.price) == 0.8 and deal.stop.kind == "candle_close", "the ledger keeps the channel's stop as it was: no БУ is presumed"
    taken = results[0]
    assert isinstance(taken, SignalResult) and taken.stop is not None and fnum(taken.stop.price) == 0.8, "the take carries the stop in force at its instant"
    out = signal(run(engine, f.stop_out(9020, "rsr_l_7", minutes=2)))
    assert out.stop is None, "no БУ was stated and the message draws none: the stop-out carries none"
    assert wire([out])[0]["support"] == "informational" and "stop_price_unresolved" not in wire([out])[0]["wire_notes"]

    stated = DealEngine()
    run(stated, f.announce(9006, "inj_l_5", entry_price="3.604", takes=["4.329"], stop=cc("2.858", "4H"), kind="market", symbol="INJ", timeframe="4H", minutes=3))
    run(stated, f.take(9050, "inj_l_5", price="4.329", share=third(), minutes=4), f.stop_set(9066, "inj_l_5", stop=bu(), minutes=5))
    out = signal(run(stated, f.stop_out(9070, "inj_l_5", minutes=6)))
    assert out.stop is not None and out.stop.kind == "fixed" and fnum(out.stop.price) == 3.604, "the БУ the channel last stated (9066)"

    drawn = DealEngine()
    run(drawn, f.announce(9006, "fil_l_3", entry_price="1.067", takes=["1.289", "1.4"], stop=cc("0.844", "4H"), kind="market", symbol="FIL", timeframe="4H", minutes=3))
    run(drawn, f.take(9050, "fil_l_3", price="1.289", share=third(), minutes=4))
    out = signal(run(drawn, f.stop_out(9070, "fil_l_3", minutes=6, stop=fixed("1.1").model_copy(update={"basis": "breakeven", "origin": "chart"}))))
    assert out.stop is not None and fnum(out.stop.price) == 1.1, "the БУ the message itself draws outranks the last stated one"


# ---- exits and stop-outs (FACT-7; LEDGER-6, LEDGER-13; O15, O16, O21; RES-5) ---------------------------


def test_exit_at_market_closes_all_that_remains_o21() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9004, "algo_l_9", entry_price="1.0", takes=["1.2"], stop=cc("0.9"), kind="market", symbol="ALGO", timeframe="4H"))
    result = signal(run(engine, f.exit(9020, "algo_l_9", minutes=1)))
    assert result.execution == "market" and result.closes_deal and result.levels == () and result.stop is None
    assert result.share is not None and result.share.of_original == 1 and result.share.of_free_remaining == 1
    assert result.ledger_state == "open" and result.position_size_sp == 0 and engine.deals["algo_l_9"].status == "closed"


def test_exit_of_the_remaining_third_by_hand_carries_the_reference_price_8741() -> None:
    """8741's shape on a deal the engine saw born (the corpus's own 8741 is an unborn record under O32)."""
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8700, "btc_l_22", entry_price="90000", takes=["103890"], stop=cc("80000"), kind="market"),
        f.take(8702, "btc_l_22", price="97000", share=two_thirds(), minutes=1),
    )

    result = signal(run(engine, f.exit(8741, "btc_l_22", share=ShareOfRemainder(fraction=Fraction(1)), minutes=2, reference="87900", markers=("reference_price_approximate",))))
    projected = wire([result])[0]
    assert result.share is not None and result.share.basis == "remainder" and fnum(result.share.of_original) == 1 / 3 and result.share.of_free_remaining == 1
    assert projected["representative_price"] == 87900 and "reference_price_approximate" in result.markers and result.closes_deal


def test_stop_out_closes_the_remainder_at_the_bu_that_was_set_o15() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8707, "xmr_l_2", entry_price="566.77", takes=["712.30"], stop=cc("400")))
    run(engine, f.take(8713, "xmr_l_2", price="712.30", share=percent("75"), minutes=1))
    run(engine, f.stop_set(8713, "xmr_l_2", stop=bu(), minutes=1))
    results = run(engine, f.stop_out(8723, "xmr_l_2", minutes=2))
    out = signals(results)[0]
    assert out.action == "stop_out" and out.execution == "market" and wire(results)[0]["support"] == "informational"
    assert out.share is not None and out.share.of_original == Fraction(1, 4) and out.share.of_free_remaining == 1 and out.closes_deal
    assert out.stop is not None and out.stop.kind == "fixed" and out.stop.basis == "breakeven" and fnum(out.stop.price) == 566.77
    assert out.position_size_sp == 0 and out.ledger_state == "open"


def test_stop_out_with_an_explicit_share_of_the_original_9090() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9030, "dusk_l_7", entry_price="0.13070", takes=["0.15090", "0.14500"], stop=cc("0.1"), kind="market", timeframe="4H", symbol="DUSK"))
    run(engine, f.take(9050, "dusk_l_7", price="0.15090", share=third(), minutes=1))
    run(engine, f.take(9077, "dusk_l_7", price="0.14500", share=third(), minutes=2))
    run(engine, f.stop_set(9077, "dusk_l_7", stop=bu(), minutes=2))
    out = signal(run(engine, f.stop_out(9090, "dusk_l_7", share=third(), minutes=3)))
    assert out.share is not None and out.share.of_original == Fraction(1, 3) and out.share.of_free_remaining == 1 and out.closes_deal
    assert out.position_size_sp == 0 and out.stop is not None and fnum(out.stop.price) == 0.13070


def test_a_close_on_a_closed_deal_is_emitted_and_annotated_never_suppressed_ledger6_o16() -> None:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(9100, "icp_l_4", entry_price="5", takes=["6"], stop=cc("4")),
        f.exit(9164, "icp_l_4", minutes=1),
    )
    again = signal(run(engine, f.exit(9171, "icp_l_4", minutes=100)))
    assert again.action == "exit" and "ledger_redundant_close" in again.markers and again.ledger_state == "closed"
    assert again.share is not None and again.share.of_original == 1 and again.share.of_free_remaining is None, "no free volume: null, never 0 or 1"
    assert again.closes_deal and wire([again])[0]["support"] == "supported" and "tag_of_closed_deal" not in again.markers


def test_a_close_on_a_never_open_deferred_deal_is_marked_ledger_no_open_position_8807() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8719, "xrp_l_16", entry_price="1.5190", takes=["1.9930"], stop=cc("0.998"), symbol="XRP", timeframe="1D"))
    result = signal(run(engine, f.exit(8807, "xrp_l_16", minutes=1, symbol="XRP", timeframe="1D")))
    assert result.ledger_state == "announced" and "ledger_no_open_position" in result.markers and result.closes_deal
    assert result.share is not None and result.share.of_original == 1 and result.share.of_free_remaining == 1
    assert engine.deals["xrp_l_16"].status == "closed" and engine.deals["xrp_l_16"].entries[0].fill_provenance == "inferred"


def test_the_deal_closes_at_remaining_zero_and_cancels_its_remaining_takes() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9100, "a_l_1", entry_price="1", takes=["1.1", "1.2"], stop=cc("0.9"), kind="market", symbol="A"))
    first = signal(run(engine, f.take(9101, "a_l_1", price="1.1", minutes=1, origin="text")))
    assert not first.closes_deal and engine.deals["a_l_1"].status == "open"
    second = signal(run(engine, f.take(9102, "a_l_1", price="1.2", minutes=2, origin="text")))
    assert second.closes_deal and second.position_size_sp == 0 and engine.deals["a_l_1"].status == "closed"
    assert [take.state for take in engine.deals["a_l_1"].takes] == ["filled", "filled"]
    whole = WholeRemainder()
    assert whole.kind == "whole_remainder"


def test_an_add_under_a_closed_tag_without_an_extension_sizes_the_new_life_once_ledger5() -> None:
    """A 2 СП add under the tag of a closed deal starts a new life of exactly 2 СП (LEDGER-5): the add is
    its whole size — not a size laid down and then grown by itself."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(9010, "a_l_1", entry_price="10", takes=["12"], stop=cc("9"), kind="market", symbol="A"), f.exit(9011, "a_l_1", minutes=1))
    added = signal(run(engine, f.add(9020, "a_l_1", zones=["8"], size=2, minutes=2, symbol="A")))
    deal = engine.deals["a_l_1"]
    assert added.size_sp == 2 and added.position_size_sp == 2 and deal.allocated == 2 and deal.status == "announced"
    assert {"tag_of_closed_deal", "reactivated"} <= set(added.markers) and deal.extends_deal is None
    filled = signal(run(engine, f.fill(9021, "a_l_1", price="8", minutes=3)))
    assert filled.size_sp == 2 and filled.position_size_sp == 2 and filled.ledger_state == "open"


def test_an_add_that_only_redraws_the_positions_stop_carries_no_candle_close_note_and_one_that_moves_it_does_o36() -> None:
    """RES-7 under O36: the candle-close wire note attaches to the results that enter a position or place or
    change a stop. An add carries the stop its message draws as a reference when it is the position's own, and
    takes no note; an add whose chart draws another stop moves it, carries the new stop among its levels and
    takes the note. After O32 no corpus case shows an add with a stop (``add-8779`` is an unborn record), so the
    rule is pinned here on a unit fact."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8770, "bnb_l_19", entry_price="950.80", takes=["1200"], stop=cc("715.10", "4H"), kind="market", symbol="BNB", timeframe="4H"))
    redrawn = signal(run(engine, f.add(8779, "bnb_l_19", zones=["706.70", "510.80"], size=2, take_deferred=True, stop=cc("715.10", "4H"), minutes=10)))
    record = wire([redrawn])[0]
    assert redrawn.stop is not None and redrawn.stop.kind == "candle_close" and fnum(redrawn.stop.price) == 715.1
    assert "candle_close_stop_not_carryable" not in record["wire_notes"] and all(level.role != "stop" for level in redrawn.levels)
    moved = signal(run(engine, f.add(8790, "bnb_l_19", zones=["600"], size=1, stop=cc("700", "4H"), minutes=20)))
    record = wire([moved])[0]
    assert moved.stop is not None and fnum(moved.stop.price) == 700 and [level.role for level in moved.levels] == ["zone", "stop"]
    assert "candle_close_stop_not_carryable" in record["wire_notes"] and record["support"] == "unsupported"
    assert fnum(engine.deals["bnb_l_19"].stop.price if engine.deals["bnb_l_19"].stop else None) == 700


def test_a_stop_set_after_a_first_take_is_supported_as_the_corpus_pins_it_ready6() -> None:
    """A stated «Стоп в БУ» after the first take matches what the broker would do by itself, yet the channel said
    it and the engine knows nothing of the broker's capabilities: the result is ``supported`` on every such corpus
    record (8713, 8843, 8915, 9066, 9068, 9175, 8776) — the owner's O35, settling the Phase 3 brief's sentence."""
    engine = DealEngine()
    f = Facts()
    run(engine, f.announce(9034, "inj_l_5", entry_price="3.604", takes=["4.329"], stop=cc("2.858", "4H"), kind="market", symbol="INJ", timeframe="4H"), f.take(9050, "inj_l_5", price="4.329", share=third(), minutes=1))
    stop = signal(run(engine, f.stop_set(9066, "inj_l_5", stop=bu(), minutes=2)))
    record = wire([stop])[0]
    assert record["support"] == "supported" and "stop_price_unresolved" not in record["wire_notes"] and stop.stop is not None and fnum(stop.stop.price) == 3.604
