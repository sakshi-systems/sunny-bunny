"""O16 tests: redundant closes (emit + annotate) and the ledger state.

Grammar units live in test_text_profile (corpus-verbatim lines of the
non-action framings and their controls). This file pins the LEDGER
state (B1: ``FactApplication.remaining_share_before``,
``redundant_close_keys`` — constructed facts, corpus files are not
fixtures), the EVENT shape (B2: the ``ledger_redundant_close`` local
note — informational, never suppressing, never on wire_notes, never
on stop_out events) and the corpus-level invariants of the default
path (B3/B4 + the integrator tallies — the real export, skipif'd off
hosts that do not carry it; the run is the same check the integrator
repeats, never a fixture).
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
from analyst.domain.channel.facts import FactKind, InterpretedFact, Side
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import project
from analyst.domain.signals.projection import (
    NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
    NOTE_LEDGER_REDUNDANT_CLOSE,
    NOTE_OVERCLOSE,
)
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)

_CORPUS = Path("/home/hermes4/inbox/corpus/ChatExport_2026-11-02_sample")
requires_corpus = pytest.mark.skipif(
    not _CORPUS.exists(), reason="corpus export not on this host"
)


def _obs(
    message_id: int, *, text: str | None = "текст сообщения"
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=_TIME,
        from_name="Traders team by Mozart" if text is not None else None,
        text=text,
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _fact(
    message_id: int,
    kind: FactKind,
    *,
    deal_id: str | None = "neo_l_3",
    ticker: str | None = "neo",
    side: Side | None = Side.LONG,
    share: float | None = None,
    share_scope: str | None = None,
    negated: bool = False,
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=_TIME,
        continuation=False,
        deal_id=deal_id,
        deal_by_reply_only=False,
        ticker=ticker,
        side=side,
        timeframe=None,
        kind=kind,
        mode=None,
        levels=(),
        share=share,
        share_verbatim=None,
        share_scope=share_scope,
        size_sp=None,
        negated=negated,
        uncertainty=(),
        evidence=(),
    )


def _announce(
    message_id: int, deal_id: str, *, ticker: str | None = None
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker or deal_id.partition("_")[0],
    )


def _exit_final(
    message_id: int, *, deal_id: str = "neo_l_3"
) -> InterpretedFact:
    return _fact(
        message_id, FactKind.EXIT_FINAL, deal_id=deal_id
    )


def _events(facts: list[InterpretedFact]) -> list[dict[str, Any]]:
    ledger = DealLedger.build(facts)
    results = project([_obs(fact.message_id) for fact in facts], facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]
    return [
        event
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]


# -- B1: the state at emission -------------------------------------------


def test_exit_application_carries_remaining_before() -> None:
    # 8962's shape: two 0.5 takes consumed the whole share BEFORE the
    # message — the exit application reads 0.0 at emission.
    facts = [
        _announce(8850, "neo_l_3"),
        _fact(8915, FactKind.EXIT_PARTIAL, share=0.5),
        _fact(8930, FactKind.EXIT_PARTIAL, share=0.5),
        _exit_final(8962),
    ]
    ledger = DealLedger.build(facts)
    applications = {
        (app.message_id, app.kind.value): app for app in ledger.applications
    }
    announce = applications[(8850, "deal_announced")]
    take_one = applications[(8915, "exit_partial")]
    take_two = applications[(8930, "exit_partial")]
    closing = applications[(8962, "exit_final")]
    assert announce.remaining_share_before is None  # no deal before
    assert take_one.remaining_share_before == 1.0
    assert take_two.remaining_share_before == 0.5
    assert closing.remaining_share_before == 0.0
    assert ledger.redundant_close_keys == {(8962, "neo_l_3")}
    neo = ledger.deals["neo_l_3"]
    assert neo.closed is not None
    assert neo.closed[0] == "exit_final"
    assert neo.closed[1] == 8962
    assert neo.remaining_share == 0.0


def test_reopened_close_reads_the_stale_math_at_emission() -> None:
    # A post-close exit reopens the deal (remaining unknown) and closes
    # again — the application records the math AS IT STOOD at emission
    # (the stale 0.0), mirroring 9090's census shape had Part A kept
    # its exit fact: emit + annotate, never suppress.
    facts = [
        _announce(1, "dusk_l_7", ticker="dusk"),
        _fact(2, FactKind.STOP_OUT, deal_id="dusk_l_7", ticker="dusk"),
        _exit_final(3, deal_id="dusk_l_7"),
    ]
    ledger = DealLedger.build(facts)
    closing = [
        app for app in ledger.applications if app.message_id == 3
    ][0]
    assert closing.remaining_share_before == 0.0
    state = ledger.deals["dusk_l_7"]
    assert state.reopened
    assert state.closed is not None
    assert state.closed[0] == "exit_final"


# -- B2: the note --------------------------------------------------------


def test_redundant_exit_carries_the_local_note_only() -> None:
    # 8962: today's event fields plus ledger_redundant_close — the
    # event stands, wire_support/wire_notes untouched (the takes keep
    # their own events; the closing one is the note carrier).
    facts = [
        _announce(8850, "neo_l_3"),
        _fact(8915, FactKind.EXIT_PARTIAL, share=0.5),
        _fact(8930, FactKind.EXIT_PARTIAL, share=0.5),
        _exit_final(8962),
    ]
    events = _events(facts)
    exit_events = [event for event in events if event["kind"] == "exit"]
    assert len(exit_events) == 3
    event = exit_events[-1]
    assert event["wire_support"] == "carried"
    assert event["wire_notes"] == [NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100]
    assert event["percent"] == "1.0"
    assert event["local"]["notes"] == [
        NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
        NOTE_LEDGER_REDUNDANT_CLOSE,
    ]


def test_exit_with_remaining_left_carries_no_note() -> None:
    facts = [
        _announce(1, "neo_l_3"),
        _fact(2, FactKind.EXIT_PARTIAL, share=0.5),
        _exit_final(3),
    ]
    events = _events(facts)
    event = [item for item in events if item["kind"] == "exit"][0]
    assert NOTE_LEDGER_REDUNDANT_CLOSE not in event["local"]["notes"]


def test_stop_out_event_takes_no_note() -> None:
    # A stop_out on a fully-consumed deal is still a broker-side
    # execution report: the closure key is recorded (the ledger's own
    # annotation), the event never carries the note.
    facts = [
        _announce(1, "dusk_l_7", ticker="dusk"),
        _fact(2, FactKind.EXIT_PARTIAL, share=1.0, deal_id="dusk_l_7",
              ticker="dusk"),
        _fact(3, FactKind.STOP_OUT, deal_id="dusk_l_7", ticker="dusk"),
    ]
    ledger = DealLedger.build(facts)
    assert (3, "dusk_l_7") in ledger.redundant_close_keys
    events = _events(facts)
    stop_out = [item for item in events if item["kind"] == "stop_out"][0]
    assert NOTE_LEDGER_REDUNDANT_CLOSE not in stop_out["local"]["notes"]
    assert stop_out["wire_notes"] == ["broker_side_execution_report"]


def test_partial_exit_at_zero_also_notes() -> None:
    # B2's letter covers EVERY emitted exit event: a partial take that
    # arrives when the math already says 0.0 carries the note too (the
    # overclose guard beside it).
    facts = [
        _announce(1, "neo_l_3"),
        _fact(2, FactKind.EXIT_PARTIAL, share=1.0),
        _fact(3, FactKind.EXIT_PARTIAL, share=0.5),
    ]
    events = _events(facts)
    event = [item for item in events if item["kind"] == "exit"][-1]
    notes = event["local"]["notes"]
    assert NOTE_OVERCLOSE in notes
    assert NOTE_LEDGER_REDUNDANT_CLOSE in notes


def test_bulk_redundant_close_carries_the_note() -> None:
    # The bulk path: a keep-list closes every open deal; a deal whose
    # takes already consumed the whole share closes with the note, its
    # neighbour without one (0 of 100 in the corpus — the path is
    # pinned here so it cannot silently die).
    facts = [
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b"),
        _fact(3, FactKind.EXIT_PARTIAL, deal_id="b_l_1", ticker="b",
              share=1.0),
        _fact(4, FactKind.EXIT_BULK, deal_id=None, ticker=None,
              side=None, negated=True),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.redundant_close_keys == {(4, "b_l_1")}
    events = _events(facts)
    bulk_exits = [
        event for event in events if event["kind"] == "exit"
    ]
    noted = {
        event["strategy_source_id"]: event["local"]["notes"]
        for event in bulk_exits
    }
    assert NOTE_LEDGER_REDUNDANT_CLOSE in noted["b_l_1"]
    assert NOTE_LEDGER_REDUNDANT_CLOSE not in noted["a_l_1"]


# -- B4 + corpus invariants (the real export, skipif'd) ------------------


@requires_corpus
def test_corpus_dusk_l_7_and_neo_l_3_states() -> None:
    # 9090's exit fact is gone: dusk_l_7 closes via its single
    # stop_out (O15/O16), never reopened. neo_l_3 is unchanged — the
    # note does not alter ledger state.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    dusk = ledger.deals["dusk_l_7"]
    assert dusk.closed is not None
    assert dusk.closed[0] == "stop_out"
    assert dusk.closed[1] == 9090
    assert dusk.reopened is False
    assert dusk.remaining_share == 0.0
    neo = ledger.deals["neo_l_3"]
    assert neo.closed is not None
    assert neo.closed[0] == "exit_final"
    assert neo.closed[1] == 8962
    assert neo.reopened is False
    assert neo.remaining_share == 0.0
    assert len(neo.takes) == 2
    # B3: exactly one redundant-close carrier, 8962.
    assert ledger.redundant_close_keys == {(8962, "neo_l_3")}
    closing = [
        app
        for app in ledger.applications
        if app.message_id == 8962 and app.kind is FactKind.EXIT_FINAL
    ][0]
    assert closing.remaining_share_before == 0.0


@requires_corpus
def test_corpus_integrators_table() -> None:
    # The spec's integrator expectations, computed from the shipped
    # code on the real export (facts 718 — see the report's honest
    # flag: the spec's own kind deltas give 718, not 713).
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]
    kinds = Counter(fact.kind.value for fact in facts)
    assert len(facts) == 718
    assert kinds["exit_final"] == 72
    assert kinds["commentary"] == 56
    events = [
        event
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]
    event_kinds = Counter(event["kind"] for event in events)
    # 021: 7 withdrawn blueprints' keep-list exits at 9277 drop —
    # exit 280→273, carried 210→203.
    assert len(events) == 675
    assert event_kinds["exit"] == 273
    assert event_kinds["stop_out"] == 4
    no_signal = Counter(
        cast(str, record["no_signal"])
        for record in records
        if record["no_signal"] is not None
    )
    assert no_signal == Counter(
        {"commentary": 56, "voice": 2, "unprocessed": 1, "channel_meta": 4}
    )
    support = Counter(event["wire_support"] for event in events)
    # Re-pinned to the 017 truth, then to the 019 truth: 227 stop-less
    # placements flip to uncarryable (broker_requires_stop) — the 016
    # exit framing is untouched (diff families disjoint, measured).
    # 021: 7 withdrawn-keep-list exits drop (carried 210→203).
    assert support == Counter(
        {"carried": 203, "degraded": 142, "uncarryable": 330}
    )
    exit_events = [event for event in events if event["kind"] == "exit"]
    full = sum(1 for event in exit_events if event["percent"] == "1.0")
    none_count = sum(1 for event in exit_events if event["percent"] is None)
    # 021: the 7 dropped keep-list exits were all percent "1.0".
    assert full == 166
    assert none_count == 12
    assert len(exit_events) == 273
    # Exactly one note carrier: 8962, note-only.
    carriers = [
        (record["message_id"], event)
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
        if NOTE_LEDGER_REDUNDANT_CLOSE
        in cast(list[str], event["local"]["notes"])
    ]
    assert len(carriers) == 1
    message_id, event = carriers[0]
    assert message_id == 8962
    assert event["kind"] == "exit"
    assert event["percent"] == "1.0"
    assert event["wire_support"] == "carried"
    assert event["wire_notes"] == [NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100]
    # The note never rides wire_notes anywhere.
    assert all(
        NOTE_LEDGER_REDUNDANT_CLOSE
        not in cast(list[str], event["wire_notes"])
        for event in events
    )
    # The five unbound non-action sites: no signal, commentary.
    by_id = {record["message_id"]: record for record in records}
    for message_id in (8710, 8855, 8955, 9167, 9301):
        assert by_id[message_id]["no_signal"] == "commentary"
        assert by_id[message_id]["events"] == []
    # 9090: ONLY its stop_out, with its БУ stop_kind (015's baseline).
    dusk_events = cast(list[dict[str, Any]], by_id[9090]["events"])
    assert [event["kind"] for event in dusk_events] == ["stop_out"]
    assert dusk_events[0]["local"]["stop_kind"] == "БУ"
    # The ledger summary. 021: closed 176→169 / bulk_keep 83→76 (the
    # 7 withdrawn blueprints leave the keep-list's close set), open
    # 14→13 (trx_l_9 withdrawn), untargeted 5→3 (the two unbound
    # bulk cancels become WITHDRAW applications).
    summary = ledger.summary()
    assert summary.closed_total == 169
    assert summary.closed_exit_final == 72
    assert summary.closed_stop_out == 4
    assert summary.closed_bulk_keep == 76
    assert summary.closed_exit_bulk == 17
    assert len(summary.open_deal_ids) == 13
    assert summary.untargeted_count == 3
    # The reopened population (the integrator table's "re_announced"
    # line names it): 3 remain, dusk_l_7 dropped out; 021 adds the two
    # withdrawn-then-reopened deals (eth_l_20, ordi_l_5 — O22/O23's
    # post-withdrawal facts take the post-close family).
    reopened = sorted(
        state.deal_id for state in ledger.deals.values() if state.reopened
    )
    assert reopened == ["axs_l_2", "chz_l_4", "dusk_l_4", "eth_l_20", "ordi_l_5"]
    assert "reading_point" not in json.dumps(records, ensure_ascii=False)
