# Task 021 — O22+O23 fix: WITHDRAWN — terminal status for cancelled blueprints

**Status: FINAL (2026-11-30 ~17:35, 17:05 driver tick — drafted AND
finalized in one chunk; the baseline is the current landed tree, nothing
in flight).** Every number measured THIS tick on HEAD 4244f84 (code tree
e50a6c2, docs-only since; git diff e50a6c2 4244f84 -- src tests = empty)
with scratch probes o21_probe1–6: the default-path composition reproduced
the pre-fix pin `d58cb53d65dca62123fa63e7a0ab3fd95f712828d09d49c1c57f39388c47fb15`
byte-identical (576 lines) before any measurement; the --charts pre-fix
pin is the 15:23 integration record
`b1e8eac63886c4613b6ae6d7553196d64063a482c95ffe25f917c4f6b186fc3d`
(same code tree, integrator-verified there). This is an ENGINE-layer
task: the profile (facts) is NOT touched — 718 facts, all kinds and
fields byte-identical before and after.

## Ruling (ORACLE O22/O23, verbatim authority — read ORACLE.md first)

O22 (Q15): a pending (отложка) is a LIMIT ORDER — the deal's blueprint.
When ALL announced entry levels are cancelled and the deal never
activated (no entry fill observed), the deal reaches TERMINAL status
WITHDRAWN and is excluded from the open-deal count (trx_l_9 8790→8803).
Partial cancellation keeps the deal announced/open; cancelling levels
AFTER activation is a level change on an ACTIVE deal (O14 family), never
a withdrawal.

O23 (Q16): «ВСЕ оставшиеся отложки (пока что) снял» (9001, 9046) =
withdrawal of every deal still in the blueprint state — the ledger
resolves the target set from its OWN observed state; activated deals
(positions) are not touched, only remaining PENDINGS; the serialized
event may stay unbound (it targets a set); «пока что» needs no special
state — a later re-place on the same tag is a new blueprint (O14
tag-reuse continuation applies).

## Interpretation — the blueprint set (pinned here; verify at acceptance)

"Still in the blueprint state" = the ledger's own observed state:

- `status is ANNOUNCED` (no post-announcement fact applied — the
  ledger's exact "no activation" proxy; ACTIVE/CLOSED/WITHDRAWN are out),
- AND `mode == "pending"` (the отложка discriminator: O22 defines the
  blueprint as the pending LIMIT ORDER; a `current`/`hedge_short`
  announcement entered at MARKET — a position from announcement, the
  fill-vs-move gap recorded in state.py — is never a blueprint),
- AND `never_announced is False` (a stub has no blueprint to withdraw),
- AND live `entry_levels` non-empty (O23's own words: "announced deals
  with live entry levels"; for the BOUND rule the level count does not
  gate — the 017 cancel clears all levels by construction).

Grounding for the mode discriminator (measured): at 9001 the 18
ANNOUNCED deals with live levels split 5 `pending` / 12 `current` /
1 `hedge_short`. The 12 current-mode + btc_s_6 (hedge_short) are
positions from announcement — withdrawing them would contradict O23's
"activated deals (positions) are not touched"; they are GUARDS
(byte-identical, still closed bulk_keep@9277 or open as today).

**«Кроме товарки» (9001's exception line) is honored by the observed
state itself — measured: the only commodity pendings live around 9001
(xag_l_2 silver @8892, xaut_l_2 gold @8929) both carry status ACTIVE at
9001 (entry_changes 8987/8989 applied) → outside the set (status gate).
No commodity deal is withdrawn; no exception mechanism is built (the
engine never resolves «товарка» by nickname — that would be the
invention O23 forbids). Guard: xag_l_2/xaut_l_2/xag_l_3 states and
events byte-identical.**

## Measured corpus facts (probes o21_probe1–6, current tree)

ENTRY_CANCEL facts: 12 total — 10 bound (8706 wlfi_l_1, 8716 dusk_l_4,
8782 scrt_l_2, 8783 axs_l_2, 8786 dusk_l_5, 8788 zro_l_1, 8803×2
zec_l_10+trx_l_9, 8971 blur_l_3, 9200 zec_l_16) + 2 unbound (9001, 9046).

Withdrawal targets (the rule's measured blast radius — exactly 10 deals):

| deal | site | state at site | today's final state | post-fix final |
|---|---|---|---|---|
| trx_l_9 | 8803 (bound) | ANNOUNCED, pending, 1 level | open (announced, levels=()) | WITHDRAWN (8803) |
| arb_l_8, chr_l_6, dusk_l_6, eth_l_20, uko_l_1 | 9001 (bulk) | ANNOUNCED, pending, 1 level | bulk_keep@9277 (4) / exit_final@9226 (eth_l_20) | WITHDRAWN (9001); eth_l_20 → reopened@9199 → closed exit_final@9226 |
| dash_l_8, ordi_l_5, zec_l_13 | 9046 (bulk) | ANNOUNCED, pending, 1 level (new since 9001) | bulk_keep@9277 (2) / exit_final@9104 (ordi_l_5) | WITHDRAWN (9046); ordi_l_5 → reopened@9084 → closed exit_final@9104 |
| zec_l_16 | 9200 (bound) | ANNOUNCED, pending, 1 level | bulk_keep@9277 | WITHDRAWN (9200) |

The post-withdrawal cascade (eth_l_20, ordi_l_5): their fills are
invisible to the ledger (the recorded fill-vs-move gap) — the channel
reality is the отложка filled before the bulk cancel; the ruling's set
(own observed state) withdraws them, and the LATER observed exits then
arrive on a withdrawn deal. The engine absorbs them exactly like today's
post-CLOSE facts: reopen (reopened=True, remaining None), apply, close.
This is O26-honest: at 9001 the engine knows only the prefix state; the
reopen later records the drift, never hides it.

Bound-cancel GUARDS (byte-identical): 8706 wlfi_l_1 (never-announced
stub — no blueprint), 8716 dusk_l_4 (CLOSED → today's reopen family),
8782 scrt_l_2 / 8783 axs_l_2 / 8786 dusk_l_5 / 8788 zro_l_1 /
8803 zec_l_10 / 8971 blur_l_3 (all ACTIVE at the cancel — level-change
family, status kept).

Keep-list sites: 8712 (Jan 19, "closed 5 open deal(s)" — before ANY
withdrawal site, byte-identical guard) and 9277 (Oct 7, closed 81).
9277's closed set ∩ withdrawn-final = exactly {arb_l_8, chr_l_6,
dash_l_8, dusk_l_6, uko_l_1, zec_l_13, zec_l_16} — 7 deals that
post-fix are WITHDRAWN at 9277 (not open → not closed by the keep-list;
today they close bulk_keep@9277).

`_o7_resolve` (bare-ticker bulk exits): ZERO corpus exercises today
(every non-negated EXIT_BULK is bound; the keep-lists are the negated
family) — its open-predicate change has no corpus delta, correctness
and tests only.

## The change

### Part A — state (src/analyst/domain/engine/state.py)

1. `DealStatus` gains `WITHDRAWN = "withdrawn"` (terminal, alongside
   CLOSED; the docstring line gains the withdrawal path).
2. `DealState` gains `withdrawn: tuple[int, datetime | None] | None =
   None` — (message_id, time) of the withdrawal, mirroring `closed`
   (which stays None for a withdrawn deal: withdrawal is not a
   closure). STICKY: kept after a reopen (provenance, like `reopened`).
   Withdrawal NEVER touches `remaining_share`, `closed`, `takes`,
   `tp_ladder`, `stop` — a status transition plus its record only.
3. `LedgerSummary` gains `withdrawn_total: int = 0` and
   `withdrawn_deal_ids: tuple[str, ...] = ()` (current-status WITHDRAWN
   deals; the 2 withdrawn-then-reopened deals are visible in their
   state, not this count).

### Part B — ledger rules (src/analyst/domain/engine/ledger.py)

1. **Bound cancel** (the ENTRY_CANCEL branch in `_action`, ~line 559):
   after today's `state.entry_levels = ()`, if
   `state.status is ANNOUNCED and state.mode == "pending" and not
   state.never_announced` → `state.status = WITHDRAWN`,
   `state.withdrawn = (fact.message_id, fact.time)`, the application
   action becomes the new `DealAction.WITHDRAW` and the note gains
   `; withdrawn (never activated)`. DealAction gains
   `WITHDRAW = "withdraw"`.
2. **Unbound bulk cancel** (`_apply`'s `fact.deal_id is None` branch,
   ~line 411): a non-negated ENTRY_CANCEL routes to a new
   `_bulk_withdraw(fact)`: resolve every deal matching the blueprint
   predicate (status ANNOUNCED ∧ mode "pending" ∧ never_announced False
   ∧ entry_levels non-empty) → all `status = WITHDRAWN`,
   `withdrawn = (fact.message_id, fact.time)`, `entry_levels = ()`;
   ONE application entry (deal=None, action=WITHDRAW, note
   `bulk cancel: withdrew N blueprint deal(s)`) — the 9277 keep-list
   pattern ("keep-list: closed 81 open deal(s)"). N=0 → the same entry
   with note `bulk cancel: withdrew 0 blueprint deal(s)` (still
   WITHDRAW, never UNTARGETED). Negated unbound cancels keep today's
   NO_OP. The events at 9001/9046 stay EXACTLY as shipped (unbound,
   `no_source_binding`, `6.4`, uncarryable) — O23: "the serialized
   event may stay unbound; the ledger applies the set semantics".
3. **Post-withdrawal routing** — extend the post-CLOSE family to
   WITHDRAWN (same code paths, `status is CLOSED` → `in (CLOSED,
   WITHDRAWN)`): the `_action` entry check (~515), the reopen block
   (~542: status→ACTIVE, `reopened=True`, `remaining_share=None`, note
   `reopened (remaining unknown)` — the `withdrawn` record kept), and
   the `_post_close_route` loop (~668). `_successor`'s window boundary
   for a WITHDRAWN source is its `withdrawn` message (closed is None
   there): `boundary = state.closed or state.withdrawn`; no
   `_closed_in_message` keys are added on withdrawal (the closing-pair
   no-op branch simply never fires for withdrawn sources). Corpus
   exercise: 9199/9226 (eth_l_20), 9084/9104 (ordi_l_5) — both
   reopen (no successor exists), exactly today's CLOSED-deal behavior.
4. **Open-predicate sites** — "open" means ANNOUNCED or ACTIVE
   everywhere a set is resolved: `_keep_list`'s skip (~1018, `status is
   CLOSED: continue` → skip CLOSED and WITHDRAWN), `_o7_resolve`'s
   candidates (~975, `status is not CLOSED` → also exclude WITHDRAWN),
   and `summary().open_deal_ids` (~284). Announcement handling
   (`_announce`) is unchanged: a re-announce on a withdrawn deal keeps
   today's re-announce semantics (flag + revise, NO status reset — the
   conservative reading; the real re-place pattern routes through the
   successor window per O14/O23; no corpus case, synthetic test pins
   it).
5. `DealLedger.build`/docstring: record the O22/O23 rules in the
   module's fact-contract notes (the O17 note's "an ANNOUNCED deal
   stays ANNOUNCED" line is superseded: it stays ANNOUNCED only when
   the blueprint rule does not fire).

### Part C — tests (new tests/test_o22_withdrawn.py + count updates)

New tests (synthetic mini-corpora in the house style + corpus-level):
bound withdrawal (trx_l_9 shape) incl. open-count exclusion; bound
guards (ACTIVE / stub / closed-reopen / current-mode-announced); bulk
set resolution (pending-only, current/active/stub excluded, N note);
post-withdrawal reopen (eth_l_20 shape: reopen → take → exit_final
close, `withdrawn` record retained, `reopened=True`); re-place on
withdrawn (re-announce keeps status, ENTRY_CHANGE routes via successor
window, synthetic); keep-list and O7 skip withdrawn; summary fields.
Corpus-level: the exact expected numbers below (summary, events,
percents, wire, 9277 74 events with the 7 ids absent, per-message diff
vs pre-fix = exactly {9277} on BOTH CLI paths).

Count updates in existing corpus tests (the numbers move by design):
tests/test_o15_bu_default.py, tests/test_o16_redundant_closes.py,
tests/test_o17_entry_cancels.py, tests/test_o19_divergence_markers.py —
events 682→675, wire carried 210→203, exit percents "1.0" 173→166,
closed_total 176→169, closed_bulk_keep 83→76, len(open_deal_ids)
14→13. Any other corpus-count assert that the run surfaces gets the
same treatment (the numbers below are the contract).

## Expected post-fix state (the integrator contract)

Ledger summary: deals_total 190, announced 184, never_announced 6,
re_announced 4, closed_total **169** (bulk_keep **76**, exit_bulk 17,
exit_final 72, stop_out 4), open_deal_ids **13** (today's 14 minus
trx_l_9), **withdrawn_total 8, withdrawn_deal_ids (arb_l_8, chr_l_6,
dash_l_8, dusk_l_6, trx_l_9, uko_l_1, zec_l_13, zec_l_16)**,
untargeted_count **3** (8973, 9015, 9118 remain), unknown_remaining 10,
unprocessed 9165, auto_breakeven 6 — all unchanged where not named.
Withdrawal transitions: 10 total (8803×1, 9001×5, 9046×3, 9200×1);
8 terminal + 2 later reopened (eth_l_20, ordi_l_5 — closed exit_final,
reopened=True, withdrawn record kept).

Serialized (BOTH CLI paths): facts 718 unchanged; events **682→675**
(exit 280→273); per-message diff vs the pre-fix references EXACTLY
**{9277}** — 9277's exit events 81→74, the 7 dropped events are exactly
the withdrawn ids above (all (exit, carried, "1.0") shapes); exit
percents 166×"1.0" / 95 fractional / 12 None; wire support
**203 carried / 142 degraded / 330 uncarryable**; no_signal tallies
unchanged (56/2/1/4). 9199/9226/9084/9104/8803/9001/9046/9200 and every
other message byte-identical (9199's percent stays "0.5" and 9084's
"0.3333333333333333": `_exit_percent` reads PRIOR takes only — none
before these first takes; exit_final is unconditionally 1.0).

Pins: default pre-fix `d58cb53d65dca62123fa63e7a0ab3fd95f712828d09d49c1c57f39388c47fb15`
(reproduced this tick) and --charts pre-fix
`b1e8eac63886c4613b6ae6d7553196d64063a482c95ffe25f917c4f6b186fc3d`
BOTH move by design (the 9277 line changes on both paths) — re-pin
after verification; record the new pins in the delivery report. The
011 chart-vs-default invariant holds (the diff-set change is identical
on both paths; no price/notes slots move).

## Acceptance criteria (the integrator re-verifies all of this)

1. Gates green on the branch: uv sync, pyright 0/0/0, ruff clean,
   pytest (expect 403 + new tests, count reported verbatim).
2. Default-path composition reproduces the pre-fix pin FIRST (guard
   against baseline drift), then the post-fix output: 576 lines, diff
   set exactly {9277}, tallies as above.
3. Ledger dump: the summary numbers and the 10 per-deal withdrawal
   records exactly as the table above; every guard deal byte-identical
   (xag_l_2, xaut_l_2, wlfi_l_1, dusk_l_4, scrt_l_2, axs_l_2, dusk_l_5,
   zro_l_1, zec_l_10, blur_l_3, the 12 current-mode + btc_s_6 announced
   set, 8712's closers).
4. Application log: 8803/trx_l_9 and 9200/zec_l_16 action=withdraw with
   the withdrawal note; 9001/9046 single WITHDRAW entries with
   "withdrew 5/3 blueprint deal(s)"; 9199/9226/9084/9104 carry the
   reopen notes.
5. Tests: new file + updated counts; the full suite green.

Out of scope (never touch): the profile/fact layer, event shapes,
wire_notes, the O19 marker surfaces, the live session, 8712's closure
set, 9090/9166/9202 guards, the CLI composition order.
