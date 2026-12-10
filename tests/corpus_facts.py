"""The acceptance corpus as facts: each builder feeds a fresh engine the context a case needs and then
the case's own messages, and returns the results of those messages (``tests/test_corpus_cases.py``
compares them with ``cases.json``). The facts are what the first profile will hand the engine for
these messages: the levels are the hand-verified chart readings the corpus records, the shares and
sizes the message's words, the markers the profile's reading. Nothing here is read by the engine.
"""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

from fact_builder import Facts, bu, cc, fixed, run
from mozart_support import PROFILE, corpus

from analyst.domain.channel import (
    DealEngine,
    Fact,
    ShareOfOriginal,
    ShareOfRemainder,
    Stop,
)
from analyst.domain.signals.results import Result
from analyst.ports import InterpretationContext

TWO_THIRDS = ShareOfOriginal(fraction=Fraction(2, 3))
THIRD = ShareOfOriginal(fraction=Fraction(1, 3))
HALF = ShareOfOriginal(fraction=Fraction(1, 2))
ALL_LEFT = ShareOfRemainder(fraction=Fraction(1))


def pct(value: str) -> ShareOfOriginal:
    return ShareOfOriginal(fraction=Fraction(value) / 100)


def bu_at(price: str) -> Stop:
    """A БУ stated with its price («БУ на 86230 имеется ввиду»)."""
    return fixed(price).model_copy(update={"basis": "breakeven"})


def play(engine: DealEngine, *facts: Fact) -> list[Result]:
    return [result for fact in facts for result in engine.apply(fact)]


# ---- the long series: btc_l_22 → btc_l_23 ----------------------------------------------------------------------


def btc_context(f: Facts, engine: DealEngine, *, through: int) -> None:
    """8702 → 8703 → 8741 → 8742 → 8768 → 8804, the messages the btc cases start from."""
    series: list[tuple[int, Fact]] = [
        (8702, f.take(8702, "btc_l_22", price="97000", share=TWO_THIRDS, side="long", symbol="BTC", quote="USDT", origin="text")),
        (8702, f.plan(8702, "btc_l_22", change="set", prices=["103890"], origin="text")),
        (8702, f.stop_set(8702, "btc_l_22", stop=bu())),
        (8703, f.stop_set(8703, "btc_l_22", stop=bu_at("86230"), minutes=30)),
        (8741, f.exit(8741, "btc_l_22", share=ALL_LEFT, minutes=60, reference="87900", markers=("reference_price_approximate",))),
        (8742, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True, minutes=61, side="long", symbol="BTC", quote="USDT", timeframe="1D")),
        (8768, f.change(8768, "btc_l_23", prices=["81770", "69240"], roles="zone", size=3, minutes=90)),
        (8804, f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, minutes=120, side="long", symbol="BTC", quote="USDT", timeframe="1D", markers=("ignored_extra_text",), zone_color="yellow")),
    ]
    run(engine, *(fact for message_id, fact in series if message_id <= through))


def take_plan_stop_8702_8703() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    first = play(engine, f.take(8702, "btc_l_22", price="97000", share=TWO_THIRDS, side="long", symbol="BTC", quote="USDT", origin="text"))
    rest = play(
        engine,
        f.plan(8702, "btc_l_22", change="set", prices=["103890"], origin="text"),
        f.stop_set(8702, "btc_l_22", stop=bu()),
        f.stop_set(8703, "btc_l_22", stop=bu_at("86230"), minutes=30),
    )
    return first + rest


def exit_remainder_8741() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    play(
        engine,
        f.take(8702, "btc_l_22", price="97000", share=TWO_THIRDS, side="long", symbol="BTC", quote="USDT", origin="text"),
        f.plan(8702, "btc_l_22", change="set", prices=["103890"], origin="text"),
        f.stop_set(8702, "btc_l_22", stop=bu()),
        f.stop_set(8703, "btc_l_22", stop=bu_at("86230"), minutes=30),
    )
    return play(engine, f.exit(8741, "btc_l_22", share=ALL_LEFT, minutes=60, reference="87900", markers=("reference_price_approximate",)))


def add_8804() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    btc_context(f, engine, through=8768)
    return play(engine, f.add(8804, "btc_l_22", zones=["64330", "50890"], extends="btc_l_23", size=3, minutes=120, side="long", symbol="BTC", quote="USDT", timeframe="1D", markers=("ignored_extra_text",), zone_color="yellow"))


def exit_8936() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    btc_context(f, engine, through=8804)
    return play(
        engine,
        f.exit(8936, "btc_l_22", share=pct("80"), minutes=200, side="long", symbol="BTC", quote="USDT", timeframe="1D"),
        f.plan(8936, "btc_l_22", change="set", prices=["77690"], minutes=200, origin="text"),
        f.stop_set(8936, "btc_l_22", stop=bu_at("64330"), minutes=200),
    )


# ---- entries -------------------------------------------------------------------------------------------------------


def announce_deferred_8700() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8700, "1000pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372"), symbol="1000PEPE"))


def entry_change_8701() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8700, "1000pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372"), symbol="1000PEPE"))
    return play(engine, f.change(8701, "1000pepe_l_25", prices=["0.005999"], takes=["0.00857"], stop=cc("0.003475"), minutes=5, symbol="1000PEPE"))


def announce_market_8704() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"))


def announce_deferred_8742() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True, side="long", symbol="BTC", quote="USDT", timeframe="1D"))


def entry_change_8768() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8742, "btc_l_23", zones=["84090", "71560"], size=3, take_deferred=True, side="long", symbol="BTC", quote="USDT", timeframe="1D"))
    return play(engine, f.change(8768, "btc_l_23", prices=["81770", "69240"], roles="zone", size=3, minutes=30))


def entry_change_8774() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.change(8774, "eth_l_19", prices=["2385", "1771"], roles="zone", size=3, side="long", symbol="ETH", quote="USDT", timeframe=None, markers=("context_before_window",)))


def jto_context(f: Facts, engine: DealEngine) -> None:
    """The export's own messages for jto_l_3 before the case's message (MUSA-14, item 1): the announce 8750
    (photo 5799 — purple 0.4112, green 0.5054, red 0.3120) and the change 8754 (photo 5803 — the pending moved
    to 0.451, the plan's take to 0.5451, the stop reference 0.3517), every level read off its photo on
    2026-12-10. The earlier context announced the deal at 8748 — a ROSE announce in the export — over levels
    mixed from three charts and gave 8754 no take."""
    run(
        engine,
        f.announce(8750, "jto_l_3", entry_price="0.4112", takes=["0.5054"], stop=cc("0.3120", "4H"), timeframe="4H", symbol="JTO"),
        f.change(8754, "jto_l_3", prices=["0.451"], takes=["0.5451"], stop=cc("0.3517", "4H"), minutes=1),
    )


def fill_manual_8755() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    jto_context(f, engine)
    return play(engine, f.cancel(8755, "jto_l_3", minutes=2), f.fill(8755, "jto_l_3", price="0.4515", manual=True, origin="text", minutes=2))


def cancel_fill_plan_8752() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8714, "chz_l_4", entry_price="0.06", takes=["0.07"], stop=cc("0.04"), symbol="CHZ", timeframe="1D"))
    return play(
        engine,
        f.cancel(8752, "chz_l_4", minutes=1, timeframe="4H", symbol="CHZ", markers=("level_unresolved_chart",)),
        f.fill(8752, "chz_l_4", price="0.0564", manual=True, minutes=1, timeframe="4H", stop=cc("0.0398", "4H")),
        f.plan(8752, "chz_l_4", change="equal", prices=["0.0679", "0.0728"], minutes=1, timeframe="4H"),
    )


def cancel_case(tag: str, announce_id: int, cancel_id: int, entry_price: str, symbol: str) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        engine = DealEngine()
        run(engine, f.announce(announce_id, tag, entry_price=entry_price, takes=["2.0"], stop=cc("1.0"), symbol=symbol, timeframe="1D"))
        # The corpus's accepted cancel records carry ``level_unresolved_chart`` (kept there as accepted, O30): the fact carries it.
        return play(engine, f.cancel(cancel_id, tag, minutes=1, markers=("level_unresolved_chart",)))

    return build


def cancel_8706() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.cancel(8706, "wlfi_l_1", prices=[None], side="long", symbol="WLFI", quote="USDT", markers=("level_unresolved_chart",)))


def fill_and_cancels_8803() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8797, "link_l_11", entry_price="8.6", takes=["12.34", "10.36"], stop=cc("4.677"), size=2, symbol="LINK", timeframe="1D"),
        f.change(8798, "link_l_11", prices=["8.526"], minutes=1),
        f.announce(8717, "zec_l_10", entry_price="8.0", takes=["9"], stop=cc("7"), symbol="ZEC", timeframe="1D", minutes=2),
        f.announce(8790, "trx_l_9", entry_price="9.354", takes=["12.34"], stop=cc("4.677"), symbol="TRX", timeframe="1D", minutes=3),
    )
    return play(
        engine,
        f.fill(8803, "link_l_11", price="8.526", minutes=4),
        f.cancel(8803, "zec_l_10", minutes=4, markers=("level_unresolved_chart",)),
        f.cancel(8803, "trx_l_9", minutes=4, markers=("level_unresolved_chart",)),
    )


def bulk_cancel_9001() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8987, "xag_l_2", entry_price="30", stop=cc("25"), symbol="XAG", commodity=True, timeframe="4H"),
        f.announce(9024, "enj_l_3", entry_price="0.2", stop=cc("0.15"), symbol="ENJ", timeframe="4H"),
        f.announce(9025, "theta_l_5", entry_price="1.5", stop=cc("1.2"), symbol="THETA", timeframe="4H"),
    )
    scope = f.scope("all_open_pendings", excludes=("commodities",)).model_copy(update={"note": "Every pending the ledger holds open at this message, minus the commodity deals (xag, xcu, xaut, uko)."})
    return play(engine, f.cancel(9001, scope=scope, minutes=10))


def bulk_cancel_9046() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    # The corpus's own trace of the ledger at 9046 (sushi_l_4, zec_l_13, dash_l_8, rsr_l_8, ordi_l_5 beside the commodities):
    # one quoted pending of it is played, so the ledger has learned the channel's quote (RES-12, O33).
    run(
        engine,
        f.announce(8987, "xag_l_2", entry_price="30", stop=cc("25"), symbol="XAG", commodity=True, timeframe="4H"),
        f.announce(9026, "sushi_l_4", entry_price="1.0", stop=cc("0.8"), symbol="SUSHI", timeframe="4H"),
    )
    scope = f.scope("all_open_pendings").model_copy(update={"note": "Every pending the ledger holds open at this message; the ledger cannot know which pendings filled without a message."})
    return play(engine, f.cancel(9046, scope=scope, minutes=10))


def duplicate(first: int, second: int, tag: str, symbol: str, timeframe: str, kind: str, entry: str, take: str, stop: str) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        engine = DealEngine()
        first_results = play(engine, f.announce(first, tag, entry_price=entry, takes=[take], stop=cc(stop, timeframe), kind=kind, symbol=symbol, timeframe=timeframe))
        return first_results + play(engine, f.announce(second, tag, entry_price=entry, takes=[take], stop=cc(stop, timeframe), kind=kind, symbol=symbol, timeframe=timeframe, minutes=1))

    return build


def reactivation_8732() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08"), symbol="DUSK"),
        f.cancel(8716, "dusk_l_4", minutes=1),
    )
    return play(engine, f.announce(8732, "dusk_l_4", entry_price="0.14489", takes=["0.2098"], stop=cc("0.07888"), minutes=2, symbol="DUSK"))


def add_8779() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.add(8779, "bnb_l_19", zones=["706.70", "510.80"], size=2, take_deferred=True, stop=cc("715.10"), side="long", symbol="BNB", quote="USDT", markers=("context_before_window",)))


def announce_short(message_id: int, tag: str, symbol: str, entry: str, takes: tuple[str, ...], stop: str) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        return play(DealEngine(), f.announce(message_id, tag, entry_price=entry, takes=list(takes), stop=cc(stop), kind="market", side="short", symbol=symbol, flags=["hedge"]))

    return build


# ---- takes, plans, stops -------------------------------------------------------------------------------------------


def xmr_context(f: Facts, engine: DealEngine) -> list[Result]:
    run(engine, f.announce(8707, "xmr_l_2", entry_price="566.77", takes=["712.30"], stop=cc("419.45", "1D"), symbol="XMR", timeframe="1D"))
    return play(
        engine,
        f.take(8713, "xmr_l_2", price="646.46", share=pct("75"), minutes=1),
        f.stop_set(8713, "xmr_l_2", stop=bu(), minutes=1),
    )


def take_8713() -> list[Result]:
    f = Facts()
    return xmr_context(f, DealEngine())


def stop_out_and_announce_8723() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    xmr_context(f, engine)
    return play(
        engine,
        f.stop_out(8723, "xmr_l_2", minutes=2),
        f.announce(8723, "xmr_l_3", entry_price="511.40", takes=["663.90"], stop=cc("354.77"), minutes=2, symbol="XMR", timeframe="1D"),
    )


def take_manual_8776() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    # The plan's takes near-to-far, as the channel counts them: «первый тейк» is the nearest (0.19780) — the
    # order the corpus's record cancels (MUSA-15). The close itself is at market, at the current price of photo
    # 5822 (O37), and names the take it takes (O9, O38).
    run(engine, f.announce(8753, "cc_l_1", entry_price="0.1677", takes=["0.19780", "0.21390"], stop=cc("0.12040", "4H"), kind="market", symbol="CC", timeframe="4H"))
    return play(
        engine,
        f.take(8776, "cc_l_1", price="0.19304", manual=True, index=1, minutes=1),
        f.stop_set(8776, "cc_l_1", stop=bu(), minutes=1),
    )


def split_take_8756() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    jto_context(f, engine)
    run(engine, f.cancel(8755, "jto_l_3", minutes=2), f.fill(8755, "jto_l_3", price="0.4515", manual=True, origin="text", minutes=2))
    return play(engine, f.plan(8756, "jto_l_3", change="split", prices=["0.5151", "0.5451"], minutes=3))


def split_deferred(announce_id: int, plan_id: int, tag: str, symbol: str, timeframe: str, size: int | None, entry: str, take: str, stop: str, new: tuple[str, str]) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        engine = DealEngine()
        run(engine, f.announce(announce_id, tag, entry_price=entry, takes=[take], stop=cc(stop, timeframe), symbol=symbol, timeframe=timeframe, size=size))
        return play(engine, f.plan(plan_id, tag, change="split", prices=list(new), minutes=1))

    return build


def two_takes_8793() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8769, "sol_l_24", entry_price="106.80", stop=cc("72.80"), size=2, take_deferred=True, symbol="SOL", timeframe="1D"))
    return play(engine, f.plan(8793, "sol_l_24", change="equal", prices=["121.49", "140.30"], minutes=1))


def ton_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8865, "ton_l_9", entry_price="1.329", takes=["1.522"], stop=cc("1.135", "4H"), symbol="TON", timeframe="4H"),
        f.plan(8880, "ton_l_9", change="set", prices=["1.550"], minutes=1),
        f.stop_set(8880, "ton_l_9", stop=cc("1.163", "4H"), minutes=1),
    )


def take_no_bu_8925() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    ton_context(f, engine)
    return play(engine, f.take(8925, "ton_l_9", price="1.429", share=THIRD, minutes=2), f.suppress(8925, "ton_l_9", minutes=2))


def take_no_bu_market(announce_id: int, take_id: int, tag: str, symbol: str, entry: str, take: str, stop: str, share: ShareOfOriginal, current: str) -> Callable[[], list[Result]]:
    """``take`` is the plan's take, ``current`` the current price of the take message's own photo — the close is at market there (O37)."""

    def build() -> list[Result]:
        f = Facts()
        engine = DealEngine()
        run(engine, f.announce(announce_id, tag, entry_price=entry, takes=[take], stop=cc(stop, "4H"), kind="market", symbol=symbol, timeframe="4H"))
        return play(engine, f.take(take_id, tag, price=current, share=share, minutes=1), f.suppress(take_id, tag, minutes=1))

    return build


def inj_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(9034, "inj_l_5", entry_price="3.604", takes=["4.329"], stop=cc("2.858", "4H"), kind="market", symbol="INJ", timeframe="4H"),
        f.take(9050, "inj_l_5", price="4.329", share=THIRD, minutes=1),
        f.stop_set(9066, "inj_l_5", stop=bu(), minutes=2),
    )


def stop_set_9066() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(9034, "inj_l_5", entry_price="3.604", takes=["4.329"], stop=cc("2.858", "4H"), kind="market", symbol="INJ", timeframe="4H"),
        f.take(9050, "inj_l_5", price="4.329", share=THIRD, minutes=1),
    )
    return play(engine, f.stop_set(9066, "inj_l_5", stop=bu(), minutes=2))


def take_9067() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    inj_context(f, engine)
    return play(engine, f.take(9067, "inj_l_5", price="4.042", share=pct("17"), minutes=3, markers=("reconciliation_note",)))


def take_9068() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9058, "fil_l_3", entry_price="1.067", takes=["1.289"], stop=cc("0.844", "4H"), kind="market", symbol="FIL", timeframe="4H"))
    return play(
        engine,
        f.take(9068, "fil_l_3", price="1.246", share=pct("80"), minutes=1),
        f.plan(9068, "fil_l_3", change="raise", prices=["1.341"], replaces="1.289", minutes=1),
        f.stop_set(9068, "fil_l_3", stop=bu(), minutes=1),
    )


def fill_take_no_bu_9113() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(9095, "xag_l_3", entry_price="83.37", takes=["93.61"], stop=cc("72.96", "4H"), symbol="XAG", timeframe="4H", commodity=True))
    return play(
        engine,
        f.fill(9113, "xag_l_3", price="83.37", minutes=1),
        f.take(9113, "xag_l_3", price="86.97", share=THIRD, minutes=1),
        f.suppress(9113, "xag_l_3", minutes=1),
    )


def link_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8797, "link_l_11", entry_price="8.526", takes=["12.34", "10.36"], stop=cc("4.677"), size=2, symbol="LINK", timeframe="1D"),
        f.fill(8803, "link_l_11", price="8.526", minutes=1),
        # 8851 closed the plan's second take (the corpus's context); O37: the index names it, the price is the close's own.
        f.take(8851, "link_l_11", price="10.36", index=2, minutes=2),
        f.stop_set(9071, "link_l_11", stop=bu(), minutes=3),
    )


def take_9175() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    link_context(f, engine)
    return play(engine, f.take(9175, "link_l_11", price="11.748", index=1, minutes=4, markers=("size_note",)))


def take_8915() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], kind="market", symbol="NEO", timeframe="4H"))
    return play(engine, f.take(8915, "neo_l_3", price="0.007439", share=HALF, minutes=1), f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1))


def sol_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8769, "sol_l_24", entry_price="106.80", stop=cc("72.80"), size=2, take_deferred=True, symbol="SOL", timeframe="1D"),
        f.plan(8793, "sol_l_24", change="equal", prices=["121.49", "140.30"], minutes=1),
        f.cancel(9001, scope=f.scope("all_open_pendings", excludes=("commodities",)), minutes=2),
    )


def take_9255() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    sol_context(f, engine)
    return play(engine, f.take(9255, "sol_l_24", price="121.21", index=1, minutes=3, markers=("size_note",)), f.suppress(9255, "sol_l_24", minutes=3))


def xcu_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8946, "xcu_l_1", entry_price="81.84", takes=["96.079"], stop=cc("67.649", "24H"), symbol="XCU", timeframe="24H", commodity=True),
        f.cancel(9046, scope=f.scope("all_open_pendings"), minutes=1),
    )


def late_report_9056() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    xcu_context(f, engine)
    return play(
        engine,
        f.fill(9056, "xcu_l_1", price="5.7971", minutes=2, markers=("late_report",), timeframe="4H", stop=cc("5.5106", "4H")),
        f.take(9056, "xcu_l_1", price="6.09938", minutes=2, markers=("late_report",)),
    )


def chr_context(f: Facts, engine: DealEngine) -> None:
    """The export's own messages for chr_l_5 before the case's message (MUSA-15): the announce 8879 «С текущих» (photo
    5889 — purple 0.0182, green 0.0235, red 0.0130), then 8931 «закрыл 2/3 позы / На остаток поднял тейк повыше / Стоп
    в БУ» (photo 5938 — green 0.02455, purple 0.01824, the 0.02174 box the current price): two thirds closed at
    market (O37), the take raised to 0.02455, the stop to БУ."""
    run(
        engine,
        f.announce(8879, "chr_l_5", entry_price="0.0182", takes=["0.0235"], stop=cc("0.0130", "4H"), kind="market", symbol="CHR", timeframe="4H"),
        f.take(8931, "chr_l_5", price="0.02174", share=TWO_THIRDS, minutes=1),
        f.plan(8931, "chr_l_5", change="raise", prices=["0.02455"], replaces="0.0235", minutes=1),
        f.stop_set(8931, "chr_l_5", stop=bu(), minutes=1),
    )


HALF_OF_REMAINDER = ShareOfRemainder(fraction=Fraction(1, 2))


def take_8947() -> list[Result]:
    """«Закрыл еще половину остатка по текущей цене» (8947): a close by hand naming no take — half of the remainder at
    the current price 0.02335 of photo 5952 (O37); the plan's take stands (O38)."""
    f = Facts()
    engine = DealEngine()
    chr_context(f, engine)
    return play(engine, f.take(8947, "chr_l_5", price="0.02335", share=HALF_OF_REMAINDER, manual=True, minutes=2))


def take_8951() -> list[Result]:
    """«закрыл последний тейк прямо у цели» (8951): the plan's last take, named and unpriced — at market, at the current
    price 0.02452 of photo 5956 (O37); it takes all that remains and closes the deal (O38)."""
    f = Facts()
    engine = DealEngine()
    chr_context(f, engine)
    run(engine, f.take(8947, "chr_l_5", price="0.02335", share=HALF_OF_REMAINDER, manual=True, minutes=2))
    return play(engine, f.take(8951, "chr_l_5", price="0.02452", names_take=True, minutes=3))


def announce_s_lines_8795() -> list[Result]:
    """«Новая отложка, на 3 СП, пока без тейка» over the S1–S4 chart (photo 5833): no entry level is read off it —
    the fact carries the profile's two markers, the level unresolved and the warning (O43)."""
    f = Facts()
    return play(DealEngine(), f.announce(8795, "eth_l_20", entry_price=None, size=3, take_deferred=True, markers=("level_unresolved_chart", "chart_gives_no_level"), symbol="ETH", timeframe="1D"))


def dusk_announce(f: Facts) -> Fact:
    """The export's announce of dusk_l_7 (9033, photo 6021): market at 0.13070, ONE take 0.16378, stop 0.09771 —
    read off the photo on 2026-12-10 (MUSA-14, item 1). The earlier context announced two takes at a 9030 that is
    commentary in the export."""
    return f.announce(9033, "dusk_l_7", entry_price="0.13070", takes=["0.16378"], stop=cc("0.09771", "4H"), kind="market", symbol="DUSK", timeframe="4H")


def take_9050() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, dusk_announce(f))
    return play(engine, f.take(9050, "dusk_l_7", price="0.145", share=THIRD, origin="text", minutes=1), f.suppress(9050, "dusk_l_7", minutes=1))


def take_9077() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, dusk_announce(f), f.take(9050, "dusk_l_7", price="0.145", share=THIRD, origin="text", minutes=1), f.suppress(9050, "dusk_l_7", minutes=1))
    return play(engine, f.take(9077, "dusk_l_7", price="0.15086", share=THIRD, minutes=2, markers=("reconciliation_note",)), f.stop_set(9077, "dusk_l_7", stop=bu(), minutes=2))


def dusk_context(f: Facts, engine: DealEngine) -> None:
    """The export's own messages for dusk_l_7 before the stop-out (MUSA-14, item 1): the announce 9033 (photo
    6021 — one take, 0.16378), the take 9050 at the text's 0.145 with «Без БУ пока что», and the take 9077 at
    the plan's 0.16378 (photo 6054 draws 0.16378 and 0.14500 by then) with the stop to БУ."""
    run(
        engine,
        dusk_announce(f),
        f.take(9050, "dusk_l_7", price="0.145", share=THIRD, origin="text", minutes=1),
        f.suppress(9050, "dusk_l_7", minutes=1),
        f.take(9077, "dusk_l_7", price="0.15086", share=THIRD, minutes=2, markers=("reconciliation_note",)),
        f.stop_set(9077, "dusk_l_7", stop=bu(), minutes=2),
    )


def keep_only_8940() -> list[Result]:
    """«Из хэдж-шортов оставляю только #btc_s_6» (MUSA-14, item 6): a bulk exit of the shorts' side minus the tag
    written whole (O7, RES-12). The context is btc_s_6, announced at 8833 and still open — the only hedge short the
    ledger holds at 8940 — so no per-deal result follows and the scoped record is the important log (O33)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8833, "btc_s_6", entry_price="68450", takes=["55100"], stop=cc("82100"), kind="market", side="short", symbol="BTC", timeframe="1D", flags=["hedge"], size=3))
    return play(engine, f.exit(8940, side="short", scope=f.scope("all_open_shorts", excludes=("btc_s_6",)), minutes=1))


def keep_only_9025() -> list[Result]:
    """«из последних лонгов оставил только ICP» (MUSA-14, item 6): a bulk exit whose «последних» names a set the
    text does not enumerate — the scope is unclear, no target is resolved and the scoped record is the important
    log (O33). The context is icp_l_3, announced at 8992 (the engine's own reading of that chart)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8992, "icp_l_3", entry_price="2.522", takes=["3.003"], stop=cc("2.031"), kind="market", symbol="ICP", timeframe="4H"))
    return play(engine, f.exit(9025, side="long", scope=f.scope("unclear", excludes=("icp_l_3",)), minutes=1))


def split_take_8763() -> list[Result]:
    """«#rose_l_8 - это разделил на 2 тейка»: rose_l_8 was announced at 8748 (deferred: 0.01871 / 0.02449 /
    0.01299) and is still pending at 8763; the take in force is split in two (O13a)."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8748, "rose_l_8", entry_price="0.01871", takes=["0.02449"], stop=cc("0.01299", "1D"), symbol="ROSE", timeframe="1D"))
    return play(engine, f.plan(8763, "rose_l_8", change="split", prices=["0.02287", "0.02449"], minutes=1, timeframe="1D"))


def stop_out_9090() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    dusk_context(f, engine)
    return play(engine, f.stop_out(9090, "dusk_l_7", share=THIRD, minutes=3))


def ada_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8777, "ada_l_18", entry_price="0.2715", takes=["0.4088"], stop=cc("0.1387"), size=2, symbol="ADA", timeframe="1D"),
        f.plan(8791, "ada_l_18", change="split", prices=["0.3455", "0.4088"], minutes=1),
        f.cancel(9001, scope=f.scope("all_open_pendings", excludes=("commodities",)), minutes=2),
    )


def stop_out_9274() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    ada_context(f, engine)
    return play(engine, f.stop_out(9274, "ada_l_18", minutes=3, markers=("reading_contested",)))


def exit_market(announce_id: int, exit_id: int, tag: str, symbol: str) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        engine = DealEngine()
        run(engine, f.announce(announce_id, tag, entry_price="1.0", takes=["1.2"], stop=cc("0.9"), kind="market", symbol=symbol, timeframe="4H"))
        return play(engine, f.exit(exit_id, tag, minutes=1))

    return build


def exit_8807() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8719, "xrp_l_16", entry_price="1.5190", takes=["1.9930"], stop=cc("0.998"), symbol="XRP", timeframe="1D"))
    return play(engine, f.exit(8807, "xrp_l_16", minutes=1))


# ---- bulk exits ------------------------------------------------------------------------------------------------------


def open_longs_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"),
        f.announce(8705, "dash_l_5", entry_price="84.40", takes=["117.30"], stop=cc("51.29"), kind="market", symbol="DASH"),
        f.take(8702, "btc_l_22", price="97000", share=TWO_THIRDS, side="long", symbol="BTC", quote="USDT", origin="text", minutes=1),
    )


def bulk_exit_8712() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    open_longs_context(f, engine)
    return play(engine, f.exit(8712, side="long", scope=f.scope("all_open_longs", excludes=("bnb_l_19", "btc_l_22", "eth_l_19", "sol_l_23", "zen_l_1", "dash_l_5", "xmr_l_2")).model_copy(update={"note": "Resolved against the ledger's latest state per deal (O7)."}), minutes=2))


def bulk_exit_8734() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    open_longs_context(f, engine)
    run(
        engine,
        f.announce(8720, "h_l_1", entry_price="0.20220", takes=["0.27730"], stop=cc("0.12699"), kind="market", symbol="H", timeframe="4H", flags=["risk"], minutes=1),
        f.announce(8722, "at_l_1", entry_price="0.17370", takes=["0.22490"], stop=cc("0.12234"), kind="market", symbol="AT", timeframe="4H", minutes=1),
    )
    return play(
        engine,
        f.exit(8734, "zen_l_1", minutes=2),
        f.exit(8734, "dash_l_5", minutes=2),
        f.exit(8734, "h_l_1", minutes=2),
        f.exit(8734, "at_l_1", minutes=2),
    )


TWELVE = (
    ("icp_l_4", "ICP", "deferred"), ("fil_l_4", "FIL", "market"), ("op_l_5", "OP", "deferred"), ("atom_l_5", "ATOM", "market"), ("dusk_l_8", "DUSK", "market"),
    ("zec_l_14", "ZEC", "market"), ("dash_l_9", "DASH", "market"), ("aero_l_4", "AERO", "market"), ("tia_l_5", "TIA", "market"), ("comp_l_4", "COMP", "deferred"),
    ("ondo_l_11", "ONDO", "market"), ("sei_l_14", "SEI", "market"),
)


def twelve_context(f: Facts, engine: DealEngine) -> None:
    for index, (tag, symbol, kind) in enumerate(TWELVE):
        run(engine, f.announce(9100 + index, tag, entry_price="1.0", takes=["1.2", "1.3"], stop=cc("0.9"), kind=kind, symbol=symbol, timeframe="4H"))
    run(
        engine,
        f.take(9162, "fil_l_4", price="1.2", share=HALF, minutes=1),
        f.take(9161, "tia_l_5", price="1.2", share=THIRD, minutes=1),
    )


def bulk_exit_9164() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    twelve_context(f, engine)
    return play(engine, *(f.exit(9164, tag, minutes=2) for tag, _, _ in TWELVE))


def bulk_exit_9171() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    twelve_context(f, engine)
    run(engine, *(f.exit(9164, tag, minutes=2) for tag, _, _ in TWELVE))
    return play(engine, *(f.exit(9171, tag, minutes=100) for tag, _, _ in TWELVE))


def shorts_context(f: Facts, engine: DealEngine, *, with_bnb: bool = False) -> None:
    run(
        engine,
        f.announce(8833, "btc_s_6", entry_price="68450", takes=["55100"], stop=cc("82100"), kind="market", side="short", symbol="BTC", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "eth_s_5", entry_price="2045", takes=["1410"], stop=cc("2690"), kind="market", side="short", symbol="ETH", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "xrp_s_2", entry_price="1.3466", takes=["0.9575"], stop=cc("1.7455"), kind="market", side="short", symbol="XRP", timeframe="1D", flags=["hedge"], size=1),
    )
    if with_bnb:
        run(engine, f.announce(8835, "bnb_s_6", entry_price="588.0", takes=["457.0"], stop=cc("721.0"), kind="market", side="short", symbol="BNB", timeframe="1D", flags=["hedge"], size="1.5", minutes=1))


def exit_shorts_8811() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8808, "hype_s_1", entry_price="26.42", takes=["21.17", "16.611"], stop=cc("36.21"), kind="market", side="short", symbol="HYPE", flags=["hedge"]),
        f.announce(8809, "xrp_s_1", entry_price="1.33", takes=["1.121", "0.963"], stop=cc("1.7111"), kind="market", side="short", symbol="XRP", flags=["hedge"], minutes=1),
    )
    return play(engine, f.exit(8811, "hype_s_1", minutes=2), f.exit(8811, "xrp_s_1", minutes=2))


def exit_shorts_8937() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    shorts_context(f, engine, with_bnb=True)
    return play(engine, f.exit(8937, "xrp_s_2", minutes=2), f.exit(8938, "bnb_s_6", minutes=3), f.exit(8939, "eth_s_5", minutes=4))


def fill_take_8843() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8841, "zec_l_11", entry_price="310.19", takes=["386.70"], stop=cc("234.50", "4H"), symbol="ZEC", timeframe="4H"))
    return play(engine, f.fill(8843, "zec_l_11", price="310.19", minutes=1), f.take(8843, "zec_l_11", price="365.38", minutes=1))


def exit_8794() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(engine, f.change(8774, "eth_l_19", prices=["2385", "1771"], roles="zone", size=3, side="long", symbol="ETH", quote="USDT", markers=("context_before_window",)))
    return play(engine, f.exit(8794, "eth_l_19", minutes=1, reference="2375"))


def shorts_8833() -> list[Result]:
    f = Facts()
    return play(DealEngine(), *shorts_facts(f))


def shorts_facts(f: Facts) -> list[Fact]:
    return [
        f.announce(8833, "btc_s_6", entry_price="68450", takes=["55100"], stop=cc("82100"), kind="market", side="short", symbol="BTC", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "eth_s_5", entry_price="2045", takes=["1410"], stop=cc("2690"), kind="market", side="short", symbol="ETH", timeframe="1D", flags=["hedge"], size=3),
        f.announce(8833, "xrp_s_2", entry_price="1.3466", takes=["0.9575"], stop=cc("1.7455"), kind="market", side="short", symbol="XRP", timeframe="1D", flags=["hedge"], size=1),
    ]


def short_8835() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8835, "bnb_s_6", entry_price="588.0", takes=["457.0"], stop=cc("721.0"), kind="market", side="short", symbol="BNB", timeframe="1D", flags=["hedge"], size="1.5"))


def risk_9287() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(9287, "op_l_7", entry_price="0.13540", takes=["0.17690"], stop=cc("0.09370"), kind="market", symbol="OP", flags=["risk"]))


def commodity_8821() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8821, "xaut_l_1", entry_price="4258.0", takes=["4782.0"], stop=cc("3752.0"), kind="market", symbol="XAUT", size=3, commodity=True))


def deferred_24h_8946() -> list[Result]:
    f = Facts()
    return play(DealEngine(), f.announce(8946, "uko_l_1", entry_price="81.84", takes=["96.079"], stop=cc("67.649", "24H"), symbol="UKO", timeframe="24H", commodity=True))


# ---- retraction, no-signals, deletes -------------------------------------------------------------------------------


def neo_vet_context(f: Facts, engine: DealEngine) -> None:
    run(
        engine,
        f.announce(8854, "vet_l_5", entry_price="0.006809", takes=["0.007848"], stop=cc("0.005763", "4H"), symbol="VET", timeframe="4H"),
        f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], kind="market", symbol="NEO", timeframe="4H", minutes=1),
        f.take(8915, "neo_l_3", price="0.007439", share=HALF, minutes=2),
        f.stop_set(8915, "neo_l_3", stop=bu(), minutes=2),
    )


def retraction_8920() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    neo_vet_context(f, engine)
    return play(
        engine,
        f.retract(
            8920,
            withdraws=8915,
            withdraws_deal="neo_l_3",
            deal="vet_l_5",
            minutes=3,
            reply_to=8915,
            replacements=(
                f.take(8920, "vet_l_5", price="0.007439", share=HALF, minutes=3),
                f.stop_set(8920, "vet_l_5", stop=bu(), minutes=3),
            ),
        ),
    )


def commentary_8921() -> list[Result]:
    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8840, "neo_l_3", entry_price="0.006809", takes=["0.007848"], kind="market", symbol="NEO", timeframe="4H"),
        f.take(8915, "neo_l_3", price="0.007439", share=HALF, minutes=1),
        f.stop_set(8915, "neo_l_3", stop=bu(), minutes=1),
    )
    return play(engine, f.commentary(8921, "neo_l_3", minutes=2))


def no_signal_case(kind: str, message_id: int, deal: str | None) -> Callable[[], list[Result]]:
    def build() -> list[Result]:
        f = Facts()
        return play(DealEngine(), f.unhandled(message_id, deal) if kind == "unhandled" else f.voice(message_id) if kind == "voice" else f.commentary(message_id, deal))

    return build


def delete_open_8704() -> list[Result]:
    from corpus_support import tombstone_time

    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8704, "zen_l_1", entry_price="12.160", takes=["16.380"], stop=cc("7.93"), kind="market", symbol="ZEN"))
    return play(engine, f.deleted(8704, at=tombstone_time("delete-open-8704")))


def delete_no_open_8716() -> list[Result]:
    """The no-open delete case, re-pinned under O32 on 8716 after its own cancel: dusk_l_4 was announced at 8711 — the
    engine saw it — and the cancel withdraws it; nothing under the tag follows before 8732, three days later."""
    from corpus_support import tombstone_time

    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8711, "dusk_l_4", entry_price="0.15", takes=["0.21"], stop=cc("0.08"), symbol="DUSK", timeframe="1D"),
        f.cancel(8716, "dusk_l_4", minutes=1, markers=("level_unresolved_chart",)),
    )
    return play(engine, f.deleted(8716, at=tombstone_time("delete-no-open-8716")))


def edit_take_8713() -> list[Result]:
    """The synthetic edit of 8713 (O39): the original revision as the profile reads the export's text, then the edit —
    a retraction of the message's own id carrying the corrected close («закрыл половину») as its replacement. The
    original's reading is taken from the profile directly: the builders' ``Facts`` hands a case message's facts to
    the profile's reading of the same kind, and the edit supersedes the export's text."""
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8707, "xmr_l_2", entry_price="566.77", takes=["712.30"], stop=cc("419.45", "1D"), symbol="XMR", timeframe="1D"))
    play(engine, *PROFILE.interpret(corpus()[8713], InterpretationContext.from_ledger(engine.deals, engine.journal)))
    return play(
        engine,
        f.retract(8713, withdraws=8713, withdraws_deal=None, deal="xmr_l_2", minutes=5, reply_to=8707, replacements=(f.take(8713, "xmr_l_2", price="646.46", share=HALF, minutes=5),)),
    )


def delete_pendings_8700() -> list[Result]:
    """The tombstone of the deferred announce 8700 after its pending was re-placed at 8701 (O40): the blueprint is
    withdrawn with the message."""
    from corpus_support import tombstone_time

    f = Facts()
    engine = DealEngine()
    run(
        engine,
        f.announce(8700, "1000pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372"), symbol="1000PEPE"),
        f.change(8701, "1000pepe_l_25", prices=["0.005999"], takes=["0.00857"], stop=cc("0.003475"), minutes=5, symbol="1000PEPE"),
    )
    return play(engine, f.deleted(8700, at=tombstone_time("delete-pendings-8700")))


def delete_multi_8833() -> list[Result]:
    from corpus_support import tombstone_time

    f = Facts()
    engine = DealEngine()
    run(engine, *shorts_facts(f))
    return play(engine, f.deleted(8833, at=tombstone_time("delete-multi-8833")))


BUILDERS: dict[str, Callable[[], list[Result]]] = {
    "announce-deferred-8700": announce_deferred_8700,
    "entry-change-8701": entry_change_8701,
    "announce-market-8704": announce_market_8704,
    "announce-deferred-8742": announce_deferred_8742,
    "entry-change-8768": entry_change_8768,
    "add-8804": add_8804,
    "entry-change-8774": entry_change_8774,
    "fill-manual-8755": fill_manual_8755,
    "cancel-fill-plan-8752": cancel_fill_plan_8752,
    "cancel-8706": cancel_8706,
    "cancel-8716": cancel_case("dusk_l_4", 8711, 8716, "0.15", "DUSK"),
    "cancel-8782": cancel_case("scrt_l_2", 8725, 8782, "0.3", "SCRT"),
    "cancel-8786": cancel_case("dusk_l_5", 8736, 8786, "0.2", "DUSK"),
    "cancel-8788": cancel_case("zro_l_1", 8740, 8788, "0.4", "ZRO"),
    "cancel-9200": cancel_case("zec_l_16", 9196, 9200, "30", "ZEC"),
    "fill-and-cancels-8803": fill_and_cancels_8803,
    "bulk-cancel-9001": bulk_cancel_9001,
    "bulk-cancel-9046": bulk_cancel_9046,
    "duplicate-8865-8866": duplicate(8865, 8866, "ton_l_9", "TON", "4H", "deferred", "1.329", "1.522", "1.135"),
    "duplicate-8896-8897": duplicate(8896, 8897, "algo_l_8", "ALGO", "4H", "market", "0.1116", "0.1332", "0.0899"),
    "duplicate-8909-8910": duplicate(8909, 8910, "comp_l_3", "COMP", "4H", "deferred", "20.77", "24.49", "16.99"),
    "duplicate-9008-9009": duplicate(9008, 9009, "sei_l_12", "SEI", "4H", "market", "0.0636", "0.0748", "0.05227"),
    "reactivation-8732": reactivation_8732,
    "add-8779": add_8779,
    "announce-short-8808": announce_short(8808, "hype_s_1", "HYPE", "26.42", ("21.17", "16.611"), "36.21"),
    "announce-short-8809": announce_short(8809, "xrp_s_1", "XRP", "1.33", ("1.121", "0.963"), "1.7111"),
    "take-plan-stop-8702-8703": take_plan_stop_8702_8703,
    "exit-remainder-8741": exit_remainder_8741,
    "take-8713": take_8713,
    "take-manual-8776": take_manual_8776,
    "split-take-8756": split_take_8756,
    "split-take-8763": split_take_8763,
    "take-9050": take_9050,
    "take-9077": take_9077,
    "keep-only-8940": keep_only_8940,
    "keep-only-9025": keep_only_9025,
    "split-take-8757": split_deferred(8748, 8757, "hype_l_8", "HYPE", "4H", 1, "32.730", "39.59", "25.62", ("36.685", "39.59")),
    "split-take-8791": split_deferred(8777, 8791, "ada_l_18", "ADA", "1D", 2, "0.2715", "0.4088", "0.1387", ("0.3455", "0.4088")),
    "split-take-8792": split_deferred(8719, 8792, "xrp_l_16", "XRP", "1D", 1, "1.5190", "1.9930", "0.998", ("1.788", "1.993")),
    "two-takes-8793": two_takes_8793,
    "take-no-bu-8925": take_no_bu_8925,
    "take-no-bu-8991": take_no_bu_market(8986, 8991, "rune_l_11", "RUNE", "0.4525", "0.5525", "0.3513", THIRD, "0.4943"),
    "take-no-bu-9032": take_no_bu_market(9027, 9032, "chr_l_7", "CHR", "0.02469", "0.03029", "0.01899", HALF, "0.02729"),
    "stop-set-9066": stop_set_9066,
    "take-9067": take_9067,
    "take-9068": take_9068,
    "fill-take-no-bu-9113": fill_take_no_bu_9113,
    "take-9175": take_9175,
    "take-8915": take_8915,
    "take-9255": take_9255,
    "exit-8936": exit_8936,
    "late-report-9056": late_report_9056,
    "stop-out-9090": stop_out_9090,
    "stop-out-9274": stop_out_9274,
    "exit-9014": exit_market(9006, 9014, "rsr_l_7", "RSR"),
    "exit-9020": exit_market(9004, 9020, "algo_l_9", "ALGO"),
    "exit-8807": exit_8807,
    "stop-out-and-announce-8723": stop_out_and_announce_8723,
    "bulk-exit-8712": bulk_exit_8712,
    "bulk-exit-8734": bulk_exit_8734,
    "bulk-exit-9164": bulk_exit_9164,
    "bulk-exit-9171": bulk_exit_9171,
    "exit-shorts-8811": exit_shorts_8811,
    "exit-shorts-8937-8939": exit_shorts_8937,
    "fill-take-8843": fill_take_8843,
    "take-8947": take_8947,
    "take-8951": take_8951,
    "announce-s-lines-8795": announce_s_lines_8795,
    "edit-take-8713": edit_take_8713,
    "exit-8794": exit_8794,
    "shorts-8833": shorts_8833,
    "short-8835": short_8835,
    "risk-9287": risk_9287,
    "commodity-8821": commodity_8821,
    "deferred-24h-8946": deferred_24h_8946,
    "retraction-8920": retraction_8920,
    "commentary-8921": commentary_8921,
    "commentary-8810": no_signal_case("commentary", 8810, None),
    "unhandled-9165": no_signal_case("unhandled", 9165, None),
    "unhandled-9166": no_signal_case("unhandled", 9166, None),
    "unhandled-8996": no_signal_case("unhandled", 8996, "xag_l_2"),
    "voice-8787": no_signal_case("voice", 8787, None),
    "voice-9284": no_signal_case("voice", 9284, None),
    "commentary-8710": no_signal_case("commentary", 8710, None),
    "commentary-8813": no_signal_case("commentary", 8813, None),
    "commentary-8955": no_signal_case("commentary", 8955, None),
    "commentary-9015": no_signal_case("commentary", 9015, None),
    "commentary-9173": no_signal_case("commentary", 9173, None),
    "commentary-9286": no_signal_case("commentary", 9286, None),
    "commentary-8941": no_signal_case("commentary", 8941, "btc_l_22"),
    "commentary-9278": no_signal_case("commentary", 9278, None),
    "commentary-9281": no_signal_case("commentary", 9281, None),
    "commentary-9300": no_signal_case("commentary", 9300, None),
    "commentary-9280": no_signal_case("commentary", 9280, None),
    "commentary-8800": no_signal_case("commentary", 8800, None),
    "commentary-8806": no_signal_case("commentary", 8806, "btc_l_22"),
    "delete-open-8704": delete_open_8704,
    "delete-no-open-8716": delete_no_open_8716,
    "delete-multi-8833": delete_multi_8833,
    "delete-pendings-8700": delete_pendings_8700,
}
