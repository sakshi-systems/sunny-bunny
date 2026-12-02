# Task 022 — O24(a) fix: text-cancel level binding in the ledger

**Status: FINAL (2026-12-02 ~06:05, 05:52 driver tick — drafted AND finalized
in one chunk; the baseline is the current landed tree, nothing in flight).**
Every number measured THIS tick on the code tree 3f69ab3 (the 021-verified
tree; docs-only since — git diff 3f69ab3 HEAD -- src tests = empty) with
scratch probes o22_probe1–6: the default-path composition reproduced the
pin `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606`
byte-identical (576 lines) before any measurement; the --charts pin is the
021 integration record
`ab347df4a1de4064ba19892eeb4b8e406aa7b467576ac347e17c3cb4ebfb7cd1`
(same code tree, integrator-verified there, 05:46 Dec 2).

**This task's distinguishing contract: ZERO corpus delta.** Both CLI pins
stay UNCHANGED; the ledger's final state, applications log, facts and
events are byte-identical. The change is the RULE (O24 binding semantics)
and its general-behavior tests — the measured corpus happens to satisfy
"binding == full cancel" at every site, which is exactly why the pins not
moving is the acceptance proof, not a sign the task is vacuous.

## Ruling (ORACLE O24, verbatim essence — read ORACLE.md first)

- **Text cancels are TEXT-AUTHORITATIVE and BINDING**: when a message
  cancels levels («отменил/снял тейк/лимитку…»), the engine resolves WHICH
  levels from the deal's own level set by the text's reference (первый
  тейк → the next Take per O9; «эти 2 лимитки» → the two pendings per
  O22/O23) and cancels them in the blueprint/ledger. At minimum a
  blueprint exists when a cancel arrives.
- **The chart NEVER arbitrates cancels** — drawn-but-cancelled lines are
  irrelevant; text outweighs the picture.
- 8776 concretely: the cancel binds to the deal's next-Take level (O9);
  the 3 drawn green lines carry no authority.
- O22 (Q15): partial cancellation (some levels remain) keeps the deal
  announced/open with the remaining blueprint; cancelling ALL announced
  entry levels with no activation observed → terminal WITHDRAWN (021).

## Measured corpus facts (probes o22_probe1–6, tree 3f69ab3)

Cancel-verb census (снял/убрал/отменил families, 38 raw line hits): the
REAL cancel surface is exactly what 017/021 already built plus one site —
facts 718 (entry_cancel 12, tp_change 24), events 675, ledger summary
169 closed / 13 open / 8 withdrawn / 3 untargeted.

1. **Bound ENTRY_CANCEL binding table** (prefix-ledger replay at every
   site — the O24 blast radius):

   | site | deal | fact levels R | live entry L | status/mode at site | binding |
   |------|------|---|---|---|---|
   | 8706 | wlfi_l_1 | 1 (chart) | 0 | stub (never announced) | removes 0 |
   | 8716 | dusk_l_4 | 1 (chart) | 1 | closed (reopen family) | full |
   | 8782 | scrt_l_2 | 1 | 1 | active/pending | full |
   | 8783 | axs_l_2 | 1 | 1 | active/pending | full |
   | 8786 | dusk_l_5 | 1 | 1 | active/pending | full |
   | 8788 | zro_l_1 | 1 | 1 | active/pending | full |
   | 8803 | zec_l_10 | 1 | 1 | active/pending | full |
   | 8803 | trx_l_9 | 1 | 1 | announced/pending | full → WITHDRAWN |
   | 8971 | blur_l_3 | 1 | 1 | active/pending | full |
   | 9200 | zec_l_16 | 1 | 1 | announced/pending | full → WITHDRAWN |
   | 9001 | (unbound) | — | 5 blueprints live | — | O23 bulk (021) |
   | 9046 | (unbound) | — | 3 blueprints live | — | O23 bulk (021) |

   **Every bound site is R == L: binding == full cancel everywhere.** No
   deal anywhere near a cancel site ever holds ≥2 live entry levels; no
   ENTRY_CANCEL fact carries a priced level (all on-chart); no negated
   ENTRY_CANCEL/TP_CHANGE fact exists. Hence the zero-delta contract.

2. **The profile's cancel fact shape** (traders_team.py `category ==
   "entry"` path, ~line 1765): one `Level(price, price is None, "entry")`
   per fact — `_first_price` of the joined action lines. The fact's
   levels ARE the text's level references (R = len(fact.levels); a priced
   reference when the text wrote a price, an on-chart reference
   otherwise). 8803's «эти 2 лимитки» = two facts × one reference each
   (per-tag attribution, `_following_cancel_tags`) — per-deal binding
   covers it; NO profile change is needed or in scope.

3. **8776 (cc_l_1) — the take-cancel site, ALREADY O24-correct**:
   announcement 8753 «📌 CC/USDT - 4H / С текущих, попробую» is
   current-mode with NO take levels stated → the ledger's take ladder is
   EMPTY when 8776 «первый тейк закрыл вручную» arrives (facts:
   exit_partial + tp_change[cancel] + stop_set). The `_tp_revision` O9
   branch removes the FIRST ladder level per cancel fact — the
   next-Take binding — and with an empty ladder records the honest no-op
   note `'no ladder level to cancel (O9)'` (application log, measured).
   Single-photo chart probe (RapidOcrChartReader on 8776's own photo):
   the cancelled take level gets NO price fill — uncertainty flags only
   (`no_chart_candidate`, `level_on_chart`, `ambiguous_ticker`) — the 3
   drawn green lines never enter the binding. «первый тейк» without
   «вручную» (8796 hype_l_8, 9255 sol_l_24) is a plain filled take
   (exit_partial), NOT a cancel — «вручн» census: 8776 is the only
   manual-close take-cancel in the corpus.

4. **«Отмена» sites are NOT level cancels (guards, byte-identical)**:
   8824 «Отмена 🤪» replies to message 8823 which is ABSENT from the
   export (id gap) — the cancel target is unobservable; the two
   just-announced deals (xaut_l_1 @8821, xag_l_1 @8822) are
   **current-mode market entries (never blueprints per the 021 mode
   discriminator) and both ran to full exits** (closed 8834 / 8891) —
   commentary is the honest rendering and STAYS. 9165 «Отмена, откупаю
   все это обратно…» replies to the 9164 bulk close — a position-action
   reversal, not a level cancel; UNPROCESSED stays.

5. **Chart vs cancels, measured**: the entry-cancel messages carry NO
   photos (8706/8803/9200 photos=0) — the chart can never touch an
   entry cancel; 8776's cancelled take level is never filled (item 3).
   The O24 "chart never arbitrates cancels" clause is SATISFIED by
   today's code; this task pins it in docstrings + guards, no change.

## The change

### Part A — ledger: the bound ENTRY_CANCEL binds levels (ledger.py)

Replace the blanket `state.entry_levels = ()` in the ENTRY_CANCEL branch
of `_action` (~line 597) with an INDEX-based binding (never equality —
two on-chart levels compare equal, equality-removal would drop both):

1. `refs = fact.levels` (the text's references, R); `live =
   state.entry_levels` (placement order, L).
2. For each ref, bind ONE live level by index:
   - a ref with `price is not None` binds the first not-yet-bound live
     level whose price equals it; no equal live level → the reference is
     UNMATCHED (counted, noted);
   - an on-chart ref binds the first not-yet-bound live level
     (positional — the O9 next-Take pattern applied to pendings);
   - more refs than live levels → the surplus refs bind nothing (no
     unmatched note for on-chart refs — 8706's "cancelled 0" shape must
     stay byte-identical).
3. `state.entry_levels` becomes the live levels NOT bound (order kept).
4. Notes: `cancelled {removed} pending level(s)` (unchanged shape,
   removed = bound count); append `; {remaining} pending level(s)
   remain` when remaining > 0; append `; {unmatched} unmatched level
   reference(s)` when unmatched > 0.
5. Withdrawal (021's rule, UNCHANGED conditions): fires iff the binding
   leaves `entry_levels` EMPTY and status ANNOUNCED and mode
   `pending` and not `never_announced` → WITHDRAWN + record + action.
   A partial cancel leaves the deal ANNOUNCED/open with the remaining
   blueprint (O22).
6. `_activate` is still NEVER called (O17: a cancel is not an entry
   action). The unbound `_bulk_withdraw` path (O23) and the negated
   paths are UNTOUCHED. The docstring comment in the branch and the
   module docstring's O17/O22 note block (~lines 104–117) gain the O24
   rule: a bound cancel cancels the levels the TEXT references
   (positional/price binding), withdrawal only when the binding empties
   the blueprint — the blanket clear-all is superseded.

### Part B — take side: pin the O24 wording (docstrings only, no code)

`_tp_revision`'s O9 cancels block (~lines 876–893) and its docstring
gain the O24 sentence: a text take-cancel binds to the deal's next-Take
(the ladder's first rung — the channel's own ordinal; «первый тейк» =
next Take per O9); the chart NEVER arbitrates a cancel (its lines never
nominate the binding target — 8776's 3 green lines carry no authority);
an empty ladder → the honest `no ladder level to cancel (O9)` note.
The measured corpus guard: 8776 is the only take-cancel site and it
exercises exactly the empty-ladder no-op.

### Part C — tests (new tests/test_o24_cancel_binding.py + zero count updates)

Synthetic mini-corpora in the house style:
1. partial cancel keeps the deal open: pending 2-level ANNOUNCED deal,
   bound cancel with 1 on-chart ref → 1 level remains, status ANNOUNCED,
   no withdrawal, note `cancelled 1 pending level(s); 1 pending level(s)
   remain`;
2. full cancel on a 2-level pending deal (2 refs) → withdrawal (WITHDRAWN
   status, record, action);
3. price binding: live (100.0, 200.0), ref 200.0 → only the 200 level
   goes, deal open; ref 300.0 → removed 0 + `unmatched level
   reference(s)` note, deal unchanged;
4. more refs than live (R=2, L=1, chart refs) → removes the 1, remainder
   empty → withdrawal fires, note `cancelled 1 pending level(s)`;
5. index-based removal: two EQUAL on-chart live levels, 1 ref → exactly
   one level remains (the equality trap);
6. stub / zero-live guard (8706 corpus shape): `cancelled 0 pending
   level(s)` byte-identical;
7. ACTIVE partial cancel: 2-level ACTIVE deal, 1 ref → status kept, 1
   level remains;
8. take-cancel guards: 8776 corpus shape (empty ladder → the O9 no-op
   note) and a synthetic populated ladder (2 rungs, 1 cancel fact →
   rung[0] goes — next-Take; a second cancel fact in another message →
   the next rung).
Corpus-level: the EXISTING corpus tests stay green with ZERO count
edits (the distinguishing property — if any pinned number moves, the
binding is wrong). The full-suite count grows by the new tests only
(421 → expect ~429–433, report verbatim).

## Expected post-fix state (the integrator contract)

**Everything byte-identical**: facts 718; events 675 (exit 273);
no_signal 56/2/1/4; wire 203/142/330; exit percents 166×"1.0"/95/12;
ledger summary 169 closed (bulk_keep 76, exit_final 72, stop_out 4,
exit_bulk 17) / 13 open / 8 withdrawn / 3 untargeted / 10
unknown-remaining / UNPROCESSED 9165 / auto_breakeven 6; the 10
withdrawal deals' records and the 11 application changes exactly as the
021 integration recorded. Applications log byte-identical (every cancel
site's note `cancelled 1 pending level(s)` / `cancelled 0 pending
level(s)` reproduced by the binding with R==L). Serialized per-message
diff vs the pre-fix references: **EMPTY on BOTH CLI paths**; pins
UNCHANGED: default `8f662214…`, --charts `ab347df4…` (reproduce both
FIRST on the base, then again after the change — neither may move).
Ledger full-state compare: sort set-typed fields before byte-compare
(the 019/020 lesson).

## Acceptance criteria (the integrator re-verifies all of this)

1. Gates green on the branch: uv sync, pyright 0/0/0, ruff clean,
   pytest (count reported verbatim; only new tests added).
2. Default-path composition: pre-fix pin `8f662214…` reproduced FIRST
   on the base tree, post-fix output byte-identical (pin UNMOVED).
3. --charts pin `ab347df4…` unchanged (the --charts run is integrator
   work, ~9 min; the doubt/marker surfaces untouched).
4. Ledger dump + applications log byte-identical (sorted sets).
5. The new tests present and meaningful (each Part C case); the
   existing corpus tests untouched — zero count updates.
6. Report: files, decisions, tests, last pytest line verbatim, commit
   hash, and the explicit statement that both pins were checked
   unchanged.

## Scope guards (byte-identical, never touch)

The profile/fact layer (all 718 facts, kinds, levels, notes); the
projection/matrix/serialize layers (event shapes, wire_notes, O19
markers, O14 notes, chart_doubt surfaces); the `_bulk_withdraw` O23
path; the negated paths; 8776's events exactly as shipped; 8824
commentary; 9165 unprocessed; the live session; the CLI composition
order; the 018 zone-family arbitration (O24 keeps it delegated to the
chart — no interaction with cancels).

## Constraints

stdlib only; pyright strict; ruff; no new deps; corpus files are not
fixtures; gates green before commit; repo-local identity
`Musafir (hermes-musafir) <hermes4@users.noreply.github.com>`; branch
`hermes/task-022-text-cancel-binding` cut from the FINALIZED spec's
base (this tick's pushed hermes/build HEAD), pushed with the
explicit-URL GIT_SSH_COMMAND recipe. Never commit to hermes/build or
master. Task cap 45–60 min: the spec is the contract; if part of it
cannot be satisfied, STOP and report `BLOCKED:<reason>` — never
improvise around a wall.

## Deliverable

Branch pushed from musafir's own clone; report: files, decisions,
tests, pytest last line verbatim, commit hash. The integrator re-runs
gates + the independent zero-delta verification (both pins, ledger
dump, applications, the new tests' assertions) and re-records the
ACCEPTANCE Q17 row.
