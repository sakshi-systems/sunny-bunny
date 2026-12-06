"""One focused test per lifecycle rule, on synthetic facts.

The representative cases (``test_engine_cases``) show the engine agreeing with the reference on
every case; these tests pin each rule on its own, including the ones no case exercises: a share
over the remainder, an unknown take share, a stated-remainder mismatch, a close with a residual,
an unresolved timeframe, a deal without a stop, an implied bulk scope, the automatic breakeven,
tag reuse without a single live sibling, and the snapshot. ``all_results`` gathers every result
the rule scenarios and the cases produce so the vocabulary test can prove that every result
kind, flag and wire note of the contract is emitted somewhere.
"""

import json
from datetime import UTC, datetime
from fractions import Fraction

import pytest

from analyst.domain.channel import (
    BulkCancel,
    BulkExit,
    CloseConfirmed,
    Correction,
    DealEngine,
    EntryAnnounced,
    Exit,
    FactSource,
    Instrument,
    Level,
    Share,
    TakeLevelsSet,
)
from analyst.domain.format import format_decimal, format_fraction, parse_fraction
from analyst.domain.signals import NoSignalResult, Result, Wire
from analyst.domain.vocabulary import FLAGS, RESULT_KINDS, WIRE_NOTES
from analyst.ports import DealEngineProtocol
from tests.case_expectations import EXPECTED
from tests.case_facts import A04, BTC_L_23_LIVE, CASES, E01, E03, Case, opened, pending
from tests.engine_support import (
    Message,
    announced,
    bulk_cancel,
    bulk_exit,
    cancelled,
    chart_stop,
    close_confirmed,
    correction,
    d,
    dicts,
    exit_,
    no_signal,
    run,
    size_added,
    stop_moved,
    take_cancelled,
    take_split,
    text_stop,
    withheld,
)

WHEN = datetime(2026, 1, 1, tzinfo=UTC)


def case_results(case: Case) -> list[Result]:
    engine = DealEngine()
    for observation in case.seed_observations:
        engine.apply(list(observation))
    results: list[Result] = []
    for observation in case.fact_observations:
        results.extend(engine.apply(list(observation)))
    return results


# -- the rule scenarios, as messages -------------------------------------------------------------------

TWO_THIRDS_THEN_80: tuple[Message, ...] = (
    E01,
    exit_("btc_l_22", 8800, share="80/100", execution="market"),
)
UNKNOWN_TAKE_SHARE: tuple[Message, ...] = (
    opened("x_l_1", 1),
    exit_("x_l_1", 2, take_index=1),
)
STATED_MISMATCH: tuple[Message, ...] = (
    opened("y_l_1", 1),
    exit_("y_l_1", 2, share="1/3", stated_remainder="1/3"),
)
STATED_ANNOTATION_MISMATCH: tuple[Message, ...] = (
    opened("y2_l_1", 1),
    (
        exit_("y2_l_1", 2, share="1/3"),
        no_signal("y2_l_1", 2, "stated_remainder", report=False, stated_remainder="1/3"),
    ),
)
CLOSE_WITH_RESIDUAL: tuple[Message, ...] = (
    opened("z_l_1", 1),
    exit_("z_l_1", 2, share="1/2"),
    close_confirmed("z_l_1", 3),
    close_confirmed("z_l_1", 4),
)
NO_TIMEFRAME: tuple[Message, ...] = (announced("abc_l_1", 1, ticker="ABC", levels=[None], stop=chart_stop()),)
WITH_TIMEFRAME: tuple[Message, ...] = (
    announced("abc_l_1", 1, ticker="ABC", tf="4H", levels=[None], stop=chart_stop()),
)
NO_STOP: tuple[Message, ...] = (announced("nod_l_1", 1, ticker="NOD", flags=["U-NO-STOP"]),)
CHART_DOUBT: tuple[Message, ...] = (
    announced(
        "dbt_l_1",
        1,
        ticker="DBT",
        tf="1D",
        flags=["U-CHART-UNREAD", "U-CHART-DOUBT", "U-CHART-AMBIGUOUS"],
        levels=[None],
        stop=chart_stop(),
    ),
)
IMPLIED_BULK: tuple[Message, ...] = (
    opened("imp_l_1", 1, ticker="IMP"),
    opened("imp_l_2", 2, ticker="IMP"),
    opened("imp_s_1", 3, ticker="IMP"),
    bulk_exit(4, side="long", implied=True),
)
IMPLIED_CANCEL_WITHOUT_TARGETS: tuple[Message, ...] = (
    opened("imp_l_1", 1),
    bulk_cancel(2, implied=True),
)
AUTO_BU: tuple[Message, ...] = (
    opened("bu_l_1", 1, stop=chart_stop("100")),
    exit_("bu_l_1", 2, share="1/3"),
)
AUTO_BU_WITHHELD: tuple[Message, ...] = (
    opened("buw_l_1", 1, stop=chart_stop("100")),
    (exit_("buw_l_1", 2, share="1/3"), withheld("buw_l_1", 2)),
)
NO_SINGLE_SIBLING: tuple[Message, ...] = (
    E01,
    E03,
    A04,
    opened("btc_l_24", 8900, ticker="BTC"),
    exit_("btc_l_22", 8950, share="1", basis="remainder"),
)
NO_SIBLING_AT_ALL: tuple[Message, ...] = (
    E01,
    E03,
    exit_("btc_l_22", 8742, share="1", basis="remainder"),
)
LATER_MESSAGE_FOLLOWS_THE_ALIAS: tuple[Message, ...] = (
    *BTC_L_23_LIVE,
    stop_moved("btc_l_22", 8950),
)
NEW_LIFE_UNDER_A_CLOSED_TAG: tuple[Message, ...] = (
    E01,
    E03,
    announced("btc_l_22", 8800, ticker="BTC", tf="1D", size="2", stop=chart_stop()),
)
CORRECTION_OF_AN_UNSEEN_MESSAGE: tuple[Message, ...] = (
    opened("c_l_1", 1),
    correction("c_l_2", 2, retargets=999, from_deal="c_l_1"),
)
AMENDMENT_OF_AN_UNSEEN_MESSAGE: tuple[Message, ...] = (
    opened("am_l_1", 1),
    correction("am_l_1", 2, amends=999, stop=text_stop("50", "to_breakeven")),
)
SPLIT_IN_THIRDS: tuple[Message, ...] = (
    opened("sp_l_1", 1, takes=[None]),
    take_split("sp_l_1", 2, parts=3),
)
NEVER_ANNOUNCED: tuple[Message, ...] = (
    exit_("na_l_1", 1, share="1/3"),
    size_added("na_l_1", 2, size="2", levels=[None]),
)
WITHDRAWN_TALLY: tuple[Message, ...] = (
    pending("w_l_1", 1),
    pending("w_l_2", 2),
    cancelled("w_l_1", 3),
    opened("w_l_3", 4),
    exit_("w_l_3", 5, share="1", basis="remainder"),
)

SCENARIOS: dict[str, tuple[Message, ...]] = {
    "two thirds then 80 percent": TWO_THIRDS_THEN_80,
    "unknown take share": UNKNOWN_TAKE_SHARE,
    "stated remainder mismatch": STATED_MISMATCH,
    "stated remainder annotation mismatch": STATED_ANNOTATION_MISMATCH,
    "close with residual": CLOSE_WITH_RESIDUAL,
    "no timeframe": NO_TIMEFRAME,
    "with timeframe": WITH_TIMEFRAME,
    "no stop": NO_STOP,
    "chart doubt": CHART_DOUBT,
    "implied bulk": IMPLIED_BULK,
    "implied cancel without targets": IMPLIED_CANCEL_WITHOUT_TARGETS,
    "automatic breakeven": AUTO_BU,
    "automatic breakeven withheld": AUTO_BU_WITHHELD,
    "no single sibling": NO_SINGLE_SIBLING,
    "no sibling at all": NO_SIBLING_AT_ALL,
    "later message follows the alias": LATER_MESSAGE_FOLLOWS_THE_ALIAS,
    "new life under a closed tag": NEW_LIFE_UNDER_A_CLOSED_TAG,
    "correction of an unseen message": CORRECTION_OF_AN_UNSEEN_MESSAGE,
    "amendment of an unseen message": AMENDMENT_OF_AN_UNSEEN_MESSAGE,
    "split in thirds": SPLIT_IN_THIRDS,
    "never announced": NEVER_ANNOUNCED,
    "withdrawn tally": WITHDRAWN_TALLY,
}


def all_results() -> list[Result]:
    """Every result the rule scenarios and the representative cases produce."""
    results: list[Result] = []
    for messages in SCENARIOS.values():
        results.extend(run(messages)[1])
    for case in CASES:
        results.extend(case_results(case))
    return results


# -- exits ---------------------------------------------------------------------------------------------


def test_share_over_the_remainder_is_emitted_as_is_and_flagged() -> None:
    """80% of a 1/3 remainder is 2.4: emitted unclamped with U-EXCEEDS-REMAINING, the deal closes (O14)."""
    engine, results = run(TWO_THIRDS_THEN_80)
    last = d(results[-1])

    assert last["share"] == {"basis": "original", "fraction": "4/5"}
    assert last["exit_percent_of_remaining"] == "2.4"
    assert last["flags"] == ["U-NEVER-ANNOUNCED", "U-EXCEEDS-REMAINING"]
    assert last["finality"] == "final"
    assert last["after"]["status"] == "closed"
    assert last["after"]["remaining"] == "0"
    assert engine.snapshot().closed[0].deal_id == "btc_l_22"


def test_unknown_take_share_leaves_the_share_null_and_the_ledger_untouched() -> None:
    """A take index whose share the ledger does not know exits with U-SHARE-UNKNOWN (O9)."""
    engine, results = run(UNKNOWN_TAKE_SHARE)
    last = d(results[-1])

    assert last["share"] is None
    assert last["exit_percent_of_remaining"] is None
    assert last["finality"] == "partial"
    assert last["flags"] == ["U-SHARE-UNKNOWN"]
    assert last["wire"] == {"support": "partial", "notes": ["W-SHARE-UNKNOWN"]}
    assert last["after"]["remaining"] == "1"
    assert engine.snapshot().open[0].remaining == "1"


def test_stated_remainder_mismatch_is_applied_literally_and_flagged() -> None:
    """«на руках осталась треть» after a third of a whole position is applied as stated and flagged."""
    _, results = run(STATED_MISMATCH)
    last = d(results[-1])

    assert last["share"] == {"basis": "original", "fraction": "1/3"}
    assert last["after"]["remaining"] == "0.6667"
    assert last["flags"] == ["U-STATED-REMAINING-MISMATCH"]


def test_stated_remainder_annotation_flags_the_exit_it_annotates() -> None:
    """The profile's stated-remainder note is checked once the message's exits are applied."""
    _, results = run(STATED_ANNOTATION_MISMATCH)
    assert [d(result)["flags"] for result in results[1:]] == [["U-STATED-REMAINING-MISMATCH"]]


def test_a_stated_remainder_at_its_own_precision_agrees() -> None:
    """A stated remainder is compared at the granularity the statement claims: half of 0.4967 agrees."""
    engine, _ = run((opened("p_l_1", 1), exit_("p_l_1", 2, share="1/3")))
    results = engine.apply([exit_("p_l_1", 3, share="17/100", stated_remainder="1/2")])

    assert d(results[0])["after"]["remaining"] == "0.4967"
    assert d(results[0])["flags"] == []


def test_close_confirmed_with_a_residual_closes_the_remainder_with_the_flag() -> None:
    """«Сделка закрыта» on a deal the ledger still holds a remainder of closes it (U-CLOSE-WITH-RESIDUAL)."""
    engine, results = run(CLOSE_WITH_RESIDUAL)
    third, fourth = dicts(results[2:])

    assert third["kind"] == "exit"
    assert third["share"] == {"basis": "remainder", "fraction": "1/2"}
    assert third["exit_percent_of_remaining"] == "1"
    assert third["execution"] == "market"
    assert third["trigger"] == "manual"
    assert third["finality"] == "final"
    assert third["flags"] == ["U-CLOSE-WITH-RESIDUAL"]
    assert third["after"]["status"] == "closed"
    assert third["after"]["remaining"] == "0"

    assert fourth["kind"] == "exit"
    assert fourth["flags"] == ["U-LEDGER-REDUNDANT-CLOSE"]
    assert fourth["exit_percent_of_remaining"] is None
    assert engine.snapshot().closed[0].remaining == "0"


def test_exit_by_take_index_is_a_limit_take_unless_taken_by_hand() -> None:
    """A take named by index is read as a limit order at its level; a manual one says so (O9)."""
    engine, _ = run((opened("ti_l_1", 1, takes=[None, None]),))
    by_index = dicts(engine.apply([exit_("ti_l_1", 2, take_index=2)]))[0]
    assert (by_index["execution"], by_index["trigger"], by_index["price"]) == (
        "limit",
        "take",
        None,
    )

    engine, _ = run((opened("ti_l_2", 1, takes=[None, None]),))
    by_hand = dicts(engine.apply([exit_("ti_l_2", 2, take_index=1, execution="manual")]))[0]
    assert (by_hand["execution"], by_hand["trigger"]) == ("manual", "manual")


def test_a_bare_acknowledgement_never_closes() -> None:
    """«Готово» acknowledging an exit leaves the remainder open (O16)."""
    engine, _ = run((opened("ack_l_1", 1), exit_("ack_l_1", 2, share="1/2")))
    results = engine.apply([no_signal("ack_l_1", 3, "exit_acknowledged")])

    assert [result.kind for result in results] == ["no_signal"]
    assert d(results[0])["after"]["remaining"] == "0.5"
    assert len(engine.snapshot().open) == 1


# -- stops ---------------------------------------------------------------------------------------------


def test_candle_close_stop_without_a_timeframe_is_unresolved() -> None:
    """Without a timeframe the candle-close stop stays U-TF-UNRESOLVED; with one it does not."""
    _, (unresolved,) = run(NO_TIMEFRAME)
    _, (resolved,) = run(WITH_TIMEFRAME)

    assert d(unresolved)["flags"] == ["U-LEVEL-ON-CHART", "U-TF-UNRESOLVED"]
    assert d(unresolved)["wire"] == {
        "support": "partial",
        "notes": ["W-CANDLE-CLOSE-STOP"],
    }
    assert d(resolved)["flags"] == ["U-LEVEL-ON-CHART"]


def test_deal_without_a_stop_is_emitted_as_is() -> None:
    """A deal the profile marks as having no stop keeps the mark and the wire gap (U-NO-STOP, W-NO-STOP)."""
    _, (result,) = run(NO_STOP)
    data = d(result)

    assert data["flags"] == ["U-LEVEL-ON-CHART", "U-NO-STOP"]
    assert "stop" not in data
    assert data["wire"] == {"support": "partial", "notes": ["W-NO-STOP"]}


def test_profile_uncertainty_passes_through_to_the_result() -> None:
    """Chart flags the profile settled ride on the result untouched and in the contract's order."""
    _, (result,) = run(CHART_DOUBT)
    assert d(result)["flags"] == [
        "U-LEVEL-ON-CHART",
        "U-CHART-UNREAD",
        "U-CHART-AMBIGUOUS",
        "U-CHART-DOUBT",
    ]


def test_automatic_breakeven_follows_the_first_take_unless_withheld() -> None:
    """After the first take the ledger's stop is at breakeven (O15); withheld, it stays (O3)."""
    _, (_, taken) = run(AUTO_BU)
    assert d(taken)["after"]["stop"] == {
        "kind": "breakeven",
        "price": None,
        "source": None,
    }

    _, withheld_results = run(AUTO_BU_WITHHELD)
    withheld_result = withheld_results[-1]
    assert d(withheld_result)["after"]["stop"] == {
        "kind": "candle_close",
        "price": "100",
        "source": "chart",
    }
    assert d(withheld_result)["wire"] == {
        "support": "uncarryable",
        "notes": ["W-AUTO-BU-SUPPRESS"],
    }


def test_withheld_breakeven_persists_until_a_later_breakeven_message() -> None:
    """A second take leaves the withheld state alone; «Стоп в БУ» lifts it (O3)."""
    engine = DealEngine()
    engine.apply(list(opened("wh_l_1", 1, stop=chart_stop("100"))))
    engine.apply([exit_("wh_l_1", 2, share="1/3"), withheld("wh_l_1", 2)])
    second = dicts(engine.apply([exit_("wh_l_1", 3, share="1/3")]))[0]
    assert second["after"]["stop"]["kind"] == "candle_close"

    moved = dicts(engine.apply([stop_moved("wh_l_1", 4, price="101", source="text")]))[0]
    assert moved["stop"] == {"action": "to_breakeven", "price": "101", "source": "text"}
    assert moved["after"]["stop"] == {
        "kind": "breakeven",
        "price": "101",
        "source": "text",
    }

    engine.apply([exit_("wh_l_1", 5, share="1", basis="remainder")])
    assert engine.snapshot().open == ()


def test_a_stop_arriving_later_is_a_change_at_its_own_time() -> None:
    """A later stop never patches the entry: the entry result stays as emitted (O26)."""
    engine = DealEngine()
    entry = dicts(engine.apply(list(opened("late_l_1", 1))))[0]
    assert "stop" not in entry

    change = dicts(engine.apply([stop_moved("late_l_1", 2, action="set_candle_close", price="90", source="text")]))[0]
    assert change["kind"] == "stop_change"
    assert change["stop"] == {
        "action": "set_candle_close",
        "price": "90",
        "source": "text",
    }
    assert change["after"]["stop"] == {
        "kind": "candle_close",
        "price": "90",
        "source": "text",
    }


# -- identity ------------------------------------------------------------------------------------------


def test_tag_reuse_needs_a_single_live_sibling() -> None:
    """With two live deals of the ticker, or none, the fact keeps its own tag and the close is redundant (O14, O16)."""
    engine, results = run(NO_SINGLE_SIBLING)
    last = d(results[-1])
    assert last["deal"] == "btc_l_22"
    assert last["flags"] == ["U-NEVER-ANNOUNCED", "U-LEDGER-REDUNDANT-CLOSE"]
    assert [deal.deal_id for deal in engine.snapshot().open] == ["btc_l_24"]
    assert [deal.deal_id for deal in engine.snapshot().announced] == ["btc_l_23"]

    _, results = run(NO_SIBLING_AT_ALL)
    assert d(results[-1])["deal"] == "btc_l_22"
    assert d(results[-1])["flags"] == [
        "U-NEVER-ANNOUNCED",
        "U-LEDGER-REDUNDANT-CLOSE",
    ]


def test_later_messages_under_the_old_tag_follow_the_alias() -> None:
    """Once routed, every later message under the old tag reaches the live deal (O14)."""
    _, results = run(LATER_MESSAGE_FOLLOWS_THE_ALIAS)
    last = d(results[-1])
    assert last["deal"] == "btc_l_23"
    assert last["flags"] == ["U-TAG-REUSE"]
    assert last["after"]["accumulated_size"] == "6"


def test_an_announcement_under_a_closed_tag_starts_a_new_life() -> None:
    """One tag is one deal life; a closed tag announced again begins again, marked as the tag's reuse."""
    engine, results = run(NEW_LIFE_UNDER_A_CLOSED_TAG)
    last = d(results[-1])
    assert last["kind"] == "entry"
    assert last["flags"] == ["U-TAG-REUSE", "U-LEVEL-ON-CHART"]
    assert last["after"]["status"] == "announced"
    assert last["after"]["accumulated_size"] == "2"
    assert [deal.deal_id for deal in engine.snapshot().announced] == ["btc_l_22"]


def test_a_never_announced_deal_starts_with_one_unknown_unit() -> None:
    """A deal the window never announced is created pre-existing: open, size 1, remainder 1, flagged (O14)."""
    _, results = run(NEVER_ANNOUNCED)
    first, second = dicts(results)

    assert first["flags"] == ["U-NEVER-ANNOUNCED"]
    assert first["after"]["status"] == "open"
    assert first["after"]["remaining"] == "0.6667"
    assert first["after"]["accumulated_size"] == "1"
    assert second["after"]["accumulated_size"] == "3"
    assert second["after"]["remaining"] == "0.8889"


def test_an_add_on_keeps_the_remainder_units_over_the_larger_position() -> None:
    """Two units left of six, then three more: the remainder is 5/9 of nine, not 1/3 of nine (O14)."""
    engine = DealEngine()
    engine.apply(list(opened("add_l_1", 1, size="6")))
    engine.apply([exit_("add_l_1", 2, share="2/3")])
    result = dicts(engine.apply([size_added("add_l_1", 3, size="3", levels=[None])]))[0]

    assert result["after"]["accumulated_size"] == "9"
    assert result["after"]["remaining"] == "0.5556"
    assert result["levels"][0]["price"] is None


def test_an_add_on_on_an_open_position_adds_a_pending_level_without_withdrawing_it() -> None:
    """An add-on level of an open position is a pending the deal keeps; cancelling it leaves the position."""
    engine = DealEngine()
    engine.apply(list(opened("ao_l_1", 1)))
    engine.apply([size_added("ao_l_1", 2, size="1", levels=["50"])])
    cancel = dicts(engine.apply([cancelled("ao_l_1", 3)]))[0]

    assert cancel["kind"] == "entry_cancel"
    assert cancel["cancelled_levels"] == [None]
    assert cancel["after"]["status"] == "open"
    assert engine.snapshot().open[0].remaining == "1"


def test_a_cancel_of_an_unknown_pending_marks_the_deal_never_announced_and_withdrawn() -> None:
    """«снял отложку» on a deal the window never saw: the ledger learns a withdrawn pending (O22)."""
    engine, results = run((cancelled("un_l_1", 1),))
    last = d(results[-1])

    assert last["flags"] == ["U-NEVER-ANNOUNCED"]
    assert last["after"]["status"] == "withdrawn"
    assert engine.snapshot().withdrawn == 1


# -- bulk ----------------------------------------------------------------------------------------------


def test_an_implied_bulk_scope_is_flagged_on_its_results() -> None:
    """«оставляю только …» resolves like a stated bulk and carries U-BULK-SCOPE-IMPLIED (O7)."""
    engine, results = run(IMPLIED_BULK)
    exits = dicts(results[3:])

    assert [result["deal"] for result in exits] == ["imp_l_1", "imp_l_2"]
    assert all(result["flags"] == ["U-BULK-SCOPE-IMPLIED"] and result["bulk"] is True for result in exits)
    assert [deal.deal_id for deal in engine.snapshot().open] == ["imp_s_1"]


def test_a_bulk_cancel_without_pendings_reports_no_target() -> None:
    """An open position is not a pending: a bulk cancel finds nothing to withdraw (O22, O23)."""
    engine, results = run(IMPLIED_CANCEL_WITHOUT_TARGETS)
    last = d(results[-1])

    assert last["kind"] == "entry_cancel"
    assert last["deal"] is None
    assert last["targets"] == []
    assert last["cancelled_levels"] == []
    assert last["flags"] == ["U-BULK-NO-TARGETS", "U-BULK-SCOPE-IMPLIED"]
    assert last["wire"] == {
        "support": "uncarryable",
        "notes": ["W-CANCEL", "W-LEDGER-ONLY"],
    }
    assert [deal.deal_id for deal in engine.snapshot().open] == ["imp_l_1"]


def test_bulk_scope_honours_the_side_and_every_exception_kind() -> None:
    """Targets are every open position of the side minus the named deals, tickers and asset classes (O7)."""
    engine = DealEngine()
    engine.apply(list(opened("k_l_1", 1, ticker="AAA")))
    engine.apply(list(opened("k_l_2", 2, ticker="BBB", asset_class="commodity")))
    engine.apply(list(opened("k_l_3", 3, ticker="CCC")))
    engine.apply(list(opened("k_s_1", 4, ticker="AAA")))
    engine.apply(list(pending("k_l_4", 5, ticker="DDD")))
    results = engine.apply(
        [
            bulk_exit(
                6,
                side="long",
                except_deals=["k_l_1"],
                except_tickers=["bbb"],
                except_asset_classes=["stock"],
            )
        ]
    )

    assert [d(result)["deal"] for result in results] == ["k_l_3"]


def test_a_routed_exit_reports_the_position_it_proves() -> None:
    """An exit routed by tag reuse to a deal the ledger held as a pending first reports the position."""
    engine = DealEngine()
    for observation in BTC_L_23_LIVE[:-1]:
        engine.apply(list(observation))
    results = engine.apply(list(BTC_L_23_LIVE[-1]))

    assert results[0].kind == "position_reported"
    assert d(results[0])["deal"] == "btc_l_23"
    assert d(results[0])["flags"] == ["U-TAG-REUSE", "U-ACTIVATION-INFERRED"]
    assert results[0].wire.notes == ("W-LEDGER-ONLY",)


# -- corrections ---------------------------------------------------------------------------------------


def test_a_correction_of_an_unseen_message_changes_nothing() -> None:
    """A re-targeting of a message before the window is emitted and referenced; nothing is invented."""
    engine, results = run(CORRECTION_OF_AN_UNSEEN_MESSAGE)
    last = d(results[-1])

    assert last["kind"] == "correction"
    assert last["deal"] == "c_l_2"
    assert last["retargets"] == 999
    assert last["from_deal"] == "c_l_1"
    assert last["wire"] == {"support": "uncarryable", "notes": ["W-CORRECTION"]}
    assert "after" not in last
    assert [deal.deal_id for deal in engine.snapshot().open] == ["c_l_1"]


def test_an_amendment_of_an_unseen_message_applies_the_stop_now() -> None:
    """A stop price for a message the ledger never saw is applied to the deal as stated."""
    _, results = run(AMENDMENT_OF_AN_UNSEEN_MESSAGE)
    last = d(results[-1])

    assert last["amends"] == 999
    assert last["stop"] == {"action": "to_breakeven", "price": "50", "source": "text"}
    assert last["after"]["stop"] == {
        "kind": "breakeven",
        "price": "50",
        "source": "text",
    }


# -- takes ---------------------------------------------------------------------------------------------


def test_a_split_divides_the_take_it_names() -> None:
    """One take of the whole position in three parts is three thirds of it (O13a)."""
    _, results = run(SPLIT_IN_THIRDS)
    last = d(results[-1])

    assert last["change"] == "split"
    assert [take["share_of_original"] for take in last["takes"]] == [
        "1/3",
        "1/3",
        "1/3",
    ]
    assert [take["price"] for take in last["takes"]] == [None, None, None]
    assert last["after"]["takes"][0]["share_of_original"] == "1/3"


def test_a_cancelled_take_keeps_its_share_for_the_exit_that_follows() -> None:
    """«первый тейк закрыл вручную» cancels the level; the exit by index still knows its share (O9)."""
    engine = DealEngine()
    engine.apply(list(opened("ct_l_1", 1, takes=["10", "11"])))
    cancel = dicts(engine.apply([take_cancelled("ct_l_1", 2, index=1)]))[0]
    exit_result = dicts(engine.apply([exit_("ct_l_1", 2, take_index=1, execution="manual")]))[0]

    assert cancel["takes"] == [{"index": 1, "price": "10"}]
    assert exit_result["share"] == {
        "basis": "original",
        "fraction": "1/2",
        "take_index": 1,
    }
    assert exit_result["after"]["takes"] == [{"price": "11", "share_of_original": "1/2", "source": "chart"}]


# -- snapshot ------------------------------------------------------------------------------------------


def test_snapshot_lists_open_deals_pendings_closed_deals_and_the_withdrawn_tally() -> None:
    """Pendings are blueprints, not positions: listed apart from open deals, withdrawn ones counted (O22)."""
    engine, _ = run(WITHDRAWN_TALLY)
    snapshot = engine.snapshot()

    assert [deal.deal_id for deal in snapshot.open] == []
    assert [deal.deal_id for deal in snapshot.announced] == ["w_l_2"]
    assert [deal.deal_id for deal in snapshot.closed] == ["w_l_3"]
    assert snapshot.withdrawn == 1


def test_the_engine_satisfies_its_port() -> None:
    assert isinstance(DealEngine(), DealEngineProtocol)


# -- vocabulary and formats ----------------------------------------------------------------------------


def test_every_result_kind_flag_and_wire_note_of_the_contract_is_produced() -> None:
    """The rule scenarios and the cases together emit every kind, flag and note; nothing outside them."""
    results = all_results()
    kinds = {result.kind for result in results}
    flags: set[str] = set()
    notes: set[str] = set()
    for result in results:
        flags.update(result.flags)
        notes.update(result.wire.notes)

    assert kinds == set(RESULT_KINDS)
    assert flags == set(FLAGS)
    assert notes == set(WIRE_NOTES)


def test_no_result_carries_a_flag_or_note_outside_the_vocabulary() -> None:
    for result in all_results():
        assert set(result.flags) <= FLAGS
        assert set(result.wire.notes) <= set(WIRE_NOTES)


def test_flags_and_notes_outside_the_vocabulary_are_rejected() -> None:
    with pytest.raises(ValueError, match="outside the vocabulary"):
        Wire(support="partial", notes=("W-NOT-A-NOTE",))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="outside the vocabulary"):
        _no_signal_with_flag("U-NOT-A-FLAG")
    with pytest.raises(ValueError, match="supported result carries no wire notes"):
        Wire(support="supported", notes=("W-CANCEL",))
    with pytest.raises(ValueError, match="names its wire gap"):
        Wire(support="partial")


def _no_signal_with_flag(flag: str) -> NoSignalResult:
    return NoSignalResult(
        deal_id=None,
        side=None,
        instrument=Instrument(),
        flags=(flag,),  # type: ignore[arg-type]
        wire=Wire(support="uncarryable", notes=("W-LEDGER-ONLY",)),
        state_after=None,
        source=FactSource(message_id=1, time=WHEN),
        reason="commentary",
    )


def test_to_dict_keeps_the_cases_shape_with_null_for_the_unknown() -> None:
    """Decimal strings, fraction strings and null for what is not settled: the adapter only prints."""
    _, (_, unknown) = run(UNKNOWN_TAKE_SHARE)
    data = d(unknown)

    assert list(data)[:4] == ["source", "kind", "deal", "side"]
    assert data["share"] is None
    assert data["exit_percent_of_remaining"] is None
    assert json.dumps(data)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Fraction(2, 3), "0.6667"),
        (Fraction(1, 3), "0.3333"),
        (Fraction(1, 6), "0.1667"),
        (Fraction(51, 200), "0.255"),
        (Fraction(149, 300), "0.4967"),
        (Fraction(3, 2), "1.5"),
        (Fraction(1, 5), "0.2"),
        (Fraction(1), "1"),
        (Fraction(0), "0"),
    ],
)
def test_decimal_format_rounds_half_up_to_four_places(value: Fraction, expected: str) -> None:
    assert format_decimal(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Fraction(3, 2), "3/2"),
        (Fraction(2, 3), "2/3"),
        (Fraction(1), "1"),
        (Fraction(4, 5), "4/5"),
    ],
)
def test_fraction_format_writes_lowest_terms(value: Fraction, expected: str) -> None:
    assert format_fraction(value) == expected


def test_fraction_parsing_is_exact_and_rejects_the_non_positive() -> None:
    assert parse_fraction("17/100") == Fraction(17, 100)
    assert parse_fraction("1.5") == Fraction(3, 2)
    with pytest.raises(ValueError, match="must be positive"):
        parse_fraction("0")
    with pytest.raises(ValueError, match="not a fraction"):
        parse_fraction("third")


# -- fact validation -----------------------------------------------------------------------------------


def test_facts_reject_what_they_cannot_carry() -> None:
    """A malformed fact is refused at the boundary, before it reaches the ledger."""
    with pytest.raises(ValueError, match="not a decimal"):
        Level(price="around 100", source="text")
    with pytest.raises(ValueError, match="must be positive"):
        Share(basis="original", fraction="0")
    with pytest.raises(ValueError, match="take_index is 1-based"):
        Exit(deal_id="x_l_1", source=FactSource(message_id=1, time=WHEN), take_index=0)
    with pytest.raises(ValueError, match="scope must be all_open_positions"):
        BulkExit(
            deal_id=None,
            source=FactSource(message_id=1, time=WHEN),
            scope="all_unfilled_pendings",
        )
    with pytest.raises(ValueError, match="scope must be all_unfilled_pendings"):
        BulkCancel(
            deal_id=None,
            source=FactSource(message_id=1, time=WHEN),
            scope="all_open_positions",
        )
    with pytest.raises(ValueError, match="nothing is corrected"):
        Correction(deal_id="x_l_1", source=FactSource(message_id=1, time=WHEN))
    with pytest.raises(ValueError, match="time must carry a UTC offset"):
        FactSource(message_id=1, time=datetime(2026, 1, 1))
    with pytest.raises(ValueError, match="outside the vocabulary"):
        EntryAnnounced(
            deal_id="x_l_1",
            source=FactSource(message_id=1, time=WHEN),
            flags=("U-NOT-A-FLAG",),  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="names no deal"):
        DealEngine().apply([CloseConfirmed(deal_id=None, source=FactSource(message_id=1, time=WHEN))])
    with pytest.raises(ValueError, match="message_id must be positive"):
        FactSource(message_id=0, time=WHEN)
    with pytest.raises(ValueError, match="a take count needs the levels' source"):
        TakeLevelsSet(deal_id="t_l_1", source=FactSource(message_id=1, time=WHEN), takes_count=2).levels()


def test_the_cases_expectations_are_a_faithful_copy_of_the_reference_shape() -> None:
    """Every copied case has results and every result names a kind of the contract."""
    assert len(EXPECTED) == 94
    for case_id, text in EXPECTED.items():
        results = json.loads(text)
        assert results, case_id
        assert all(result["kind"] in RESULT_KINDS for result in results), case_id
