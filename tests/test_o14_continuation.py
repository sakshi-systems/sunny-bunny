"""O14 continuation tests: add-on accounting, tag reuse, whole-position
shares (spec 014, Parts A-D).

Corpus files are not fixtures (house rule): the profile section quotes
the verbatim corpus lines the spec names; the engine/projection
sections construct facts directly, carrying exactly the fields the
rule under test needs. Floats are binary-exact where plain ``==``
pins the math (0.8/1.0 → 0.8; the 1.2 remainder is float-approx).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from analyst.domain.channel.facts import FactKind, InterpretedFact, Level, Side
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealAction, DealLedger, DealStatus
from analyst.domain.signals import EventKind, MessageResult, SignalEvent, project
from analyst.domain.signals.projection import (
    NOTE_NEVER_ANNOUNCED_DEAL,
    NOTE_O14_CONTINUATION_TO,
    NOTE_O14_POST_CLOSE_NO_REOPEN,
)
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 15, 0, 37, tzinfo=_TZ)


# -- profile (Part A): verbatim corpus lines -----------------------------

# 8774 (eth family): the добор-volume target — «до N СП» parses with the
# «добор» noun in the line; semantics set_to.
MSG_8774 = (
    "#eth_l_19 - поменял параметры добора и увеличил объем добора до 3 СП"
)
# 8779 (bnb family): the add-on verb + «ещё» + «на N СП» → increment.
MSG_8779 = "#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка"
# 8804 (btc family, the O14 numbered case): «доберу … еще на 3 СП».
MSG_8804 = "#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст"
# 9227: a SIZE_REPORT line — «ещё» без глагола добора, never increment.
MSG_9227 = (
    "#bnb_l_19 - закрыл треть\n\nБез БУ\n\nТоже еще из старых лонгов, на 2 СП"
)
# 9015: O12 reduction text — size 1, no deal, no add-on semantics.
MSG_9015 = (
    "Сократился в позах, т.к. прошлая 4H-свеча в BTC спорная, плюс "
    "коррекции на фонде уже давно не было, а проблема с Ормузом по "
    "факту не решена"
)


def _observation(
    message_id: int, text: str, *, time: datetime | None = _TIME
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=time,
        from_name="Traders team by Mozart" if time is not None else None,
        text=text,
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _size_facts(message_id: int, text: str) -> tuple[InterpretedFact, ...]:
    return tuple(
        fact
        for fact in TradersTeamTextProfile().parse_all(
            [_observation(message_id, text)]
        )
        if fact.kind in (FactKind.SIZE_OVERRIDE, FactKind.SIZE_REPORT)
    )


def test_8774_dobor_target_parses_and_marks_set_to() -> None:
    facts = _size_facts(8774, MSG_8774)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.kind is FactKind.SIZE_OVERRIDE
    assert fact.deal_id == "eth_l_19"
    assert fact.size_sp == 3
    assert fact.size_semantics == "set_to"


def test_8779_and_8804_addon_lines_mark_increment() -> None:
    for message_id, text, deal, size in (
        (8779, MSG_8779, "bnb_l_19", 2),
        (8804, MSG_8804, "btc_l_22", 3),
    ):
        facts = _size_facts(message_id, text)
        assert len(facts) == 1
        fact = facts[0]
        assert fact.kind is FactKind.SIZE_OVERRIDE
        assert fact.deal_id == deal
        assert fact.size_sp == size
        assert fact.size_semantics == "increment"


def test_9227_report_line_carries_no_semantics() -> None:
    facts = _size_facts(9227, MSG_9227)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.kind is FactKind.SIZE_REPORT
    assert fact.size_sp == 2
    assert fact.size_semantics is None


def test_9015_o12_reduction_carries_no_semantics_and_no_deal() -> None:
    facts = _size_facts(9015, MSG_9015)
    assert len(facts) == 1
    fact = facts[0]
    assert fact.kind is FactKind.SIZE_OVERRIDE
    assert fact.deal_id is None
    assert fact.size_sp == 1
    assert fact.size_semantics is None


def test_bare_do_n_sp_without_dobor_is_not_parsed() -> None:
    # The narrow rule: «до N СП» only with the «добор» noun in the
    # line — a bare target form stays unmeasured (size None, the O12
    # default never fills a stated-but-unmatched size).
    facts = _size_facts(8000, "#eth_l_19 - увеличил объем до 3 СП")
    assert len(facts) == 1
    assert facts[0].size_sp is None
    assert facts[0].size_semantics is None


# -- engine helpers (duplicated locally: pyright strict forbids the
#    sibling test module's underscore helpers) ---------------------------


def _fact(
    message_id: int,
    kind: FactKind,
    *,
    deal_id: str | None = "btc_l_22",
    ticker: str | None = "btc",
    side: Side | None = Side.LONG,
    time: datetime | None = _TIME,
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    share: float | None = None,
    share_verbatim: str | None = None,
    share_scope: str | None = None,
    size_sp: int | None = None,
    size_semantics: str | None = None,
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
        share_verbatim=share_verbatim,
        share_scope=share_scope,
        size_sp=size_sp,
        size_semantics=size_semantics,
        negated=negated,
        uncertainty=(),
        evidence=(),
    )


def _announce(
    message_id: int,
    deal_id: str,
    *,
    ticker: str | None = None,
    size_sp: int | None = None,
    mode: str | None = "pending",
    side: Side | None = Side.LONG,
) -> InterpretedFact:
    return _fact(
        message_id,
        FactKind.DEAL_ANNOUNCED,
        deal_id=deal_id,
        ticker=ticker,
        side=side,
        mode=mode,
        levels=(Level(None, True, "entry"),),
        size_sp=size_sp,
    )


def _level(price: float | None, role: str, note: str | None = None) -> Level:
    return Level(price, price is None, role, note=note)


# The btc family (the O14 numbered case), fact shapes mirroring the
# corpus stream: 8702 stub+take → 8741 close → 8742 btc_l_23 announced
# → 8804 add-on under the CLOSED tag → 8936 80% exit + tp + stop →
# 8941 final close.
def _btc_family() -> list[InterpretedFact]:
    return [
        _fact(8702, FactKind.EXIT_PARTIAL, share=2 / 3, share_verbatim="2/3",
              share_scope="original"),
        _fact(8741, FactKind.EXIT_FINAL, share=1 / 3, share_verbatim="1/3",
              share_scope="all_remainder"),
        _announce(8742, "btc_l_23", size_sp=3),
        _fact(8768, FactKind.ENTRY_CHANGE, deal_id="btc_l_23",
              ticker="btc", levels=(_level(None, "entry"),)),
        _fact(8804, FactKind.SIZE_OVERRIDE, size_sp=3,
              size_semantics="increment"),
        _fact(8936, FactKind.EXIT_PARTIAL, share=0.8, share_verbatim="80%",
              share_scope="original"),
        _fact(8936, FactKind.TP_CHANGE, levels=(_level(77690.0, "take"),)),
        _fact(8936, FactKind.STOP_SET,
              levels=(_level(64330.0, "stop", "fixed at averaged entry"),)),
        _fact(8941, FactKind.EXIT_FINAL),
    ]


# -- engine: the btc family lands as the B3 table ------------------------


def test_btc_family_routes_and_lands_as_b3_table() -> None:
    ledger = DealLedger.build(_btc_family())
    source = ledger.deals["btc_l_22"]
    assert source.status is DealStatus.CLOSED
    assert source.closed == ("exit_final", 8741, _TIME)
    assert source.reopened is False
    assert source.never_announced is True
    assert source.position_size_sp is None
    assert source.size_directive is None
    assert [take.message_id for take in source.takes] == [8702]
    assert source.remaining_share == 0.0

    target = ledger.deals["btc_l_23"]
    assert target.status is DealStatus.CLOSED
    assert target.closed == ("exit_final", 8941, _TIME)
    assert target.reopened is False
    assert target.size_directive == 3
    assert target.position_size_sp == 6.0
    assert [take.message_id for take in target.takes] == [8936]
    assert target.takes[0].share == 0.8
    assert target.remaining_share == 0.0
    assert target.remaining_size_sp == 0.0
    assert [rung.level.price for rung in target.tp_ladder] == [77690.0]
    assert target.stop.level is not None
    assert target.stop.level.price == 64330.0
    # 8742's announcement was pending; the O14 note shapes the
    # position: 3 (announced) + 3 (add-on under the closed tag) = 6.
    assert ledger.continuation_targets == {
        (8804, "size_override", "btc_l_22"): "btc_l_23",
        (8936, "exit_partial", "btc_l_22"): "btc_l_23",
        (8936, "tp_change", "btc_l_22"): "btc_l_23",
        (8936, "stop_set", "btc_l_22"): "btc_l_23",
        (8941, "exit_final", "btc_l_22"): "btc_l_23",
    }
    routed = [app for app in ledger.applications if app.applied_deal_id]
    assert [app.message_id for app in routed] == [8804, 8936, 8936, 8936, 8941]
    assert all(app.applied_deal_id == "btc_l_23" for app in routed)
    addon = next(
        app for app in routed if app.message_id == 8804
    )
    assert addon.action is DealAction.REVISE
    assert addon.note == "O14 continuation: btc_l_22 → btc_l_23; " \
        "add-on +3 СП → 6 СП"
    final = next(app for app in routed if app.message_id == 8941)
    assert final.action is DealAction.CLOSE


def test_btc_l_23_remaining_size_sp_intermediate_and_final() -> None:
    sliced = [
        fact for fact in _btc_family() if fact.message_id < 8941
    ]
    state = DealLedger.build(sliced).deals["btc_l_23"]
    assert state.position_size_sp == 6.0
    assert state.remaining_share == pytest.approx(0.2)
    # 6 СП × 0.2 = 1.2 — the O14 case ruling's remainder.
    assert state.remaining_size_sp == pytest.approx(1.2)


def test_map_persists_and_beats_a_newer_successor() -> None:
    # After 8804 established btc_l_22 → btc_l_23, a LATER same-ticker
    # deal (btc_l_24) is announced; a fact still under btc_l_22 follows
    # the MAP (map hit first), not the newer successor window.
    facts = _btc_family()[:5] + [
        _announce(8805, "btc_l_24"),
        _fact(8806, FactKind.TP_CHANGE, levels=(_level(80000.0, "take"),)),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.continuation_targets[
        (8806, "tp_change", "btc_l_22")
    ] == "btc_l_23"
    app = next(
        app for app in ledger.applications if app.message_id == 8806
    )
    assert app.applied_deal_id == "btc_l_23"
    # The newer deal is untouched by the routed fact.
    assert ledger.deals["btc_l_24"].status is DealStatus.ANNOUNCED


# -- engine: the eth/icp closing-pair families ---------------------------


def _eth_family() -> list[InterpretedFact]:
    # 8774 (set_to on a stub) → 8794 exit_final + entry_change in ONE
    # message — the отложка change is the NEXT deal's business.
    return [
        _fact(8774, FactKind.SIZE_OVERRIDE, deal_id="eth_l_19",
              ticker="eth", size_sp=3, size_semantics="set_to"),
        _fact(8794, FactKind.EXIT_FINAL, deal_id="eth_l_19", ticker="eth"),
        _fact(8794, FactKind.ENTRY_CHANGE, deal_id="eth_l_19",
              ticker="eth", levels=(_level(None, "entry"),)),
        _announce(8795, "eth_l_20", ticker="eth", size_sp=3),
    ]


def test_eth_family_closing_pair_no_reopen() -> None:
    ledger = DealLedger.build(_eth_family())
    state = ledger.deals["eth_l_19"]
    assert state.status is DealStatus.CLOSED
    assert state.closed == ("exit_final", 8794, _TIME)
    assert state.reopened is False
    assert state.remaining_share == 0.0
    assert state.position_size_sp is None
    # eth_l_20 (announced AFTER the fact's message) never enters the
    # window — the exit closed at 8794, the fact is at 8794.
    assert ledger.deals["eth_l_20"].status is DealStatus.ANNOUNCED
    assert ledger.post_close_noop_facts == {
        (8794, "entry_change", "eth_l_19")
    }
    app = next(
        app for app in ledger.applications
        if app.message_id == 8794 and app.kind is FactKind.ENTRY_CHANGE
    )
    assert app.action is DealAction.NO_OP
    assert app.applied_deal_id is None
    assert app.note == (
        "post-close entry_change: next deal's business, no reopen (O14)"
    )
    # 8774's set_to on an unknown (stub) position: never invented.
    addon = next(
        app for app in ledger.applications if app.message_id == 8774
    )
    assert "add-on 3 СП on unknown position size" in (addon.note or "")


def _icp_family() -> list[InterpretedFact]:
    # 9083 announce → 9166 exit_final + tp + stop in ONE message →
    # 9277 keep-list bulk close: keep_l_1 kept, other_l_1 (open, not
    # kept) closed bulk_keep, icp_l_4 already CLOSED → skipped.
    return [
        _announce(9083, "icp_l_4", ticker="icp"),
        _announce(9084, "keep_l_1", ticker="keep"),
        _announce(9085, "other_l_1", ticker="other"),
        _fact(9166, FactKind.EXIT_FINAL, deal_id="icp_l_4", ticker="icp"),
        _fact(9166, FactKind.TP_CHANGE, deal_id="icp_l_4", ticker="icp",
              levels=(_level(None, "take", "tp deferred"),)),
        _fact(9166, FactKind.STOP_SET, deal_id="icp_l_4", ticker="icp",
              levels=(_level(None, "stop", "stop deferred"),)),
        _fact(9277, FactKind.EXIT_BULK, deal_id="keep_l_1",
              ticker="keep", negated=True),
    ]


def test_icp_family_no_reopen_and_keep_list_skips_closed() -> None:
    ledger = DealLedger.build(_icp_family())
    state = ledger.deals["icp_l_4"]
    assert state.closed == ("exit_final", 9166, _TIME)
    assert state.reopened is False
    assert state.remaining_share == 0.0
    assert ledger.post_close_noop_facts == {
        (9166, "tp_change", "icp_l_4"),
        (9166, "stop_set", "icp_l_4"),
    }
    # The keep-list fired at 9277: other_l_1 (open, not kept) closed
    # bulk_keep; icp_l_4 was already closed — skipped, no new closure.
    assert ledger.deals["other_l_1"].closed == ("bulk_keep", 9277, _TIME)
    assert ledger.deals["keep_l_1"].closed is None
    assert state.closed == ("exit_final", 9166, _TIME)
    keep = next(
        app for app in ledger.applications
        if app.message_id == 9277 and app.kind is FactKind.EXIT_BULK
    )
    assert "closed 1 open deal" in (keep.note or "")


# -- engine: the scope guards keep today's behavior ----------------------


def _guard_family() -> list[InterpretedFact]:
    # The 8714-8716 shape: a keep-list (its negated fact names the KEPT
    # deal keep_l_1) closes just-announced chz_l_4, then a standalone
    # post-close entry_change arrives with NO successor in the window —
    # reopen, exactly as before O14.
    return [
        _announce(8707, "keep_l_1", ticker="keep"),
        _announce(8708, "chz_l_4", ticker="chz"),
        _fact(8712, FactKind.EXIT_BULK, deal_id="keep_l_1",
              ticker="keep", negated=True),
        _fact(8714, FactKind.ENTRY_CHANGE, deal_id="chz_l_4", ticker="chz",
              levels=(_level(None, "entry"),)),
    ]


def test_post_close_level_fact_without_successor_reopens() -> None:
    ledger = DealLedger.build(_guard_family())
    state = ledger.deals["chz_l_4"]
    assert state.status is DealStatus.ACTIVE
    assert state.reopened is True
    assert state.remaining_share is None
    app = next(
        app for app in ledger.applications if app.message_id == 8714
    )
    assert app.action is DealAction.REOPEN
    assert app.note == "reopened (remaining unknown); supersedes 1 pending level(s)"
    assert app.applied_deal_id is None
    assert (8714, "entry_change", "chz_l_4") not in ledger.post_close_noop_facts


def test_stop_out_then_exit_final_recloses_as_before() -> None:
    # 9090's shape: stop_out closes, the SAME message's exit_final is an
    # EXIT kind — it never takes the no-op branch, it re-closes with
    # exit_final as the last closure.
    facts = [
        _announce(9033, "dusk_l_7", ticker="dusk"),
        _fact(9050, FactKind.EXIT_PARTIAL, deal_id="dusk_l_7",
              ticker="dusk", share=1 / 3, share_verbatim="треть",
              share_scope="original"),
        _fact(9090, FactKind.STOP_OUT, deal_id="dusk_l_7", ticker="dusk"),
        _fact(9090, FactKind.EXIT_FINAL, deal_id="dusk_l_7", ticker="dusk"),
    ]
    ledger = DealLedger.build(facts)
    state = ledger.deals["dusk_l_7"]
    assert state.closed == ("exit_final", 9090, _TIME)
    assert state.reopened is True
    assert state.remaining_share == 0.0
    assert ledger.post_close_noop_facts == frozenset()


# -- engine: successor-window strictness ----------------------------------


def test_successor_announced_before_close_does_not_count() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a"),
        _announce(11, "a_l_2", ticker="a"),  # before the close
        _fact(12, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _fact(14, FactKind.ENTRY_CHANGE, deal_id="a_l_1", ticker="a",
              levels=(_level(None, "entry"),)),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].reopened is True
    assert ledger.continuation_targets == {}


def test_successor_announced_after_fact_does_not_count() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a"),
        _fact(12, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _fact(14, FactKind.ENTRY_CHANGE, deal_id="a_l_1", ticker="a",
              levels=(_level(None, "entry"),)),
        _announce(16, "a_l_2", ticker="a"),  # after the fact
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].reopened is True
    assert ledger.continuation_targets == {}


def test_successor_window_same_ticker_and_side_only() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a"),
        _fact(12, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        # Same ticker, SHORT — a hedge, not the continuation.
        _announce(13, "a_s_2", ticker="a", side=Side.SHORT),
        # Another ticker, long.
        _announce(13, "b_l_1", ticker="b"),
        _fact(14, FactKind.ENTRY_CHANGE, deal_id="a_l_1", ticker="a",
              levels=(_level(None, "entry"),)),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].reopened is True
    assert ledger.continuation_targets == {}


def test_successor_window_picks_the_latest() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a"),
        _fact(12, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _announce(13, "a_l_2", ticker="a"),
        _announce(15, "a_l_3", ticker="a"),
        _fact(16, FactKind.ENTRY_CHANGE, deal_id="a_l_1", ticker="a",
              levels=(_level(None, "entry"),)),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.continuation_targets == {
        (16, "entry_change", "a_l_1"): "a_l_3"
    }
    app = next(app for app in ledger.applications if app.message_id == 16)
    assert app.applied_deal_id == "a_l_3"
    assert ledger.deals["a_l_1"].closed == ("exit_final", 12, _TIME)
    assert ledger.deals["a_l_2"].status is DealStatus.ANNOUNCED


def test_closing_pair_noop_only_for_level_kinds_in_same_message() -> None:
    # A level fact whose deal was closed in an EARLIER message (not
    # the same message) reopens — the no-op is the closing-pair rule.
    facts = [
        _announce(10, "a_l_1", ticker="a"),
        _fact(12, FactKind.EXIT_FINAL, deal_id="a_l_1", ticker="a"),
        _fact(14, FactKind.STOP_SET, deal_id="a_l_1", ticker="a",
              levels=(_level(100.0, "stop"),)),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].reopened is True
    assert ledger.post_close_noop_facts == frozenset()


def test_routed_chain_target_closed_follows_its_own_rules() -> None:
    # Unexercised-in-corpus edge, pinned: the mapped target Y itself
    # CLOSED when a later fact routes to it — Y's own post-close rules
    # fire (here: no successor, same-message close, level kind → no-op).
    facts = _btc_family()[:5]  # map btc_l_22 → btc_l_23; l_23 ACTIVE
    facts += [
        _fact(8936, FactKind.EXIT_FINAL),  # routes, closes btc_l_23
        _fact(8936, FactKind.TP_CHANGE,
              levels=(_level(77690.0, "take"),)),  # routes to CLOSED l_23
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["btc_l_23"].closed == ("exit_final", 8936, _TIME)
    assert (8936, "tp_change", "btc_l_22") in ledger.post_close_noop_facts
    app = next(
        app for app in ledger.applications
        if app.message_id == 8936 and app.kind is FactKind.TP_CHANGE
    )
    assert app.action is DealAction.NO_OP


# -- engine: position accounting ------------------------------------------


def test_position_size_sources() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a", size_sp=3),
        _announce(11, "b_l_1", ticker="b"),  # O12: no size → 1 СП
        _fact(12, FactKind.EXIT_PARTIAL, deal_id="c_l_1", ticker="c",
              share=0.5, share_scope="original"),  # stub → None
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].position_size_sp == 3.0
    assert ledger.deals["b_l_1"].position_size_sp == 1.0
    assert ledger.deals["c_l_1"].position_size_sp is None
    assert ledger.deals["c_l_1"].remaining_size_sp is None


def test_increment_set_to_and_reports_on_position() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a", size_sp=3),
        _fact(11, FactKind.SIZE_OVERRIDE, deal_id="a_l_1", ticker="a",
              size_sp=3, size_semantics="increment"),
        # A reduction (O12, semantics None) never touches the size.
        _fact(12, FactKind.SIZE_OVERRIDE, deal_id="a_l_1", ticker="a",
              size_sp=1),
        # A SIZE_REPORT never touches the size either.
        _fact(13, FactKind.SIZE_REPORT, deal_id="a_l_1", ticker="a",
              size_sp=2),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].position_size_sp == 6.0
    assert ledger.deals["a_l_1"].size_directive == 1
    assert ledger.deals["a_l_1"].size_report == 2


def test_set_to_on_known_position_is_base_plus_n() -> None:
    facts = [
        _announce(10, "a_l_1", ticker="a", size_sp=2),
        _fact(11, FactKind.SIZE_OVERRIDE, deal_id="a_l_1", ticker="a",
              size_sp=3, size_semantics="set_to"),
    ]
    ledger = DealLedger.build(facts)
    assert ledger.deals["a_l_1"].position_size_sp == 5.0


def test_increment_on_unknown_position_stays_none() -> None:
    facts = [
        _fact(10, FactKind.EXIT_PARTIAL, deal_id="c_l_1", ticker="c",
              share=0.5, share_scope="original"),  # stub
        _fact(11, FactKind.SIZE_OVERRIDE, deal_id="c_l_1", ticker="c",
              size_sp=2, size_semantics="increment"),
    ]
    ledger = DealLedger.build(facts)
    state = ledger.deals["c_l_1"]
    assert state.position_size_sp is None
    app = next(app for app in ledger.applications if app.message_id == 11)
    assert app.note == "add-on 2 СП on unknown position size"


# -- projection (Part C) ---------------------------------------------------


def _project(facts: list[InterpretedFact]) -> tuple[MessageResult, ...]:
    observations = [
        _observation(fact.message_id, "текст") for fact in _seen(facts)
    ]
    ledger = DealLedger.build(facts)
    return project(observations, facts, ledger)


def _seen(facts: list[InterpretedFact]) -> list[InterpretedFact]:
    seen: list[InterpretedFact] = []
    ids: set[int] = set()
    for fact in facts:
        if fact.message_id not in ids:
            ids.add(fact.message_id)
            seen.append(fact)
    return seen


def _events(
    results: tuple[MessageResult, ...], message_id: int
) -> list[SignalEvent]:
    for result in results:
        if result.message_id == message_id:
            return list(result.events)
    return []


def test_projection_btc_family_percent_and_notes() -> None:
    results = _project(_btc_family())
    exit_events = _events(results, 8936)
    kinds = [event.kind for event in exit_events]
    assert kinds == [
        EventKind.EXIT, EventKind.TAKE_LEVEL, EventKind.STOP_STATEMENT,
    ]
    exit_event = exit_events[0]
    # The O14 conversion: 0.8 of the WHOLE accumulated position —
    # btc_l_23's take history is empty before 8936 → 0.8/1.0.
    assert exit_event.percent == 0.8
    # The stub note keeps the SOURCE tag's state (btc_l_22).
    assert NOTE_NEVER_ANNOUNCED_DEAL in exit_event.notes
    for event in exit_events:
        assert f"{NOTE_O14_CONTINUATION_TO}_btc_l_23" in event.notes
    final = _events(results, 8941)[0]
    assert final.percent == 1.0
    assert NOTE_NEVER_ANNOUNCED_DEAL in final.notes
    assert f"{NOTE_O14_CONTINUATION_TO}_btc_l_23" in final.notes
    size = _events(results, 8804)[0]
    assert size.notes == (f"{NOTE_O14_CONTINUATION_TO}_btc_l_23",)
    # strategy_source_id keeps the channel's own tag, never rewritten.
    assert size.strategy_source_id == "btc_l_22"
    assert exit_event.strategy_source_id == "btc_l_22"


def test_projection_eth_and_icp_families_no_reopen_notes() -> None:
    results = _project(_eth_family())
    resend = _events(results, 8794)[1]
    assert resend.kind is EventKind.ENTRY_RESEND
    assert NOTE_O14_POST_CLOSE_NO_REOPEN in resend.notes
    exit_event = _events(results, 8794)[0]
    assert exit_event.percent == 1.0
    assert NOTE_O14_POST_CLOSE_NO_REOPEN not in exit_event.notes

    results = _project(_icp_family())
    events = _events(results, 9166)
    assert [event.kind for event in events] == [
        EventKind.EXIT, EventKind.TAKE_LEVEL, EventKind.STOP_STATEMENT,
    ]
    for event in events[1:]:
        assert NOTE_O14_POST_CLOSE_NO_REOPEN in event.notes
    assert NOTE_O14_POST_CLOSE_NO_REOPEN not in events[0].notes
    # The keep-list at 9277 skips the already-closed icp_l_4: exactly
    # one bulk exit event (other_l_1), none for icp_l_4.
    bulk = _events(results, 9277)
    assert [event.strategy_source_id for event in bulk] == ["other_l_1"]


def test_projection_guards_carry_no_o14_notes() -> None:
    results = _project(_guard_family())
    events = _events(results, 8714)
    assert [event.kind for event in events] == [EventKind.ENTRY_RESEND]
    assert NOTE_O14_POST_CLOSE_NO_REOPEN not in events[0].notes
    assert not any(
        note.startswith(NOTE_O14_CONTINUATION_TO)
        for note in events[0].notes
    )
