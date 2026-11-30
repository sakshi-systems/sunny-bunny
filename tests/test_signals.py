"""Signal projection tests on constructed facts (spec 007, Parts A-C).

Corpus files are not fixtures (house rule): every fact and observation
here is constructed directly, carrying exactly the fields the rule
under test needs. Floats are chosen binary-exact so plain ``==`` pins
the math (0.5, 0.25; 2/3 pins as the identical float of share/1.0).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from analyst.adapters.output.matrix import classify, wire_notes
from analyst.domain.channel.facts import (
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import (
    EventKind,
    MessageResult,
    NoSignal,
    SignalEvent,
    project,
)
from analyst.domain.signals.projection import (
    NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE,
    NOTE_CANCEL_PLUS_PLACE,
    NOTE_CORRECTION_NO_RETROACTIVE_REWRITE,
    NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
    NOTE_HEDGE_SHORT,
    NOTE_NEVER_ANNOUNCED_DEAL,
    NOTE_NO_SOURCE_BINDING,
    NOTE_NO_STOP_IN_CHANNEL,
    NOTE_OVERCLOSE,
    NOTE_SIZE_KIND_REPORT,
    NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT,
    NOTE_UNKNOWN_FRACTION,
)

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)
_UTC_EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)
_UTC_EPOCH_SECONDS = 1767225600


def _obs(
    message_id: int,
    *,
    text: str | None = "текст сообщения",
    time: datetime | None = _TIME,
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=time,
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
    deal_id: str | None = "test_l_1",
    ticker: str | None = "test",
    side: Side | None = Side.LONG,
    time: datetime | None = _TIME,
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    share: float | None = None,
    share_verbatim: str | None = None,
    share_scope: str | None = None,
    size_sp: int | None = None,
    negated: bool = False,
    evidence: tuple[str, ...] = (),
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
        timeframe=None,
        kind=kind,
        mode=mode,
        levels=levels,
        share=share,
        share_verbatim=share_verbatim,
        share_scope=share_scope,
        size_sp=size_sp,
        negated=negated,
        uncertainty=uncertainty,
        evidence=evidence,
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    mode: str | None = None,
    side: Side | None = None,
    ticker: str | None = None,
    time: datetime | None = _TIME,
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
    size_sp: int | None = None,
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker if ticker is not None else deal_id.partition("_")[0],
        side=side
        if side is not None
        else (Side.SHORT if mode == "hedge_short" else Side.LONG),
        time=time,
        mode=mode,
        levels=levels,
        size_sp=size_sp,
    )


def _project(
    observations: list[SourceObservation], facts: list[InterpretedFact]
) -> tuple[MessageResult, ...]:
    return project(observations, facts, DealLedger.build(facts))


def _sole_event(result: MessageResult) -> SignalEvent:
    assert len(result.events) == 1
    return result.events[0]


# -- Part A: the one-of invariant --------------------------------------


def test_one_of_invariant_rejects_both() -> None:
    event = SignalEvent(message_id=1, created_at=None, kind=EventKind.SIZE)
    with pytest.raises(ValueError, match="mutually exclusive"):
        MessageResult(
            message_id=1, time=None, events=(event,), no_signal="commentary"
        )


def test_one_of_invariant_rejects_neither() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        MessageResult(message_id=1, time=None)


def test_one_result_per_observation_in_source_order() -> None:
    observations = [_obs(3, text=None), _obs(1), _obs(2, text="только текст")]
    facts = [
        _announce(1, "a_l_1"),
    ]
    results = _project(observations, facts)
    assert [result.message_id for result in results] == [3, 1, 2]
    assert all(
        (bool(result.events)) != (result.no_signal is not None)
        for result in results
    )


def test_projection_is_pure() -> None:
    observations = [_obs(1)]
    facts = [_announce(1, "a_l_1")]
    assert _project(observations, facts) == _project(observations, facts)


def test_created_at_unix_seconds_and_none() -> None:
    results = _project(
        [_obs(1), _obs(2)],
        [
            _announce(1, "a_l_1", levels=(Level(0.4515, False, "entry"),)),
            _announce(2, "b_l_1", time=None),
        ],
    )
    assert _sole_event(results[0]).created_at == int(_TIME.timestamp())
    assert _sole_event(results[1]).created_at is None
    assert results[1].time is None


def test_utc_epoch_literal() -> None:
    # CONTRACTS §4: tz-aware .timestamp() is exact Unix seconds.
    assert int(_UTC_EPOCH.timestamp()) == _UTC_EPOCH_SECONDS


# -- Part A: the source→kind table -------------------------------------


def test_entry_from_current_announcement() -> None:
    results = _project(
        [_obs(1)],
        [
            _announce(
                1,
                "a_l_1",
                mode="current",
                size_sp=2,
                levels=(Level(None, True, "entry"),),
            )
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY
    assert event.strategy_source_id == "a_l_1"
    assert event.direction is Side.LONG
    assert event.execution_type == "market"
    assert event.signal_price is None
    # O19: the constructed deal carries no stop — the placement is
    # named (no_stop_in_channel), the engine invents none.
    assert event.notes == ("level_on_chart", NOTE_NO_STOP_IN_CHANNEL)
    assert event.stop_price is None
    assert event.stop_percent is None
    assert event.percent is None
    assert event.size_sp == 2
    assert event.levels == (Level(None, True, "entry"),)


def test_entry_hedge_short_direction_and_note() -> None:
    results = _project([_obs(1)], [_announce(1, "h_s_1", mode="hedge_short")])
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY
    assert event.direction is Side.SHORT
    assert event.execution_type == "market"
    assert NOTE_HEDGE_SHORT in event.notes


def test_deferred_entry_limit_semantics() -> None:
    results = _project(
        [_obs(1)],
        [
            _announce(
                1, "a_l_1", mode="pending", levels=(Level(0.25, False, "entry"),)
            )
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.DEFERRED_ENTRY
    assert event.execution_type == "limit"
    assert event.signal_price == 0.25
    assert event.notes == (
        NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT,
        NOTE_NO_STOP_IN_CHANNEL,  # O19: stop-less placement named
    )


def test_deferred_entry_chart_level_noted() -> None:
    results = _project(
        [_obs(1)], [_announce(1, "a_l_1", mode="pending")]
    )
    event = _sole_event(results[0])
    assert event.signal_price is None
    assert NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT in event.notes
    assert "level_on_chart" in event.notes


def test_entry_without_mode_never_defaults_market() -> None:
    results = _project([_obs(1)], [_announce(1, "a_l_1", mode=None)])
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY
    assert event.execution_type is None
    assert "mode_unclear" in event.notes


def test_entry_resend_stateless_correlation() -> None:
    results = _project(
        [_obs(2)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.ENTRY_CHANGE,
                levels=(Level(97.5, False, "entry"),),
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY_RESEND
    assert event.strategy_source_id == "test_l_1"
    assert event.direction is Side.LONG
    assert event.signal_price == 97.5
    assert event.execution_type is None
    assert event.notes == (
        NOTE_CANCEL_PLUS_PLACE,
        NOTE_NO_STOP_IN_CHANNEL,  # O19: stop-less placement named
    )


def test_entry_resend_pending_mode_derives_limit_execution() -> None:
    # O17: «поменял отложку» (mode "pending") is cancel + place of a
    # pending — a pending order is a limit order by definition; the
    # derivation is the projection's, the note set is unchanged.
    # O19: the marker no_stop_in_channel joins it (the constructed
    # deal is stop-less — the placement is named, the kind notes keep
    # their own order).
    results = _project(
        [_obs(2)],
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
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY_RESEND
    assert event.execution_type == "limit"
    assert event.notes == (
        NOTE_CANCEL_PLUS_PLACE,
        NOTE_NO_STOP_IN_CHANNEL,
    )


def test_entry_resend_market_companion_keeps_execution_none() -> None:
    # O17 family C: the resend path NEVER derives market — the mode-None
    # resend (market companion / manual activation) keeps execution_type
    # None beside the pending sibling's derived limit: the split, one
    # projection.
    results = _project(
        [_obs(2), _obs(3)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.ENTRY_CHANGE,
                mode="pending",
                levels=(Level(97.5, False, "entry"),),
            ),
            _fact(
                3,
                FactKind.ENTRY_CHANGE,
                mode=None,
                levels=(Level(96.5, False, "entry"),),
            ),
        ],
    )
    pending = _sole_event(results[0])
    market = _sole_event(results[1])
    assert pending.execution_type == "limit"
    assert market.execution_type is None
    # O19: both facts ride the same stop-less deal — the marker joins
    # both notes alike; the exec split stands on its own.
    assert pending.notes == market.notes == (
        NOTE_CANCEL_PLUS_PLACE,
        NOTE_NO_STOP_IN_CHANNEL,
    )


def test_entry_cancel_event_shape() -> None:
    # O17: the cancel-only shape — kind entry_cancel, the cancelled
    # pending's level state (on-chart noted), NO cancel_plus_place
    # note (nothing is placed), NO execution_type.
    results = _project(
        [_obs(2)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.ENTRY_CANCEL,
                levels=(Level(None, True, "entry"),),
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY_CANCEL
    assert event.strategy_source_id == "test_l_1"
    assert event.direction is Side.LONG
    assert event.signal_price is None
    assert event.execution_type is None
    assert event.notes == ("level_on_chart",)
    assert NOTE_CANCEL_PLUS_PLACE not in event.notes


def test_entry_cancel_unbound_no_source_binding() -> None:
    # 9001/9046's shape: no deal tag — no_source_binding, everything
    # else of the cancel-only surface unchanged.
    results = _project(
        [_obs(1)], [_fact(1, FactKind.ENTRY_CANCEL, deal_id=None, side=None)]
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.ENTRY_CANCEL
    assert event.strategy_source_id is None
    assert event.execution_type is None
    assert NOTE_NO_SOURCE_BINDING in event.notes


def test_untargeted_resend_no_source_binding() -> None:
    results = _project(
        [_obs(1)], [_fact(1, FactKind.ENTRY_CHANGE, deal_id=None, side=None)]
    )
    event = _sole_event(results[0])
    assert event.strategy_source_id is None
    assert event.direction is None
    assert NOTE_NO_SOURCE_BINDING in event.notes


def test_stop_out_event() -> None:
    results = _project([_obs(1)], [_fact(1, FactKind.STOP_OUT)])
    event = _sole_event(results[0])
    assert event.kind is EventKind.STOP_OUT
    assert event.strategy_source_id == "test_l_1"
    assert event.percent is None
    assert event.stop_kind is None
    assert event.notes == ()


def test_stop_out_at_breakeven_event_shape() -> None:
    # O15: the at-breakeven level rides stop_kind as «БУ» and NEVER
    # the event's levels slot — the stop-out reports the broker-side
    # outcome, not an order. No price is invented (stop_price None),
    # no percent, no notes.
    event = _sole_event(
        _project(
            [_obs(1)],
            [
                _fact(
                    1,
                    FactKind.STOP_OUT,
                    levels=(Level(None, False, "stop", note="at breakeven"),),
                    evidence=("#qlc_l_2 - наконец-то вышла в ноль",),
                )
            ],
        )[0]
    )
    assert event.kind is EventKind.STOP_OUT
    assert event.stop_kind == "БУ"
    assert event.percent is None
    assert event.stop_price is None
    assert event.levels == ()
    assert event.notes == ()


def test_trader_subject_zero_exit_carries_no_breakeven_marker() -> None:
    # O15 boundary at the projection: an EXIT fact (the trader acted —
    # «вышел в ноль») is a plain full close; the former
    # breakeven-vs-returned reading-point marker is RETIRED and never
    # appears on any event.
    event = _sole_event(
        _project(
            [_obs(1), _obs(2)],
            [
                _announce(1, "a_l_1", ticker="a"),
                _fact(
                    2,
                    FactKind.EXIT_FINAL,
                    deal_id="a_l_1",
                    ticker="a",
                    evidence=("#a_l_1 - вышел в ноль",),
                ),
            ],
        )[1]
    )
    assert event.kind is EventKind.EXIT
    assert event.percent == 1.0
    assert event.stop_kind is None
    assert event.notes == (NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,)
    assert not any("breakeven" in note for note in event.notes)


def test_take_level_keeps_local_share_and_scope() -> None:
    results = _project(
        [_obs(1)],
        [
            _fact(
                1,
                FactKind.TP_CHANGE,
                share=0.5,
                share_verbatim="пополам",
                share_scope="of_rung",
                levels=(Level(None, True, "take", note="split"),),
            )
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.TAKE_LEVEL
    assert event.share == 0.5
    assert event.share_scope == "of_rung"
    assert event.percent is None
    assert "level_on_chart" in event.notes


def test_stop_statement_stop_kinds_stay_distinct() -> None:
    shapes = (
        (
            _fact(
                1,
                FactKind.STOP_SET,
                levels=(Level(None, True, "stop", note="СТ"),),
            ),
            "СТ",
        ),
        (
            _fact(
                1,
                FactKind.STOP_SET,
                levels=(Level(None, True, "stop", note="СЛ"),),
            ),
            "СЛ",
        ),
        (
            _fact(
                1,
                FactKind.STOP_SET,
                levels=(
                    Level(
                        None, True, "stop", note="fixed at averaged entry"
                    ),
                ),
            ),
            "БУ",
        ),
        (
            _fact(
                1,
                FactKind.BREAKEVEN_MOVE,
                levels=(Level(86230.0, False, "stop"),),
            ),
            "БУ",
        ),
        (
            _fact(
                1,
                FactKind.STOP_SET,
                levels=(Level(None, True, "stop", note="stop deferred"),),
            ),
            None,
        ),
    )
    for fact, stop_kind in shapes:
        event = _sole_event(_project([_obs(1)], [fact])[0])
        assert event.kind is EventKind.STOP_STATEMENT
        assert event.stop_kind == stop_kind


def test_stop_statement_carries_price_or_chart_note() -> None:
    priced = _sole_event(
        _project(
            [_obs(1)],
            [
                _fact(
                    1,
                    FactKind.BREAKEVEN_MOVE,
                    levels=(Level(86230.0, False, "stop"),),
                )
            ],
        )[0]
    )
    assert priced.stop_price == 86230.0
    assert "level_on_chart" not in priced.notes
    chart = _sole_event(
        _project(
            [_obs(1)],
            [
                _fact(
                    1,
                    FactKind.BREAKEVEN_MOVE,
                    levels=(Level(None, True, "stop"),),
                )
            ],
        )[0]
    )
    assert chart.stop_price is None
    assert "level_on_chart" in chart.notes


def test_size_events_override_and_report() -> None:
    directive = _sole_event(
        _project(
            [_obs(1)], [_fact(1, FactKind.SIZE_OVERRIDE, size_sp=2)]
        )[0]
    )
    assert directive.kind is EventKind.SIZE
    assert directive.size_sp == 2
    assert directive.notes == ()
    report = _sole_event(
        _project([_obs(1)], [_fact(1, FactKind.SIZE_REPORT, size_sp=2)])[0]
    )
    assert report.kind is EventKind.SIZE
    assert report.size_sp == 2
    assert report.notes == (NOTE_SIZE_KIND_REPORT,)


def test_correction_event_local_note() -> None:
    results = _project([_obs(1)], [_fact(1, FactKind.CORRECTION)])
    event = _sole_event(results[0])
    assert event.kind is EventKind.CORRECTION
    assert event.notes == (NOTE_CORRECTION_NO_RETROACTIVE_REWRITE,)


def test_stacked_facts_stack_events_in_fact_order() -> None:
    results = _project(
        [_obs(1)],
        [
            _announce(1, "xmr_l_2"),
            _fact(1, FactKind.STOP_OUT, deal_id="test_l_1"),
        ],
    )
    assert [event.kind for event in results[0].events] == [
        EventKind.ENTRY,
        EventKind.STOP_OUT,
    ]


# -- Part C: percent of what remains -----------------------------------


def test_exit_final_percent_1_regardless_of_share() -> None:
    for share, scope in ((None, None), (0.5, "all_remainder")):
        results = _project(
            [_obs(1), _obs(2)],
            [
                _announce(1, "a_l_1"),
                _fact(
                    2,
                    FactKind.EXIT_FINAL,
                    deal_id="a_l_1",
                    share=share,
                    share_scope=scope,
                ),
            ],
        )
        event = _sole_event(results[1])
        assert event.percent == 1.0
        assert event.share == share
        assert event.share_scope == scope
        assert event.notes == (NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,)


def test_exit_partial_all_remainder_is_full_close() -> None:
    results = _project(
        [_obs(2)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="all_remainder",
            ),
        ],
    )
    assert _sole_event(results[0]).percent == 1.0


def test_exit_partial_of_remainder_needs_no_chain() -> None:
    # Unknown ledger chain (a prior take with consumed None) must not
    # stop the of_remainder percent: half OF what remains is knowable.
    results = _project(
        [_obs(3)],
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1"),
            _fact(
                3,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_verbatim="половину",
                share_scope="of_remainder",
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.percent == 0.5
    assert NOTE_UNKNOWN_FRACTION not in event.notes


def test_exit_partial_share_none_is_unknown_fraction() -> None:
    results = _project(
        [_obs(1), _obs(2)],
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1"),
        ],
    )
    event = _sole_event(results[1])
    assert event.percent is None
    assert NOTE_UNKNOWN_FRACTION in event.notes


def test_exit_original_share_over_remaining() -> None:
    # 8702's shape: a stub's first take, 2/3 of the original over a
    # full remaining 1.0.
    results = _project(
        [_obs(1)],
        [
            _fact(
                1,
                FactKind.EXIT_PARTIAL,
                deal_id="btc_l_22",
                share=2 / 3,
                share_verbatim="2/3",
                share_scope="original",
            )
        ],
    )
    event = _sole_event(results[0])
    assert event.percent == 2 / 3
    assert event.notes == (NOTE_NEVER_ANNOUNCED_DEAL,)


def test_exit_original_exact_full_close() -> None:
    # 8930's shape: 0.5 original after a 0.5 take → 0.5 / 0.5 = 1.0.
    results = _project(
        [_obs(3)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
            _fact(
                3,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
        ],
    )
    assert _sole_event(results[0]).percent == 1.0


def test_exit_original_unknown_chain() -> None:
    # 9071's shape: a prior take with consumed None (share unstated)
    # makes the original-scope fraction unknown.
    results = _project(
        [_obs(3)],
        [
            _announce(1, "a_l_1"),
            _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1"),
            _fact(
                3,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.percent is None
    assert NOTE_UNKNOWN_FRACTION in event.notes


def test_exit_original_overclose_guard() -> None:
    # §3: a percent that would oversell is never emitted — the prior
    # takes consumed everything, remaining_before <= 0.
    results = _project(
        [_obs(3)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=1.0,
                share_scope="original",
            ),
            _fact(
                3,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.percent is None
    assert NOTE_OVERCLOSE in event.notes


def test_exit_untargeted_original_has_no_chain() -> None:
    results = _project(
        [_obs(1)],
        [
            _fact(
                1,
                FactKind.EXIT_PARTIAL,
                deal_id=None,
                side=None,
                share=0.5,
                share_scope="original",
            )
        ],
    )
    event = _sole_event(results[0])
    assert event.strategy_source_id is None
    assert event.percent is None
    assert NOTE_NO_SOURCE_BINDING in event.notes
    assert NOTE_UNKNOWN_FRACTION in event.notes


def test_exit_same_message_take_not_counted_before() -> None:
    # remaining_before sums takes STRICTLY before this message: the
    # same message's own take does not enter the base.
    results = _project(
        [_obs(2)],
        [
            _announce(1, "a_l_1"),
            _fact(
                2,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.25,
                share_scope="original",
            ),
            _fact(
                2,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
        ],
    )
    assert [event.percent for event in results[0].events] == [0.25, 0.5]


# -- Part B: negation, notes, bulk resolution --------------------------


def test_negated_facts_never_emit() -> None:
    results = _project(
        [_obs(1)],
        [
            _fact(1, FactKind.STOP_SET, negated=True),
            _fact(1, FactKind.EXIT_BULK, negated=True),
        ],
    )
    assert results[0].events == ()
    assert results[0].no_signal == NoSignal.NEGATED_ONLY


def test_bu_suppression_note_rides_the_exit() -> None:
    # «Без БУ» (O3): the exit emits, the stop-stays fact does not, and
    # the exit carries the not-carryable marker.
    results = _project(
        [_obs(1)],
        [
            _fact(
                1,
                FactKind.EXIT_PARTIAL,
                deal_id="a_l_1",
                share=0.5,
                share_scope="original",
            ),
            _fact(
                1,
                FactKind.STOP_SET,
                deal_id="a_l_1",
                negated=True,
                levels=(Level(None, True, "stop", note="no BU move"),),
            ),
        ],
    )
    event = _sole_event(results[0])
    assert event.kind is EventKind.EXIT
    assert NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE in event.notes


def test_bulk_resolution_reads_deal_states_not_facts() -> None:
    # A keep-list fixture: a_l_1 and b_l_1 close, c_l_1 is kept. The
    # negated EXIT_BULK facts emit nothing themselves; the closures do.
    observations = [_obs(1), _obs(2), _obs(3), _obs(10)]
    facts = [
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b"),
        _announce(3, "c_l_1", ticker="c"),
        _fact(
            10,
            FactKind.EXIT_BULK,
            deal_id="c_l_1",
            ticker="c",
            negated=True,
        ),
    ]
    results = _project(observations, facts)
    events = results[3].events
    assert [event.kind for event in events] == [EventKind.EXIT, EventKind.EXIT]
    assert [event.strategy_source_id for event in events] == [
        "a_l_1",
        "b_l_1",
    ]
    assert all(event.percent == 1.0 for event in events)
    assert all(event.direction is Side.LONG for event in events)
    assert all(
        event.notes == (NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,)
        for event in events
    )
    assert results[3].no_signal is None


def test_bulk_exit_closer_events() -> None:
    # EXIT_BULK facts never emit at fact level — only the ledger's
    # closed deals at that message do (two facts, two closures, not
    # four events).
    observations = [_obs(1), _obs(2), _obs(5)]
    facts = [
        _announce(1, "a_l_1", ticker="a"),
        _announce(2, "b_l_1", ticker="b", side=Side.SHORT),
        _fact(5, FactKind.EXIT_BULK, deal_id="a_l_1", ticker="a"),
        _fact(5, FactKind.EXIT_BULK, deal_id="b_l_1", ticker="b", side=Side.SHORT),
    ]
    results = _project(observations, facts)
    events = results[2].events
    assert len(events) == 2
    assert [event.strategy_source_id for event in events] == [
        "a_l_1",
        "b_l_1",
    ]
    assert [event.direction for event in events] == [Side.LONG, Side.SHORT]
    assert [event.percent for event in events] == [1.0, 1.0]


def test_bulk_stub_deal_carries_never_announced_note() -> None:
    # An orphan bulk exit creates a never-announced stub and closes it
    # — the ledger-resolved exit event marks the stub.
    observations = [_obs(1), _obs(5)]
    facts = [
        _announce(1, "a_l_1", ticker="a"),
        _fact(
            5,
            FactKind.EXIT_BULK,
            deal_id="stub_l_1",
            ticker="stub",
        ),
    ]
    results = _project(observations, facts)
    events = results[1].events
    assert [event.strategy_source_id for event in events] == ["stub_l_1"]
    assert events[0].notes == (
        NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100,
        NOTE_NEVER_ANNOUNCED_DEAL,
    )


# -- Part A: no-signal classes -----------------------------------------


def test_voice_observation() -> None:
    results = _project([_obs(8787, text=None)], [])
    assert results[0].no_signal == NoSignal.VOICE
    assert results[0].events == ()
    assert results[0].time == _TIME


def test_no_facts_text_observation() -> None:
    results = _project([_obs(1)], [])
    assert results[0].no_signal == NoSignal.NO_FACTS


def test_commentary_only_message() -> None:
    results = _project([_obs(1)], [_fact(1, FactKind.COMMENTARY)])
    assert results[0].no_signal == NoSignal.COMMENTARY


def test_channel_meta_only_message() -> None:
    results = _project([_obs(1)], [_fact(1, FactKind.CHANNEL_META)])
    assert results[0].no_signal == NoSignal.CHANNEL_META


def test_unprocessed_message() -> None:
    results = _project([_obs(1)], [_fact(1, FactKind.UNPROCESSED)])
    assert results[0].no_signal == NoSignal.UNPROCESSED


def test_negated_only_without_closure() -> None:
    results = _project(
        [_obs(1)],
        [_fact(1, FactKind.EXIT_BULK, negated=True)],
    )
    assert results[0].no_signal == NoSignal.NEGATED_ONLY


def test_unresolved_bulk_falls_back_to_commentary() -> None:
    # A non-negated bulk fact that closed no deal (no open deal for
    # the ticker): no events, no informational fact — the documented
    # fallback class.
    results = _project(
        [_obs(1)],
        [_fact(1, FactKind.EXIT_BULK, deal_id=None, ticker="none")],
    )
    assert results[0].no_signal == NoSignal.COMMENTARY


# -- O18 (018): the size-default / zone-split note carriers ------------


def test_o18_zone_split_note_order_on_deferred_entry() -> None:
    # The 8742 post-fix shape, hand-built: the fact's doubt flag
    # (the unsettled take's no_chart_candidate) rides BEFORE the
    # zone-split note — the pass order doubt → O18 → O14 pins the
    # serialized local.notes order; the signal level's chart_price
    # comes from the level state in the constructor. O20: doubt-блок
    # замыкается нотой счёта (одно вхождение на факте).
    fact = _fact(
        8742,
        FactKind.DEAL_ANNOUNCED,
        deal_id="btc_l_23",
        ticker="BTC",
        mode="pending",
        size_sp=3,
        levels=(
            Level(71560.0, True, "entry", note="по голубым линиям"),
            Level(84090.0, True, "entry", note="по голубым линиям"),
            Level(None, True, "take", note="tp deferred"),
        ),
        uncertainty=(
            "level_on_chart",
            "chart_price",
            "no_chart_candidate",
            "chart_zone_split: 1.5+1.5",
        ),
    )
    (result,) = _project([_obs(8742)], [fact])
    (event,) = result.events
    assert event.kind is EventKind.DEFERRED_ENTRY
    assert event.signal_price == 71560.0  # first entry level ascending
    # O19: no_stop_in_channel lands with the kind's own notes (before
    # the doubt/O18/O14 extension passes) — btc_l_23 is stop-less.
    assert event.notes == (
        "triggered_semantics_degraded_to_limit",
        "chart_price",
        "no_stop_in_channel",
        "no_chart_candidate",
        "chart_doubt_count: 1",
        "chart_zone_split: 1.5+1.5",
    )
    assert event.size_sp == 3


def test_o18_size_default_flag_is_local_not_wire() -> None:
    # The 9015 shape, hand-built: the visible default rides local.notes
    # (after no_source_binding), while wire_notes keep their own closed
    # set — size_source never leaks into the wire.
    fact = _fact(
        9015,
        FactKind.SIZE_OVERRIDE,
        deal_id=None,
        ticker=None,
        side=None,
        size_sp=1,
        uncertainty=("size_source: default",),
    )
    (result,) = _project([_obs(9015)], [fact])
    (event,) = result.events
    assert event.kind is EventKind.SIZE
    assert event.notes == ("no_source_binding", "size_source: default")
    row = classify(event)
    assert row.support.value == "uncarryable"
    assert wire_notes(event, row) == ("source_relative_size", "no_source_binding")
