# Task 017 — O17 fix: LIMIT by definition for отложка resends;
ENTRY_CANCEL as the cancel-only shape

STATUS: **FINAL** (2026-11-30 08:38 driver tick). Base: `ffef14e`
(pushed hermes/build HEAD — task 016 INTEGRATED + independently
verified this tick; code tree identical to musafir's 968ebf2). Every
draft number re-measured on the landed-016 tree this tick: the family
classification re-ran on ffef14e's code (CANCEL 12 / LIMIT 101 / NULL
10 = 123 — identical, the entry family is untouched by 016 as measured)
and the event tallies come from the integration check (events 682, exit
280, entry_resend 123, wire 404/187/91). One draft correction: the
landed-016 facts total is **718**, not 713 — spec 016's "719→713" was
its own arithmetic slip (719 − 6 exit facts + 5 commentary facts = 718;
the breakdown exit_final 72 / commentary 56 is the contract and it
matched exactly). This spec's family reclassification changes KINDS
only (12 ENTRY_CHANGE → ENTRY_CANCEL), so the facts total stays 718.

## Ruling (ORACLE O17, verbatim essence)

- «поменял отложку» = **cancel + place**, execution_type **LIMIT** — a
  pending order is a limit order by definition (a market order cannot
  wait); this is a derivation, not an invention. The `6.4`/
  `execution_type_none` gap notes **fall away** for resend events of the
  отложка family. **Non-отложка resends keep null.**
- «снял отложку» = **cancel-only** — a distinct event shape with no
  place half; today it renders identically to «поменял» and must not.
- Strategic direction (owner): today's broker can neither reprice
  levels in place nor place limit orders AT ALL — the signal side still
  builds and exposes the **full surface** (LIMIT entries, cancel+place,
  cancel-only), **marked as unsupported on today's wire**, so the
  capability manifests explicitly. Never narrow the product to the wire.
- Acceptance reading point 5 CLOSED by this ruling.

## Corpus grounding (measured on 7f037ea this tick)

All 123 ENTRY_CHANGE facts, classified by verb family (regex census +
manual adjudication of every hit):

### A. CANCEL family — 12 facts on 11 messages → new FactKind.ENTRY_CANCEL

| id | deal | verbatim line |
|----|------|---------------|
| 8706 | wlfi_l_1 | «#wlfi_l_1 - снял эту отложку» |
| 8716 | dusk_l_4 | «#dusk_l_4 - снял отложку» |
| 8782 | scrt_l_2 | «#scrt_l_2 - эту отложку снял» (reversed word order) |
| 8783 | axs_l_2 | «#axs_l_2 - снял эту отложку» |
| 8786 | dusk_l_5 | «#dusk_l_5 - эту отложку тоже снял» |
| 8788 | zro_l_1 | «#zro_l_1 - снял эту отложку» |
| 8803 | zec_l_10 + trx_l_9 (2 facts) | «А вот эти 2 лимитки снял:» + tag lines (#link_l_11 - этот откупился → exit_partial STAYS) |
| 8971 | blur_l_3 | «#blur_l_3 - убрал отложку» (no place companion) |
| 9001 | None | «⚠️ ВСЕ оставшиеся отложки пока что снял» / «* Кроме товарки» |
| 9046 | None | «Снял все оставшимся отложки, которые не откупились» |
| 9200 | zec_l_16 | «#zec_l_16 - снял эту отложку» |

**The place-half companion test** (the family boundary): a cancel verb
(снял/убрал beside отложк/лимитк, either word order) is CANCEL-ONLY
exactly when the message's action carries NO place half — no
«по текущим / с текущ» market companion and no change verb
(поменял/вернул/поставил новую/поменяю/переставлю/выставил). With a
market companion the fact STAYS ENTRY_CHANGE (the cancel+market-place
composite, family C below); with a change verb it is family B.

### B. LIMIT family — 101 facts → ENTRY_CHANGE with mode="pending"

«поменял отложку» (95 sites), «снова поменял отложку» (8974, 8975, 9123,
9133), «вернул отложку с новыми параметрами» (8732), future
«Поменяю отложку» (8794), «поменял отложку и ТФ на 4H» (8751), and the
new-pending intent «В любом случае, снизу еще больше прикроюсь новыми
отложками» (8973, deal=None). Full id list (measured): 8701, 8714,
8715, 8727, 8728, 8729, 8730, 8732, 8733, 8737, 8738, 8739, 8744,
8751, 8754, 8761, 8762, 8765, 8768, 8770, 8771, 8772, 8773, 8775,
8780, 8781, 8784, 8794, 8798, 8799, 8858, 8861, 8862, 8869, 8872,
8873, 8874, 8880, 8886, 8887, 8888, 8889, 8898, 8899, 8900, 8902,
8905, 8906, 8907, 8923, 8924, 8927, 8928, 8932, 8944, 8945, 8949,
8953, 8954, 8956, 8968, 8969, 8970, 8972, 8973, 8974, 8975, 8976,
8977, 8979, 8980, 8987, 8988, 8989, 8995, 9002, 9043, 9044, 9096,
9097, 9098, 9105, 9106, 9107, 9108, 9109, 9110, 9112, 9121, 9122,
9123, 9127, 9128, 9129, 9131, 9132, 9133, 9134, 9138, 9157, 9158.

### C. NULL family — 10 facts → ENTRY_CHANGE, mode stays None (byte-identical events)

Non-отложка resends per the ruling — the place half is market/manual,
execution_type keeps None: 8752 («поменял ТФ на 4H, параметры сделки и
вошел по текущим»), 8755 («активировал вручную прямо у ТВХ, по
0.4515$»), and the 8 «убрал отложку, вошел/зашел по текущим …»
composites: 8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143.
Contrast control inside the corpus: 8751 «поменял отложку и ТФ» →
LIMIT; 8752 «поменял ТФ … вошел по текущим» → NULL.

### D. Current wire rendering of all 123 (the defect)

Every entry_resend today: `execution_type=None`,
`wire_support=carried`, `wire_notes=[6.4, execution_type_none]`
(+ no_source_binding on the 3 unbound facts 8973/9001/9046),
`local.notes=[cancel_plus_place, …]` — «снял отложку» renders
identically to «поменял отложку», exactly what O17 forbids.
deferred_entry (80 events) already renders `execution_type=limit`,
degraded, gap 6.2 — the LIMIT-entry half of the surface EXISTS; this
task completes it with cancel+place LIMIT and cancel-only.

## Part A — profile: FactKind.ENTRY_CANCEL + mode="pending" on pendings

1. `facts.py`: new `FactKind.ENTRY_CANCEL = "entry_cancel"` (the
   pending-cancel action; comment: «снял/убрал отложку» — cancel-only,
   O17). Fact shape identical to today's ENTRY_CHANGE for these sites
   (same deal binding, levels = the cancelled pending's level
   reference, uncertainty flags unchanged).
2. `profiles/traders_team.py`: the pending-cancel emission paths (the
   cancel-verb regex family — either word order, the
   tag-list bulk-cancel path 8803, the unbound lines 9001/9046) emit
   ENTRY_CANCEL **iff the place-half companion test says no place
   half**; otherwise the fact stays ENTRY_CHANGE (family C).
3. ENTRY_CHANGE facts whose action places an отложка/лимитка (family B)
   get `mode="pending"` (the announcement-mode vocabulary reused: the
   place half's mode). Family C facts keep `mode=None` — the ruling's
   "keep null" is enforced structurally: the resend path NEVER derives
   `market` (the announcement mode vocabulary is not reused for market
   on resends; the market-ness of family C lives in the verbatim
   evidence lines only).
4. 8803's `#link_l_11 - этот откупился` exit_partial fact is UNTOUCHED.

## Part B — projection + matrix + serialize: the O17 event surface

1. `result.py`: new `EventKind.ENTRY_CANCEL = "entry_cancel"`.
2. `projection.py`:
   - `_resend_event`: `execution_type = "limit"` iff `fact.mode ==
     "pending"`, else `None` (family C stays None — no market
     derivation on resends, ruling-literal). Everything else unchanged
     (NOTE_CANCEL_PLUS_PLACE stays — «поменял отложку» IS cancel+place).
   - New `_cancel_event(fact)`: kind=ENTRY_CANCEL, strategy_source_id,
     direction, signal_price from the fact's entry level (None when
     on-chart, same level-state note), levels, notes
     (no_source_binding when deal is None) — **NO
     NOTE_CANCEL_PLUS_PLACE** (no place half), no execution_type.
     O14-note/chart-doubt wrapping applies as for every event.
   - The fact→event dispatch gains `ENTRY_CANCEL → _cancel_event`.
   - REWRITE the module-docstring decision note "``entry_resend``
     carries NO execution_type" — O17 supersedes it (state the new
     rule + the family-C exception).
3. `matrix.py`:
   - New rows: `ENTRY_CANCEL / ALWAYS / UNCARRYABLE /
     (GAP_NO_EDIT_DELETE_EVENTS,)` — a pending-cancel maps to NEITHER
     re-send (edit) NOR exit (delete-of-position, §3/§6.4): the
     pending was never a position; the pin has no cancel carrier.
   - Split the ENTRY_RESEND row: `EXECUTION_TYPE_STATED / DEGRADED /
     (GAP_TRIGGERED_EXECUTION_TYPES,)` (the отложка resend lands as
     limit semantics on this door — same treatment as deferred_entry;
     the 6.4/execution_type_none notes FALL AWAY per the ruling) and
     `EXECUTION_TYPE_NONE / CARRIED / (GAP_NO_EDIT_DELETE_EVENTS,)`
     (family C — unchanged).
   - `_NONE_BLOCKERS`: EXECUTION_TYPE stays on {ENTRY, ENTRY_RESEND}
     only — entry_cancel's None execution_type is NOT a missing field
     (not applicable: nothing is placed), no blocker note.
   - Docstring: the O17 surface story (full LIMIT/cancel surface,
     marked unsupported on today's wire).
4. `serialize.py`: no code change expected (kind-agnostic) — verify
   the new kind renders and classify() covers it.

## Part C — ledger: the ENTRY_CANCEL branch

1. New `elif kind is FactKind.ENTRY_CANCEL:` branch: set
   `state.entry_levels = ()` with a note «cancelled N pending
   level(s)»; **NO `_activate`** — a cancel is not an entry action (an
   ANNOUNCED deal whose pending is cancelled STAYS ANNOUNCED — it has
   no live entry path; an ACTIVE deal keeps its status, only the
   pending levels go).
2. Measured ledger effects (current tree): the 10 bound deals' final
   `entry_levels` go from the cancelled phantom on-chart level to `()`
   — today the ENTRY_CHANGE branch SUPERSDES the pending with the
   cancelled level itself (the ledger-side "renders identically"
   defect). Status/closures UNCHANGED: 9 deals closed via
   bulk_keep@9277 (or 8712), `trx_l_9` stays open — its terminal
   status becomes ANNOUNCED (today: phantom ACTIVE) with
   entry_levels=(). Deal timelines that RE-PLACE after a cancel keep
   working (dusk_l_4: cancel@8716 clears, «вернул отложку»@8732
   re-places and activates).
3. Do NOT add ENTRY_CANCEL to `_LEVEL_KINDS` (no corpus post-close
   cancel; a post-close cancel arriving later is future work).
4. 9001/9046 (deal=None): no ledger state, unchanged.

## Part D — tests (extend the existing suites)

Verbatim corpus controls: 8706/8716/8782/8786 (ENTRY_CANCEL, reversed
word order, «тоже»), 8803 (2 ENTRY_CANCEL + exit_partial stays),
8971 (убрал → CANCEL), 9001/9046 (unbound), 8908/8752 (market
companion → ENTRY_CHANGE, mode None), 8701/8732/8794 (mode="pending"),
8755 (manual, mode None); projection: resend exec limit/None split,
cancel-event shape (no place note, no exec, unbound note); matrix rows
(uncarryable 6.4 / degraded 6.2 / carried 6.4+execution_type_none);
ledger: cancel clears entry_levels + no activation (dusk_l_4 timeline,
trx_l_9 terminal ANNOUNCED). ~10-14 new tests.

## Integrator expectations (FINAL — measured on the landed-016 tree
`ffef14e`, 2026-11-30 08:38 tick; the draft's 7f037ea numbers below
superseded where they differ)

On ffef14e (post-016): facts **718** (entry_change 123→111,
entry_cancel 12 — kind reclassification, total unchanged); events 682
(entry_resend 123→111 = 101 exec"limit" + 10 exec None; entry_cancel
12; exit 280); wire 404/187/91 → **291/288/103** (carried −113 = 101
LIMIT→degraded + 12 CANCEL→uncarryable; degraded +101; uncarryable
+12); wire_notes: LIMIT events [6.2] (8973 adds no_source_binding),
CANCEL events [6.4] (9001/9046 add no_source_binding), NULL events
[6.4, execution_type_none] unchanged; **serialized per-message diff
EXACTLY the 112 ids = 11 CANCEL messages + 101 LIMIT messages; the 10
NULL-family messages byte-identical**; ledger summary unchanged
(190/176/14, all 016-landed numbers: exit_final 72 / stop_out 4 /
bulk_keep 83 / exit_bulk 17, untargeted 5), entry_levels cleared on
the 10 bound deals, trx_l_9 ANNOUNCED; both CLI sha pins move (pre-fix
pins on this tree, re-pinned at the 016 integration this tick: default
f0986f772836de7775333d23be35b3a05b4eddc054d5e4e7f9624a1c2222ff79,
--charts
58058a9bea9d0397ed1c226c8538067199044277374feac14674bcc788921dbf);
the integrator re-pins both after verification.

**Shift table (the landed-016 baseline, now real — 016 landed as
ffef14e with facts 718, events 682 exit 280, wire 404/187/91):** the
entry family is UNTOUCHED by 016 (measured disjointness — 016's diff
set {8710, 8855, 8955, 8962, 9090, 9167, 9301} ∩ ENTRY_CHANGE ids =
∅; re-verified this tick by re-running the classifier on the landed
tree: 12/101/10 identical), so on ffef14e: facts 718 (entry_change
111, entry_cancel 12), events 682 (entry_resend 111 + entry_cancel 12,
exit 280), wire 404/187/91 → **291/288/103**, diff set the SAME
112 ids.

## Reading points for the owner (flag at the next touchpoint)

- **Q15 (new)**: a pending-cancel on a never-activated deal (trx_l_9:
   announced@8790, pending cancelled@8803, nothing after) leaves the
   ledger ANNOUNCED with empty entry_levels — it still counts as
   "open" (no closure event exists; the channel gave none). Options:
   keep ANNOUNCED (manager recommendation — the ledger never claims
   entry, nothing is invented) vs a new CANCELLED status removed from
   open (a third terminal state — new summary semantics).
- **Q16 (new, minor)**: bulk pending cancels (9001 «ВСЕ оставшиеся
   отложки», 9046) stay unbound facts (no ledger resolution of "which
   pendings") — the ledger tracks no pending fills, so resolution
   would invent targets. Manager recommendation: keep unbound +
   no_source_binding.

## In-flight-016 interaction

Diff families are disjoint (measured this tick): 016 touches exit
framing only, 017 touches the entry family only. 017's baseline is the
landed-016 HEAD; each task's delta is measured on its own baseline
(the O16 sequencing rule). No StopState/slot collisions (017's ledger
branch touches entry_levels only).

## Scope guards (byte-identical after the fix)

The 10 NULL-family messages (8752, 8755, 8908, 8918, 8926, 8943, 8950,
8999, 9000, 9143); all 80 deferred_entry events; all DEAL_ANNOUNCED
facts/events; every non-entry event; 8803's exit_partial; the
8793/8804 O14 note families coexist unchanged on their LIMIT events.

## Constraints

stdlib only; pyright strict; ruff; no new deps; corpus files are not
fixtures; gates green before commit; repo-local identity
`Musafir (hermes-musafir) <hermes4@users.noreply.github.com>`; branch
`hermes/task-017-entry-cancels` cut from the FINALIZED spec's base
(the landed-016 HEAD), pushed with the explicit-URL GIT_SSH_COMMAND
recipe. Never commit to hermes/build or master.

## Deliverable

Branch pushed from musafir's own clone; report: files, decisions,
tests, pytest last line verbatim, commit hash. The integrator re-runs
gates + the independent corpus check (facts/events/wire tallies, the
112-id diff set, ledger effects, both CLI pins re-pinned).
