"""Temporal deal ledger: applies interpreted facts to deal state (005 B).

``DealLedger.build`` runs ONE pass over the facts in source order — the
profile's yield order, never re-sorted (O6 interpolation is already
ordered; a ``time=None`` fact keeps its position). Same-message groups
(a message's tp_change facts form one ladder revision — the 006 split
substitution and ordinal revision included; a keep-list message's
negated exit_bulk facts form one keep-set) are collected by a pre-pass
INDEX over the list — grouping, not sorting: facts are applied exactly
in the order given.

Decisions where the spec leaves room (recorded, not guessed):

- O7 bare-ticker resolution is gated on the fact's ``ambiguous_ticker``
  uncertainty: the profile marks every bare-ticker bulk list with it
  (the flag means the target deal is unclear), so a flagged fact is
  recorded untargeted instead of being resolved positionally — exactly
  the spec's recorded outcome for the 9293 market-prose false
  positives. A clean bare ticker resolves to the latest-open deal per
  ticker (tie → greater announcement message id); no open deal →
  untargeted, never silently dropped.
- A keep-list message (negated exit_bulk facts) closes all open deals
  except keep-members — deals named by the negated facts' ``deal_id``
  and every deal of a negated fact's bare ticker (case-insensitive) —
  when the keep-set's side is uniform (006 rule 9: the profile stamps
  the side word — 9277's «все оставшиеся лонги» → long; 8712's tag
  facts carry theirs); side absent or mixed closes every open deal
  regardless of side and flags ``bulk_side_unclear`` in the application
  note (no corpus case after 006). The first negated fact of the
  message fires the close; the others mark keep-members (an orphan
  keep-member reference creates a stub).
- Only stop_out and exit_final set ``remaining_share`` to 0.0 — the
  spec's close rules name those two closers only; an exit_bulk or
  bulk-keep close leaves the remaining share as it stood.
- A closure is (closer, message_id, time) of the LAST closure — a
  post-close engine action reopens first (status ACTIVE, reopened,
  remaining unknown) UNLESS O14 routes it (below), so the
  multi-episode flows keep the final closure (dusk_l_7: closed by
  9090's exit_final after its stop_out; 8714-8716 reopen exactly as
  before).
- O14 (014) — tag reuse, add-ons, whole-position shares. A non-negated
  fact whose deal tag resolves to a CLOSED state routes, in order:
  (1) the continuation map — an earlier fact already routed this tag
  to its economic successor; (2) the successor window — the LATEST
  same-ticker same-side deal announced strictly between the source's
  close and the arriving fact (the map is established here, any fact
  kind qualifies); (3) the closing-pair no-op — a LEVEL kind
  (entry/tp/stop/breakeven) whose deal the SAME message's exit/stop
  fact already closed: recorded as NO_OP, no reopen, no state change
  (8794's entry_change, 9166's tp/stop — «next deal's business»);
  exit kinds NEVER take this branch; (4) reopen — today's behavior
  (8714/8715/8716, 9090). Routed facts record ``applied_deal_id`` and
  the O14 note; the source deal's closed tuple, remaining and takes
  are never touched (btc_l_22 stays closed@8741).
- O14 position accounting: ``position_size_sp`` — the announcement's
  size (O12 default 1 СП), plus add-on purchases; ``increment`` adds,
  ``set_to`` (объём добора, цель) lays N over the base; an unknown
  (stub) position stays unknown with a note. ``remaining_size_sp``
  derives: position × remaining share. 8936 rules over the WHOLE
  accumulated position: btc_l_23 = 3 + 3 = 6 СП, 80% closes 4.8,
  remainder 1.2, take 77690, stop БУ 64330.
- Any action fact whose deal was never announced creates a stub
  (``announced=None``, ``never_announced=True``) and applies — the
  corpus's pre-window deals (btc_l_22, eth_l_19) enter the ledger this
  way. A stub never holds ANNOUNCED: its creating fact applies against
  it, so it starts ACTIVE.
- 006 split substitution (O13a): a same-message tp_change group whose
  levels all carry note ``'split'`` is NOT a plain ladder replace —
  one rung → N rungs of ``rung.share × 1/N`` (None propagates), an
  EMPTY ladder (all five corpus cases — takes never structured) → the
  N rungs installed with the fact shares, flagged 'split of an
  unstructured take (base share unknown)', ≥2 rungs without an
  ordinal → the ladder stays, flagged ``split_target_unclear``.
- 006 ordinal revision: a single-level tp_change whose Level.note
  carries «последний»/«верхний» revises that rung only — the last rung
  / the highest-price rung; ``ordinal_price_unknown`` when the ladder
  prices are None. Without an ordinal and without a split, a
  single-level tp_change keeps the replace semantics.
- ``unknown_remaining`` in the summary counts deals that took a
  share=None take (the remaining share became unknown at that point) —
  a later exit_final/stop_out close still zeroes the field; the take
  history, not the end value, is the honest metric.
- O15 (015) — the automatic post-take BU default, STATE ONLY. A
  negated STOP_SET («без бу») sets ``stop.no_bu_requested``; an
  explicit stop at breakeven («Стоп в БУ») or a BREAKEVEN_MOVE clears
  it (last writer wins). Every non-negated stop statement/move stamps
  ``stop_statement_after_take`` from the application order (a
  statement applied once a take exists is "after the first take").
  The derived ``DealState.stop_at_breakeven_by_default`` and the
  summary's ``auto_breakeven_default_deal_ids`` read the pair —
  nothing here reaches project/serialize: the broker's auto-BU is not
  signal-side action (CONTRACTS §6 explicit-unsupported).
- O16 (016) — redundant closes: ANNOTATE, never suppress. A close for
  an already-closed position is a normal outcome (the consumer treats
  the broker's "nothing to close" as confirmation); the ledger is a
  reconstruction that can drift (O14's lesson), so it may only mark.
  Two carriers, both informational: ``FactApplication
  .remaining_share_before`` (the applied deal's math at emission —
  fact-level exits read it in the projection) and
  ``redundant_close_keys`` ((message, deal) of every closure applied
  while the math already said ``remaining == 0.0`` — the bulk-resolved
  exits read it). Nothing gates, drops or rewrites on either; the
  ledger's state math is untouched by the annotation.
- O17 (017) + O24 (022) — pending cancels: an ENTRY_CANCEL cancels the
  levels the TEXT references — every fact level is a reference that
  binds ONE live ``entry_levels`` entry by INDEX (positional for
  on-chart references, the O9 next-Take pattern applied to pendings;
  price-match for a priced one, an honest unmatched note when no live
  level carries the price), with a ``cancelled N pending level(s)``
  note, and NEVER activates (a cancel is not an entry action; an
  ACTIVE deal keeps its status). Withdrawal fires only when the
  binding EMPTIES the blueprint (the O22/O23 rule below) — the
  blanket clear-all is superseded (a reference-less cancel fact, a
  shape the profile never emits, keeps 017's clear-all), and the
  chart never arbitrates a cancel (drawn-but-cancelled lines are
  irrelevant). An ANNOUNCED deal
  stays ANNOUNCED only when the O22/O23 blueprint rule below does not
  fire. ENTRY_CANCEL is not a level kind (the closing-pair no-op never
  takes it; a post-close cancel routes through the post-close family).
- O22/O23 (021) — withdrawal: a pending (отложка) is the deal's
  blueprint. A bound ENTRY_CANCEL that leaves a never-activated
  deal without levels (ANNOUNCED, pending mode, really announced,
  no stub) moves it to the TERMINAL WITHDRAWN status with the
  ``(message, time)`` withdrawal record — excluded from every open
  set, never closed (``closed`` stays ``None``). An unbound
  non-negated ENTRY_CANCEL («ВСЕ оставшиеся отложки снял», 9001/9046)
  withdraws EVERY live blueprint the ledger itself observes
  (ANNOUNCED ∧ pending mode ∧ announced ∧ live entry levels) — one
  WITHDRAW application names the count, never untargeted; the
  serialized event stays unbound (O23: the ledger applies the set
  semantics, the event targets a set). «пока что» needs no state: a
  withdrawal is terminal for the blueprint, later facts on the
  withdrawn tag take the post-CLOSE family (routing/reopen — the
  withdrawal record is sticky provenance), a real re-place routes
  through the successor window per O14, and a bare re-ANNOUNCE stays
  today's revise without a status reset (the conservative reading).
- The applications log is derived and in-memory only: the ledger is
  recomputed from observations per run, no second history is persisted.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum

from analyst.domain.channel.facts import (
    AMBIGUOUS_TICKER,
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.engine.state import (
    AT_BREAKEVEN_LEVEL_NOTES,
    DealState,
    DealStatus,
    LedgerSummary,
    StopState,
    TakeRecord,
    TpLevel,
)

# Rank floor for announcement-less states in the O7 latest-open pick.
_MIN_TIME = datetime.min.replace(tzinfo=timezone.utc)

_CLOSERS = frozenset(
    {FactKind.STOP_OUT, FactKind.EXIT_FINAL, FactKind.EXIT_BULK}
)

# O14 (014): level kinds — the only kinds eligible for the closing-pair
# no-op (a post-close exit kind with no successor still re-closes).
_LEVEL_KINDS = frozenset(
    {
        FactKind.ENTRY_CHANGE,
        FactKind.TP_CHANGE,
        FactKind.STOP_SET,
        FactKind.BREAKEVEN_MOVE,
    }
)


# O14 (014): a fact's continuation key — (message, kind, source deal).
_FactKey = tuple[int, str, str | None]


def _empty_targets() -> dict[_FactKey, str]:
    """Typed factory (pyright strict: bare ``dict`` stays Unknown)."""
    return {}


class DealAction(StrEnum):
    """What one fact did to the ledger."""

    CREATE = "create"
    REVISE = "revise"
    CLOSE = "close"
    REOPEN = "reopen"
    WITHDRAW = "withdraw"
    NO_OP = "no-op"
    UNTARGETED = "untargeted"


@dataclass(frozen=True)
class FactApplication:
    """One application log entry, one per input fact.

    ``deal_id`` is the SOURCE tag the message carried;
    ``applied_deal_id`` (O14, 014) names the deal the fact was APPLIED
    to when that differs from the source tag — the routed continuation
    target. ``None`` for every non-routed application.

    ``remaining_share_before`` (O16, 016): the APPLIED deal's remaining
    share as the ledger's math held it BEFORE this fact applied — the
    state at emission: after continuation routing, before any mutation
    (the fact's own reopen sets ``None``, its close sets ``0.0``, both
    AFTER the capture). ``None`` when no single deal was applied (a
    fresh announcement, a keep-list's multi-deal close, an untargeted
    or no-op record). Annotation source only: nothing gates, drops or
    rewrites on it.
    """

    message_id: int
    kind: FactKind
    deal_id: str | None
    action: DealAction
    note: str | None = None
    applied_deal_id: str | None = None
    remaining_share_before: float | None = None


@dataclass
class DealLedger:
    """Per-deal state and the application log, built from facts.

    O14 (014) continuation views, built during ``build()``:

    - ``continuation_targets``: (message_id, fact kind, source deal) →
      the APPLIED deal, for routed facts only — the fact arrived under
      a closed tag and continued the economic position on its
      successor.
    - ``post_close_noop_facts``: the keys of the closing-pair no-op'd
      facts — level facts of the SAME message that closed the deal
      (no successor, no continuation): no reopen, no state change.
    """

    deals: Mapping[str, DealState]
    applications: tuple[FactApplication, ...] = ()
    untargeted: tuple[FactApplication, ...] = ()
    continuation_targets: dict[_FactKey, str] = field(
        default_factory=_empty_targets
    )
    post_close_noop_facts: frozenset[_FactKey] = frozenset()
    # O16 (016): (message_id, deal_id) каждого закрытия, применённого
    # к сделке, чья математика уже говорила remaining_share == 0.0
    # (закрывающий факт здесь сам её ещё не обнулял) — источник пометки
    # ledger_redundant_close для bulk-выходов (фактовые читают поле
    # применения). Только аннотация: леджер не гейтит и не подавляет.
    redundant_close_keys: frozenset[tuple[int, str]] = frozenset()

    @classmethod
    def build(cls, facts: Iterable[InterpretedFact]) -> DealLedger:
        """Single pass over the facts in source order (never re-sorted)."""
        fact_list = list(facts)
        engine = _Engine(fact_list)
        engine.run()
        return cls(
            deals=engine.deals,
            applications=tuple(engine.applications),
            untargeted=tuple(
                application
                for application in engine.applications
                if application.action is DealAction.UNTARGETED
            ),
            continuation_targets=dict(engine.continuation_targets),
            post_close_noop_facts=frozenset(engine.post_close_noop_keys),
            redundant_close_keys=frozenset(engine.redundant_close_keys),
        )

    def summary(self) -> LedgerSummary:
        """The integrator corpus-check counts, computed from the state."""
        closures = [
            state.closed
            for state in self.deals.values()
            if state.status is DealStatus.CLOSED and state.closed is not None
        ]
        by_closer = Counter(closure[0] for closure in closures)
        # O22/O23 (021): the terminal-withdrawn population at the end of
        # the stream (a withdrawn-then-reopened deal lives in its state).
        withdrawn_ids = tuple(
            sorted(
                state.deal_id
                for state in self.deals.values()
                if state.status is DealStatus.WITHDRAWN
            )
        )
        return LedgerSummary(
            deals_total=len(self.deals),
            announced_deals=sum(
                1 for state in self.deals.values() if not state.never_announced
            ),
            never_announced_deals=sum(
                1 for state in self.deals.values() if state.never_announced
            ),
            re_announced_deals=sum(
                1 for state in self.deals.values() if state.re_announced
            ),
            closed_total=len(closures),
            closed_bulk_keep=by_closer.get("bulk_keep", 0),
            closed_exit_bulk=by_closer.get("exit_bulk", 0),
            closed_exit_final=by_closer.get("exit_final", 0),
            closed_stop_out=by_closer.get("stop_out", 0),
            open_deal_ids=tuple(
                sorted(
                    state.deal_id
                    for state in self.deals.values()
                    if state.status
                    not in (DealStatus.CLOSED, DealStatus.WITHDRAWN)
                )
            ),
            untargeted_count=len(self.untargeted),
            unknown_remaining_deal_ids=tuple(
                sorted(
                    state.deal_id
                    for state in self.deals.values()
                    if any(take.share is None for take in state.takes)
                )
            ),
            unprocessed_message_ids=tuple(
                sorted(
                    {
                        application.message_id
                        for application in self.applications
                        if application.kind is FactKind.UNPROCESSED
                    }
                )
            ),
            auto_breakeven_default_deal_ids=tuple(
                sorted(
                    state.deal_id
                    for state in self.deals.values()
                    if state.stop_at_breakeven_by_default
                )
            ),
            withdrawn_total=len(withdrawn_ids),
            withdrawn_deal_ids=withdrawn_ids,
        )


def _state_ticker(fact: InterpretedFact) -> str:
    """Lower-cased matching ticker: the fact's own, else the deal tag's."""
    if fact.ticker is not None:
        return fact.ticker.lower()
    return fact.deal_id.partition("_")[0].lower() if fact.deal_id else ""


def _announce_key(state: DealState) -> tuple[bool, datetime, int]:
    """O7 rank: latest announcement time, tie → greater message id.

    A stub (never announced) or a ``time=None`` announcement ranks below
    every dated announcement; among them the first in ledger order wins.
    """
    if state.announced is None:
        return (False, _MIN_TIME, 0)
    announced_time = state.announced[1]
    if announced_time is None:
        return (False, _MIN_TIME, state.announced[0])
    return (True, announced_time, state.announced[0])


def _announcement_levels(
    fact: InterpretedFact,
) -> tuple[tuple[Level, ...], tuple[TpLevel, ...], bool]:
    """(entry levels, ladder, deferred) from an announcement's levels."""
    entry = tuple(level for level in fact.levels if level.role == "entry")
    ladder: list[TpLevel] = []
    deferred = False
    for level in fact.levels:
        if level.role != "take":
            continue
        if level.note is not None and "deferred" in level.note:
            deferred = True
            continue
        ladder.append(TpLevel(level, fact.share, fact.share_verbatim))
    return entry, tuple(ladder), deferred


class _Engine:
    """The single-pass builder (internal; see the module docstring)."""

    def __init__(self, facts: list[InterpretedFact]) -> None:
        self.facts = facts
        self.deals: dict[str, DealState] = {}
        self.applications: list[FactApplication] = []
        # O14 (014): continuation routing state.
        # _continuation: source deal → applied (successor) deal, the
        # established map (8804 routes btc_l_22 → btc_l_23; every later
        # fact under btc_l_22 follows the map).
        self._continuation: dict[str, str] = {}
        # Per-fact view: (message_id, kind, source deal) → applied deal.
        self.continuation_targets: dict[tuple[int, str, str | None], str] = {}
        # Keys of the closing-pair no-op'd facts (case 3 of the routing).
        self.post_close_noop_keys: set[tuple[int, str, str | None]] = set()
        # (message_id, deal_id) of every closure applied while the
        # applied deal's own math already said remaining == 0.0 (O16,
        # 016 — the redundant-close annotation source).
        self.redundant_close_keys: set[tuple[int, str]] = set()
        # (message_id, deal_id) of every closure, in processing order —
        # the closing-pair check reads it AFTER the closing fact ran.
        self._closed_in_message: set[tuple[int, str]] = set()

    def run(self) -> None:
        tp_groups: dict[tuple[int, str | None], list[int]] = {}
        keep_groups: dict[int, list[int]] = {}
        for index, fact in enumerate(self.facts):
            if fact.kind is FactKind.TP_CHANGE and not fact.negated:
                tp_groups.setdefault((fact.message_id, fact.deal_id), []).append(
                    index
                )
            elif fact.kind is FactKind.EXIT_BULK and fact.negated:
                keep_groups.setdefault(fact.message_id, []).append(index)
        fired_keep: set[int] = set()
        for index, fact in enumerate(self.facts):
            self._apply(fact, index, tp_groups, keep_groups, fired_keep)

    # -- dispatch ---------------------------------------------------------

    def _apply(
        self,
        fact: InterpretedFact,
        index: int,
        tp_groups: dict[tuple[int, str | None], list[int]],
        keep_groups: dict[int, list[int]],
        fired_keep: set[int],
    ) -> None:
        kind = fact.kind
        if kind is FactKind.DEAL_ANNOUNCED:
            self._announce(fact)
        elif kind in (FactKind.COMMENTARY, FactKind.CHANNEL_META, FactKind.UNPROCESSED):
            note = "unparsed message (O4)" if kind is FactKind.UNPROCESSED else None
            self._record(fact, DealAction.NO_OP, note)
        elif kind is FactKind.EXIT_BULK and fact.negated:
            self._keep_list(fact, keep_groups, fired_keep)
        elif fact.deal_id is None:
            if kind is FactKind.EXIT_BULK:
                self._o7_resolve(fact)
            elif kind is FactKind.ENTRY_CANCEL and not fact.negated:
                # O23 (021): a bulk cancel without a deal tag withdraws
                # every live blueprint — the ledger resolves the set
                # from its own observed state, never from nicknames.
                self._bulk_withdraw(fact)
            elif fact.negated:
                self._record(fact, DealAction.NO_OP, "negated: no deal")
            else:
                self._record(fact, DealAction.UNTARGETED, None)
        else:
            self._action(fact, index, tp_groups)

    # -- announcements ----------------------------------------------------

    def _announce(self, fact: InterpretedFact) -> None:
        if fact.deal_id is None:
            self._record(fact, DealAction.NO_OP, "announcement without a deal id")
            return
        # O14: the announcement is the base rung of the position —
        # stated size, else the O12 standard 1 СП.
        base_size = float(fact.size_sp) if fact.size_sp is not None else 1.0
        state = self.deals.get(fact.deal_id)
        if state is None:
            state = DealState(
                deal_id=fact.deal_id,
                ticker=_state_ticker(fact),
                side=fact.side,
                timeframe=fact.timeframe,
                mode=fact.mode,
                status=DealStatus.ANNOUNCED,
                announced=(fact.message_id, fact.time),
                position_size_sp=base_size,
            )
            state.entry_levels, state.tp_ladder, state.tp_deferred = (
                _announcement_levels(fact)
            )
            self.deals[fact.deal_id] = state
            self._record(fact, DealAction.CREATE, None)
            return
        if state.never_announced:
            # A stub's first real announcement becomes the first
            # announcement; the already-applied facts stay applied.
            state.announced = (fact.message_id, fact.time)
            state.never_announced = False
            state.position_size_sp = base_size
            state.entry_levels, state.tp_ladder, state.tp_deferred = (
                _announcement_levels(fact)
            )
            if fact.mode is not None:
                state.mode = fact.mode
            if fact.timeframe is not None:
                state.timeframe = fact.timeframe
            self._record(
                fact,
                DealAction.CREATE,
                "announcement of a never-announced stub",
                remaining_share_before=state.remaining_share,
            )
            return
        # Re-announce: recorded, flagged; no state reset.
        state.re_announced = True
        if fact.mode is not None:
            state.mode = fact.mode
        if fact.timeframe is not None:
            state.timeframe = fact.timeframe
        self._record(
            fact,
            DealAction.REVISE,
            "re-announce",
            remaining_share_before=state.remaining_share,
        )

    # -- action facts -----------------------------------------------------

    def _action(
        self,
        fact: InterpretedFact,
        index: int,
        tp_groups: dict[tuple[int, str | None], list[int]],
    ) -> None:
        state = self.deals.get(fact.deal_id or "")
        created = False
        if state is None:
            state = self._stub(fact)
            created = True
        if fact.negated:
            # O3: a negated stop fact records the stay; a negated exit
            # is a keep-list member — no take, no state change.
            if fact.kind is FactKind.STOP_SET:
                # O15 (015): «без бу» — the channel asked to keep the
                # stop away from breakeven; stands until an explicit
                # BU statement clears it (last writer wins).
                state.stop.no_bu_requested = True
            note = (
                "stop stays (no BU move)"
                if fact.kind is FactKind.STOP_SET
                else "negated: no application"
            )
            self._record(
                fact,
                DealAction.CREATE if created else DealAction.NO_OP,
                note,
                remaining_share_before=state.remaining_share,
            )
            return
        notes: list[str] = []
        if created:
            notes.append("never-announced stub")
        routed_to: str | None = None
        if state.status in (DealStatus.CLOSED, DealStatus.WITHDRAWN):
            # O14 (014): a fact under a closed tag continues the
            # economic position — map, successor window, closing-pair
            # no-op, else today's reopen. O22/O23 (021): a WITHDRAWN
            # source takes the same family (a withdrawal is terminal
            # for the blueprint; the record is sticky provenance).
            target = self._post_close_route(fact, state, notes)
            if target is None:
                self.post_close_noop_keys.add(
                    (fact.message_id, fact.kind.value, fact.deal_id)
                )
                self._record(
                    fact,
                    DealAction.NO_OP,
                    f"post-close {fact.kind.value}: "
                    "next deal's business, no reopen (O14)",
                )
                return
            if target is not state:
                routed_to = target.deal_id
                self.continuation_targets[
                    (fact.message_id, fact.kind.value, fact.deal_id)
                ] = routed_to
                state = target
        # O16 (016): доля остатка ПРИМЕНЁННОЙ сделки до факта —
        # после роутинга (у преемника своя математика), до мутаций:
        # reopen обнулит её в None, закрытие — в 0.0, оба после снятия.
        remaining_before = state.remaining_share
        reopened = False
        withdrew = False
        if state.status in (DealStatus.CLOSED, DealStatus.WITHDRAWN):
            # Post-close/withdrawn engine action: reopen, then apply
            # (the withdrawn record stays — provenance, like reopened).
            state.status = DealStatus.ACTIVE
            state.reopened = True
            state.remaining_share = None
            reopened = True
            notes.append("reopened (remaining unknown)")
        kind = fact.kind
        action = DealAction.REVISE
        if kind is FactKind.TP_CHANGE:
            self._tp_revision(fact, index, state, tp_groups, notes)
        elif kind is FactKind.ENTRY_CHANGE:
            new_levels = tuple(level for level in fact.levels if level.role == "entry")
            if state.entry_levels and new_levels:
                notes.append(f"supersedes {len(state.entry_levels)} pending level(s)")
            state.entry_levels = new_levels
            self._activate(state)
        elif kind is FactKind.ENTRY_CANCEL:
            # O17 (017) + O24 (022): «снял/убрал отложку» — cancel-only:
            # the pending levels go, NO _activate (a cancel is not an
            # entry action; an ACTIVE deal keeps its status). O24 makes
            # the cancel TEXT-AUTHORITATIVE and BINDING: the fact's
            # levels are the TEXT's level references — each binds ONE
            # live pending level by INDEX (never equality: two on-chart
            # levels compare equal, an equality removal would drop
            # both): a priced reference binds the first not-yet-bound
            # live level at that price (no such level → the reference
            # is unmatched, counted and noted); an on-chart reference
            # binds the first not-yet-bound live level (positional —
            # the O9 next-Take pattern applied to pendings); surplus
            # references bind nothing (a stub's «cancelled 0» stays
            # honest). Only the BOUND levels go — the blanket clear-all
            # is superseded; the chart NEVER arbitrates a cancel.
            # A deal that re-places later (dusk_l_4: cancel@8716 →
            # «вернул отложку» @8732) re-places and activates through
            # ENTRY_CHANGE.
            live = state.entry_levels
            if not fact.levels:
                # A bound cancel with NO level reference at all — a
                # shape the profile never emits (every real cancel
                # fact carries its reference, one Level per fact):
                # the text cancelled the pending as a whole, 017's
                # blanket clear-all stands.
                state.entry_levels = ()
                notes.append(f"cancelled {len(live)} pending level(s)")
            else:
                bound: set[int] = set()
                unmatched = 0
                for ref in fact.levels:
                    if ref.price is not None:
                        match = next(
                            (
                                position
                                for position, level in enumerate(live)
                                if position not in bound and level.price == ref.price
                            ),
                            None,
                        )
                        if match is None:
                            unmatched += 1
                        else:
                            bound.add(match)
                    else:
                        position = next(
                            (free for free in range(len(live)) if free not in bound),
                            None,
                        )
                        if position is not None:
                            bound.add(position)
                state.entry_levels = tuple(
                    level
                    for position, level in enumerate(live)
                    if position not in bound
                )
                notes.append(f"cancelled {len(bound)} pending level(s)")
                if state.entry_levels:
                    notes.append(f"{len(state.entry_levels)} pending level(s) remain")
                if unmatched:
                    notes.append(f"{unmatched} unmatched level reference(s)")
            if (
                not state.entry_levels
                and state.status is DealStatus.ANNOUNCED
                and state.mode == "pending"
                and not state.never_announced
            ):
                # O22 (021): the binding emptied the blueprint and the
                # deal never activated — the withdrawal is TERMINAL.
                # Withdrawal is not a closure (closed stays None) and
                # touches no other state; a later fact reopens through
                # the post-close family. A partial cancel (O22) leaves
                # the deal ANNOUNCED with the remaining blueprint.
                state.status = DealStatus.WITHDRAWN
                state.withdrawn = (fact.message_id, fact.time)
                withdrew = True
                notes.append("withdrawn (never activated)")
        elif kind is FactKind.BREAKEVEN_MOVE:
            level = fact.levels[0] if fact.levels else None
            if level is None:
                # Never invent a price: the chart carries the level.
                level = Level(price=None, on_chart=True, role="stop", note="бу")
            state.stop = StopState(
                level=level,
                deferred=state.stop.deferred,
                breakeven=True,
                # O15 (015): an explicit BU move clears «без бу».
                no_bu_requested=False,
            )
            # O15 (015): the statement's position vs the first take
            # (the application order — takes never shrink).
            state.stop_statement_after_take = bool(state.takes)
            self._activate(state)
        elif kind is FactKind.STOP_SET:
            level = next(
                (item for item in fact.levels if item.role == "stop"),
                fact.levels[0] if fact.levels else None,
            )
            if level is not None:
                # «stop deferred» note (004): no level exists yet — the
                # note is the honesty carrier; a real stop clears it.
                deferred = level.note is not None and "deferred" in level.note
                # O15 (015): an explicit stop AT breakeven («Стоп в
                # БУ») clears «без бу»; any other statement leaves the
                # suppression standing (last writer wins).
                no_bu = (
                    False
                    if level.note in AT_BREAKEVEN_LEVEL_NOTES
                    else state.stop.no_bu_requested
                )
                state.stop = StopState(
                    level=level,
                    deferred=deferred,
                    breakeven=state.stop.breakeven,
                    no_bu_requested=no_bu,
                )
            # O15 (015): the statement's position vs the first take.
            state.stop_statement_after_take = bool(state.takes)
            self._activate(state)
        elif kind is FactKind.STOP_OUT:
            self._close(state, "stop_out", fact)
            state.remaining_share = 0.0
            action = DealAction.CLOSE
        elif kind is FactKind.EXIT_PARTIAL:
            self._take(fact, state, notes)
        elif kind is FactKind.EXIT_FINAL:
            self._close(state, "exit_final", fact)
            state.remaining_share = 0.0
            action = DealAction.CLOSE
        elif kind is FactKind.EXIT_BULK:
            self._close(state, "exit_bulk", fact)
            action = DealAction.CLOSE
        elif kind is FactKind.SIZE_OVERRIDE:
            if fact.size_sp is not None:
                state.size_directive = fact.size_sp
                self._addon_size(fact, state, notes)
            else:
                notes.append("size directive recorded without a value")
            self._activate(state)
        elif kind is FactKind.SIZE_REPORT:
            if fact.size_sp is not None:
                state.size_report = fact.size_sp
            else:
                notes.append("size report recorded without a value")
            self._activate(state)
        elif kind is FactKind.CORRECTION:
            state.corrected = True
            notes.append("correction recorded (no retroactive rewrite)")
            self._activate(state)
        if reopened and action is not DealAction.CLOSE:
            action = DealAction.REOPEN
        if withdrew and action is not DealAction.CLOSE:
            # O22 (021): the application logs the withdrawal itself
            # (mutually exclusive with reopen/create by the guards —
            # a reopened or stubbed cancel never withdraws).
            action = DealAction.WITHDRAW
        if created and action is not DealAction.CLOSE:
            # The fact brought a never-announced deal into the ledger.
            action = DealAction.CREATE
        self._record(
            fact, action, "; ".join(notes) if notes else None, routed_to,
            remaining_before,
        )

    def _post_close_route(
        self,
        fact: InterpretedFact,
        state: DealState,
        notes: list[str],
    ) -> DealState | None:
        """O14 (014): where a fact on a CLOSED/WITHDRAWN deal applies.

        Returns the state the fact is applied to (the source itself
        when the old reopen path fires), or ``None`` for the
        closing-pair no-op. Order: the continuation map → the successor
        window (establishes the map) → the closing-pair no-op (level
        kinds only) → reopen, exactly today's behavior. O22 (021): a
        WITHDRAWN source runs the same family — its window boundary is
        the withdrawal message, and the closing-pair no-op never fires
        (a withdrawal adds no ``_closed_in_message`` key).
        """
        current = state
        seen: set[str] = set()
        while (
            current.status in (DealStatus.CLOSED, DealStatus.WITHDRAWN)
            and current.deal_id not in seen
        ):
            seen.add(current.deal_id)
            # 1. Continuation map hit: an earlier fact already routed
            # this tag — follow it. A mapped target that is itself
            # CLOSED follows its own post-close rules (the loop walks
            # onward; unexercised in the corpus).
            mapped = self._continuation.get(current.deal_id)
            if mapped is not None:
                target = self.deals.get(mapped)
                if target is not None and target is not current:
                    current = target
                    continue
            # 2. Successor window — establishes the map: the latest
            # same-ticker same-side deal announced strictly between
            # the close and this fact (any fact kind qualifies — an
            # add-on, an exit, a level fact all continue the position).
            successor = self._successor(fact, current)
            if successor is not None:
                self._continuation[current.deal_id] = successor.deal_id
                notes.append(
                    f"O14 continuation: {current.deal_id} → {successor.deal_id}"
                )
                current = successor
                continue
            # 3. Closing-pair no-op: a LEVEL kind after the SAME
            # message's exit/stop fact closed the deal — the next
            # deal's business, no reopen. Exit kinds never take this
            # branch (9090's exit_final re-closes as before).
            if fact.kind in _LEVEL_KINDS and (
                fact.message_id, current.deal_id
            ) in self._closed_in_message:
                return None
            # 4. Reopen the current state — today's behavior.
            return current
        return current

    def _successor(
        self, fact: InterpretedFact, state: DealState
    ) -> DealState | None:
        """O14: the latest same-ticker same-side deal in the window.

        The window is strict: the successor's announcement is AFTER the
        source's close message and BEFORE the arriving fact's message —
        announced before the close or after the fact does not count.
        O22 (021): a WITHDRAWN source's boundary is its withdrawal
        message (``closed`` is None there) — the re-place pattern
        continues through this window exactly like a closed tag.
        """
        if state.closed is not None:
            boundary_id = state.closed[1]
        elif state.withdrawn is not None:
            boundary_id = state.withdrawn[0]
        else:
            return None
        ranked: list[tuple[int, DealState]] = []
        for candidate in self.deals.values():
            announced = candidate.announced
            if (
                announced is not None
                and candidate.deal_id != state.deal_id
                and candidate.ticker == state.ticker
                and candidate.side == state.side
                and boundary_id < announced[0] < fact.message_id
            ):
                ranked.append((announced[0], candidate))
        if not ranked:
            return None
        return max(ranked, key=lambda pair: pair[0])[1]

    def _addon_size(
        self, fact: InterpretedFact, state: DealState, notes: list[str]
    ) -> None:
        """O14 (014): add-on purchases accumulate into the position.

        ``increment`` («доберу еще на 3 СП») adds its N to the known
        position; ``set_to`` («объем добора до 3 СП») names the
        добор-volume target. A stub's unknown position stays unknown
        (never invented) — the note says so. SIZE facts without add-on
        semantics (O12 reductions, reports) never touch the size.
        """
        if fact.size_semantics not in ("increment", "set_to"):
            return
        if fact.size_sp is None:
            return
        if state.position_size_sp is None:
            notes.append(f"add-on {fact.size_sp} СП on unknown position size")
            return
        # Путь set_to на известной позиции неиспробован (в корпусе нет):
        # заявленная цель объёма добора N ложится поверх базовой
        # позиции — base + N, как и добавка.
        total = state.position_size_sp + float(fact.size_sp)
        state.position_size_sp = total
        shown = int(total) if total.is_integer() else total
        notes.append(f"add-on +{fact.size_sp} СП → {shown} СП")

    def _tp_revision(
        self,
        fact: InterpretedFact,
        index: int,
        state: DealState,
        tp_groups: dict[tuple[int, str | None], list[int]],
        notes: list[str],
    ) -> None:
        """All tp_change facts of one message form ONE ladder revision.

        006 shapes beside the plain replace: a split group (every level
        note 'split') performs the O13a substitution; a single-level
        ordinal fact (note «последний»/«верхний») revises one rung only.

        O24 (022) pins the take-cancel side: a text take-cancel binds
        to the deal's NEXT Take — the ladder's first rung, the
        channel's own ordinal («первый тейк» = next Take per O9). The
        chart NEVER arbitrates a cancel: its drawn lines never
        nominate the binding target (8776's three green lines carry
        no authority). An empty ladder keeps the honest ``no ladder
        level to cancel (O9)`` note — 8776, the corpus's only
        take-cancel site, exercises exactly that no-op.
        """
        group_indices = tp_groups.get((fact.message_id, fact.deal_id), [index])
        if group_indices[0] != index:
            notes.append("same-message ladder revision")
            return
        group_facts = [self.facts[group_index] for group_index in group_indices]
        levels = [
            level for group_fact in group_facts for level in group_fact.levels
        ]
        if levels and all(level.note == "split" for level in levels):
            self._split_substitution(state, group_facts, notes)
            self._activate(state)
            return
        if (
            len(group_facts) == 1
            and len(levels) == 1
            and levels[0].note in ("последний", "верхний")
        ):
            self._ordinal_revision(state, group_facts[0], levels[0], notes)
            self._activate(state)
            return
        plain: list[TpLevel] = []
        deferred = False
        cancels = 0
        for group_index in group_indices:
            group_fact = self.facts[group_index]
            for level in group_fact.levels:
                if level.note is not None and "tp deferred" in level.note:
                    deferred = True
                elif level.note is not None and "tp level cancelled" in level.note:
                    cancels += 1
                else:
                    plain.append(
                        TpLevel(level, group_fact.share, group_fact.share_verbatim)
                    )
        old_ladder = state.tp_ladder
        if deferred:
            # O3 «без тейка»/«tp deferred»: no level exists yet.
            state.tp_ladder = ()
            state.tp_deferred = True
            notes.append("tp deferred")
        elif plain:
            state.tp_ladder = tuple(plain)
            state.tp_deferred = False
            if old_ladder:
                notes.append(f"supersedes {len(old_ladder)}-level ladder")
        elif cancels:
            # O9 + O24 (022): the closed level is cancelled — remove
            # the FIRST ladder level per cancellation fact (the
            # next-Take binding: «первый тейк» = the ladder's first
            # rung, the channel's own ordinal). The chart never
            # arbitrates a cancel — its drawn lines never nominate the
            # binding target (8776's three green lines carry no
            # authority); an empty ladder keeps the honest no-op note.
            removed = 0
            for _ in range(cancels):
                if state.tp_ladder:
                    state.tp_ladder = state.tp_ladder[1:]
                    removed += 1
            if removed == 0:
                notes.append("no ladder level to cancel (O9)")
            elif removed == 1:
                notes.append("cancelled first ladder level (O9)")
            else:
                notes.append(f"cancelled first {removed} ladder levels (O9)")
        else:
            state.tp_ladder = ()
            if old_ladder:
                notes.append(f"supersedes {len(old_ladder)}-level ladder")
        self._activate(state)

    def _split_substitution(
        self,
        state: DealState,
        group_facts: list[InterpretedFact],
        notes: list[str],
    ) -> None:
        """O13a (006): a split group reshapes ONE take into N rungs.

        The share is rung-relative — each new rung takes ``1/N`` of the
        split take's own share (``None`` propagates, never invented):
        - ladder has exactly ONE rung → the rung is replaced by the N
          split rungs;
        - ladder EMPTY (takes never structured) → the N rungs are
          installed with their fact shares, the application note flags
          the unstructured split;
        - ladder has ≥2 rungs and the split names no ordinal → the
          ladder stays, flagged ``split_target_unclear`` (recorded gap).
        """
        pairs = [
            (group_fact, level)
            for group_fact in group_facts
            for level in group_fact.levels
        ]
        old_ladder = state.tp_ladder
        if len(old_ladder) == 1:
            rung = old_ladder[0]
            share = rung.share * (1 / len(pairs)) if rung.share is not None else None
            state.tp_ladder = tuple(
                TpLevel(level, share, group_fact.share_verbatim)
                for group_fact, level in pairs
            )
            state.tp_deferred = False
            notes.append(f"split: 1 rung replaced by {len(pairs)} (rung-relative)")
        elif not old_ladder:
            state.tp_ladder = tuple(
                TpLevel(level, group_fact.share, group_fact.share_verbatim)
                for group_fact, level in pairs
            )
            state.tp_deferred = False
            notes.append("split of an unstructured take (base share unknown)")
        else:
            notes.append("split_target_unclear")

    def _ordinal_revision(
        self,
        state: DealState,
        fact: InterpretedFact,
        level: Level,
        notes: list[str],
    ) -> None:
        """006: an ordinal tp_change revises ONE rung, not the ladder.

        «последний» → the last rung; «верхний» → the highest-price rung
        (``ordinal_price_unknown`` when the ladder prices are None —
        never invented, the ladder stays). An ordinal fact on an empty
        ladder installs its level (nothing to select from).
        """
        old_ladder = state.tp_ladder
        if not old_ladder:
            state.tp_ladder = (TpLevel(level, fact.share, fact.share_verbatim),)
            state.tp_deferred = False
            notes.append("ordinal move on an empty ladder: installed as the only rung")
            return
        if level.note == "последний":
            target = len(old_ladder) - 1
            notes.append("ordinal move: revised the last rung")
        else:
            prices = [rung.level.price for rung in old_ladder]
            if any(price is None for price in prices):
                notes.append("ordinal_price_unknown")
                return
            priced = [
                (price, position)
                for position, price in enumerate(prices)
                if price is not None
            ]
            target = max(priced)[1]
            notes.append("ordinal move: revised the highest-price rung")
        rung = old_ladder[target]
        state.tp_ladder = (
            old_ladder[:target]
            + (TpLevel(level, rung.share, rung.share_verbatim),)
            + old_ladder[target + 1 :]
        )

    def _take(self, fact: InterpretedFact, state: DealState, notes: list[str]) -> None:
        """A take with the O2 accounting (rule 7)."""
        old = state.remaining_share
        scope = fact.share_scope
        if fact.share is None:
            consumed = None
            state.remaining_share = None
            notes.append("take without a share: remaining unknown")
        else:
            if scope == "of_remainder":
                consumed = None if old is None else old * fact.share
            elif scope == "all_remainder":
                consumed = old
            else:
                consumed = fact.share
            if old is None:
                # No math on unknown; the take still stands recorded.
                state.remaining_share = None
                notes.append("remaining unknown: no math")
            else:
                leftover = old - (consumed if consumed is not None else old)
                if leftover < 0:
                    state.remaining_share = 0.0
                    notes.append("over_closed: remaining clamped at 0")
                else:
                    state.remaining_share = leftover
        state.takes = state.takes + (
            TakeRecord(
                message_id=fact.message_id,
                time=fact.time,
                share=fact.share,
                share_verbatim=fact.share_verbatim,
                share_scope=scope,
                consumed=consumed,
            ),
        )
        self._activate(state)

    # -- bulk exits -------------------------------------------------------

    def _o7_resolve(self, fact: InterpretedFact) -> None:
        """Bare-ticker bulk exit → latest-open deal per ticker (O7)."""
        if AMBIGUOUS_TICKER in fact.uncertainty:
            # The profile flagged the target deal unclear (every
            # bare-ticker list of this channel carries the flag): the
            # fact is recorded untargeted, never positionally resolved.
            self._record(
                fact, DealAction.UNTARGETED, "bulk ticker flagged ambiguous"
            )
            return
        ticker = (fact.ticker or "").lower()
        candidates = [
            state
            for state in self.deals.values()
            if state.ticker == ticker
            # O22 (021): a withdrawn blueprint is not an open deal.
            and state.status
            not in (DealStatus.CLOSED, DealStatus.WITHDRAWN)
        ]
        if not candidates:
            self._record(fact, DealAction.UNTARGETED, "no open deal for ticker")
            return
        target = max(candidates, key=_announce_key)
        # O16 (016): доля остатка выбранной сделки до закрытия.
        remaining_before = target.remaining_share
        self._close(target, "exit_bulk", fact)
        self._record(
            fact,
            DealAction.CLOSE,
            "O7 latest-open resolution by ticker",
            remaining_share_before=remaining_before,
        )

    def _keep_list(
        self,
        fact: InterpretedFact,
        keep_groups: dict[int, list[int]],
        fired_keep: set[int],
    ) -> None:
        """«Вышел из всех, кроме …» — close all open deals but the keeps."""
        message_id = fact.message_id
        group_facts = [self.facts[i] for i in keep_groups[message_id]]
        if message_id not in fired_keep:
            fired_keep.add(message_id)
            keep_deals = {
                group_fact.deal_id
                for group_fact in group_facts
                if group_fact.deal_id is not None
            }
            keep_tickers = {
                (group_fact.ticker or "").lower()
                for group_fact in group_facts
                if group_fact.ticker is not None
            }
            sides = [group_fact.side for group_fact in group_facts]
            uniform_side: Side | None = None
            if sides and all(side is not None and side == sides[0] for side in sides):
                uniform_side = sides[0]
            closed_count = 0
            for state in self.deals.values():
                # O22 (021): a withdrawn deal is not open — a keep-list
                # never closes what the channel already withdrew.
                if state.status in (DealStatus.CLOSED, DealStatus.WITHDRAWN):
                    continue
                if state.deal_id in keep_deals or state.ticker in keep_tickers:
                    continue
                if uniform_side is not None and state.side != uniform_side:
                    continue
                self._close(state, "bulk_keep", fact)
                closed_count += 1
            notes = [f"keep-list: closed {closed_count} open deal(s)"]
            if uniform_side is None:
                notes.append("bulk_side_unclear: closed regardless of side")
            if fact.deal_id is not None and fact.deal_id not in self.deals:
                # The triggering keep-member itself may be an orphan —
                # it is kept, never closed by its own keep-list.
                self._stub(fact)
                notes.append("never-announced stub (keep-member)")
            self._record(fact, DealAction.CLOSE, "; ".join(notes))
            return
        if fact.deal_id is not None and fact.deal_id not in self.deals:
            self._stub(fact)
            self._record(
                fact, DealAction.CREATE, "never-announced stub (keep-list member)"
            )
            return
        self._record(fact, DealAction.NO_OP, "keep-list member")

    def _bulk_withdraw(self, fact: InterpretedFact) -> None:
        """O23 (021): «ВСЕ оставшиеся отложки снял» — withdraw all
        live blueprints.

        The target set is the ledger's OWN observed state (never
        nicknames — resolving «товарка» would be the invention O23
        forbids): every deal still in the blueprint state — ANNOUNCED
        (no activation transition), pending mode (a отложка is a LIMIT
        ORDER, the blueprint; a market-mode announcement is a position
        from announcement), really announced (a stub has no blueprint)
        and live entry levels (O23's own words). Each member moves to
        the terminal WITHDRAWN status with the withdrawal record and an
        empty ``entry_levels`` — no other state is touched. ONE
        application entry carries the count (the keep-list pattern:
        ``deal_id`` None, the statement targets a set — the serialized
        event stays unbound). N=0 keeps the same entry — a bulk cancel
        is never untargeted.
        """
        targets = [
            state
            for state in self.deals.values()
            if state.status is DealStatus.ANNOUNCED
            and state.mode == "pending"
            and not state.never_announced
            and state.entry_levels
        ]
        for state in targets:
            state.status = DealStatus.WITHDRAWN
            state.withdrawn = (fact.message_id, fact.time)
            state.entry_levels = ()
        self._record(
            fact,
            DealAction.WITHDRAW,
            f"bulk cancel: withdrew {len(targets)} blueprint deal(s)",
        )

    # -- helpers ----------------------------------------------------------

    def _stub(self, fact: InterpretedFact) -> DealState:
        """A never-announced deal referenced by an action fact."""
        state = DealState(
            deal_id=fact.deal_id or "",
            ticker=_state_ticker(fact),
            side=fact.side,
            timeframe=fact.timeframe,
            status=DealStatus.ACTIVE,
            never_announced=True,
        )
        self.deals[state.deal_id] = state
        return state

    def _activate(self, state: DealState) -> None:
        """ANNOUNCED → ACTIVE: a post-announcement fact was applied."""
        if state.status is DealStatus.ANNOUNCED:
            state.status = DealStatus.ACTIVE

    def _close(
        self, state: DealState, closer: str, fact: InterpretedFact
    ) -> None:
        # O16 (016): закрытие применено, когда математика сделки уже
        # говорила ноль — источник пометки redundant close. Здесь
        # remaining ещё «до»: exit_final/stop_out обнуляют его ПОСЛЕ
        # _close, bulk-закрытия не трогают вовсе.
        if state.remaining_share == 0.0:
            self.redundant_close_keys.add((fact.message_id, state.deal_id))
        state.closed = (closer, fact.message_id, fact.time)
        state.status = DealStatus.CLOSED
        # O14: the closing-pair check reads this — a LEVEL fact of the
        # same message that runs after the closure no-ops instead of
        # reopening (8794, 9166).
        self._closed_in_message.add((fact.message_id, state.deal_id))

    def _record(
        self,
        fact: InterpretedFact,
        action: DealAction,
        note: str | None,
        applied_deal_id: str | None = None,
        remaining_share_before: float | None = None,
    ) -> None:
        self.applications.append(
            FactApplication(
                message_id=fact.message_id,
                kind=fact.kind,
                deal_id=fact.deal_id,
                action=action,
                note=note,
                applied_deal_id=applied_deal_id,
                remaining_share_before=remaining_share_before,
            )
        )
