"""O15 tests: the breakeven stop-out and the auto-BU default (spec 015).

Grammar units live in test_text_profile (corpus-verbatim lines), the
event shape in test_signals, the wire shape in test_wire_output. This
file pins the LEDGER state (Part B, constructed facts — corpus files
are not fixtures) and the corpus-level invariants of the default path
(Part C: counts, wire tallies, the note closed sets, the pinned
auto-BU population and ada_l_18's closure — the real export, skipif'd
off hosts that do not carry it; the run is the same check the
integrator repeats, never a fixture).
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.output import serialize
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.facts import FactKind, InterpretedFact, Level, Side
from analyst.domain.engine import DealLedger, DealStatus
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
    deal_id: str = "a_l_1",
    ticker: str = "test",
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
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        mode="current",
        levels=levels,
    )


def _ledger(*facts: InterpretedFact) -> DealLedger:
    return DealLedger.build(list(facts))


def _take(
    message_id: int, *, share: float = 0.5, deal_id: str = "a_l_1"
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.EXIT_PARTIAL,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        share=share,
    )


def _stop_stays(
    message_id: int, *, deal_id: str = "a_l_1"
) -> InterpretedFact:
    # The profile's «Без БУ» emission: the negated STOP_SET.
    return _fact(
        message_id,
        FactKind.STOP_SET,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        negated=True,
        levels=(Level(None, True, "stop", note="no BU move"),),
    )


def _stop_set(
    message_id: int, level: Level, *, deal_id: str = "a_l_1"
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.STOP_SET,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        levels=(level,),
    )


# -- B1: the suppression state -------------------------------------------


def test_stop_stays_fact_sets_no_bu_requested() -> None:
    # «без бу» (O3/O15): the negated STOP_SET applies to the deal and
    # the suppression stands — the default is off for it.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _take(2),
        _stop_stays(3),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.no_bu_requested is True
    assert state.stop_at_breakeven_by_default is False


def test_stop_in_bu_statement_clears_no_bu_requested() -> None:
    # «Стоп в БУ» is an explicit stop at breakeven — last writer wins.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _take(2),
        _stop_stays(3),
        _stop_set(4, Level(None, True, "stop", note="fixed at averaged entry")),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.no_bu_requested is False
    # The statement is also explicit БУ (and applied after the take):
    # not the default.
    assert state.stop_at_breakeven_by_default is False


def test_breakeven_move_clears_no_bu_requested() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _take(2),
        _stop_stays(3),
        _fact(4, FactKind.BREAKEVEN_MOVE),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.no_bu_requested is False
    assert state.stop.breakeven is True
    assert state.stop_at_breakeven_by_default is False


def test_plain_stop_statement_keeps_no_bu_requested() -> None:
    # A СТ statement is not a BU statement — the suppression stands.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _take(2),
        _stop_stays(3),
        _stop_set(4, Level(100.0, False, "stop", note="СТ")),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.no_bu_requested is True
    assert state.stop_at_breakeven_by_default is False


# -- B2: the derived default ---------------------------------------------


def test_default_holds_after_first_take() -> None:
    # O15: after the FIRST take the stop sits at breakeven unless the
    # channel said otherwise — nothing else was said here.
    ledger = _ledger(_announce(1, "a_l_1"), _take(2))
    state = ledger.deals["a_l_1"]
    assert state.takes
    assert state.stop_at_breakeven_by_default is True
    summary = ledger.summary()
    assert summary.auto_breakeven_default_deal_ids == ("a_l_1",)


def test_statement_after_first_take_blocks_the_default() -> None:
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _take(2),
        _stop_set(3, Level(100.0, False, "stop", note="СТ")),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop_statement_after_take is True
    assert state.stop_at_breakeven_by_default is False


def test_statement_before_first_take_is_superseded() -> None:
    # O15 "always": a stop set BEFORE the first take does not hold the
    # stop away — the default supersedes it.
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _stop_set(2, Level(100.0, False, "stop", note="СТ")),
        _take(3),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop_statement_after_take is False
    assert state.stop.level is not None
    assert state.stop_at_breakeven_by_default is True


def test_announcement_stop_is_superseded() -> None:
    # The announcement's own stop level never enters StopState — the
    # announcement stop is superseded by the default (O15).
    ledger = _ledger(
        _announce(
            1,
            "a_l_1",
            levels=(Level(None, True, "entry"), Level(64330.0, False, "stop")),
        ),
        _take(2),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop.level is None
    assert state.stop_at_breakeven_by_default is True


def test_no_takes_no_default() -> None:
    ledger = _ledger(_announce(1, "a_l_1"))
    state = ledger.deals["a_l_1"]
    assert state.stop_at_breakeven_by_default is False
    assert ledger.summary().auto_breakeven_default_deal_ids == ()


def test_at_bu_level_blocks_the_default() -> None:
    # An explicit «Стоп в БУ» before the take: already at breakeven by
    # statement — not "by default".
    ledger = _ledger(
        _announce(1, "a_l_1"),
        _stop_set(2, Level(None, True, "stop", note="fixed at averaged entry")),
        _take(3),
    )
    state = ledger.deals["a_l_1"]
    assert state.stop_at_breakeven_by_default is False


# -- the corpus: population, closure, invariants (default path) ----------


@requires_corpus
def test_corpus_population_and_ada_l_18_closure() -> None:
    # The finalize-time pinned population (spec 015, B2/B3): exactly
    # the six deals; ada_l_18 closes by 9274's stop_out.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    summary = ledger.summary()
    assert summary.auto_breakeven_default_deal_ids == (
        "comp_l_2",
        "dusk_l_4",
        "strk_l_2",
        "uni_l_9",
        "vvv_l_1",
        "zec_l_11",
    )
    ada = ledger.deals["ada_l_18"]
    assert ada.status is DealStatus.CLOSED
    assert ada.closed is not None
    assert ada.closed[0] == "stop_out"
    assert ada.closed[1] == 9274
    assert ada.remaining_share == 0.0
    assert ada.takes == ()
    # 016: 9090's exit fact is gone — dusk_l_7 closes by its stop_out
    # (exit_final 73→72, stop_out 3→4); nothing else moves. 021: the
    # 7 withdrawn blueprints leave the closed count (bulk_keep 83→76).
    assert summary.closed_total == 169
    assert summary.closed_exit_final == 72
    assert summary.closed_stop_out == 4
    assert summary.closed_bulk_keep == 76
    assert summary.closed_exit_bulk == 17
    assert len(summary.open_deal_ids) == 13


@requires_corpus
def test_corpus_default_path_counts_tallies_and_notes() -> None:
    # The integrator tallies of the default path (015 C4, re-pinned to
    # the 016 truth, then to the 017 truth, then to the 021 truth):
    # facts 718 (kind reclassification only — entry_change 123→111 +
    # entry_cancel 12, the total unchanged), events 675 (exit 273 /
    # stop_out 4 / entry_resend 111 = 101 exec "limit" + 10 exec None /
    # entry_cancel 12; the 7 withdrawn blueprints' keep-list exits at
    # 9277 drop, O22/O23), wire 203/142/330 (carried 210→203), the
    # note closed sets as shipped + the one O16 local note (the
    # retired reading-point note still nowhere).
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]
    assert len(facts) == 718
    events = [
        event
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]
    kinds = Counter(event["kind"] for event in events)
    assert len(events) == 675
    assert kinds["exit"] == 273
    assert kinds["stop_out"] == 4
    support = Counter(event["wire_support"] for event in events)
    # 019 re-pin: 227 stop-less placements flip uncarryable
    # (broker_requires_stop) — 210/142/330; 021: 7 withdrawn-keep-list
    # exits drop (carried 210→203).
    assert support == Counter(
        {"carried": 203, "degraded": 142, "uncarryable": 330}
    )
    local_notes = {
        note
        for event in events
        for note in cast(list[str], event["local"]["notes"])
    }
    wire_notes_seen = {
        note for event in events for note in cast(list[str], event["wire_notes"])
    }
    # No new note kinds beyond the 019 additions (the closed sets, as
    # shipped; 016 added ledger_redundant_close, 018 added
    # size_source: default — LOCAL notes only; 019 adds the Part A
    # divergence marker + stop_ref_* (local) and the Part B
    # no_stop_in_channel marker — the wire set gains the divergence
    # marker and the broker_requires_stop row gap only).
    assert local_notes == {
        "auto_bu_suppression_requested_not_carryable",
        "cancel_plus_place",
        "correction_no_retroactive_rewrite",
        "divergence_channel_no_bu_broker_auto_bu",
        "full_close_is_cancel_then_exit_100",
        "hedge_short",
        "ledger_redundant_close",
        "level_on_chart",
        "never_announced_deal",
        "no_source_binding",
        "no_stop_in_channel",
        "o14_continuation_to_btc_l_23",
        "o14_post_close_no_reopen",
        "size_kind_report",
        "size_source: default",
        "stop_ref_on_chart",
        "triggered_semantics_degraded_to_limit",
        "unknown_fraction",
    }
    assert wire_notes_seen == {
        "6.1",
        "6.2",
        "6.4",
        "6.5",
        "6.7",
        "auto_bu_suppression_requested_not_carryable",
        "broker_requires_stop",
        "broker_side_execution_report",
        "divergence_channel_no_bu_broker_auto_bu",
        "execution_type_none",
        "full_close_is_cancel_then_exit_100",
        "local_note",
        "never_announced_deal",
        "no_source_binding",
        "signal_price_none",
        "source_relative_size",
        "unknown_fraction",
    }
    # The retired reading-point note appears NOWHERE (O15 resolved it).
    assert "reading_point" not in json.dumps(records, ensure_ascii=False)
