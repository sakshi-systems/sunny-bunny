"""O17 tests: LIMIT by definition for отложка resends, ENTRY_CANCEL (017).

Grammar units live in test_text_profile (corpus-verbatim lines), the
event shape in test_signals, the wire shape in test_wire_output. This
file pins the LEDGER state (Part C, constructed facts — corpus files
are not fixtures) and the corpus-level invariants of the default path
(the integrator expectation: facts 718 with the 12/111 kind split,
events 682 with the exec limit/None split, wire 291/288/103, the 10
bound deals' entry_levels cleared, trx_l_9 terminal ANNOUNCED, the
ledger summary unchanged — the real export, skipif'd off hosts that
do not carry it; the run is the same check the integrator repeats,
never a fixture).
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
        negated=False,
        uncertainty=(),
        evidence=(),
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    ticker: str | None = None,
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker if ticker is not None else deal_id.partition("_")[0],
        mode="pending",
        levels=levels,
    )


def _ledger(*facts: InterpretedFact) -> DealLedger:
    return DealLedger.build(list(facts))


# -- Part C: the ledger branch (constructed facts) -----------------------


def test_cancel_clears_entry_levels_and_never_activates() -> None:
    # The trx_l_9 shape: announced (pending) → the pending cancelled →
    # nothing after. 021 (O22): the blueprint is gone, the deal never
    # activated — WITHDRAWN (terminal), entry_levels go (), no closure
    # (closed stays None), no other state touched.
    ledger = _ledger(
        _announce(1, "trx_l_9"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="trx_l_9", ticker="trx"),
    )
    state = ledger.deals["trx_l_9"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.entry_levels == ()
    assert state.closed is None
    assert state.withdrawn == (2, _TIME)
    assert state.remaining_share == 1.0
    assert state.takes == ()
    app = ledger.applications[-1]
    assert app.kind is FactKind.ENTRY_CANCEL
    assert app.action is DealAction.WITHDRAW
    assert app.note == "cancelled 1 pending level(s); withdrawn (never activated)"


def test_cancel_on_an_active_deal_keeps_status_and_levels_go() -> None:
    # An ACTIVE deal keeps its status; only the pending levels go —
    # the cancel never re-derives the entry (no _activate).
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
        _fact(3, FactKind.ENTRY_CANCEL),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.entry_levels == ()
    assert state.remaining_share == 0.5


def test_cancel_then_re_place_replaces_and_activates() -> None:
    # The dusk_l_4 timeline: cancel@8716 clears (021: WITHDRAWN);
    # «вернул отложку»@8732 re-places — a fact on a withdrawn tag
    # takes the post-close family (no successor here → reopen), then
    # the ordinary ENTRY_CHANGE path applies and re-places the levels.
    ledger = _ledger(
        _announce(1, "dusk_l_4", ticker="dusk"),
        _fact(2, FactKind.ENTRY_CANCEL, deal_id="dusk_l_4", ticker="dusk"),
        _fact(
            3,
            FactKind.ENTRY_CHANGE,
            deal_id="dusk_l_4",
            ticker="dusk",
            mode="pending",
            levels=(Level(None, True, "entry"),),
        ),
    )
    state = ledger.deals["dusk_l_4"]
    assert state.status is DealStatus.ACTIVE
    assert state.reopened is True
    assert state.withdrawn == (2, _TIME)
    assert state.entry_levels == (Level(None, True, "entry"),)
    cancel_app = ledger.applications[1]
    assert cancel_app.action is DealAction.WITHDRAW
    assert cancel_app.note == (
        "cancelled 1 pending level(s); withdrawn (never activated)"
    )
    replace_app = ledger.applications[2]
    assert replace_app.kind is FactKind.ENTRY_CHANGE
    assert replace_app.action is DealAction.REOPEN
    assert "reopened (remaining unknown)" in (replace_app.note or "")


def test_cancel_is_not_a_level_kind_for_the_closing_pair_noop() -> None:
    # ENTRY_CANCEL is not in _LEVEL_KINDS: a cancel after the same
    # message's close takes the ordinary post-close route (no
    # closing-pair no-op) — corpus-free future behavior, pinned.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _fact(2, FactKind.EXIT_FINAL, deal_id="a_l_1"),
        _fact(3, FactKind.ENTRY_CANCEL),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.reopened is True
    assert state.entry_levels == ()


def test_unbound_cancel_records_no_ledger_state() -> None:
    # 9001/9046 (021, O23): no deal tag — the bulk set semantics. An
    # empty ledger withdraws nothing, but the application is still a
    # WITHDRAW naming the count — never untargeted, no deal is created.
    ledger = _ledger(_fact(1, FactKind.ENTRY_CANCEL, deal_id=None, ticker=None))
    assert ledger.deals == {}
    app = ledger.applications[0]
    assert app.action is DealAction.WITHDRAW
    assert app.deal_id is None
    assert app.note == "bulk cancel: withdrew 0 blueprint deal(s)"


# -- the corpus invariants (the integrator expectation) ------------------


@requires_corpus
def test_corpus_kind_reclassification_and_event_tallies() -> None:
    # Facts 718 — kind reclassification only: entry_change 123→111 +
    # entry_cancel 12, the total unchanged. Events 675 (021: the 7
    # withdrawn blueprints' keep-list exits at 9277 drop): entry_resend
    # 111 = 101 exec "limit" + 10 exec None; entry_cancel 12; exit 273.
    # Wire 203/142/330 (101 LIMIT→degraded 6.2; 12 CANCEL→uncarryable
    # 6.4; family C carried 6.4 + execution_type_none; carried
    # 210→203 by the 7 dropped exit events).
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]

    fact_kinds = Counter(fact.kind.value for fact in facts)
    assert len(facts) == 718
    assert fact_kinds["entry_change"] == 111
    assert fact_kinds["entry_cancel"] == 12

    events = [
        event
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]
    event_kinds = Counter(event["kind"] for event in events)
    assert len(events) == 675
    assert event_kinds["entry_resend"] == 111
    assert event_kinds["entry_cancel"] == 12
    assert event_kinds["exit"] == 273

    resends = [event for event in events if event["kind"] == "entry_resend"]
    exec_split = Counter(event["execution_type"] for event in resends)
    assert exec_split == Counter({"limit": 101, None: 10})

    support = Counter(event["wire_support"] for event in events)
    # O19 re-pin: 227 stop-less placements flip to uncarryable
    # (broker_requires_stop) — 210/142/330; 021: 7 withdrawn-keep-list
    # exits drop — 203/142/330.
    assert support == Counter(
        {"carried": 203, "degraded": 142, "uncarryable": 330}
    )

    # The note shapes: LIMIT events [6.2] (8973 adds no_source_binding),
    # CANCEL events [6.4] (9001/9046 add no_source_binding), NULL events
    # [6.4, execution_type_none] — and NO cancel_plus_place on a cancel.
    # O19: a stop-less LIMIT resend hits the STOP_LESS row instead —
    # [6.4, broker_requires_stop] (its deal's placement is rejected);
    # a stop-less NULL resend keeps its execution_type_none blocker
    # beside the new gap; the non-stop-less shapes stand as before.
    limit_notes = {
        tuple(event["wire_notes"])
        for event in resends
        if event["execution_type"] == "limit"
    }
    assert limit_notes == {
        ("6.2",),
        ("6.2", "no_source_binding"),
        ("6.4", "broker_requires_stop"),
    }
    cancels = [event for event in events if event["kind"] == "entry_cancel"]
    cancel_notes = {tuple(event["wire_notes"]) for event in cancels}
    assert cancel_notes == {("6.4",), ("6.4", "no_source_binding")}
    null_notes = {
        tuple(event["wire_notes"])
        for event in resends
        if event["execution_type"] is None
    }
    assert null_notes == {
        ("6.4", "execution_type_none"),
        ("6.4", "broker_requires_stop", "execution_type_none"),
    }
    assert all(
        "cancel_plus_place" not in cast(list[str], event["local"]["notes"])
        for event in cancels
    )
    assert all(
        "cancel_plus_place" in cast(list[str], event["local"]["notes"])
        for event in resends
    )


@requires_corpus
def test_corpus_bound_cancels_clear_levels_and_trx_l_9_withdrawn() -> None:
    # The 10 bound deals' entry_levels go to () — except dusk_l_4,
    # whose «вернул отложку»@8732 re-places its pending after the
    # cancel@8716 (the timeline keeps working through the reopen).
    # 021 (O22): trx_l_9's terminal status is WITHDRAWN with the
    # withdrawal record; zec_l_16 likewise. The summary to the 021
    # truth: closed 169 / bulk_keep 76 (the 7 withdrawn blueprints
    # leave the keep-list's close set), open 13, untargeted 3.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    summary = ledger.summary()

    bound = [
        "wlfi_l_1", "scrt_l_2", "axs_l_2", "dusk_l_5", "zro_l_1",
        "zec_l_10", "trx_l_9", "blur_l_3", "zec_l_16",
    ]
    for deal_id in bound:
        assert ledger.deals[deal_id].entry_levels == (), deal_id
    assert ledger.deals["dusk_l_4"].entry_levels == (
        Level(None, True, "entry"),
    )
    trx = ledger.deals["trx_l_9"]
    assert trx.status is DealStatus.WITHDRAWN
    assert trx.entry_levels == ()
    assert trx.closed is None
    assert trx.withdrawn is not None
    assert trx.withdrawn[0] == 8803
    zec16 = ledger.deals["zec_l_16"]
    assert zec16.status is DealStatus.WITHDRAWN
    assert zec16.withdrawn is not None
    assert zec16.withdrawn[0] == 9200

    assert summary.deals_total == 190
    assert summary.closed_total == 169
    assert summary.closed_exit_final == 72
    assert summary.closed_stop_out == 4
    assert summary.closed_bulk_keep == 76
    assert summary.closed_exit_bulk == 17
    assert summary.untargeted_count == 3
    assert len(summary.open_deal_ids) == 13
