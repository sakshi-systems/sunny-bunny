"""One focused test per lifecycle rule, on synthetic facts.

The representative cases (``test_engine_cases``) show the engine agreeing with the reference on
every case; these tests pin each rule on its own, including the ones no case exercises: a share
over the remainder, an unknown take share, a stated-remainder mismatch and its tolerance, a close
with a residual, an unresolved timeframe, a deal without a stop, an implied bulk scope, the
automatic breakeven and its withheld state, tag reuse without a single live sibling, a tag taken
back by a new life, a close of a closed deal beside a live sibling, any number of corrections in
a row, and the snapshot. ``all_results`` gathers every result the rule scenarios and the cases
produce so the vocabulary test can prove that every result kind, flag and wire note of the
contract is emitted somewhere.
"""

import json
from datetime import UTC, datetime
from fractions import Fraction
from typing import cast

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
from analyst.domain.channel.engine import remainder_agrees
from analyst.domain.format import format_decimal, format_fraction, parse_fraction
from analyst.domain.signals import CorrectionResult, NoSignalResult, Result, Wire
from analyst.domain.vocabulary import CHART_UNREAD, FLAGS, RESULT_KINDS, WIRE_NOTES
from analyst.ports import DealEngineProtocol
from tests.case_expectations import EXPECTED
from tests.case_facts import A04, BTC_L_23_LIVE, CASES, E01, E03, Case, opened, pending
from tests.engine_support import (
    Message,
    activated,
    announced,
    bulk_cancel,
    bulk_exit,
    cancelled,
    changed,
    chart_stop,
    close_confirmed,
    correction,
    d,
    dicts,
    exit_,
    facts_of,
    no_signal,
    replaced_with_market,
    run,
    size_added,
    stop_moved,
    take_cancelled,
    take_split,
    text_stop,
    withheld,
)
from tests.export_history import HISTORY

WHEN = datetime(2026, 1, 1, tzinfo=UTC)


def case_results(case: Case) -> list[Result]:
    engine = DealEngine()
    for observation in case.seed_observations:
        engine.apply(list(observation))
    results: list[Result] = []
    for observation in case.fact_observations:
        results.extend(engine.apply(list(observation)))
    return results


def export_upto(message_id: int) -> tuple[DealEngine, list[dict[str, object]]]:
    """A fresh engine fed the export's history through ``message_id`` inclusive; the engine and the results of that message."""
    engine = DealEngine()
    results: list[Result] = []
    for mid, message in HISTORY:
        if mid > message_id:
            break
        results = engine.apply(facts_of(message))
    return engine, dicts(results)


# -- the rule scenarios, as messages -------------------------------------------------------------------

TWO_THIRDS_THEN_80: tuple[Message, ...] = (
    E01,
    exit_("btc_l_22", 8800, share="80/100", execution="market"),
)
UNKNOWN_TAKE_SHARE: tuple[Message, ...] = (
    opened("x_l_1", 1),
    exit_("x_l_1", 2, take_index=1),
)
SPLIT_WITHOUT_A_TAKE: tuple[Message, ...] = (
    opened("sw_l_1", 1),
    take_split("sw_l_1", 2),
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
NEW_LIFE_TAKES_THE_TAG_BACK: tuple[Message, ...] = (
    *BTC_L_23_LIVE,
    announced("btc_l_22", 8950, ticker="BTC", tf="1D", size="2", stop=chart_stop()),
    stop_moved("btc_l_22", 8951),
    exit_("btc_l_22", 8952, share="1", basis="remainder"),
)
CLOSE_OF_A_CLOSED_TAG_BESIDE_A_LIVE_SIBLING: tuple[Message, ...] = (
    opened("cl_l_1", 1, ticker="CL"),
    opened("cl_l_2", 2, ticker="CL"),
    exit_("cl_l_1", 3, share="1", basis="remainder"),
    bulk_exit(4, deals=["cl_l_1"]),
)
CORRECTION_OF_AN_UNSEEN_MESSAGE: tuple[Message, ...] = (
    opened("c_l_1", 1),
    correction("c_l_2", 2, retargets=999, from_deal="c_l_1"),
)
AMENDMENT_OF_AN_UNSEEN_MESSAGE: tuple[Message, ...] = (
    opened("am_l_1", 1),
    correction("am_l_1", 2, amends=999, stop=text_stop("50", "to_breakeven")),
)
AMENDMENT_ON_A_NEVER_ANNOUNCED_DEAL: tuple[Message, ...] = (
    (exit_("na2_l_1", 1, share="1/2"), stop_moved("na2_l_1", 1)),
    correction("na2_l_1", 2, amends=1, stop=text_stop("50", "to_breakeven")),
)
RETARGET_THEN_AMEND: tuple[Message, ...] = (
    opened("tc_l_1", 1),
    opened("tc_l_2", 2),
    (exit_("tc_l_1", 3, share="1/2"), stop_moved("tc_l_1", 3)),
    correction("tc_l_2", 4, retargets=3, from_deal="tc_l_1"),
    correction("tc_l_2", 5, amends=3, stop=text_stop("100", "to_breakeven")),
)
AMEND_THEN_AMEND: tuple[Message, ...] = (
    opened("ta_l_1", 1),
    (exit_("ta_l_1", 2, share="1/2"), stop_moved("ta_l_1", 2)),
    correction("ta_l_1", 3, amends=2, stop=text_stop("100", "to_breakeven")),
    correction("ta_l_1", 4, amends=2, stop=text_stop("101", "to_breakeven")),
)
RETARGET_THEN_RETARGET: tuple[Message, ...] = (
    opened("tr_l_1", 1),
    opened("tr_l_2", 2),
    opened("tr_l_3", 3),
    (exit_("tr_l_1", 4, share="1/2"), stop_moved("tr_l_1", 4)),
    correction("tr_l_2", 5, retargets=4, from_deal="tr_l_1"),
    correction("tr_l_3", 6, retargets=4, from_deal="tr_l_2"),
)
FILL_THEN_PARTIAL_EXIT: tuple[Message, ...] = (
    pending("fx_l_1", 1),
    (activated("fx_l_1", 2), exit_("fx_l_1", 2, share="1/3"), withheld("fx_l_1", 2)),
)
FILL_THEN_FINAL_EXIT: tuple[Message, ...] = (
    pending("ff_l_1", 1),
    (activated("ff_l_1", 2), exit_("ff_l_1", 2, take_index=1), close_confirmed("ff_l_1", 2)),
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
PIN_REPOSTED: tuple[Message, ...] = (
    announced("pr_l_1", 1, ticker="PR", pinned=True),
    announced("pr_l_1", 2, ticker="PR", pinned=True),
)
PIN_AFTER_ACTIVITY: tuple[Message, ...] = (
    announced("pa_l_1", 1, ticker="PA", pinned=True, stop=chart_stop("9")),
    changed("pa_l_1", 2, levels=[None]),
    stop_moved("pa_l_1", 3, price="10.5", source="text"),
    announced("pa_l_1", 4, ticker="PA", size="2", pinned=True, stop=chart_stop("8.5")),
)
PIN_RED_OVER_A_STATED_STOP: tuple[Message, ...] = (
    announced("pr_l_2", 1, ticker="PR2", pinned=True, stop=chart_stop("9")),
    exit_("pr_l_2", 2, share="1/2"),
    stop_moved("pr_l_2", 3, price="10.5", source="text"),
    announced("pr_l_2", 4, ticker="PR2", pinned=True, stop=chart_stop("8.5")),
)
REPLACED_BY_MARKET_RED_OVER_A_STATED_STOP: tuple[Message, ...] = (
    pending("rm_l_1", 1, ticker="RM", stop=chart_stop("9")),
    stop_moved("rm_l_1", 2, price="10.5", source="text"),
    replaced_with_market("rm_l_1", 3, ticker="RM", stop=chart_stop("8.5")),
)
PIN_RED_ON_A_DEAL_WITHOUT_A_STOP_STILL_SETS_IT: tuple[Message, ...] = (
    announced("pn_l_1", 1, ticker="PN", pinned=True),
    changed("pn_l_1", 2, levels=[None]),
    announced("pn_l_1", 3, ticker="PN", size="2", pinned=True, stop=chart_stop("8.5")),
)
PIN_UNDER_A_WITHDRAWN_TAG: tuple[Message, ...] = (
    pending("pw_l_1", 1),
    cancelled("pw_l_1", 2),
    announced("pw_l_1", 3, ticker="PW", size="2", pinned=True),
)
TAKE_HIT_ONE_LIVE_TAKE: tuple[Message, ...] = (
    opened("th_l_1", 1, takes=["10"]),
    exit_("th_l_1", 2, execution="limit", trigger="take"),
)
TAKE_HIT_TWO_LIVE_TAKES: tuple[Message, ...] = (
    opened("th2_l_1", 1, takes=["10", "11"]),
    exit_("th2_l_1", 2, execution="limit", trigger="take"),
)
ONLY_TAKE_BY_WORDING: tuple[Message, ...] = (
    pending("ot_l_1", 1),
    (activated("ot_l_1", 2), exit_("ot_l_1", 2, take_index=1, share="1", execution="limit", trigger="take")),
)
SPLIT_TWO_LIVE_TAKES: tuple[Message, ...] = (
    opened("sw2_l_1", 1, takes=["10", "11"]),
    take_split("sw2_l_1", 2),
)
SPLIT_PRICED: tuple[Message, ...] = (
    opened("sp2_l_1", 1, takes=[None]),
    take_split("sp2_l_1", 2, takes=["36.685", "39.590"]),
)
ADD_ON_CHART_STOP: tuple[Message, ...] = (
    opened("as_l_1", 1),
    size_added("as_l_1", 2, size="1", levels=[None], stop=chart_stop("50")),
)
ADD_ON_CHART_STOP_OVER_ONE: tuple[Message, ...] = (
    opened("as2_l_1", 1, stop=chart_stop("40")),
    size_added("as2_l_1", 2, size="1", levels=[None], stop=chart_stop("50")),
)
PENDING_CHANGED_CHART_STOP_OVER_ONE: tuple[Message, ...] = (
    opened("pc_l_1", 1, stop=text_stop("45")),
    changed("pc_l_1", 2, levels=[None], stop=chart_stop("50")),
)
ADD_ON_CHANGED_CHART_STOP_OVER_ONE: tuple[Message, ...] = (
    opened("ac_l_1", 1, stop=text_stop("45")),
    changed("ac_l_1", 2, levels=[None], stop=chart_stop("50"), zones="cyan"),
)
REMAINING_PERCENT_AGREEING: tuple[Message, ...] = (
    opened("rp_l_1", 1),
    exit_("rp_l_1", 2, share="4/5"),
    exit_("rp_l_1", 3, share="1", basis="remainder", remainder_before="20/100"),
)
REMAINING_PERCENT_DISAGREEING: tuple[Message, ...] = (
    opened("rp2_l_1", 1),
    exit_("rp2_l_1", 2, share="1/2"),
    exit_("rp2_l_1", 3, share="1", basis="remainder", remainder_before="20/100"),
)

KIND_UNSETTLED: tuple[Message, ...] = (announced("hg_s_1", 1, ticker="HG", tf="1D", kind=None, pinned=True),)
HEDGE_SHORT_BY_WORDING: tuple[Message, ...] = (
    announced("hg_s_2", 1, ticker="HG2", tf="1D", kind="market", size="3", flags=[CHART_UNREAD]),
)


SCENARIOS: dict[str, tuple[Message, ...]] = {
    "two thirds then 80 percent": TWO_THIRDS_THEN_80,
    "unknown take share": UNKNOWN_TAKE_SHARE,
    "split without a take": SPLIT_WITHOUT_A_TAKE,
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
    "new life takes the tag back": NEW_LIFE_TAKES_THE_TAG_BACK,
    "close of a closed tag beside a live sibling": CLOSE_OF_A_CLOSED_TAG_BESIDE_A_LIVE_SIBLING,
    "correction of an unseen message": CORRECTION_OF_AN_UNSEEN_MESSAGE,
    "amendment of an unseen message": AMENDMENT_OF_AN_UNSEEN_MESSAGE,
    "amendment on a never announced deal": AMENDMENT_ON_A_NEVER_ANNOUNCED_DEAL,
    "retarget then amend": RETARGET_THEN_AMEND,
    "amend then amend": AMEND_THEN_AMEND,
    "retarget then retarget": RETARGET_THEN_RETARGET,
    "fill then partial exit": FILL_THEN_PARTIAL_EXIT,
    "fill then final exit": FILL_THEN_FINAL_EXIT,
    "split in thirds": SPLIT_IN_THIRDS,
    "never announced": NEVER_ANNOUNCED,
    "withdrawn tally": WITHDRAWN_TALLY,
    "pin reposted": PIN_REPOSTED,
    "pin after activity": PIN_AFTER_ACTIVITY,
    "pin red over a stated stop": PIN_RED_OVER_A_STATED_STOP,
    "replaced by market, red over a stated stop": REPLACED_BY_MARKET_RED_OVER_A_STATED_STOP,
    "pin red on a deal without a stop": PIN_RED_ON_A_DEAL_WITHOUT_A_STOP_STILL_SETS_IT,
    "pin under a withdrawn tag": PIN_UNDER_A_WITHDRAWN_TAG,
    "take hit with one live take": TAKE_HIT_ONE_LIVE_TAKE,
    "take hit with two live takes": TAKE_HIT_TWO_LIVE_TAKES,
    "only take by wording": ONLY_TAKE_BY_WORDING,
    "split with two live takes": SPLIT_TWO_LIVE_TAKES,
    "split priced by the chart": SPLIT_PRICED,
    "add-on chart stop": ADD_ON_CHART_STOP,
    "add-on chart stop over one": ADD_ON_CHART_STOP_OVER_ONE,
    "pending changed, chart stop over one": PENDING_CHANGED_CHART_STOP_OVER_ONE,
    "add-on changed, chart stop over one": ADD_ON_CHANGED_CHART_STOP_OVER_ONE,
    "remaining percent agreeing": REMAINING_PERCENT_AGREEING,
    "remaining percent disagreeing": REMAINING_PERCENT_DISAGREEING,
    "entry kind unsettled": KIND_UNSETTLED,
    "hedge short by wording": HEDGE_SHORT_BY_WORDING,
}

def test_an_entry_whose_text_and_chart_leave_the_kind_open_stays_a_pending_until_the_chart_or_a_fill_settles_it() -> None:
    """«Хэдж-шорт» with neither «Отложка» nor «Открыл» and an unread chart: a pending with its execution unsettled (T5)."""
    entry = d(run(KIND_UNSETTLED)[1][0])
    assert entry["execution"] is None and entry["wire"]["notes"] == ["W-EXEC-TYPE-UNSETTLED"]
    assert entry["after"]["status"] == "announced"


def test_a_hedge_short_opened_by_wording_is_a_market_entry_whatever_its_chart_shows() -> None:
    """«Открыл хэдж-шорт» opens the position at market; an unread chart adds its flag and prices nothing (T5)."""
    entry = d(run(HEDGE_SHORT_BY_WORDING)[1][0])
    assert entry["execution"] == "market" and entry["size"] == "3"
    assert entry["levels"] == [{"price": None, "source": "chart"}]
    assert entry["flags"] == ["U-LEVEL-ON-CHART", "U-CHART-UNREAD"]
    assert entry["after"]["status"] == "open"


def all_results() -> list[Result]:
    """Every result the rule scenarios and the representative cases produce."""
    results: list[Result] = []
    for messages in SCENARIOS.values():
        results.extend(run(messages)[1])
    for case in CASES:
        results.extend(case_results(case))
    return results


def open_remaining(engine: DealEngine, deal_id: str) -> str:
    return next(deal.remaining for deal in engine.snapshot().open if deal.deal_id == deal_id)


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


def test_a_split_with_no_live_take_leaves_the_parts_shares_unknown() -> None:
    """No live take names the size being split: the parts carry null shares and U-SHARE-UNKNOWN, never the remainder (O13a)."""
    engine, results = run(SPLIT_WITHOUT_A_TAKE)
    last = d(results[-1])

    assert last["change"] == "split"
    assert [take["share_of_original"] for take in last["takes"]] == [None, None]
    assert last["flags"] == ["U-SHARE-UNKNOWN", "U-LEVEL-ON-CHART"]
    assert last["wire"] == {"support": "partial", "notes": ["W-TAKE-CHANGE", "W-SHARE-UNKNOWN"]}
    assert [take["share_of_original"] for take in last["after"]["takes"]] == [None, None]
    assert open_remaining(engine, "sw_l_1") == "1"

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


def test_a_stated_remainder_agrees_to_within_one_hundredth_of_the_position() -> None:
    """The contract's tolerance: 0.4967 and 0.49 agree with «половина»; 0.4899 does not; a stated 0.6667 agrees with 2/3."""
    assert remainder_agrees(Fraction(149, 300), Fraction(1, 2))
    assert remainder_agrees(Fraction(49, 100), Fraction(1, 2))
    assert not remainder_agrees(Fraction(4899, 10000), Fraction(1, 2))
    assert remainder_agrees(Fraction(2, 3), Fraction(6667, 10000))


def test_a_stated_remainder_within_tolerance_leaves_the_exit_unflagged() -> None:
    """A stated remainder is compared after the message's own exits: half of 0.4967 is no mismatch."""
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


def test_a_reported_fill_that_leaves_the_deal_open_goes_out_as_an_entry() -> None:
    """«откупился» and a partial exit in one message: the fill is reported, so the entry goes out and the exit follows."""
    engine, results = run(FILL_THEN_PARTIAL_EXIT)
    entry, exit_result, stop = dicts(results[1:])

    assert entry["kind"] == "entry"
    assert entry["activation"] == "reported"
    assert entry["after"]["status"] == "open"
    assert exit_result["share"] == {"basis": "original", "fraction": "1/3"}
    assert exit_result["flags"] == []
    assert exit_result["after"]["remaining"] == "0.6667"
    assert stop["kind"] == "stop_change"
    assert open_remaining(engine, "fx_l_1") == "0.6667"


def test_a_reported_fill_that_closes_the_deal_is_carried_by_the_exit() -> None:
    """«откупился и закрыл» in one message: the exit tells the whole story, flagged U-ACTIVATION-INFERRED as the cases have it."""
    engine, results = run(FILL_THEN_FINAL_EXIT)

    assert [result.kind for result in results] == ["entry", "exit"]
    exit_result = d(results[1])
    assert exit_result["share"] == {"basis": "remainder", "fraction": "1", "take_index": 1}
    assert exit_result["flags"] == ["U-ACTIVATION-INFERRED"]
    assert exit_result["after"]["status"] == "closed"
    assert engine.snapshot().open == ()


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
    """Withhold at N, first take at N+1: the stop does not move; «Стоп в БУ» later lifts the withhold (O3).

    The automatic move follows only the first take, so this is the one ordering in which the
    withheld state is observable: a withhold that is ignored moves the stop to breakeven here.
    """
    engine = DealEngine()
    engine.apply(facts_of(opened("wh_l_1", 1, stop=chart_stop("100"))))
    engine.apply(facts_of(withheld("wh_l_1", 2)))
    first = dicts(engine.apply([exit_("wh_l_1", 3, share="1/3")]))[0]
    assert first["after"]["stop"] == {"kind": "candle_close", "price": "100", "source": "chart"}
    assert first["after"]["remaining"] == "0.6667"

    second = dicts(engine.apply([exit_("wh_l_1", 4, share="1/3")]))[0]
    assert second["after"]["stop"] == {"kind": "candle_close", "price": "100", "source": "chart"}

    moved = dicts(engine.apply([stop_moved("wh_l_1", 5, price="101", source="text")]))[0]
    assert moved["stop"] == {"action": "to_breakeven", "price": "101", "source": "text"}
    assert moved["after"]["stop"] == {
        "kind": "breakeven",
        "price": "101",
        "source": "text",
    }

    engine.apply([exit_("wh_l_1", 6, share="1", basis="remainder")])
    assert engine.snapshot().open == ()


def test_a_stop_arriving_later_is_a_change_at_its_own_time() -> None:
    """A later stop never patches the entry: the entry result stays as emitted (O26)."""
    engine = DealEngine()
    entry = dicts(engine.apply(facts_of(opened("late_l_1", 1))))[0]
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


def test_a_new_life_under_a_reused_tag_takes_the_tag_back() -> None:
    """A tag with a live deal of its own is no reuse: later facts under it reach that deal (whose fill the exit infers), not the aliased one."""
    engine, results = run(NEW_LIFE_TAKES_THE_TAG_BACK)
    entry, stop, exit_result = dicts(results[-3:])

    assert entry["deal"] == "btc_l_22"
    assert entry["flags"] == ["U-TAG-REUSE", "U-LEVEL-ON-CHART"]
    assert entry["after"]["accumulated_size"] == "2"
    assert stop["deal"] == "btc_l_22"
    assert stop["flags"] == []
    assert stop["after"]["stop"] == {"kind": "breakeven", "price": None, "source": None}
    assert exit_result["deal"] == "btc_l_22"
    assert exit_result["flags"] == ["U-ACTIVATION-INFERRED"]
    assert exit_result["after"]["status"] == "closed"
    assert open_remaining(engine, "btc_l_23") == "0.2"


def test_a_close_of_an_already_closed_deal_stays_with_that_deal() -> None:
    """A redundant close under a closed tag never reaches for a live sibling of the ticker (O16 before O14); the sibling stays open."""
    engine, results = run(CLOSE_OF_A_CLOSED_TAG_BESIDE_A_LIVE_SIBLING)
    last = d(results[-1])

    assert last["deal"] == "cl_l_1"
    assert last["flags"] == ["U-LEDGER-REDUNDANT-CLOSE"]
    assert last["exit_percent_of_remaining"] is None
    assert [deal.deal_id for deal in engine.snapshot().open] == ["cl_l_2"]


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
    engine.apply(facts_of(opened("add_l_1", 1, size="6")))
    engine.apply([exit_("add_l_1", 2, share="2/3")])
    result = dicts(engine.apply([size_added("add_l_1", 3, size="3", levels=[None])]))[0]

    assert result["after"]["accumulated_size"] == "9"
    assert result["after"]["remaining"] == "0.5556"
    assert result["levels"][0]["price"] is None


def test_an_add_on_on_an_open_position_adds_a_pending_level_without_withdrawing_it() -> None:
    """An add-on level of an open position is a pending the deal keeps; cancelling it leaves the position."""
    engine = DealEngine()
    engine.apply(facts_of(opened("ao_l_1", 1)))
    engine.apply([size_added("ao_l_1", 2, size="1", levels=["50"])])
    cancel = dicts(engine.apply(facts_of(cancelled("ao_l_1", 3))))[0]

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


# -- a 📌 is the engine's to judge ---------------------------------------------------------------------------


def test_a_pin_reposted_on_a_live_deal_with_no_activity_is_a_duplicate() -> None:
    """A 📌 re-posted while its deal is live and nothing has acted on the tag since: no signal, the deal as it was."""
    engine, results = run(PIN_REPOSTED)
    first, second = dicts(results)

    assert first["kind"] == "entry"
    assert (second["kind"], second["reason"]) == ("no_signal", "duplicate_announcement")
    assert second["flags"] == [] and second["wire"] == {"support": "uncarryable", "notes": ["W-LEDGER-ONLY"]}
    assert second["after"]["status"] == "announced"
    assert len(engine.snapshot().announced) == 1


def test_an_edited_pin_read_again_is_the_same_announcement() -> None:
    """The same message read again (an edit) is the same announcement updated, never a duplicate of itself."""
    engine = DealEngine()
    engine.apply(facts_of(announced("ed_l_1", 1, ticker="ED", pinned=True)))

    revision = dicts(engine.apply(facts_of(announced("ed_l_1", 1, ticker="ED", size="2", pinned=True))))[0]

    assert revision["kind"] == "entry" and revision["size"] == "2"
    assert len(engine.snapshot().announced) == 1


def test_a_pin_that_follows_activity_under_the_tag_updates_the_deal() -> None:
    """A 📌 after a change under the tag is no immediate re-post: it is the deal's announcement, refreshed."""
    engine, results = run(PIN_AFTER_ACTIVITY)
    entry, change, stop, again = dicts(results)

    assert (entry["kind"], change["kind"], stop["kind"], again["kind"]) == ("entry", "entry_resend", "stop_change", "entry")
    assert again["size"] == "2" and again["flags"] == ["U-LEVEL-ON-CHART"]
    assert len(engine.snapshot().announced) == 1


def test_a_chart_red_on_a_pin_that_follows_activity_never_replaces_a_stop_the_text_stated() -> None:
    """S8: 📌 (chart red 9) → a change → «Стоп в БУ на 10.5» → 📌 (chart red 8.5): the stated 10.5 stands; the red is the stop only while the ledger holds none."""
    engine, results = run(PIN_AFTER_ACTIVITY)
    entry, _, stop, again = dicts(results)

    assert entry["after"]["stop"] == {"kind": "candle_close", "price": "9", "source": "chart"}  # the first 📌's red, with nothing stated yet
    assert stop["after"]["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}
    assert again["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}  # the result carries the stated stop, not the chart's
    assert again["after"]["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}
    assert again["flags"] == ["U-LEVEL-ON-CHART"] and again["size"] == "2"  # the refresh itself still applies
    assert len(engine.snapshot().announced) == 1


def test_a_chart_red_on_a_reposted_pin_never_replaces_a_stop_the_text_stated_after_an_exit() -> None:
    """S8, after activity on an open deal: 📌 (chart red 9) → «закрыл половину» → «Стоп в БУ на 10.5» → 📌 (chart red 8.5): 10.5 stands, the remainder 1/2 too."""
    engine, results = run(PIN_RED_OVER_A_STATED_STOP)
    assert [result["kind"] for result in dicts(results)] == ["entry", "exit", "stop_change", "entry"]
    again = d(results[-1])

    assert again["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}
    assert again["after"]["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"} and again["after"]["remaining"] == "0.5"
    assert [deal.remaining for deal in engine.snapshot().open] == ["0.5"]


def test_a_chart_red_on_a_market_replacement_never_replaces_a_stop_the_text_stated() -> None:
    """S8, the replaced-with-market path: a pending with a stated stop, replaced by a market entry whose chart shows a red: the stated stop stands."""
    _, results = run(REPLACED_BY_MARKET_RED_OVER_A_STATED_STOP)
    _, _, replaced = dicts(results)

    assert replaced["kind"] == "entry" and replaced["execution"] == "market"
    assert replaced["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}
    assert replaced["after"]["status"] == "open" and replaced["after"]["stop"] == {"kind": "breakeven", "price": "10.5", "source": "text"}


def test_a_chart_red_on_a_pin_that_follows_activity_still_sets_a_stop_the_ledger_lacks() -> None:
    """The guard only protects a stop already held: a 📌 whose chart shows a red on a deal without one still sets it."""
    _, results = run(PIN_RED_ON_A_DEAL_WITHOUT_A_STOP_STILL_SETS_IT)
    entry, _, again = dicts(results)

    assert "stop" not in entry["after"]  # nothing stated, nothing drawn: the ledger holds no stop yet
    assert again["after"]["stop"] == {"kind": "candle_close", "price": "8.5", "source": "chart"}
    assert again["stop"] == {"kind": "candle_close", "price": "8.5", "source": "chart"}


def test_a_pin_under_a_withdrawn_tag_starts_a_new_life() -> None:
    """A 📌 under a tag whose pending was withdrawn begins a new life under it, marked as the tag's reuse."""
    engine, results = run(PIN_UNDER_A_WITHDRAWN_TAG)
    last = d(results[-1])

    assert last["kind"] == "entry"
    assert last["flags"] == ["U-TAG-REUSE", "U-LEVEL-ON-CHART"]
    assert last["after"]["status"] == "announced" and last["after"]["accumulated_size"] == "2"
    assert engine.snapshot().withdrawn == 0


def test_a_pending_placed_again_by_its_wording_is_not_a_new_life() -> None:
    """«вернул отложку» (B04) re-places the withdrawn pending in place: no U-TAG-REUSE, since no 📌 was posted."""
    _, results = run((pending("pl_l_1", 1), cancelled("pl_l_1", 2), announced("pl_l_1", 3, ticker="PL", levels=[None])))
    last = d(results[-1])

    assert last["kind"] == "entry" and last["flags"] == ["U-LEVEL-ON-CHART"]
    assert last["after"]["status"] == "announced"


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
    engine.apply(facts_of(opened("k_l_1", 1, ticker="AAA")))
    engine.apply(facts_of(opened("k_l_2", 2, ticker="BBB", asset_class="commodity")))
    engine.apply(facts_of(opened("k_l_3", 3, ticker="CCC")))
    engine.apply(facts_of(opened("k_s_1", 4, ticker="AAA")))
    engine.apply(facts_of(pending("k_l_4", 5, ticker="DDD")))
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
        engine.apply(facts_of(observation))
    results = engine.apply(facts_of(BTC_L_23_LIVE[-1]))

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


def test_a_correction_result_carries_the_deals_identity_flags() -> None:
    """Identity flags ride every result on the deal, a correction included: a never-announced deal stays flagged."""
    _, results = run(AMENDMENT_ON_A_NEVER_ANNOUNCED_DEAL)
    last = d(results[-1])

    assert last["kind"] == "correction"
    assert last["flags"] == ["U-NEVER-ANNOUNCED"]
    assert last["stop"] == {"action": "to_breakeven", "price": "50", "source": "text"}
    assert last["after"]["remaining"] == "0.5"


def test_a_second_correction_replays_the_corrected_history_without_re_entering_the_first() -> None:
    """Retarget then amend, amend then amend, retarget then retarget: each rebuild replays the earlier correction as applied."""
    engine, results = run(RETARGET_THEN_AMEND)
    last = d(results[-1])
    assert last["kind"] == "correction"
    assert last["stop"] == {"action": "to_breakeven", "price": "100", "source": "text"}
    assert last["after"]["remaining"] == "0.5"
    assert open_remaining(engine, "tc_l_1") == "1"
    assert open_remaining(engine, "tc_l_2") == "0.5"

    engine, results = run(AMEND_THEN_AMEND)
    assert d(results[-1])["after"]["stop"] == {"kind": "breakeven", "price": "101", "source": "text"}
    assert open_remaining(engine, "ta_l_1") == "0.5"

    engine, results = run(RETARGET_THEN_RETARGET)
    assert d(results[-1])["after"]["remaining"] == "0.5"
    assert open_remaining(engine, "tr_l_1") == "1"
    assert open_remaining(engine, "tr_l_2") == "1"
    assert open_remaining(engine, "tr_l_3") == "0.5"


def test_the_exports_amendment_then_retargeting_replays_in_order() -> None:
    """8702 → 8703 (amendment) → … → 8920 (re-targeting) on the export's own facts: the second correction replays the first as applied."""
    engine, results = export_upto(8920)
    correction_result = results[0]

    assert correction_result["kind"] == "correction"
    assert correction_result["deal"] == "vet_l_5"
    assert correction_result["retargets"] == 8915
    assert correction_result["from_deal"] == "neo_l_3"
    after = cast(dict[str, object], correction_result["after"])
    assert after["remaining"] == "0.5"
    assert after["stop"] == {"kind": "breakeven", "price": None, "source": None}
    assert open_remaining(engine, "vet_l_5") == "0.5"
    assert open_remaining(engine, "neo_l_3") == "1"

    # the amended stop survived the second rebuild: at 8741 the deal's stop was the 86230 breakeven
    engine, results = export_upto(8741)
    closed_deal = cast(dict[str, object], results[0]["after"])
    assert closed_deal["status"] == "closed"
    assert closed_deal["stop"] == {"kind": "breakeven", "price": "86230", "source": "text"}


# -- edits, applied as amendments -------------------------------------------------------------------------


def test_an_edited_announcement_replaces_its_facts_and_reports_one_correction_never_a_second_entry() -> None:
    """A 📌 edited to another size: the deal stands as if it had said so, later facts apply on it, and one correction names the message."""
    engine = DealEngine()
    first = engine.apply([announced("ed_l_1", 1, ticker="ED", tf="1D", size="1", pinned=True)])
    engine.apply([exit_("ed_l_1", 2, share="1/3")])

    amendment = engine.amend(1, [announced("ed_l_1", 1, ticker="ED", tf="1D", size="3", pinned=True)])

    assert [result.kind for result in first] == ["entry"]
    assert [result.kind for result in amendment] == ["correction"]
    correction = cast(CorrectionResult, amendment[0])
    assert correction.amends == 1 and correction.deal_id == "ed_l_1"
    assert correction.retargets is None and correction.stop is None
    assert correction.wire == Wire(support="uncarryable", notes=("W-CORRECTION",))
    assert correction.source.message_id == 1
    assert correction.state_after is not None
    # the exit's third was taken from the edited size: the ledger was replayed over the corrected history
    assert correction.state_after.accumulated_size == "3" and correction.state_after.remaining == "0.6667"
    assert correction.state_after.status == "open"
    assert open_remaining(engine, "ed_l_1") == "0.6667"
    # the deal was announced once: a second announcement under a live tag is no second deal
    assert [deal.deal_id for deal in engine.snapshot().open] == ["ed_l_1"]


def test_an_edited_exit_never_exits_twice() -> None:
    """An exit edited from two thirds to a half: one correction, and the remainder is the half the edit left."""
    engine = DealEngine()
    engine.apply([announced("ed_l_2", 1, ticker="ED", tf="1D", kind="market", pinned=True)])
    exit_result = engine.apply([exit_("ed_l_2", 2, share="2/3")])
    assert [result.kind for result in exit_result] == ["exit"]

    amendment = engine.amend(2, [exit_("ed_l_2", 2, share="1/2")])

    assert [result.kind for result in amendment] == ["correction"]
    correction = cast(CorrectionResult, amendment[0])
    assert correction.amends == 2
    assert correction.state_after is not None and correction.state_after.remaining == "0.5"
    assert open_remaining(engine, "ed_l_2") == "0.5"


def test_an_edit_that_turns_a_signal_into_commentary_withdraws_it_from_the_ledger() -> None:
    """A 📌 edited into prose: the replay creates no deal, a later exit finds it never announced, and the correction names the deal it spoke about."""
    engine = DealEngine()
    engine.apply([announced("ed_l_3", 1, ticker="ED", tf="1D", pinned=True)])

    amendment = engine.amend(1, [no_signal(None, 1, "commentary")])

    assert [result.kind for result in amendment] == ["correction"]
    correction = cast(CorrectionResult, amendment[0])
    assert correction.deal_id == "ed_l_3" and correction.state_after is None
    assert engine.snapshot().announced == () and engine.snapshot().open == ()
    later = engine.apply([exit_("ed_l_3", 2, share="1")])
    assert "U-NEVER-ANNOUNCED" in later[0].flags


def test_an_edit_of_a_message_the_engine_never_applied_is_applied_as_it_stands() -> None:
    """An edit arriving for a message from before the run: nothing to amend, so its facts are applied as a first sighting."""
    engine = DealEngine()

    results = engine.amend(7, [announced("ed_l_4", 7, ticker="ED", tf="1D", pinned=True)])

    assert [result.kind for result in results] == ["entry"]
    assert [deal.deal_id for deal in engine.snapshot().announced] == ["ed_l_4"]


def test_an_edit_that_reads_a_correction_applies_it_before_the_replay() -> None:
    """A message edited into «это #X, а не #Y»: the retarget moves the earlier message's facts as a fresh correction would."""
    engine = DealEngine()
    engine.apply([announced("er_l_1", 1, ticker="ER", tf="1D", pinned=True)])
    engine.apply([no_signal(None, 2, "commentary")])

    amendment = engine.amend(2, [correction("er_l_2", 2, retargets=1, from_deal="er_l_1")])

    assert [result.kind for result in amendment] == ["correction"]
    assert [(cast(CorrectionResult, result).deal_id, cast(CorrectionResult, result).amends) for result in amendment] == [("er_l_2", 2)]
    assert engine.snapshot().announced[0].deal_id == "er_l_2" and len(engine.snapshot().announced) == 1


def test_an_edit_of_a_multi_deal_message_reports_one_correction_per_deal() -> None:
    """A hedge-short announcement edited: each deal it speaks about gets its correction, the edited deals first."""
    engine = DealEngine()
    engine.apply(
        [
            announced("mu_s_1", 1, ticker="MU1", tf="1D", kind="market", pinned=True),
            announced("mu_s_2", 1, ticker="MU2", tf="1D", kind="market", pinned=True),
        ]
    )

    amendment = engine.amend(
        1,
        [
            announced("mu_s_1", 1, ticker="MU1", tf="1D", kind="market", size="2", pinned=True),
            announced("mu_s_3", 1, ticker="MU3", tf="1D", kind="market", pinned=True),
        ],
    )

    assert [(cast(CorrectionResult, result).deal_id, cast(CorrectionResult, result).amends) for result in amendment] == [
        ("mu_s_1", 1),
        ("mu_s_3", 1),
        ("mu_s_2", 1),
    ]
    assert [deal.deal_id for deal in engine.snapshot().open] == ["mu_s_1", "mu_s_3"]


def test_an_amendment_of_a_never_announced_deal_keeps_its_identity_flag() -> None:
    """Identity flags ride the amendment's correction as they ride every result on the deal."""
    engine = DealEngine()
    engine.apply([exit_("na_l_9", 1, share="1/2")])

    amendment = engine.amend(1, [exit_("na_l_9", 1, share="1/3")])

    assert "U-NEVER-ANNOUNCED" in amendment[0].flags
    state = cast(CorrectionResult, amendment[0]).state_after
    assert state is not None and state.remaining == "0.6667"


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
    engine.apply(facts_of(opened("ct_l_1", 1, takes=["10", "11"])))
    cancel = dicts(engine.apply([take_cancelled("ct_l_1", 2, index=1)]))[0]
    exit_result = dicts(engine.apply([exit_("ct_l_1", 2, take_index=1, execution="manual")]))[0]

    assert cancel["takes"] == [{"index": 1, "price": "10"}]
    assert exit_result["share"] == {
        "basis": "original",
        "fraction": "1/2",
        "take_index": 1,
    }
    assert exit_result["after"]["takes"] == [{"price": "11", "share_of_original": "1/2", "source": "chart"}]


def test_a_take_index_follows_the_first_hit_order_the_profile_lists() -> None:
    """8776: the long's takes listed lowest first, so «первый тейк» cancels the 0.19780 level and 0.21390 stays (O9)."""
    engine = DealEngine()
    engine.apply(facts_of(opened("fh_l_1", 1, takes=["0.19780", "0.21390"])))

    cancel = dicts(engine.apply([take_cancelled("fh_l_1", 2, index=1)]))[0]

    assert cancel["takes"] == [{"index": 1, "price": "0.19780"}]
    assert [take["price"] for take in cancel["after"]["takes"]] == ["0.21390"]


def test_a_take_named_by_no_index_is_the_one_live_take() -> None:
    """«ударил в тейк»: with one live take the exit is that take at its level; with two live the share stays unknown and nothing is touched."""
    engine, results = run(TAKE_HIT_ONE_LIVE_TAKE)
    last = d(results[-1])

    assert last["share"] == {"basis": "original", "fraction": "1", "take_index": 1}
    assert (last["execution"], last["trigger"], last["finality"]) == ("limit", "take", "final")
    assert last["flags"] == [] and last["after"]["takes"] == []
    assert engine.snapshot().closed[0].deal_id == "th_l_1"

    engine, results = run(TAKE_HIT_TWO_LIVE_TAKES)
    last = d(results[-1])

    assert last["share"] is None and last["exit_percent_of_remaining"] is None
    assert last["flags"] == ["U-SHARE-UNKNOWN"]
    assert [take["price"] for take in last["after"]["takes"]] == ["10", "11"]
    assert open_remaining(engine, "th2_l_1") == "1"


def test_an_only_take_closes_the_whole_position_by_the_wording() -> None:
    """E29: the ledger never read the deal's chart; «единственный тейк» says the take is the whole position, and no share is unknown."""
    engine, results = run(ONLY_TAKE_BY_WORDING)
    last = d(results[-1])

    assert last["share"] == {"basis": "original", "fraction": "1", "take_index": 1}
    assert last["finality"] == "final" and "U-SHARE-UNKNOWN" not in last["flags"]
    assert last["flags"] == ["U-ACTIVATION-INFERRED"]
    assert engine.snapshot().closed[0].deal_id == "ot_l_1"


def test_a_split_with_several_live_takes_splits_nothing() -> None:
    """Two live takes and no wording that picks one (O13a): nothing is split, U-SHARE-UNKNOWN, the candidates named and kept."""
    engine, results = run(SPLIT_TWO_LIVE_TAKES)
    last = d(results[-1])

    assert last["change"] == "split"
    assert [(take["price"], take["share_of_original"]) for take in last["takes"]] == [("10", "1/2"), ("11", "1/2")]
    assert last["flags"] == ["U-SHARE-UNKNOWN", "U-LEVEL-ON-CHART"]
    assert last["wire"] == {"support": "partial", "notes": ["W-TAKE-CHANGE", "W-SHARE-UNKNOWN"]}
    assert [(take["price"], take["share_of_original"]) for take in last["after"]["takes"]] == [("10", "1/2"), ("11", "1/2")]
    assert open_remaining(engine, "sw2_l_1") == "1"


def test_a_split_priced_by_the_charts_greens_carries_the_prices() -> None:
    """T01: the split message's chart shows exactly two greens: the halves are priced in first-hit order and the ledger keeps them."""
    _, results = run(SPLIT_PRICED)
    last = d(results[-1])

    assert [(take["price"], take["share_of_original"]) for take in last["takes"]] == [("36.685", "1/2"), ("39.590", "1/2")]
    assert [take["price"] for take in last["after"]["takes"]] == ["36.685", "39.590"]
    assert last["flags"] == ["U-LEVEL-ON-CHART"]


def test_an_add_ons_chart_stop_fills_an_absent_stop_and_never_overrides_one() -> None:
    """E32: a red level on the add-on's chart is the deal's stop while the ledger holds none, and never replaces one it holds."""
    _, results = run(ADD_ON_CHART_STOP)
    assert d(results[-1])["after"]["stop"] == {"kind": "candle_close", "price": "50", "source": "chart"}

    _, results = run(ADD_ON_CHART_STOP_OVER_ONE)
    assert d(results[-1])["after"]["stop"] == {"kind": "candle_close", "price": "40", "source": "chart"}


@pytest.mark.parametrize("scenario", [PENDING_CHANGED_CHART_STOP_OVER_ONE, ADD_ON_CHANGED_CHART_STOP_OVER_ONE], ids=["поменял отложку", "поменял параметры добора"])
def test_a_chart_red_on_a_pending_change_never_replaces_a_stop_the_text_stated(scenario: tuple[Message, ...]) -> None:
    """S9: «поменял отложку» / «поменял параметры добора» with a red on the chart against «Стоп … 45»: the stated stop stays, in the result and in the ledger."""
    _, results = run(scenario)
    change = d(results[-1])

    assert change["kind"] == "entry_resend" and change["wire"]["notes"] == ["W-CANCEL"]
    assert change["after"]["stop"] == {"kind": "candle_close", "price": "45", "source": "text"}


def test_a_chart_red_on_a_pending_change_still_sets_a_stop_the_ledger_lacks() -> None:
    _, results = run((pending("pc2_l_1", 1), changed("pc2_l_1", 2, levels=[None], stop=chart_stop("50"))))

    assert d(results[-1])["after"]["stop"] == {"kind": "candle_close", "price": "50", "source": "chart"}


def test_a_stated_remaining_percent_is_checked_before_the_exit() -> None:
    """«закрыл оставшиеся 20%»: the ledger's remainder before the exit is compared with the stated fifth of the position."""
    _, results = run(REMAINING_PERCENT_AGREEING)
    last = d(results[-1])
    assert last["share"] == {"basis": "remainder", "fraction": "1/5"} and last["flags"] == []  # the remainder, a fifth of the position
    assert last["after"]["status"] == "closed"

    _, results = run(REMAINING_PERCENT_DISAGREEING)
    last = d(results[-1])
    assert last["flags"] == ["U-STATED-REMAINING-MISMATCH"]
    assert last["after"]["status"] == "closed"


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


def test_a_late_fill_date_is_named_on_the_result() -> None:
    """A late-reported fill's date rides the entry result, and the exit that closes the deal in the same message."""
    engine = DealEngine()
    engine.apply(facts_of(pending("lf_l_1", 1)))
    entry = dicts(engine.apply([activated("lf_l_1", 2, reported_late=True, filled_on="2026-05-04")]))[0]
    assert entry["filled_on"] == "2026-05-04"
    assert entry["flags"] == ["U-LATE-REPORT", "U-LEVEL-ON-CHART"]

    engine = DealEngine()
    engine.apply(facts_of(pending("lf_l_3", 1)))
    results = dicts(
        engine.apply(
            [
                activated("lf_l_3", 2, reported_late=True, filled_on="2026-05-04"),
                exit_("lf_l_3", 2, take_index=1),
                close_confirmed("lf_l_3", 2),
            ]
        )
    )
    assert [result["kind"] for result in results] == ["exit"]
    assert results[0]["filled_on"] == "2026-05-04"
    assert results[0]["flags"] == ["U-LATE-REPORT", "U-ACTIVATION-INFERRED"]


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
    assert len(EXPECTED) == 96
    for case_id, text in EXPECTED.items():
        results = json.loads(text)
        assert results, case_id
        assert all(result["kind"] in RESULT_KINDS for result in results), case_id
