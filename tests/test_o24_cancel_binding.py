"""O24 tests: the text-cancel level binding (022, Part A rule).

ORACLE O24: text cancels are TEXT-AUTHORITATIVE and BINDING — the
engine resolves WHICH levels from the deal's own level set by the
text's reference; the chart NEVER arbitrates a cancel. This file pins
the LEDGER's index-based binding on constructed facts (corpus files
are not fixtures): each fact level is a reference that binds ONE live
entry level (positional for on-chart references, price-match for
priced ones with an honest unmatched note), partial cancels keep the
deal ANNOUNCED/open with the remaining blueprint (O22), withdrawal
(021's conditions unchanged) only when the binding empties the
blueprint; plus the take-side guards (Part B pins only — the O9
next-Take binding, the empty-ladder no-op note of 8776) and the
corpus-level guard that every cancel site's application note keeps
its pre-binding shape byte-identically (the zero-delta contract: the
measured corpus has binding == full cancel at every site —
skipif'd off hosts that do not carry the export).
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.facts import FactKind, InterpretedFact, Level, Side
from analyst.domain.engine import DealAction, DealLedger, DealStatus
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


def _cancel(
    message_id: int,
    deal_id: str,
    levels: tuple[Level, ...] = (Level(None, True, "entry"),),
) -> InterpretedFact:
    return _fact(message_id, FactKind.ENTRY_CANCEL, deal_id=deal_id, levels=levels)


def _ledger(*facts: InterpretedFact) -> DealLedger:
    return DealLedger.build(list(facts))


# -- the binding (constructed facts) ---------------------------------------


def test_partial_cancel_keeps_the_deal_open() -> None:
    # Case 1 (O22): a pending 2-level ANNOUNCED deal, a bound cancel
    # with ONE on-chart reference — one level remains, the deal stays
    # ANNOUNCED, no withdrawal, the honest remainder note.
    ledger = _ledger(
        _announce(
            1, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
        _cancel(2, "a_l_1", levels=(Level(None, True, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ANNOUNCED
    assert state.withdrawn is None
    assert state.entry_levels == (Level(None, True, "entry"),)
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == "cancelled 1 pending level(s); 1 pending level(s) remain"


def test_full_cancel_with_all_references_withdraws() -> None:
    # Case 2: a 2-level pending deal, a bound cancel with TWO
    # references — the binding empties the blueprint: WITHDRAWN, the
    # record, the WITHDRAW application (021's conditions unchanged).
    ledger = _ledger(
        _announce(
            1, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
        _cancel(
            2, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.withdrawn == (2, _TIME)
    assert state.closed is None
    assert state.entry_levels == ()
    app = ledger.applications[-1]
    assert app.action is DealAction.WITHDRAW
    assert app.note == (
        "cancelled 2 pending level(s); withdrawn (never activated)"
    )


def test_priced_reference_binds_the_matching_level() -> None:
    # Case 3a: live (100.0, 200.0), a priced reference 200.0 — only
    # the 200 level goes; the deal stays open with the 100 blueprint.
    ledger = _ledger(
        _announce(
            1,
            "a_l_1",
            levels=(Level(100.0, False, "entry"), Level(200.0, False, "entry")),
        ),
        _cancel(2, "a_l_1", levels=(Level(200.0, False, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ANNOUNCED
    assert state.withdrawn is None
    assert state.entry_levels == (Level(100.0, False, "entry"),)
    app = ledger.applications[-1]
    assert app.note == "cancelled 1 pending level(s); 1 pending level(s) remain"


def test_unmatched_priced_reference_notes_and_keeps_levels() -> None:
    # Case 3b: a priced reference no live level carries (300.0) —
    # removed 0, the honest unmatched note, the deal unchanged.
    ledger = _ledger(
        _announce(
            1,
            "a_l_1",
            levels=(Level(100.0, False, "entry"), Level(200.0, False, "entry")),
        ),
        _cancel(2, "a_l_1", levels=(Level(300.0, False, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ANNOUNCED
    assert state.withdrawn is None
    assert state.entry_levels == (
        Level(100.0, False, "entry"),
        Level(200.0, False, "entry"),
    )
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == (
        "cancelled 0 pending level(s); 2 pending level(s) remain; "
        "1 unmatched level reference(s)"
    )


def test_more_references_than_live_levels_still_withdraws() -> None:
    # Case 4: R=2 on-chart references over L=1 live level — the
    # surplus binds nothing (no unmatched note for on-chart refs),
    # the one live level goes, the remainder is empty: the withdrawal
    # fires, the note names the ONE removed level.
    ledger = _ledger(
        _announce(1, "a_l_1", levels=(Level(None, True, "entry"),)),
        _cancel(
            2, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.WITHDRAWN
    assert state.withdrawn == (2, _TIME)
    assert state.entry_levels == ()
    app = ledger.applications[-1]
    assert app.action is DealAction.WITHDRAW
    assert app.note == (
        "cancelled 1 pending level(s); withdrawn (never activated)"
    )


def test_equal_on_chart_levels_cancel_exactly_one() -> None:
    # Case 5 (the equality trap): two EQUAL on-chart live levels, ONE
    # reference — the INDEX binding removes exactly one, the other
    # stays (an equality removal would drop both).
    ledger = _ledger(
        _announce(
            1, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
        _cancel(2, "a_l_1", levels=(Level(None, True, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ANNOUNCED
    assert state.withdrawn is None
    assert len(state.entry_levels) == 1
    assert state.entry_levels == (Level(None, True, "entry"),)
    app = ledger.applications[-1]
    assert app.note == "cancelled 1 pending level(s); 1 pending level(s) remain"


def test_stub_zero_live_cancel_note_is_byte_identical() -> None:
    # Case 6 (the 8706 corpus shape): the ENTRY_CANCEL itself creates
    # the never-announced stub (zero live levels, one on-chart
    # reference) — «cancelled 0», byte-identical, no withdrawal.
    ledger = _ledger(_cancel(1, "wlfi_l_1", levels=(Level(None, True, "entry"),)))
    state = ledger.deals["wlfi_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.never_announced is True
    assert state.withdrawn is None
    assert state.entry_levels == ()
    app = ledger.applications[-1]
    assert app.action is DealAction.CREATE
    assert app.note == "never-announced stub; cancelled 0 pending level(s)"


def test_active_partial_cancel_keeps_status_and_levels() -> None:
    # Case 7: a 2-level ACTIVE deal, a bound cancel with one
    # reference — the status is kept (O17: a cancel is not an entry
    # action), one level remains.
    ledger = _ledger(
        _announce(
            1, "a_l_1", levels=(Level(None, True, "entry"), Level(None, True, "entry"))
        ),
        _fact(2, FactKind.EXIT_PARTIAL, deal_id="a_l_1", share=0.5),
        _cancel(3, "a_l_1", levels=(Level(None, True, "entry"),)),
    )
    state = ledger.deals["a_l_1"]
    assert state.status is DealStatus.ACTIVE
    assert state.withdrawn is None
    assert state.entry_levels == (Level(None, True, "entry"),)
    app = ledger.applications[-1]
    assert app.action is DealAction.REVISE
    assert app.note == "cancelled 1 pending level(s); 1 pending level(s) remain"


# -- the take side (Part B pins: O9 next-Take binding, 8776 no-op) ---------


def _take_cancel(message_id: int, deal_id: str) -> InterpretedFact:
    # The 8776 shape: «первый тейк закрыл вручную» → the TP-cancel
    # tp_change fact (its level IS the text's reference; the note is
    # the cancel marker the ledger's O9 branch counts).
    return _fact(
        message_id,
        FactKind.TP_CHANGE,
        deal_id=deal_id,
        levels=(Level(None, True, "take", note="tp level cancelled, taken at market"),),
    )


def test_take_cancel_on_an_empty_ladder_is_the_o9_noop() -> None:
    # Case 8a (the 8776 corpus shape): a current-mode announcement
    # with NO take levels — the ladder is empty when the manual
    # take-cancel arrives → the honest no-op note, nothing invented.
    ledger = _ledger(
        _announce(1, "cc_l_1", mode="current", levels=()),
        _take_cancel(2, "cc_l_1"),
    )
    state = ledger.deals["cc_l_1"]
    assert state.tp_ladder == ()
    app = ledger.applications[-1]
    assert app.note == "no ladder level to cancel (O9)"


def test_take_cancel_binds_the_next_take_rung() -> None:
    # Case 8b: a populated 2-rung ladder — one cancel fact removes
    # rung[0] (the next Take, the channel's own ordinal); a SECOND
    # cancel fact in another message removes the next rung.
    ledger = _ledger(
        _announce(
            1,
            "a_l_1",
            levels=(
                Level(None, True, "entry"),
                Level(100.0, False, "take"),
                Level(110.0, False, "take"),
            ),
        ),
        _take_cancel(2, "a_l_1"),
        _take_cancel(3, "a_l_1"),
    )
    state = ledger.deals["a_l_1"]
    first = ledger.applications[-2]
    assert first.note == "cancelled first ladder level (O9)"
    second = ledger.applications[-1]
    assert second.note == "cancelled first ladder level (O9)"
    # Two cancels over two rungs — the ladder is empty, both notes
    # name the first (the LIVE first at their own moment).
    assert state.tp_ladder == ()
    # After ONE cancel only rung[0] (100.0) went — the binding is
    # positional on the LIVE ladder, never on the original order.
    ledger_one = _ledger(
        _announce(
            1,
            "a_l_1",
            levels=(
                Level(None, True, "entry"),
                Level(100.0, False, "take"),
                Level(110.0, False, "take"),
            ),
        ),
        _take_cancel(2, "a_l_1"),
    )
    assert [
        rung.level.price for rung in ledger_one.deals["a_l_1"].tp_ladder
    ] == [110.0]


# -- the corpus guard: every cancel site's note keeps its shape ------------


@requires_corpus
def test_corpus_cancel_notes_and_8776_noop_are_unchanged() -> None:
    # The zero-delta contract: the measured corpus satisfies
    # binding == full cancel at every bound site (R == L), so every
    # application note keeps its pre-binding shape byte-identically —
    # the full multiset of entry-cancel notes plus 8776's take-side
    # no-op (the corpus's ONLY take-cancel site).
    observations = tuple(read_export(_CORPUS))
    facts = tuple(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)

    cancel_notes = Counter(
        app.note
        for app in ledger.applications
        if app.kind is FactKind.ENTRY_CANCEL
        and app.deal_id is not None
        and "cancelled" in (app.note or "")
    )
    assert cancel_notes == Counter(
        {
            "cancelled 1 pending level(s)": 6,
            "cancelled 1 pending level(s); withdrawn (never activated)": 2,
            "never-announced stub; cancelled 0 pending level(s)": 1,
            "reopened (remaining unknown); cancelled 1 pending level(s)": 1,
        }
    )

    take_noops = [
        app
        for app in ledger.applications
        if app.kind is FactKind.TP_CHANGE
        and (app.note or "").startswith("no ladder level to cancel")
    ]
    assert len(take_noops) == 1
    assert take_noops[0].message_id == 8776
    assert take_noops[0].deal_id == "cc_l_1"
    assert take_noops[0].note == "no ladder level to cancel (O9)"
