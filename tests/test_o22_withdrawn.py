"""O22/O23 tests: WITHDRAWN — the terminal status of cancelled
blueprints (021).

Grammar lives in test_text_profile (the fact layer is untouched by
021), the event shapes in test_signals/test_wire_output (the events
at 9001/9046 stay exactly as shipped — unbound, O23: the ledger
applies the set semantics). This file pins the LEDGER state (Part C,
constructed facts — corpus files are not fixtures) and the
corpus-level invariants of the default path (the integrator
expectation: the 10 withdrawal transitions, 8 terminal + 2 reopened;
summary closed 169 / bulk_keep 76 / open 13 / withdrawn 8; events
675, exit 273, wire 203/142/330, exit percents 166/95/12; 9277's 74
keep-list exits carry none of the withdrawn ids — the real export,
skipif'd off hosts that do not carry it).
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.output import serialize
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.facts import FactKind, InterpretedFact, Level, Side
from analyst.domain.engine import DealAction, DealLedger, DealStatus
from analyst.domain.signals import project
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)

_CORPUS = Path("/home/hermes4/inbox/corpus/ChatExport_2026-11-02_sample")
requires_corpus = pytest.mark.skipif(
    not _CORPUS.exists(), reason="corpus export not on this host"
)


def _fact(
    message_id: int,
    kind: FactKind,
    *,
    deal_id: str | None = "a_l_1",
    ticker: str | None = "a",
    side: Side | None = Side.LONG,
    time: datetime | None = _TIME,
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    share: float | None = None,
    negated: bool = False,
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=time,
        continuation=False,
        deal_id=deal_id,
        deal_by_reply_only=False,
        ticker=ticker,
        side=side,
        timeframe=None,
        kind=kind,
        mode=mode,
        levels=levels,
        share=share,
        share_verbatim=None,
        share_scope=None,
        size_sp=None,
        negated=negated,
        uncertainty=(),
        evidence=(),
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    ticker: str | None = None,
    mode: str = "pending",
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker if ticker is not None else deal_id.partition("_")[0],
        mode=mode,
        levels=levels,
    )


def _ledger(*facts: InterpretedFact) -> DealLedger:
    return DealLedger.build(list(facts))


# -- Part C: the bound rule (constructed facts) ---------------------------


def test_bound_cancel_withdraws_a_never_activated_pending() -> None:
    # The trx_l_9 shape (8790 announced pending → 8803 «снял»): ALL
    # levels cancelled, the deal never activated — WITHDRAWN, out of
    # the open set, no closure (withdrawal is not a closing).
    ledger = _ledger(
        _announce(1, "trx_l_9"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="trx_l_9"),
    )
    state = ledger.deals["trx_l_9"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.withdrawn == (2, _TIME)
    assert state.closed is None
    assert state.entry_levels == ()
    # A withdrawal never touches the rest of the state.
    assert state.remaining_share == 1.0
    assert state.takes == ()
    assert state.tp_ladder == ()
    summary = ledger.summary()
    assert "trx_l_9" not in summary.open_deal_ids
    app = ledger.applications[-1]
    assert app.action is DealAction.WITHDRAW
    assert app.note == "cancelled 1 pending level(s); withdrawn (never activated)"


def test_bound_cancel_on_active_deal_never_withdraws() -> None:
    # Cancelling levels AFTER activation is a level change on an
    # ACTIVE deal (O22: the O14 family) — never a withdrawal.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
        _fact(3, FactKind.ENTRY_CANCEL, deal_id="a_l_1"),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.withdrawn is None
    assert state.entry_levels == ()
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == "cancelled 1 pending level(s)"


def test_bound_cancel_on_stub_never_withdraws() -> None:
    # A stub has no blueprint to withdraw (wlfi_l_1 @8706).
    ledger = _ledger(
        _fact(
            1,
            FactKind.STOP_SET,
            deal_id="wlfi_l_1",
            levels=(Level(100.0, False, "stop"),),
        ),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="wlfi_l_1"),
    )
    state = ledger.deals["wlfi_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.never_announced is True
    assert state.withdrawn is None
    assert ledger.applications[-1].action is DealAction.REVISE


def test_bound_cancel_on_closed_deal_takes_the_reopen_family() -> None:
    # dusk_l_4 @8716: the CLOSED → reopen family, unchanged by 021 —
    # the cancel never withdraws an already-closed deal.
    ledger = _ledger(
        _announce(1, "dusk_l_4"),
        _fact(2, FactKind.EXIT_FINAL, deal_id="dusk_l_4"),
        _fact(3, FactKind.ENTRY_CANCEL, deal_id="dusk_l_4"),
    )
    state = ledger.deals["dusk_l_4"]
    assert state.status is DealStatus.ACTIVE
    assert state.reopened is True
    assert state.withdrawn is None
    assert "reopened (remaining unknown)" in (ledger.applications[-1].note or "")


def test_bound_cancel_on_current_mode_announced_stays_announced() -> None:
    # A current-mode announcement entered at MARKET — a position from
    # announcement, never a blueprint: no withdrawal (the 12
    # current-mode guards of 9001).
    ledger = _ledger(
        _announce(1, "a_l_1", mode="current"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="a_l_1"),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ANNOUNCED
    assert state.withdrawn is None
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == "cancelled 1 pending level(s)"


# -- Part C: the bulk set (constructed facts) -----------------------------


def test_bulk_cancel_withdraws_only_live_blueprints() -> None:
    # 9001/9046: the set is the ledger's OWN observed state — pending
    # blueprints with live levels only. Market-mode announcements,
    # activated deals, stubs and level-less announcements stay.
    ledger = _ledger(
        _announce(1, "pend_l_1", ticker="pend"),
        _announce(2, "cur_l_1", ticker="cur", mode="current"),
        _announce(3, "act_l_1", ticker="act"),
        _fact(4, FactKind.EXIT_PARTIAL, deal_id="act_l_1", share=0.5),
        _fact(
            5,
            FactKind.STOP_SET,
            deal_id="stub_l_1",
            ticker="stub",
            levels=(Level(100.0, False, "stop"),),
        ),
        _announce(6, "empty_l_1", ticker="empty", levels=()),
        _fact(7, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
    )
    pend = ledger.deals["pend_l_1"]
    assert pend.status is DealStatus.WITHDRAWN
    assert pend.withdrawn == (7, _TIME)
    assert pend.entry_levels == ()
    assert pend.closed is None
    assert ledger.deals["cur_l_1"].status is DealStatus.ANNOUNCED
    assert ledger.deals["cur_l_1"].withdrawn is None
    assert ledger.deals["act_l_1"].status is DealStatus.ACTIVE
    assert ledger.deals["act_l_1"].withdrawn is None
    assert ledger.deals["stub_l_1"].status is DealStatus.ACTIVE
    assert ledger.deals["stub_l_1"].never_announced is True
    assert ledger.deals["empty_l_1"].status is DealStatus.ANNOUNCED
    assert ledger.deals["empty_l_1"].withdrawn is None
    app = ledger.applications[-1]
    assert app.deal_id is None
    assert app.action is DealAction.WITHDRAW
    assert app.note == "bulk cancel: withdrew 1 blueprint deal(s)"
    assert ledger.untargeted == ()


def test_bulk_cancel_with_zero_targets_is_still_a_withdraw() -> None:
    # N=0 keeps the same entry — never untargeted (the O23 rule).
    ledger = _ledger(
        _announce(1, "cur_l_1", ticker="cur", mode="current"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
    )
    assert ledger.deals["cur_l_1"].status is DealStatus.ANNOUNCED
    app = ledger.applications[-1]
    assert app.action is DealAction.WITHDRAW
    assert app.deal_id is None
    assert app.note == "bulk cancel: withdrew 0 blueprint deal(s)"
    assert ledger.untargeted == ()


def test_bulk_cancel_does_not_rewithdraw_earlier_withdrawals() -> None:
    # «пока что» (9046 after 9001): an already-withdrawn deal has no
    # live levels — the set never re-fires on it.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
        _fact(3, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.withdrawn == (2, _TIME)
    second = ledger.applications[-1]
    assert second.note == "bulk cancel: withdrew 0 blueprint deal(s)"


def test_negated_unbound_cancel_stays_a_no_op() -> None:
    ledger = _ledger(
        _fact(1, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None, negated=True)
    )
    assert ledger.deals == {}
    app = ledger.applications[0]
    assert app.action is DealAction.NO_OP
    assert app.note == "negated: no deal"


# -- Part C: post-withdrawal routing (constructed facts) ------------------


def test_post_withdrawal_facts_take_the_post_close_family() -> None:
    # The eth_l_20 shape: withdrawn@9001 → take@9199 reopens
    # (remaining unknown, the record kept) → exit_final@9226 closes.
    # Exactly today's CLOSED-deal behavior, O26-honest.
    ledger = _ledger(
        _announce(1, "eth_l_20"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
        _fact(3, FactKind.EXIT_PARTIAL, deal_id="eth_l_20", share=0.5),
        _fact(4, FactKind.EXIT_FINAL, deal_id="eth_l_20"),
    )
    state = ledger.deals["eth_l_20"]
    assert state.withdrawn == (2, _TIME)
    assert state.reopened is True
    assert state.status is DealStatus.CLOSED
    assert state.closed is not None
    assert state.closed[0] == "exit_final"
    assert state.closed[1] == 4
    assert state.remaining_share == 0.0
    assert len(state.takes) == 1
    assert state.takes[0].message_id == 3
    take_app = ledger.applications[2]
    assert take_app.action is DealAction.REOPEN
    assert "reopened (remaining unknown)" in (take_app.note or "")
    close_app = ledger.applications[3]
    assert close_app.action is DealAction.CLOSE


def test_re_announce_on_withdrawn_keeps_status() -> None:
    # The conservative reading: a bare re-ANNOUNCE stays today's
    # flag + revise, NO status reset — a real re-place routes through
    # the successor window instead.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="a_l_1"),
        _announce(3, "a_l_1", levels=(Level(None, True, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.withdrawn == (2, _TIME)
    assert state.re_announced is True
    assert state.entry_levels == ()
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == "re-announce"


def test_re_place_routes_through_the_successor_window() -> None:
    # O23: a later re-place on the same tag is a NEW blueprint — a
    # fact under the withdrawn tag continues on the successor
    # announced strictly between the withdrawal and the fact.
    ledger = _ledger(
        _announce(1, "a_l_1", ticker="a"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="a_l_1", ticker="a"),
        _announce(3, "a_l_9", ticker="a"),
        _fact(
            4,
            FactKind.ENTRY_CHANGE,
            deal_id="a_l_1",
            ticker="a",
            mode="pending",
            levels=(Level(None, True, "entry"),),
        ),
    )
    source = ledger.deals["a_l_1"]
    assert source.status is DealStatus.WITHDRAWN
    assert source.withdrawn == (2, _TIME)
    assert source.closed is None
    successor = ledger.deals["a_l_9"]
    assert successor.status is DealStatus.ACTIVE
    assert successor.entry_levels == (Level(None, True, "entry"),)
    assert ledger.continuation_targets[(4, "entry_change", "a_l_1")] == "a_l_9"
    app = ledger.applications[-1]
    assert app.applied_deal_id == "a_l_9"
    assert "O14 continuation: a_l_1 → a_l_9" in (app.note or "")


def test_re_place_with_no_successor_reopens() -> None:
    # No successor in the window — the withdrawn deal itself reopens
    # (the dusk_l_4 timeline's engine shape).
    ledger = _ledger(
        _announce(1, "dusk_l_4"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="dusk_l_4"),
        _fact(
            3,
            FactKind.ENTRY_CHANGE,
            deal_id="dusk_l_4",
            mode="pending",
            levels=(Level(None, True, "entry"),),
        ),
    )
    state = ledger.deals["dusk_l_4"]
    assert state.status is DealStatus.ACTIVE
    assert state.reopened is True
    assert state.withdrawn == (2, _TIME)
    assert state.entry_levels == (Level(None, True, "entry"),)


# -- Part C: the open-predicate sites (constructed facts) -----------------


def test_keep_list_skips_withdrawn_deals() -> None:
    # A keep-list never closes what the channel already withdrew.
    ledger = _ledger(
        _announce(1, "w_l_1", ticker="w"),
        _announce(2, "k_l_1", ticker="k"),
        _announce(3, "o_l_1", ticker="o"),
        _fact(4, FactKind.EXIT_PARTIAL, deal_id="k_l_1", share=0.5),
        _fact(5, FactKind.EXIT_PARTIAL, deal_id="o_l_1", share=0.5),
        _fact(6, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
        _fact(7, FactKind.EXIT_BULK, deal_id="k_l_1", negated=True),
    )
    withdrawn = ledger.deals["w_l_1"]
    assert withdrawn.status is DealStatus.WITHDRAWN
    assert withdrawn.closed is None
    kept = ledger.deals["k_l_1"]
    assert kept.status is DealStatus.ACTIVE
    assert kept.closed is None
    closed = ledger.deals["o_l_1"]
    assert closed.status is DealStatus.CLOSED
    assert closed.closed is not None
    assert closed.closed[0] == "bulk_keep"
    assert closed.closed[1] == 7
    app = ledger.applications[-1]
    assert app.action is DealAction.CLOSE
    assert "keep-list: closed 1 open deal(s)" in (app.note or "")


def test_o7_resolution_skips_withdrawn_deals() -> None:
    # A withdrawn blueprint is not an open deal: a bare-ticker bulk
    # exit finds nothing (the deal it names was withdrawn).
    ledger = _ledger(
        _announce(1, "x_l_1", ticker="X"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None),
        _fact(3, FactKind.EXIT_BULK, deal_id=None, ticker="X", side=None),
    )
    state = ledger.deals["x_l_1"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.closed is None
    app = ledger.applications[-1]
    assert app.action is DealAction.UNTARGETED
    assert app.note == "no open deal for ticker"


def test_summary_withdrawn_fields() -> None:
    # The summary counts CURRENT-status withdrawn deals only — a
    # withdrawn-then-reopened deal lives in its own state.
    ledger = _ledger(
        _announce(1, "gone_l_1", ticker="gone"),
        _announce(2, "back_l_1", ticker="back"),
        _announce(3, "open_l_1", ticker="open"),
        _fact(4, FactKind.EXIT_PARTIAL, deal_id="open_l_1", share=0.5),
        _fact(5, FactKind.ENTRY_CANCEL, deal_id="back_l_1"),
        _fact(6, FactKind.EXIT_PARTIAL, deal_id="back_l_1", share=0.5),
        _fact(7, FactKind.EXIT_FINAL, deal_id="back_l_1"),
        _fact(8, FactKind.ENTRY_CANCEL, deal_id="gone_l_1"),
    )
    summary = ledger.summary()
    assert summary.withdrawn_total == 1
    assert summary.withdrawn_deal_ids == ("gone_l_1",)
    assert summary.open_deal_ids == ("open_l_1",)
    back = ledger.deals["back_l_1"]
    assert back.status is DealStatus.CLOSED
    assert back.withdrawn == (5, _TIME)
    assert back.reopened is True
    assert "back_l_1" not in summary.withdrawn_deal_ids
    assert summary.closed_total == 1
    assert summary.closed_exit_final == 1


# -- the corpus invariants (the integrator expectation) ------------------


@requires_corpus
def test_corpus_withdrawal_records_and_guards() -> None:
    # 10 withdrawal transitions (8803×1, 9001×5, 9046×3, 9200×1):
    # 8 terminal + 2 reopened (eth_l_20 → closed exit_final@9226,
    # ordi_l_5 → closed exit_final@9104). The guard deals keep
    # today's closure state byte-identically.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)

    expected: dict[str, tuple[int, str, bool]] = {
        # deal: (withdrawal message, final status, reopened)
        "trx_l_9": (8803, "withdrawn", False),
        "arb_l_8": (9001, "withdrawn", False),
        "chr_l_6": (9001, "withdrawn", False),
        "dusk_l_6": (9001, "withdrawn", False),
        "eth_l_20": (9001, "closed", True),
        "uko_l_1": (9001, "withdrawn", False),
        "dash_l_8": (9046, "withdrawn", False),
        "ordi_l_5": (9046, "closed", True),
        "zec_l_13": (9046, "withdrawn", False),
        "zec_l_16": (9200, "withdrawn", False),
    }
    for deal_id, (message_id, status, reopened) in expected.items():
        state = ledger.deals[deal_id]
        assert state.withdrawn is not None, deal_id
        assert state.withdrawn[0] == message_id, deal_id
        assert state.status.value == status, deal_id
        assert state.reopened is reopened, deal_id
        assert state.closed is None if status == "withdrawn" else True

    # The reopened pair closes exit_final with the record kept.
    for deal_id, closer_message in (("eth_l_20", 9226), ("ordi_l_5", 9104)):
        state = ledger.deals[deal_id]
        assert state.closed is not None
        assert state.closed[0] == "exit_final"
        assert state.closed[1] == closer_message

    # The withdraw applications: bound notes carry the pair, the bulk
    # entries name the count.
    withdraw_apps = [
        app
        for app in ledger.applications
        if app.action is DealAction.WITHDRAW
    ]
    by_message = {app.message_id: app for app in withdraw_apps}
    assert sorted(by_message) == [8803, 9001, 9046, 9200]
    assert by_message[8803].deal_id == "trx_l_9"
    assert by_message[8803].note == (
        "cancelled 1 pending level(s); withdrawn (never activated)"
    )
    assert by_message[9001].deal_id is None
    assert by_message[9001].note == "bulk cancel: withdrew 5 blueprint deal(s)"
    assert by_message[9046].deal_id is None
    assert by_message[9046].note == "bulk cancel: withdrew 3 blueprint deal(s)"
    assert by_message[9200].deal_id == "zec_l_16"
    assert by_message[9200].note == (
        "cancelled 1 pending level(s); withdrawn (never activated)"
    )

    # The post-withdrawal reopen sites carry today's reopen note.
    for message_id, deal_id in ((9199, "eth_l_20"), (9084, "ordi_l_5")):
        apps = [
            app
            for app in ledger.applications
            if app.message_id == message_id and app.deal_id == deal_id
        ]
        reopen = next(
            app for app in apps if app.action is DealAction.REOPEN
        )
        assert "reopened (remaining unknown)" in (reopen.note or "")

    # The keep-lists: 8712 closes its 5 (before any withdrawal);
    # 9277 closes 74 — the 7 withdrawn are no longer open.
    keep_notes = {
        app.message_id: app.note
        for app in ledger.applications
        if app.note and app.note.startswith("keep-list: closed")
    }
    assert keep_notes[8712].startswith("keep-list: closed 5 open deal(s)")
    assert keep_notes[9277] == "keep-list: closed 74 open deal(s)"

    # Guards byte-identical: the commodity pendings (ACTIVE at 9001 —
    # «Кроме товарки» honored by the observed state), the bound-cancel
    # guards and the current-mode/hedge announced set stay unwithdrawn.
    for deal_id in (
        "xag_l_2", "xaut_l_2", "xag_l_3", "wlfi_l_1", "dusk_l_4",
        "scrt_l_2", "axs_l_2", "dusk_l_5", "zro_l_1", "zec_l_10",
        "blur_l_3", "btc_s_6",
    ):
        state = ledger.deals[deal_id]
        assert state.withdrawn is None, deal_id
    assert ledger.deals["xag_l_2"].closed is not None
    assert ledger.deals["xag_l_2"].closed[0] == "exit_final"
    assert ledger.deals["xag_l_2"].closed[1] == 9094
    assert ledger.deals["xaut_l_2"].closed is not None
    assert ledger.deals["xaut_l_2"].closed[0] == "bulk_keep"
    assert ledger.deals["btc_s_6"].status is DealStatus.ANNOUNCED

    summary = ledger.summary()
    assert summary.withdrawn_total == 8
    assert summary.withdrawn_deal_ids == (
        "arb_l_8", "chr_l_6", "dash_l_8", "dusk_l_6", "trx_l_9",
        "uko_l_1", "zec_l_13", "zec_l_16",
    )
    assert summary.deals_total == 190
    assert summary.closed_total == 169
    assert summary.closed_bulk_keep == 76
    assert summary.closed_exit_bulk == 17
    assert summary.closed_exit_final == 72
    assert summary.closed_stop_out == 4
    assert len(summary.open_deal_ids) == 13
    assert "trx_l_9" not in summary.open_deal_ids
    assert summary.untargeted_count == 3
    assert len(summary.unknown_remaining_deal_ids) == 10
    assert summary.unprocessed_message_ids == (9165,)
    assert len(summary.auto_breakeven_default_deal_ids) == 6


@requires_corpus
def test_corpus_serialized_tallies_and_9277() -> None:
    # Events 675 (exit 273), wire 203/142/330, exit percents
    # 166×"1.0" / 95 fractional / 12 None. 9277's line: 74 exit
    # events, none of the withdrawn ids — the whole serialized delta
    # of 021 (verified per-message against the pre-fix reference in
    # the task's scratch measurements: exactly {9277}).
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    assert len(facts) == 718
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]
    events = [
        event
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]
    kinds = Counter(event["kind"] for event in events)
    assert len(events) == 675
    assert kinds["exit"] == 273
    support = Counter(event["wire_support"] for event in events)
    assert support == Counter(
        {"carried": 203, "degraded": 142, "uncarryable": 330}
    )
    exit_events = [event for event in events if event["kind"] == "exit"]
    percents = Counter(
        "None" if event["percent"] is None
        else ("1.0" if event["percent"] == "1.0" else "fractional")
        for event in exit_events
    )
    assert percents == Counter({"1.0": 166, "fractional": 95, "None": 12})

    by_id = {record["message_id"]: record for record in records}
    events_9277 = cast(list[dict[str, Any]], by_id[9277]["events"])
    assert len(events_9277) == 74
    assert all(event["kind"] == "exit" for event in events_9277)
    withdrawn_ids = {
        "arb_l_8", "chr_l_6", "dash_l_8", "dusk_l_6", "trx_l_9",
        "uko_l_1", "zec_l_13", "zec_l_16",
    }
    assert all(
        event["strategy_source_id"] not in withdrawn_ids
        for event in events_9277
    )

    # The post-withdrawal messages keep today's percents: the exit
    # percent reads PRIOR takes only (none before these first takes;
    # exit_final is unconditionally 1.0).
    for message_id, source_id, percent in (
        (9199, "eth_l_20", "0.5"),
        (9084, "ordi_l_5", "0.3333333333333333"),
        (9226, "eth_l_20", "1.0"),
        (9104, "ordi_l_5", "1.0"),
    ):
        exits = [
            event
            for event in cast(list[dict[str, Any]], by_id[message_id]["events"])
            if event["kind"] == "exit"
        ]
        assert any(
            event["strategy_source_id"] == source_id
            and event["percent"] == percent
            for event in exits
        ), (message_id, source_id)

    # The unbound cancel events at 9001/9046 stay exactly as shipped.
    for message_id in (9001, 9046):
        cancels = [
            event
            for event in cast(list[dict[str, Any]], by_id[message_id]["events"])
            if event["kind"] == "entry_cancel"
        ]
        assert len(cancels) == 1
        assert cancels[0]["wire_support"] == "uncarryable"
        assert cancels[0]["wire_notes"] == ["6.4", "no_source_binding"]

    no_signal = Counter(
        cast(str, record["no_signal"])
        for record in records
        if record["no_signal"] is not None
    )
    assert no_signal == Counter(
        {"commentary": 56, "voice": 2, "unprocessed": 1, "channel_meta": 4}
    )
