"""Deal-ledger tests on constructed facts (spec 005, Part B).

Corpus files are not fixtures (house rule): every fact here is
constructed directly, carrying exactly the fields the rule under test
needs. Floats are chosen binary-exact so plain ``==`` pins the math.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from analyst.domain.channel.facts import (
    AMBIGUOUS_TICKER,
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.engine import (
    DealAction,
    DealLedger,
    DealStatus,
)

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)
_TIME_LATER = datetime(2026, 1, 9, 12, 0, tzinfo=_TZ)


def _fact(
    message_id: int,
    kind: FactKind,
    *,
    deal_id: str | None = "test_l_1",
    ticker: str | None = "test",
    side: Side | None = Side.LONG,
    time: datetime | None = _TIME,
    timeframe: str | None = None,
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    share: float | None = None,
    share_verbatim: str | None = None,
    share_scope: str | None = None,
    size_sp: int | None = None,
    negated: bool = False,
    uncertainty: tuple[str, ...] = (),
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=time,
        continuation=False,
        deal_id=deal_id,
        deal_by_reply_only=False,
        ticker=ticker,
        side=side,
        timeframe=timeframe,
        kind=kind,
        mode=mode,
        levels=levels,
        share=share,
        share_verbatim=share_verbatim,
        share_scope=share_scope,
        size_sp=size_sp,
        negated=negated,
        uncertainty=uncertainty,
        evidence=(),
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    ticker: str | None = None,
    time: datetime | None = _TIME,
    side: Side | None = Side.LONG,
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker or deal_id.partition("_")[0],
        side=side,
        time=time,
        mode="current",
        levels=levels,
    )


def _ledger(*facts: InterpretedFact) -> DealLedger:
    return DealLedger.build(list(facts))


def _app(ledger: DealLedger, message_id: int, index: int = 0):
    matches = [
        app for app in ledger.applications if app.message_id == message_id
    ]
    assert len(matches) > index
    return matches[index]


def test_share_math_original_of_remainder_all_remainder() -> None:
    # Rule 7: original consumes the share itself; of_remainder consumes
    # remaining × share; all_remainder consumes all of the remaining.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.25,
            share_verbatim="четверть",
            share_scope="original",
        ),
        _fact(
            3,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.5,
            share_verbatim="половину",
            share_scope="of_remainder",
        ),
        _fact(
            4,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=1 / 3,
            share_verbatim="треть",
            share_scope="all_remainder",
        ),
    )
    state = ledger.deals["a_l_1"]
    # 1.0 → 0.75 → 0.375 → 0.0; consumed 0.25, 0.375, 0.375.
    assert [take.consumed for take in state.takes] == [0.25, 0.375, 0.375]
    assert [take.share_scope for take in state.takes] == [
        "original",
        "of_remainder",
        "all_remainder",
    ]
    assert state.remaining_share == 0.0
    assert state.status is DealStatus.ACTIVE


def test_take_without_share_sets_unknown_remaining() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", ticker="a"),
        _fact(
            3,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.5,
            share_verbatim="половину",
            share_scope="original",
        ),
    )
    state = ledger.deals["a_l_1"]
    # Unknown base: consumed of the first take is unknown, and no later
    # math on unknown — the second take records its own share.
    assert state.takes[0].consumed is None
    assert state.takes[0].share is None
    assert state.takes[1].consumed == 0.5
    assert state.remaining_share is None
    assert ledger.summary().unknown_remaining_deal_ids == ("a_l_1",)


def test_over_close_clamps_at_zero_and_flags() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.75,
            share_verbatim="3/4",
            share_scope="original",
        ),
        _fact(
            3,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.5,
            share_verbatim="половину",
            share_scope="original",
        ),
    )
    state = ledger.deals["a_l_1"]
    # 0.25 − 0.5 would go below zero: clamped, flagged.
    assert state.remaining_share == 0.0
    application = _app(ledger, 3)
    assert application.action is DealAction.REVISE
    assert application.note is not None and "over_closed" in application.note


def test_negated_stop_set_keeps_stop() -> None:
    # O3 «Без БУ»: the take was made, the stop is NOT moved — the
    # negated stop fact records the stay, the stop stays unchanged.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.STOP_SET,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(100.0, False, "stop", note="СЛ"),),
        ),
        _fact(
            3,
            FactKind.STOP_SET,
            deal_id="a_l_1",
            ticker="a",
            negated=True,
            levels=(Level(None, True, "stop", note="no BU move"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.level is not None
    assert state.stop.level.price == 100.0
    assert state.stop.breakeven is False
    application = _app(ledger, 3)
    assert application.action is DealAction.NO_OP
    assert application.note == "stop stays (no BU move)"


def test_breakeven_move_with_price_sets_level() -> None:
    # 8703: «БУ на 86230 имеется ввиду» — the fact's own level wins.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.BREAKEVEN_MOVE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(86230.0, False, "stop"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.breakeven is True
    assert state.stop.level is not None
    assert state.stop.level.price == 86230.0


def test_breakeven_move_without_price_invents_nothing() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.BREAKEVEN_MOVE, deal_id="a_l_1", ticker="a"),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.breakeven is True
    assert state.stop.level is not None
    assert state.stop.level.price is None
    assert state.stop.level.on_chart is True
    assert state.stop.level.note == "бу"


def test_o9_cancel_removes_first_ladder_level() -> None:
    # O9: «первый тейк закрыл вручную» cancels the NEXT TP level's price
    # — the take executed at market instead.
    ledger = _ledger(
        _announce(
            1,
            "a_l_1",
            ticker="a",
            levels=(
                Level(None, True, "entry"),
                Level(101.0, False, "take"),
                Level(102.0, False, "take"),
            ),
        ),
        _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", ticker="a"),
        _fact(
            3,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(
                Level(None, True, "take", note="tp level cancelled, taken at market"),
            ),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert [level.level.price for level in state.tp_ladder] == [102.0]
    application = _app(ledger, 3)
    assert application.note is not None and "(O9)" in application.note


def test_deferred_tp_and_stop_flags_without_invented_prices() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take", note="tp deferred"),),
        ),
        _fact(
            3,
            FactKind.STOP_SET,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "stop", note="stop deferred"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.tp_ladder == ()
    assert state.tp_deferred is True
    assert state.stop.deferred is True
    assert state.stop.level is not None
    assert state.stop.level.price is None
    assert state.stop.level.note == "stop deferred"


def test_same_message_tp_changes_form_one_revision() -> None:
    # 8793 «выставил 2 равных тейка»: two tp_change facts of one
    # message replace the ladder together, one revision.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take"),),
            share=0.5,
        ),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take"),),
            share=0.5,
        ),
        _fact(
            3,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(105.0, False, "take"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    # The message-2 pair formed ONE revision: the pair's second fact
    # joined it, and the next single-fact revision superseded a
    # 2-level ladder (the note proves the pair produced two levels).
    second = _app(ledger, 2, index=1)
    assert second.note == "same-message ladder revision"
    third = _app(ledger, 3)
    assert third.note == "supersedes 2-level ladder"
    assert state.tp_ladder[0].level.price == 105.0


def test_bulk_tag_close_keeps_remaining() -> None:
    # Rule 9: a tagged bulk exit closes its deal (closer exit_bulk);
    # only stop_out and exit_final zero the remaining share.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.25,
            share_verbatim="четверть",
            share_scope="original",
        ),
        _fact(3, FactKind.EXIT_BULK, deal_id="a_l_1", ticker="a"),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.CLOSED
    assert state.closed is not None and state.closed[0] == "exit_bulk"
    assert state.remaining_share == 0.75
    assert _app(ledger, 3).action is DealAction.CLOSE


def test_keep_list_side_filter_closes_long_side_only() -> None:
    # 8712: «Вышел из всех лонгов, кроме …» — the keep-set's uniform
    # long side filters the closure; shorts stay.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b"),
        _announce(3, "c_s_1", ticker="c", side=Side.SHORT),
        _fact(
            4,
            FactKind.EXIT_BULK,
            deal_id="a_l_1",
            ticker="a",
            negated=True,
        ),
    )
    assert ledger.deals["a_l_1"].status is not DealStatus.CLOSED
    assert ledger.deals["b_l_1"].status is DealStatus.CLOSED
    assert ledger.deals["b_l_1"].closed is not None
    assert ledger.deals["b_l_1"].closed[0] == "bulk_keep"
    assert ledger.deals["c_s_1"].status is not DealStatus.CLOSED
    application = _app(ledger, 4)
    assert application.action is DealAction.CLOSE
    assert application.note is not None
    assert "bulk_side_unclear" not in application.note


def test_keep_list_without_side_closes_all_and_flags() -> None:
    # A side-less keep-set (no stamps, no tag sides) closes every open
    # deal regardless of side and flags bulk_side_unclear — no corpus
    # case after 006 (9277 stamps long), the general guard stands.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b"),
        _announce(3, "c_s_1", ticker="c", side=Side.SHORT),
        _fact(
            4,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="A",
            side=None,
            negated=True,
        ),
    )
    assert ledger.deals["a_l_1"].status is not DealStatus.CLOSED
    assert ledger.deals["b_l_1"].status is DealStatus.CLOSED
    assert ledger.deals["c_s_1"].status is DealStatus.CLOSED
    application = _app(ledger, 4)
    assert application.note is not None and "bulk_side_unclear" in application.note


def test_o7_resolves_to_latest_open_deal() -> None:
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X"),
        _announce(2, "x_l_2", ticker="X", time=_TIME_LATER),
        _fact(
            3,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="X",
            side=None,
        ),
    )
    assert ledger.deals["x_l_2"].status is DealStatus.CLOSED
    assert ledger.deals["x_l_1"].status is not DealStatus.CLOSED
    application = _app(ledger, 3)
    assert application.action is DealAction.CLOSE
    assert application.note == "O7 latest-open resolution by ticker"


def test_o7_tie_breaks_on_greater_message_id() -> None:
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X"),
        _announce(2, "x_l_2", ticker="X"),
        _fact(
            3,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="X",
            side=None,
        ),
    )
    assert ledger.deals["x_l_1"].status is not DealStatus.CLOSED
    assert ledger.deals["x_l_2"].status is DealStatus.CLOSED


def test_o7_no_open_deal_is_untargeted() -> None:
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X"),
        _fact(2, FactKind.EXIT_FINAL, deal_id="x_l_1", ticker="X"),
        _fact(
            3,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="X",
            side=None,
        ),
    )
    application = _app(ledger, 3)
    assert application.action is DealAction.UNTARGETED
    assert ledger.untargeted == (application,)
    assert application.note == "no open deal for ticker"


def test_ambiguous_bare_ticker_is_not_resolved() -> None:
    # 9293: the profile flags every bare-ticker bulk list ambiguous —
    # the engine records the fact untargeted instead of resolving it
    # positionally.
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X"),
        _fact(
            2,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="X",
            side=None,
            uncertainty=(AMBIGUOUS_TICKER,),
        ),
    )
    application = _app(ledger, 2)
    assert application.action is DealAction.UNTARGETED
    assert application.note is not None and "ambiguous" in application.note
    assert ledger.deals["x_l_1"].status is not DealStatus.CLOSED


def test_exit_final_zeroes_remaining_exactly() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.25,
            share_verbatim="четверть",
            share_scope="original",
        ),
        _fact(3, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a", time=_TIME_LATER),
    )
    state = ledger.deals["a_l_1"]
    assert state.remaining_share == 0.0
    assert state.status is DealStatus.CLOSED
    assert state.closed == ("exit_final", 3, _TIME_LATER)


def test_stop_out_closes_with_zero_remaining() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.STOP_OUT, deal_id="a_l_1", ticker="a"),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.CLOSED
    assert state.closed is not None and state.closed[0] == "stop_out"
    assert state.remaining_share == 0.0


def test_post_close_action_reopens_and_last_closure_stands() -> None:
    # btc_l_22's episode: closed 8741, the 8804 size add-on reopens
    # (the new position's base is unknown), the final closure stands.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _fact(3, FactKind.SIZE_OVERRIDE, deal_id="a_l_1", ticker="a", size_sp=3),
        _fact(
            4,
            FactKind.EXIT_FINAL,
            deal_id="a_l_1",
            ticker="a",
            time=_TIME_LATER,
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.closed == ("exit_final", 4, _TIME_LATER)
    assert state.status is DealStatus.CLOSED
    assert state.reopened is True
    assert state.size_directive == 3
    assert state.remaining_share == 0.0
    reopen_note = _app(ledger, 3).note
    assert _app(ledger, 3).action is DealAction.REOPEN
    assert reopen_note is not None and "reopened" in reopen_note


def test_orphan_action_creates_never_announced_stub() -> None:
    # Pre-window deal referenced without an announcement (btc_l_22,
    # eth_l_19 in the corpus): the action fact creates the stub.
    ledger = _ledger(
        _fact(
            1,
            FactKind.EXIT_PARTIAL,
            deal_id="orphan_l_1",
            ticker="orphan",
            share=0.5,
            share_verbatim="половину",
            share_scope="original",
        ),
    )
    state = ledger.deals["orphan_l_1"]
    assert state.announced is None
    assert state.never_announced is True
    assert state.status is DealStatus.ACTIVE
    assert state.remaining_share == 0.5
    application = _app(ledger, 1)
    assert application.action is DealAction.CREATE
    assert application.note is not None and "stub" in application.note


def test_reannounce_records_first_announcement() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a", time=_TIME),
        _announce(2, "a_l_1", ticker="a", time=_TIME_LATER),
    )
    state = ledger.deals["a_l_1"]
    assert state.re_announced is True
    assert state.announced == (1, _TIME)
    assert _app(ledger, 1).action is DealAction.CREATE
    assert _app(ledger, 2).action is DealAction.REVISE
    assert _app(ledger, 2).note == "re-announce"


def test_correction_recorded_without_retroactive_rewrite() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.EXIT_PARTIAL,
            deal_id="a_l_1",
            ticker="a",
            share=0.25,
            share_verbatim="четверть",
            share_scope="original",
        ),
        _fact(
            3,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(105.0, False, "take"),),
        ),
        _fact(4, FactKind.CORRECTION, deal_id="a_l_1", ticker="a"),
    )
    state = ledger.deals["a_l_1"]
    assert state.corrected is True
    # No retroactive rewrite: the applied facts stand as they were.
    assert [take.consumed for take in state.takes] == [0.25]
    assert state.tp_ladder[0].level.price == 105.0
    application = _app(ledger, 4)
    assert application.note is not None
    assert "no retroactive rewrite" in application.note


def test_unprocessed_surfaced_in_summary() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _fact(3, FactKind.UNPROCESSED, deal_id=None, ticker=None),
    )
    application = _app(ledger, 3)
    assert application.action is DealAction.NO_OP
    summary = ledger.summary()
    assert summary.unprocessed_message_ids == (3,)
    assert summary.deals_total == 1
    assert summary.closed_total == 1
    assert summary.closed_exit_final == 1
    assert summary.open_deal_ids == ()
    assert summary.untargeted_count == 0
    assert _app(ledger, 1).action is DealAction.CREATE


def test_source_order_single_pass_with_time_none_fact() -> None:
    # A time=None fact keeps its position: it is applied in place, and
    # a never-dated announcement ranks below every dated one in the O7
    # pick (the dated deal is the latest open one).
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X", time=_TIME),
        _announce(2, "x_l_2", ticker="X", time=None),
        _fact(
            3,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="X",
            side=None,
        ),
    )
    assert ledger.deals["x_l_2"].announced == (2, None)
    assert [app.message_id for app in ledger.applications] == [1, 2, 3]
    assert ledger.deals["x_l_1"].status is DealStatus.CLOSED
    assert ledger.deals["x_l_2"].status is not DealStatus.CLOSED


# 006 — O13a split substitution, ordinal revision, side-stamped keep-list.


def _split_fact(
    message_id: int, deal_id: str = "a_l_1", ticker: str = "a"
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.TP_CHANGE,
        deal_id=deal_id,
        ticker=ticker,
        levels=(Level(None, True, "take", note="split"),),
        share=0.5,
        share_verbatim="пополам",
        share_scope="of_rung",
    )


def test_split_single_rung_halves_the_rung_share() -> None:
    # O13a branch: ladder of exactly one rung → N rungs, each
    # rung.share × 1/N (rung-relative, None never invented).
    ledger = _ledger(
        _fact(
            1,
            FactKind.DEAL_ANNOUNCED,
            deal_id="a_l_1",
            ticker="a",
            mode="current",
            levels=(Level(None, True, "entry"), Level(100.0, False, "take")),
            share=0.5,
            share_scope="original",
        ),
        _split_fact(2),
        _split_fact(2),
    )
    state = ledger.deals["a_l_1"]
    # The announcement's take rung carried share 0.5; the split halves
    # it rung-relative: 2 rungs × 0.25, not 2 × 0.5 (O13 fresh shape).
    assert [rung.share for rung in state.tp_ladder] == [0.25, 0.25]
    assert all(rung.share_verbatim == "пополам" for rung in state.tp_ladder)
    assert all(rung.level.note == "split" for rung in state.tp_ladder)
    first = _app(ledger, 2)
    assert first.note is not None and "split" in first.note
    assert _app(ledger, 2, index=1).note == "same-message ladder revision"


def test_split_unknown_rung_share_stays_unknown() -> None:
    # None propagates — the engine never invents the base share.
    ledger = _ledger(
        _fact(
            1,
            FactKind.DEAL_ANNOUNCED,
            deal_id="a_l_1",
            ticker="a",
            mode="current",
            levels=(Level(None, True, "entry"), Level(100.0, False, "take")),
        ),
        _split_fact(2),
        _split_fact(2),
    )
    state = ledger.deals["a_l_1"]
    assert [rung.share for rung in state.tp_ladder] == [None, None]


def test_split_empty_ladder_installs_fact_shares_with_flag() -> None:
    # All five corpus cases: takes never structured — the N rungs are
    # installed with their fact shares, flagged.
    ledger = _ledger(_announce(1, "a_l_1", ticker="a"), _split_fact(2), _split_fact(2))
    state = ledger.deals["a_l_1"]
    assert [rung.share for rung in state.tp_ladder] == [0.5, 0.5]
    assert all(rung.share_verbatim == "пополам" for rung in state.tp_ladder)
    application = _app(ledger, 2)
    assert application.note is not None
    assert application.note == (
        "split of an unstructured take (base share unknown)"
    )


def test_split_multi_rung_ladder_is_left_untouched() -> None:
    # ≥2 rungs and the split names no ordinal — recorded gap.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            1,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(100.0, False, "take"), Level(120.0, False, "take")),
        ),
        _split_fact(2),
        _split_fact(2),
    )
    state = ledger.deals["a_l_1"]
    assert [rung.level.price for rung in state.tp_ladder] == [100.0, 120.0]
    application = _app(ledger, 2)
    assert application.note is not None and "split_target_unclear" in application.note


def test_ordinal_last_rung_move_revises_one_rung() -> None:
    # «Последний ТП поднял повыше» — the LAST rung only.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            1,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(
                Level(100.0, False, "take"),
                Level(110.0, False, "take"),
                Level(120.0, False, "take"),
            ),
        ),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(130.0, False, "take", note="последний"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert [rung.level.price for rung in state.tp_ladder] == [
        100.0,
        110.0,
        130.0,
    ]
    application = _app(ledger, 2)
    assert application.note is not None
    assert "ordinal move: revised the last rung" in application.note


def test_ordinal_upper_rung_move_revises_highest_price_rung() -> None:
    # «верхний» → the highest-price rung (not the last).
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            1,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(
                Level(130.0, False, "take"),
                Level(110.0, False, "take"),
            ),
        ),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(105.0, False, "take", note="верхний"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert [rung.level.price for rung in state.tp_ladder] == [105.0, 110.0]
    application = _app(ledger, 2)
    assert application.note is not None
    assert "ordinal move: revised the highest-price rung" in application.note


def test_ordinal_upper_rung_with_unknown_prices_flags_and_keeps_ladder() -> None:
    # Ladder prices are None — the target cannot be identified: flag,
    # the ladder stays untouched.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            1,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take"), Level(110.0, False, "take")),
        ),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(105.0, False, "take", note="верхний"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert [(rung.level.price, rung.level.on_chart) for rung in state.tp_ladder] == [
        (None, True),
        (110.0, False),
    ]
    application = _app(ledger, 2)
    assert application.note is not None and "ordinal_price_unknown" in application.note


def test_ordinal_move_on_empty_ladder_installs_the_level() -> None:
    # 8948 corpus shape: no rung to select — the level is installed.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take", note="последний"),),
        ),
    )
    state = ledger.deals["a_l_1"]
    assert len(state.tp_ladder) == 1
    assert state.tp_ladder[0].level.note == "последний"


def test_side_stamped_keep_list_closes_long_side_only() -> None:
    # 9277-style: the profile stamps side=long on the bare-ticker
    # negated facts — the keep-list closes only long-side open deals
    # and the bulk_side_unclear note is gone. Keep-members (b via its
    # ticker, the short c) stay open.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b"),
        _announce(3, "c_s_1", ticker="c", side=Side.SHORT),
        _fact(
            4,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="B",
            side=Side.LONG,
            negated=True,
        ),
        _fact(
            4,
            FactKind.EXIT_BULK,
            deal_id=None,
            ticker="C",
            side=Side.LONG,
            negated=True,
        ),
    )
    assert ledger.deals["a_l_1"].status is DealStatus.CLOSED
    assert ledger.deals["a_l_1"].closed is not None
    assert ledger.deals["a_l_1"].closed[0] == "bulk_keep"
    assert ledger.deals["b_l_1"].status is not DealStatus.CLOSED
    assert ledger.deals["c_s_1"].status is not DealStatus.CLOSED
    application = _app(ledger, 4)
    assert application.action is DealAction.CLOSE
    assert application.note is not None
    assert "bulk_side_unclear" not in application.note


def test_equal_tps_and_plain_replace_unchanged_by_split_logic() -> None:
    # 8793 regression guard (O13a branch 1): a fresh-equal-TP group
    # (no 'split' note) keeps the plain replace — 2 × 0.5 position.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take"),),
            share=0.5,
            share_scope="original",
        ),
        _fact(
            2,
            FactKind.TP_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            levels=(Level(None, True, "take"),),
            share=0.5,
            share_scope="original",
        ),
    )
    state = ledger.deals["a_l_1"]
    assert [rung.share for rung in state.tp_ladder] == [0.5, 0.5]
    assert all(rung.level.note is None for rung in state.tp_ladder)
    application = _app(ledger, 2)
    assert application.note is None
