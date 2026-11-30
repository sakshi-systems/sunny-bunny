"""O19 tests: divergence markers — suppressed-BU stop_ref + broker
law; stop-less placements named (019).

Grammar units live in test_text_profile (corpus-verbatim lines), the
event shape in test_signals, the wire shape in test_wire_output. This
file pins the O19 surfaces on constructed facts (corpus files are not
fixtures) and the corpus-level invariants of the default path (the
integrator expectation: 43 suppression carriers — the divergence
marker and stop_ref_on_chart on every one; 227 stop-less placements
named no_stop_in_channel → uncarryable broker_requires_stop; wire
210/142/330; the guards — 9202 byte-identical, the later-stop deals'
placements unmarked, cancels and unbound facts unmarked — the real
export, skipif'd off hosts that do not carry it; the run is the same
check the integrator repeats, never a fixture).
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.output import classify, serialize
from analyst.adapters.output.matrix import (
    GAP_BROKER_REQUIRES_STOP,
    WIRE_DOMAIN_NOTES,
    MatrixCondition,
)
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.facts import FactKind, InterpretedFact, Level, Side
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import EventKind, MessageResult, project
from analyst.domain.signals.projection import (
    NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE,
    NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU,
    NOTE_NO_STOP_IN_CHANNEL,
)
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)

_CORPUS = Path("/home/hermes4/inbox/corpus/ChatExport_2026-11-02_sample")
requires_corpus = pytest.mark.skipif(
    not _CORPUS.exists(), reason="corpus export not on this host"
)

# The measured carrier ids (spec 019, Part A; all exit kind).
_CARRIER_IDS = (
    8925, 8991, 8997, 8998, 9005, 9032, 9035, 9047, 9048, 9050, 9053,
    9055, 9060, 9075, 9084, 9087, 9113, 9142, 9148, 9161, 9162, 9191,
    9201, 9207, 9208, 9209, 9213, 9217, 9218, 9220, 9227, 9228, 9229,
    9230, 9231, 9234, 9236, 9237, 9239, 9255, 9258, 9267, 9299,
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
    size_sp: int | None = None,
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
        size_sp=size_sp,
        negated=negated,
        uncertainty=(),
        evidence=(),
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    mode: str | None = "current",
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        mode=mode,
        levels=levels,
    )


def _obs(message_id: int) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=_TIME,
        from_name="Traders team by Mozart",
        text="текст",
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _project(facts: list[InterpretedFact]) -> tuple[MessageResult, ...]:
    message_ids = sorted({fact.message_id for fact in facts})
    observations = [_obs(mid) for mid in message_ids]
    return project(observations, facts, DealLedger.build(facts))


def _result_at(
    results: tuple[MessageResult, ...], message_id: int
) -> MessageResult:
    return next(result for result in results if result.message_id == message_id)


def _stop_stays(
    message_id: int,
    *,
    deal_id: str = "a_l_1",
    level: Level | None = Level(None, True, "stop", note="no BU move"),
) -> InterpretedFact:
    # The profile's «Без БУ» emission: the negated STOP_SET.
    return _fact(
        message_id,
        FactKind.STOP_SET,
        deal_id=deal_id,
        ticker=deal_id.partition("_")[0],
        negated=True,
        levels=() if level is None else (level,),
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


def _take(message_id: int, *, share: float = 0.5) -> InterpretedFact:
    return _fact(message_id, FactKind.EXIT_PARTIAL, share=share)


# -- Part A: the suppression carriers gain the markers -------------------


def test_suppression_carries_divergence_and_stop_ref() -> None:
    # «Без БУ» (O3): the exit carries the suppression note, the
    # divergence marker (channel: no BU; broker law: auto-BU WILL be
    # applied) and the stop reference it concerns — the deal-matched
    # stop-stays fact's on-chart level, unread.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(2),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert event.notes == (
        "auto_bu_suppression_requested_not_carryable",
        "divergence_channel_no_bu_broker_auto_bu",
        "stop_ref_on_chart",
    )
    row = classify(event)
    assert row.support.value == "degraded"  # markers never classify
    record = cast(dict[str, Any], serialize(_result_at(results, 2)))
    assert cast(list[str], record["events"][0]["wire_notes"]) == [
        "6.1",
        "auto_bu_suppression_requested_not_carryable",
        "divergence_channel_no_bu_broker_auto_bu",
    ]


def test_stop_ref_renders_the_price() -> None:
    # A chart-read stop level (9227's 715.1 shape): the price rides
    # the note as its shortest exact repr — the O14 embedded-value
    # pattern.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(2, level=Level(715.1, True, "stop", note="no BU move")),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert "stop_ref_715.1" in event.notes
    assert NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU in event.notes


def test_stop_ref_single_unmatched_fact() -> None:
    # The message's only negated STOP_SET belongs to ANOTHER deal —
    # the message scoping (007 Part B) still fires the suppression
    # note, and the single fact is the reference.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _announce(1, "b_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(2, deal_id="b_l_1"),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert "stop_ref_on_chart" in event.notes


def test_stop_ref_falls_back_to_the_ledger_stop() -> None:
    # Two negated STOP_SET facts, neither matching the exit's deal —
    # resolution (a) fails, the ledger stop of the applied deal is
    # the reference (a priced statement from an earlier message).
    results = _project(
        [
            _announce(1, "a_l_1"),
            _announce(1, "b_l_1"),
            _announce(1, "c_l_1"),
            _stop_set(2, Level(100.0, False, "stop", "СТ")),
            _fact(3, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(3, deal_id="b_l_1"),
            _stop_stays(3, deal_id="c_l_1"),
        ],
    )
    (event,) = _result_at(results, 3).events
    assert "stop_ref_100.0" in event.notes


def test_stop_ref_fallback_renders_on_chart_ledger_stop() -> None:
    # The same fallback against an on-chart (unread) ledger stop.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _announce(1, "b_l_1"),
            _announce(1, "c_l_1"),
            _stop_set(2, Level(None, True, "stop", "СТ")),
            _fact(3, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(3, deal_id="b_l_1"),
            _stop_stays(3, deal_id="c_l_1"),
        ],
    )
    (event,) = _result_at(results, 3).events
    assert "stop_ref_on_chart" in event.notes


def test_stop_ref_matched_fact_without_level_falls_back() -> None:
    # The deal-matched stop-stays fact carries no stop level — the
    # chain does not stop at the empty fact, the ledger stop is the
    # reference.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _stop_set(2, Level(100.0, False, "stop", "СТ")),
            _fact(3, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(3, level=None),
        ],
    )
    (event,) = _result_at(results, 3).events
    assert "stop_ref_100.0" in event.notes


def test_stop_ref_unknown_when_neither_source_holds() -> None:
    # No matching fact level, no ledger stop — the note says unknown,
    # the engine never invents a level.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _announce(1, "b_l_1"),
            _announce(1, "c_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
            _stop_stays(2, deal_id="b_l_1"),
            _stop_stays(2, deal_id="c_l_1"),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert "stop_ref_unknown" in event.notes


def test_markers_absent_without_the_suppression_note() -> None:
    # A plain exit carries neither marker; entries never carry them.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
        ],
    )
    (event,) = results[0].events
    assert NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE not in event.notes
    assert NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU not in event.notes
    assert not any(note.startswith("stop_ref") for note in event.notes)


def test_wire_domain_note_membership() -> None:
    # The divergence marker rides wire_notes (a broker-behavior
    # prediction, countable); stop_ref_* and no_stop_in_channel stay
    # local — the wire's stop slots belong to entries, and the
    # stop-less naming is classified, not carried.
    assert NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU in WIRE_DOMAIN_NOTES
    assert NOTE_NO_STOP_IN_CHANNEL not in WIRE_DOMAIN_NOTES


# -- Part B: stop-less placements named -----------------------------------


def test_entry_of_a_never_stop_deal_is_marked() -> None:
    results = _project([_announce(1, "a_l_1")])
    (event,) = results[0].events
    assert event.kind is EventKind.ENTRY
    assert event.notes == ("level_on_chart", NOTE_NO_STOP_IN_CHANNEL)
    row = classify(event)
    assert row.support.value == "uncarryable"
    assert row.gaps == (GAP_BROKER_REQUIRES_STOP,)


def test_deferred_entry_stop_less_gap_tuple() -> None:
    results = _project([_announce(1, "a_l_1", mode="pending")])
    (event,) = results[0].events
    row = classify(event)
    assert row.support.value == "uncarryable"
    assert row.gaps == ("6.2", GAP_BROKER_REQUIRES_STOP)


def test_resend_stop_less_gap_tuple() -> None:
    results = _project(
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.ENTRY_CHANGE,
                mode="pending",
                levels=(Level(97.5, False, "entry"),),
            ),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert event.kind is EventKind.ENTRY_RESEND
    assert event.execution_type == "limit"
    row = classify(event)
    # The §6.2 limit-degradation falls away for the class: the row's
    # own gaps are §6.4 + the broker's stop law.
    assert row.support.value == "uncarryable"
    assert row.gaps == ("6.4", GAP_BROKER_REQUIRES_STOP)
    record = cast(dict[str, Any], serialize(_result_at(results, 2)))
    assert cast(list[str], record["events"][0]["wire_notes"]) == [
        "6.4",
        "broker_requires_stop",
    ]


def test_stop_less_entry_keeps_the_none_blocker() -> None:
    # A mode-less announcement of a stop-less deal: the placement is
    # rejected AND the absent execution_type is still named — the
    # None-blocker mechanism is untouched.
    results = _project([_announce(1, "a_l_1", mode=None)])
    (event,) = results[0].events
    assert "mode_unclear" in event.notes
    record = cast(dict[str, Any], serialize(results[0]))
    assert cast(list[str], record["events"][0]["wire_notes"]) == [
        "broker_requires_stop",
        "execution_type_none",
    ]


def test_later_stop_deal_placements_unmarked() -> None:
    # The 47-family: the stop arrives as a LATER statement — the deal
    # is with-stop in the final ledger, its placement stays unmarked.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _stop_set(2, Level(100.0, False, "stop", "СТ")),
        ],
    )
    (event,) = results[0].events
    assert NOTE_NO_STOP_IN_CHANNEL not in event.notes
    assert classify(event).support.value == "carried"


def test_chart_stop_deal_placements_unmarked() -> None:
    # A stop level that exists but is on-chart (price None): the level
    # EXISTS — not a never-stop deal.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _stop_set(2, Level(None, True, "stop", "СТ")),
        ],
    )
    (event,) = results[0].events
    assert NOTE_NO_STOP_IN_CHANNEL not in event.notes


def test_unbound_resend_unmarked() -> None:
    # 9001/9046's shape: no deal tag — no_source_binding already
    # covers it, no stop-less naming.
    results = _project(
        [_fact(1, FactKind.ENTRY_CHANGE, deal_id=None, ticker=None)],
    )
    (event,) = results[0].events
    assert event.notes == ("cancel_plus_place", "no_source_binding")


def test_entry_cancel_never_marked() -> None:
    # A cancel places nothing — unmarked even on a stop-less deal.
    results = _project(
        [
            _announce(1, "a_l_1", mode="pending"),
            _fact(2, FactKind.ENTRY_CANCEL),
        ],
    )
    (event,) = _result_at(results, 2).events
    assert event.kind is EventKind.ENTRY_CANCEL
    assert NOTE_NO_STOP_IN_CHANNEL not in event.notes


def test_non_placement_events_of_stop_less_deals_unmarked() -> None:
    # The ruling names the FAILED PLACEMENT; outcome observations of
    # the same stop-less deal stay as they are.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _take(2),
            _fact(3, FactKind.TP_CHANGE, levels=(Level(90.0, False, "take"),)),
            _fact(4, FactKind.SIZE_OVERRIDE, size_sp=2),
            _stop_stays(5, level=Level(100.0, False, "stop", note="СТ")),
        ],
    )
    for result in results:
        for event in result.events:
            if event.kind is EventKind.ENTRY:
                assert NOTE_NO_STOP_IN_CHANNEL in event.notes
            else:
                assert NOTE_NO_STOP_IN_CHANNEL not in event.notes, event.kind


# -- the matrix rows: exact tuples, first match ---------------------------


def test_matrix_stop_less_rows_exact() -> None:
    from analyst.adapters.output import MATRIX

    rows = [row for row in MATRIX if row.condition is MatrixCondition.STOP_LESS]
    assert [(row.kind, row.gaps) for row in rows] == [
        (EventKind.ENTRY, ("broker_requires_stop",)),
        (EventKind.DEFERRED_ENTRY, ("6.2", "broker_requires_stop")),
        (EventKind.ENTRY_RESEND, ("6.4", "broker_requires_stop")),
    ]
    # First match wins: each STOP_LESS row precedes its kind's rows.
    for row in rows:
        kind_rows = [item for item in MATRIX if item.kind is row.kind]
        assert kind_rows[0] is row


def test_non_stop_less_events_classify_as_today() -> None:
    # With-stop deals: the O17/O18 classification stands unchanged.
    results = _project(
        [
            _announce(1, "a_l_1"),
            _stop_set(2, Level(100.0, False, "stop", "СТ")),
            _announce(3, "b_l_1", mode="pending"),
            _stop_set(4, Level(50.0, False, "stop", "СТ"), deal_id="b_l_1"),
            _fact(
                5,
                FactKind.ENTRY_CHANGE,
                deal_id="b_l_1",
                ticker="b",
                mode="pending",
                levels=(Level(97.5, False, "entry"),),
            ),
        ],
    )
    events = [event for result in results for event in result.events]
    by_kind = {event.kind: event for event in events}
    assert classify(by_kind[EventKind.ENTRY]).support.value == "carried"
    assert classify(by_kind[EventKind.DEFERRED_ENTRY]).gaps == ("6.2",)
    assert classify(by_kind[EventKind.ENTRY_RESEND]).support.value == "degraded"
    assert classify(by_kind[EventKind.ENTRY_RESEND]).gaps == ("6.2",)


# -- the corpus invariants (the integrator expectation) -------------------


@requires_corpus
def test_corpus_suppressed_bu_carriers() -> None:
    # 43 exit events on 43 distinct messages, every one carrying the
    # divergence marker and stop_ref_on_chart (the default path never
    # reads the chart); all stay wire-DEGRADED — markers never
    # classify.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = [cast(dict[str, Any], serialize(result)) for result in results]
    events = [
        (record["message_id"], event)
        for record in records
        for event in cast(list[dict[str, Any]], record["events"])
    ]
    carriers = [
        (mid, event)
        for mid, event in events
        if NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE
        in cast(list[str], event["local"]["notes"])
    ]
    assert sorted(mid for mid, _ in carriers) == list(_CARRIER_IDS)
    for mid, event in carriers:
        notes = cast(list[str], event["local"]["notes"])
        wire = cast(list[str], event["wire_notes"])
        assert NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU in notes, mid
        assert "stop_ref_on_chart" in notes, mid
        assert NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU in wire, mid
        assert not any(note.startswith("stop_ref") for note in wire), mid
        assert event["kind"] == "exit", mid
        assert event["wire_support"] == "degraded", mid


@requires_corpus
def test_corpus_stop_less_placements() -> None:
    # 141 never-stop deals (ledger stop.level is None); 227 placement
    # events (74 entry / 66 deferred / 87 resend) named and rejected;
    # the 10 cancels and the 1 unbound placement stay unmarked.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    events = [
        event for result in results for event in result.events
    ]
    never_stop = {
        deal_id
        for deal_id, state in ledger.deals.items()
        if state.stop.level is None
    }
    assert len(never_stop) == 141
    placements = [
        event
        for event in events
        if NOTE_NO_STOP_IN_CHANNEL in event.notes
    ]
    kinds = Counter(event.kind.value for event in placements)
    assert len(placements) == 227
    assert kinds == Counter({"entry": 74, "deferred_entry": 66, "entry_resend": 87})
    for event in placements:
        assert event.strategy_source_id in never_stop
        row = classify(event)
        assert row.support.value == "uncarryable"
        assert GAP_BROKER_REQUIRES_STOP in row.gaps
    cancels = [
        event
        for event in events
        if event.kind.value == "entry_cancel"
        and event.strategy_source_id in never_stop
    ]
    assert len(cancels) == 10
    assert all(NOTE_NO_STOP_IN_CHANNEL not in event.notes for event in cancels)
    unbound = [
        event
        for event in events
        if event.kind.value in ("entry", "deferred_entry", "entry_resend")
        and event.strategy_source_id is None
    ]
    assert len(unbound) == 1
    assert all(NOTE_NO_STOP_IN_CHANNEL not in event.notes for event in unbound)
    support = Counter(classify(event).support.value for event in events)
    # 021: 7 withdrawn-keep-list exits drop (carried 210→203); the
    # placement surface itself is unchanged (facts and stop state
    # untouched by withdrawal).
    assert support == Counter(
        {"carried": 203, "degraded": 142, "uncarryable": 330}
    )


@requires_corpus
def test_corpus_guards() -> None:
    # 9202 (the ltc narrative divergence is a census note, not an
    # O19 marker) stays byte-identical: the with-stop ltc_l_8 entry,
    # no markers, carried, empty wire notes. The 47 later-stop deals'
    # 69 placements stay unmarked; dusk_l_7 (the O15 breakeven
    # stop-out WITH a «Стоп в БУ» statement) is with-stop; ada_l_18
    # never held a stop statement at all (its 9274 stop_out is a
    # broker report, never StopState) — the ledger criterion marks
    # its placement, exactly the measured 268-id diff set.
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    records = {result.message_id: result for result in results}
    record_9202 = cast(dict[str, Any], serialize(records[9202]))
    assert record_9202["events"][0]["kind"] == "entry"
    assert record_9202["events"][0]["wire_support"] == "carried"
    assert record_9202["events"][0]["wire_notes"] == []
    assert record_9202["events"][0]["local"]["notes"] == [
        "level_on_chart",
        "size_source: default",
    ]
    assert record_9202["events"][0]["strategy_source_id"] == "ltc_l_8"

    with_stop = {
        deal_id
        for deal_id, state in ledger.deals.items()
        if state.stop.level is not None
    }
    events = [event for result in results for event in result.events]
    later_placements = [
        event
        for event in events
        if event.kind.value in ("entry", "deferred_entry", "entry_resend")
        and event.strategy_source_id in with_stop
    ]
    assert len(later_placements) == 71  # 69 later-stop + btc_l_22/23 (O14)
    assert all(NOTE_NO_STOP_IN_CHANNEL not in event.notes
               for event in later_placements)
    assert ledger.deals["dusk_l_7"].stop.level is not None
    ada_events = [
        event for event in events if event.strategy_source_id == "ada_l_18"
    ]
    assert [(event.message_id, event.kind.value) for event in ada_events] == [
        (8777, "deferred_entry"),
        (8791, "take_level"),
        (8791, "take_level"),
        (9274, "stop_out"),
    ]
    # Only the PLACEMENT is named (the ruling); the take_levels and
    # the stop_out report carry no marker.
    assert NOTE_NO_STOP_IN_CHANNEL in ada_events[0].notes
    assert all(
        NOTE_NO_STOP_IN_CHANNEL not in event.notes for event in ada_events[1:]
    )
