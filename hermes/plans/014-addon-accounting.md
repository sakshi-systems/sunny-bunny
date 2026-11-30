# Task 014 — O14 fix: add-on accounting, tag-reuse continuation, whole-position shares

STATUS: **FINAL** (04:31 driver tick, 2026-11-30). Base for musafir's branch:
the hermes/build HEAD pushed with this spec (**4b04f81** — verify with
`git ls-remote origin refs/heads/hermes/build`, cut your branch from the
same commit in your own clone). Code tree at 4b04f81 is identical to the
verified 1c5c843 tree (docs-only commits since).

Oracle: **O14** (hermes/ORACLE.md, ruled 2026-11-30) — verbatim duties:

1. The channel has an author-side tag bug: an add-on may arrive under a
   CLOSED deal's tag (l_22) while the new deal was announced under a
   different tag (l_23); economically it is ONE position across both tags.
   Measured blast radius: 3 of 190 deals (btc_l_22, eth_l_19, icp_l_4).
2. The ledger MUST account for add-on purchases («доберу ещё на N СП» /
   «на N СП» lines), including those arriving under a reused tag; the
   remaining size is the SUM of all rungs (announced + add-ons).
3. Exit shares («закрываю 80% позы») are of the WHOLE accumulated
   position, never of the triggering rung alone.
4. Case 8936: position = 3 СП (l_23, blue) + 3 СП (l_22, yellow add-on)
   = 6 СП; «закрываю 80%» = 4.8 СП closed, remainder 1.2 СП, take 77690,
   stop in BU.
5. Reading point 3 (8794) resolves by the same rule: a late message under
   a closed tag continues the economic position (add-on/exit), it is not
   a reopen-or-new-deal question.

Also in force: O12 (unstated size = 1 СП — one standard position).

Everything below is measured on the corpus at 4b04f81 (576 observations,
719 facts, 190 deals). All quoted current values were dumped this tick
from the live engine; nothing is guessed.

## The corpus cases (measured)

**btc family (the O14 numbered case):**

- btc_l_22 is a never-announced stub (announcement pre-sample). In
  sample: 8702 exit 2/3 (+tp+stop) → 8741 exit_final (l_22 CLOSES,
  remaining 0.0) → 8804 «#btc_l_22 - по желтым линиям доберу BTC еще на
  3 СП, если даст» (SIZE_OVERRIDE size_sp=3, post-close) → 8936 «по этой
  покупке на 3 СП закрываю 80% позы. На остаток ставлю тейк - 77690$.
  Стоп в БУ, на 64330$» (exit_partial share=0.8 original + tp_change +
  stop_set) → 8941 «готово…» (exit_final).
- btc_l_23: announced 8742 «Новая отложка на 3 СП по голубым линиям, без
  тейка» (size_sp=3), 8768 entry_change; today it never closes.
- Today's wrong behavior: 8804 REOPENS l_22 (remaining unknown), 8936's
  percent = share/(1−Σconsumed over l_22's whole take history) =
  0.8/(1/3) = **2.4** (serialized "2.4", event wire_support degraded
  §6.1). l_22 ends closed@8941 with reopened=True; l_23 stays ACTIVE.
- Per O14: 8804/8936/8941 continue the economic position = l_23. Expected:
  percent(8936) = **0.8**; l_23 position 3+3 = 6 СП; after 8936 4.8 closed
  / 1.2 remaining; 8941 closes l_23; l_22 stays closed@8741 (no reopen).

**eth family (reading point 3):**

- eth_l_19 (never-announced stub, kept open by the 8712 keep-list):
  8774 «поменял параметры добора и увеличил объем добора до 3 СП» — today
  SIZE_OVERRIDE with size_sp **None** (the «до 3 СП» value does not parse)
  → 8794 «здесь вышел по 2375$, около ноля. Поменяю отложку…» (exit_final
  + entry_change).
- Today: the exit_final closes l_19, then the SAME message's entry_change
  REOPENS it (status ACTIVE, reopened=True, remaining None).
- Per O14: not a reopen — the отложка change is the NEXT deal's business
  (eth_l_20 is announced in the NEXT message, 8795). eth_l_19 stays
  CLOSED at 8794.

**icp family:**

- icp_l_4: 9083 announce (Отложка) → 9097/9108 entry changes → 9164 bulk
  close (parsed commentary — settled parse, do NOT touch) → 9166 «Откупаю
  но тот же объем что оставался в сделках… Пока что без стопа и тейка,
  выставлю позже» (exit_final + tp_change + stop_set) → 9277 keep-list
  bulk close (icp_l_4 not kept → closed bulk_keep).
- Today: 9166's exit_final closes icp_l_4, then the same message's
  tp_change REOPENS it (stop_set then revises); 9277 re-closes it
  (bulk_keep) and emits a SECOND exit event for icp_l_4 at 9277.
- Per O14 (same closing-pair pattern as 8794): the post-close tp/stop
  facts in the closing message do not reopen. icp_l_4 stays CLOSED at
  9166 (closer exit_final); at 9277 it is already closed → the bulk close
  skips it → the icp_l_4 exit event at 9277 disappears.

**Must NOT change (scope guards — the O14 blast radius is exactly 3
deals):**

- 8714/8715/8716 (chz_l_4/axs_l_2/dusk_l_4 «поменял/снял отложку»):
  standalone post-close entry changes after the 8712 keep-list closed
  these just-announced pendings. No successor deal exists in their
  window; they are NOT the reuse pattern. Keep today's reopen behavior
  byte-identical.
- 9090 (dusk_l_7 «оставшаяся треть вылетела в БУ» — stop_out then
  exit_final in one message): post-close exit kind without any successor;
  keep today's behavior (re-close, closer exit_final). The 9090 reading
  point stays open for the owner.
- 9175/9227/9255 (SIZE_REPORT lines), 9015/9118 (O12 SIZE_OVERRIDE
  reductions, deal=None): no routing, no accumulation, byte-identical.

## Part A — profile: the «до N СП» value and the add-on semantics
(`src/analyst/profiles/traders_team/`)

1. **Parse the set-to value (8774).** Corpus census: `до N СП` (N
   numeric) appears in EXACTLY ONE corpus line — 8774 «увеличил объем
   добора до 3 СП». Extend the SIZE_OVERRIDE size grammar so a directive
   line of the shape `…добор(а)? … до N СП` yields `size_sp=N` (here 3).
   Keep the rule narrow (the «добор» noun within the line is required);
   do not generalize to bare `до N СП` (no other corpus line has it, and
   a bare generalization is unmeasurable).
2. **Mark the add-on semantics.** `InterpretedFact` gains one optional
   field `size_semantics: str | None = None` with exactly two non-None
   values emitted by the profile:
   - `"increment"` — an add-on purchase line: an add-on verb
     (добер*/добав*/докуп*) with «еще/ещё» and `на N СП` in the directive
     line. Corpus hits: 8779 («добавлюсь еще на 2 СП»), 8804 («доберу …
     еще на 3 СП»). These two facts keep their existing kind
     (SIZE_OVERRIDE), deal, size_sp, levels — the field is additive.
   - `"set_to"` — the добор-volume target form: `…объем добора до N СП`.
     Corpus hit: 8774 (with the new size_sp=3 from item 1).
   - `None` — every other SIZE fact: 9015/9118 (O12 reductions,
     deal=None) and all SIZE_REPORT facts. 9227's «Тоже еще из старых
     лонгов, на 2 СП» is a SIZE_REPORT (no add-on verb in the directive
     line) → semantics None — it must NOT match the increment rule.
3. Fact contract otherwise unchanged: total facts stay 719; the ONLY
   fact-level diff on the corpus is 8774 gaining `size_sp=3` (and
   `size_semantics="set_to"`); 8779/8804 gain `size_semantics="increment"`
   — fact count, kinds, deals, shares, scopes, levels all byte-identical.
   `size_semantics` is NOT serialized anywhere (not in event `local`) —
   it is profile→engine data only.

## Part B — ledger: continuation routing + position accounting
(`src/analyst/domain/engine/`)

### B1. DealState: position size

- `DealState` gains `position_size_sp: float | None = None` and a
  read-only property `remaining_size_sp: float | None` =
  `position_size_sp * remaining_share` (None if either factor is None).
  This is the O14 "sum of all rungs" accounting; it is engine state
  only — it is NOT added to LedgerSummary, not serialized, not in any
  event.
- Sources of `position_size_sp`:
  - announcement (DEAL_ANNOUNCED with `size_sp`): `position_size_sp =
    float(size_sp)`; announcement without size: `position_size_sp = 1.0`
    (O12 — one standard position). Never-announced stubs: `None` (the
    base rung was never observed; do not invent it).
  - SIZE_OVERRIDE with `size_semantics == "increment"` and
    `size_sp is not None` applied to a state whose
    `position_size_sp is not None`: `position_size_sp += size_sp`
    (application note records it, e.g. "add-on +3 СП → 6 СП"). If the
    target's `position_size_sp is None`: it STAYS None and the
    application notes "add-on N СП on unknown position size" (measured
    cases: 8779 on the bnb_l_19 stub; 8804 would have been one but
    routes — see B2).
  - SIZE_OVERRIDE with `size_semantics == "set_to"`: the stated N is the
    добор-volume TARGET. If the target's `position_size_sp is not None`:
    `position_size_sp = base + N` where base is the pre-add-on value
    (no corpus case exercises this — note it in a code comment as an
    unexercised rule). If None: stays None with the same unknown note
    (measured case: 8774 on the eth_l_19 stub).
  - SIZE_OVERRIDE with `size_semantics is None` (9015/9118 class) and
    all SIZE_REPORT facts: `position_size_sp` UNCHANGED (state.size_
    directive / state.size_report keep their current behavior).
- Expected end-state values (tests): btc_l_23.position_size_sp == 6.0
  and (facts sliced to message_id < 8941) remaining_size_sp ≈ 1.2;
  after the full build btc_l_23.remaining_share == 0.0 →
  remaining_size_sp == 0.0. btc_l_22, eth_l_19, bnb_l_19:
  position_size_sp is None. eth_l_20 == 3.0, sol_l_24 == 2.0.

### B2. Post-close continuation routing (the O14 core)

`FactApplication` gains `applied_deal_id: str | None = None` — the deal
the fact was APPLIED to when that differs from the source tag
(`deal_id` stays the source tag the message carried). DealLedger gains
two read-only views for the projection and tests (built during
`build()`):

- `continuation_targets: dict[tuple[int, str, str | None], str]` —
  key `(message_id, fact.kind.value, source_deal_id)` → applied deal,
  ONLY for routed facts.
- `post_close_noop_facts: frozenset[tuple[int, str, str | None]]` —
  keys of the case-3 no-op'd facts below.

When a non-negated fact F arrives whose `deal_id` X resolves to a
deal state with `status is CLOSED`, apply IN THIS ORDER:

1. **Continuation map hit.** If X was already mapped (an earlier fact
   routed X→Y): apply F to Y (`applied_deal_id=Y`), following Y's own
   normal application rules. [8936's tp_change/stop_set and 8941 follow
   the map established at 8804/8936.]
2. **Successor window (establishes the map).** Find Y = the LATEST deal
   (by announcement message id; latest = greatest) with the same ticker
   AND same side as X's deal, whose DEAL_ANNOUNCED fact message id is
   STRICTLY greater than X's close message id and STRICTLY less than
   F's message id. If Y exists: record the map X→Y and apply F to Y
   (`applied_deal_id=Y`, application note e.g.
   "O14 continuation: btc_l_22 → btc_l_23"). Any fact kind qualifies
   (add-on, exit, level facts — they all continue the economic
   position). Measured hits: 8804 (SIZE_OVERRIDE, close@8741 →
   successor btc_l_23@8742), 8936 (exit_partial + tp_change +
   stop_set — the exit_partial establishes/uses the map first in
   emission order, but ANY of the three would route: the window is
   per-fact, not per-message), 8941 (exit_final via the map).
   X stays CLOSED — its closed tuple, remaining_share and takes are
   NOT touched by routed facts.
   Edge (unexercised, note in a comment): if the mapped target Y is
   itself CLOSED when a later fact routes to it, the routed fact
   follows Y's own post-close rules (this may route onward).
3. **Closing-pair no-op.** No map, no successor, AND X was closed
   earlier IN THE SAME MESSAGE by an exit/stop fact of the message
   (order: the closing fact processed before F), AND F's kind is a
   LEVEL kind (ENTRY_CHANGE, TP_CHANGE, STOP_SET, BREAKEVEN_MOVE):
   record the application as NO_OP (no reopen, no state change) with
   note "post-close <kind>: next deal's business, no reopen (O14)" and
   add the fact key to `post_close_noop_facts`. Measured hits: 8794's
   entry_change (after 8794's exit_final closed eth_l_19); 9166's
   tp_change and stop_set (after 9166's exit_final closed icp_l_4).
   EXIT kinds NEVER take this branch (9090's exit_final must keep
   today's behavior).
4. **Everything else — current behavior unchanged:** reopen
   (CLOSED→ACTIVE, `reopened=True`, `remaining_share=None`, note
   "reopened (remaining unknown)") and apply, exactly as today.
   Measured hits that must stay byte-identical: 8714/8715/8716
   (standalone post-close entry changes, no successor in window);
   9090's exit_final (post-close exit, empty successor window).

Negated facts, commentary, channel_meta, unprocessed: unchanged paths.

The applications log for routed facts records `applied_deal_id` and the
O14 note; `deal_id` (the source tag) stays as the key it is today.
`_keep_list`/`_o7_resolve`/`_stub` mechanics unchanged — a bulk close
(8712/9277) still closes only OPEN deals, so with icp_l_4 already
closed at 9166 the 9277 bulk close simply skips it (no new close tuple,
no application-note change beyond what falls out).

### B3. What the ledger looks like after the fix (integrator numbers)

| state | today | expected |
|---|---|---|
| btc_l_22 | closed=(exit_final, 8941), reopened=True, takes=[8702: 2/3, 8936: 0.8], size_directive=3 | closed=(exit_final, **8741**), reopened=**False**, takes=[8702: 2/3], size_directive=**None**, remaining 0.0 |
| btc_l_23 | ACTIVE, remaining 1.0, takes=[], size_directive=None | closed=(exit_final, **8941**), reopened=False, takes=[**8936: 0.8**], remaining **0.0**, size_directive=**3**, position_size_sp **6.0**, tp_ladder holds **77690.0**, stop level **64330.0** |
| eth_l_19 | ACTIVE (reopened by 8794 entry_change), closed=(exit_final, 8794), remaining None | **CLOSED**, closed=(exit_final, 8794), reopened=**False**, remaining **0.0**, position_size_sp None |
| icp_l_4 | closed=(bulk_keep, 9277), reopened=True, remaining None | closed=(exit_final, **9166**), reopened=**False**, remaining **0.0** |
| chz_l_4 / axs_l_2 / dusk_l_4 / dusk_l_7 | (whatever today) | **byte-identical** |

LedgerSummary: deals_total 190, announced 184, never_announced 6,
re_announced 4, untargeted 10, unknown_remaining ids (same 10),
unprocessed (9165,) — all unchanged. closed_total **174 → 176**;
closed_exit_final **71 → 74** (eth_l_19@8794, btc_l_23@8941, icp_l_4
from bulk_keep→exit_final); closed_bulk_keep **84 → 83**;
closed_exit_bulk 17; closed_stop_out 2; open ids **16 → 14** (drop
btc_l_23 and eth_l_19 from today's 16-list:
avax_l_19, bnb_l_19, btc_s_6, inj_l_10, lkoh_l_1, near_l_9, nvtk_l_1,
op_l_7, ozon_l_1, sol_l_23, sol_l_24, sol_l_25, trx_l_10, trx_l_9).

## Part C — projection: percent resolution + visibility notes
(`src/analyst/domain/signals/projection.py`)

1. **Exit percent uses the APPLIED deal's state.** In `_exit_event`,
   resolve the deal state for `_exit_percent` via the routing: target =
   `ledger.continuation_targets.get((fact.message_id, fact.kind.value,
   fact.deal_id), fact.deal_id)`; `deal_state =
   ledger.deals.get(target)`. This is the O14 "whole accumulated
   position" conversion: 8936 resolves btc_l_23 (takes=[]), so percent
   = 0.8/(1−0) = **0.8** (serialized "0.8" — exact float, 0.8/1.0 is
   exact). The `never_announced_deal` note check KEEPS using the SOURCE
   deal's state (fact.deal_id — btc_l_22 is a stub; the note stays on
   8936/8941 exit events). `_exit_percent` itself is UNCHANGED code.
2. **Continuation notes (local only).** Every event whose fact routed
   gains one extra `SignalEvent.notes` entry:
   `f"o14_continuation_to_{target}"` (e.g.
   `o14_continuation_to_btc_l_23`). Measured: 8804's size event, 8936's
   exit + take_level + stop_statement events, 8941's exit event.
3. **Post-close no-op notes (local only).** Every event whose fact key
   is in `ledger.post_close_noop_facts` gains one extra note
   `o14_post_close_no_reopen`. Measured: 8794's entry_resend event,
   9166's take_level + stop_statement events.
4. Notes are LOCAL only: do NOT add them to the matrix's
   WIRE_DOMAIN_NOTES, do NOT touch serialize.py, do NOT touch
   wire_notes. `strategy_source_id` stays the fact's own tag (btc_l_22,
   eth_l_19, icp_l_4) — the channel's binding, never rewritten; the
   continuation is carried by the note (a reading point for the owner
   at acceptance).
5. 8936's exit event wire_support stays **degraded** (any fractional
   percent degrades per the matrix PERCENT_FRACTIONAL row, §6.1) — only
   the value changes 2.4 → 0.8.

## Part D — tests

Extend the existing engine/projection test modules (or add
`tests/test_o14_continuation.py`); every rule above gets at least one
test; use the corpus fixtures the suite already has plus small
hand-built fact lists for the routing edges:

- profile: 8774 size_sp=3 + set_to; 8779/8804 increment; 9227 report
  semantics None; 9015/9118 None; fact totals unchanged (719).
- routing: the three corpus families land as the B3 table; 8714-8716
  and 9090 byte-identical to pre-fix behavior (build the ledger from
  the same facts and compare those states/applications); successor
  window strictness (successor announced BEFORE the close does not
  count; successor announced AFTER the fact does not count — build
  hand-made fact sequences for both edges); continuation map persists
  across messages (8941 uses the map); closing-pair no-op only for
  level kinds (an exit kind post-close with no successor still
  re-closes); routed facts never touch the source deal's closed tuple.
- position accounting: announce-with/without size; stub None;
  increment on known (3+3=6) and unknown (stays None, note); set_to on
  unknown (stays None); remaining_size_sp property incl. the 1.2
  intermediate (slice facts to message_id < 8941) and 0.0 final.
- projection: percent(8936) == 0.8; never_announced note still present
  on 8936/8941; the exact new notes on the 7 messages' events; events
  688 total with 9277 at 81 (icp_l_4 absent); exit percents 180×1.0 /
  95 fractional / 12 None; wire support 411/187/90.

Gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest -q` —
all green before every commit (house rule).

## Hard contracts / non-goals

- NO new dependencies; stdlib + existing stack only.
- NO wire-shape changes: serialize.py and matrix.py untouched; no new
  serialized fields (size_semantics and position_size_sp are NEVER
  serialized); strategy_source_id never rewritten.
- NO changes to: the fact pipeline (beyond Part A), 8712/9277
  keep-list mechanics, O7 resolution, stub creation, the live session,
  the OCR path, the CLI surface (no new flags).
- The serialized per-message diff vs 4b04f81 is EXACTLY these 7
  messages: **8774, 8794, 8804, 8936, 8941, 9166, 9277** —
  - 8774: size event local.size_sp None → 3 (nothing else);
  - 8794: entry_resend local.notes + o14_post_close_no_reopen;
  - 8804: size event local.notes + o14_continuation_to_btc_l_23;
  - 8936: exit percent "2.4" → "0.8", exit/take_level/stop_statement
    local.notes + o14_continuation_to_btc_l_23 (wire_support and
    wire_notes UNCHANGED — degraded, 6.1, never_announced_deal);
  - 8941: exit local.notes + o14_continuation_to_btc_l_23;
  - 9166: take_level + stop_statement local.notes +
    o14_post_close_no_reopen;
  - 9277: 82 → 81 events (the icp_l_4 exit event is gone).
  Any other line changing = reject at integration.
- Both CLI sha pins (default 10bc3932…, --charts aaf9399a…) move by
  design; the integrator re-pins after verification. Your branch does
  not need to match any new sha.
- Do not touch master, do not commit to hermes/build; branch
  `hermes/task-014-addon-accounting` from 4b04f81 in YOUR clone, push
  it yourself (your usual explicit-URL recipe), report the tip sha.
- Expected effort: ~45-60 min. If you foresee more, STOP and report
  what to decompose — do not silently overrun.

## Integrator checks (manager, at integration)

- Gates in a fresh /tmp worktree; full corpus run; per-message diff
  vs 4b04f81 must be exactly the 7 messages above (field-level);
  B3 state table; summary 176/74/83/17/2 + open 14; events 688
  (exit 287; percents 180/95/12; support 411/187/90); facts 719 with
  only 8774's size_sp change; 8714-8716/9090 byte-identical states;
  new sha pins recorded in STATE/JOURNAL.
