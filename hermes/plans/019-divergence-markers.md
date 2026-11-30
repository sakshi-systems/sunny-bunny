# Task 019 — O19 fix: divergence markers (suppressed-BU stop_ref + broker
law; stop-less placements named)

STATUS: **FINAL** (2026-11-30 13:12 driver tick; drafted 10:17 on ffef14e).
Base: the driver-pushed HEAD at dispatch (code tree `05e2515` = task 018
integrated — tasks 014–018 all landed and independently verified; gates
"375 passed"). Every number below RE-MEASURED on the landed tree this tick
(scratch o19_finalize.py + o19_finalize_9227.py): the fresh default-path
composition reproduced the pre-fix pin byte-identically
(`92af3b9b147eee04568222e1fe9b097ad329ab30aab68bf1f1bcb311e1461e83`, 576
lines); the --charts pre-fix pin
(`3cf6c49c91c62da98ca07dd138fad45028f4cea7a64304c19c8e7ae5cdf1a8da`)
verified on disk from the 12:34 integration record; 9227's stop fill
715.1 re-verified on the CURRENT code via a single-photo probe. The 017
(112-id) and 018 (180-id) diff sets were reproduced programmatically by
JSONL cross-diff. Dispatch: this tick, completion-chained
(`curl && hermes chat -q` driver cycle) per the 13:05 pipeline fix.

## Ruling (ORACLE O19, verbatim essence — mirror-and-law)

- The engine mirrors the channel honestly and marked; the broker stays the
  law of execution; divergences between them are EXPLICIT markers with
  behavior predictions — countable surfaces, never silent fitting.
- **A. Suppressed auto-BU («Без БУ»)**: the note carries the stop reference
  it concerns (`stop_ref: <price>`, e.g. 715.1), plus a divergence marker:
  «channel: no BU after this take; broker law: auto-BU — BU WILL be
  applied». The broker remains as built; the signal neither suppresses nor
  negotiates.
- **B. Deals without any stop**: the engine never invents a stop. It emits
  the deal as-is: `no_stop_in_channel` + wire-side `broker_requires_stop`
  (uncarryable/rejected) — the failed placement is named. Filling a stop,
  if ever, comes ONLY from settings with an explicit source (e.g. an МДС
  policy per instrument, `stop_source: settings_mds`) — a visible
  injection by the operator, never a guess by the engine. (Alternatively
  the broker evolves to accept stop-less positions; the requirement is an
  implementation property.)
- No-stop and suppressed-BU counts belong in the acceptance tallies.
- Acceptance reading point 7 CLOSED. Fix = this task.

## Corpus grounding (re-measured on the landed-018 tree, 2026-11-30 13:12)

### Structural census — where stops live in this channel

- **Announcements NEVER carry stop levels**: 0 of 188 announcement facts
  have a `role="stop"` level (announcement level roles: entry 188, take 3;
  the draft's "190" was the DEAL count, corrected). The stop is never part
  of the 📌 message — verbatim 8700 «📌 1000PEPE / USDT - 1D | Отложка |
  #1000pepe_l_25», 8795 «📌 ETH / USDT - 1D | Новая отложка, на 3 СП, пока
  без тейка | #eth_l_20».
- **190 deals = 141 never-stop + 47 later-stop + 2 priced.** The 47 get
  their stop level only via a LATER `stop_set` statement, always after the
  announcement (measured first-stop message ≠ announcement message for
  every one of the 47; examples: xmr_l_2 8707→8713 «#xmr_l_2 - закрыл 75%
  позы | Стоп в БУ», eth_l_20 8795→9199 «… | Стоп в БУ здесь»). The
  later-stop family is dominated by «Стоп в БУ» statements after takes.
  The 2 priced-stop deals are the O15 breakeven stop-outs (ada_l_18@9274,
  dusk_l_7@9090) — engine-recorded at-breakeven outcomes with no stop_set
  fact; they are WITH-stop deals, outside 019's never-stop set.
- The stop-less criterion (ledger `stop.level is None`) is
  **path-independent**: level EXISTENCE is profile-determined; the chart
  reader only fills prices of existing levels, never creates one. 141
  stop-less deals on both CLI paths.
- No placement event carries `stop_price` today (0 of 311 entry-family
  events — all stop levels in this corpus are on-chart or absent).

### Part A — the 43 suppression-note carriers

Exactly **43 events, all `exit` kind, on 43 distinct messages** (message
scoping: `bu_suppressed` = any negated STOP_SET in the message, the
existing 007 Part-B rule). Full id list (measured): 8925, 8991, 8997,
8998, 9005, 9032, 9035, 9047, 9048, 9050, 9053, 9055, 9060, 9075, 9084,
9087, 9113, 9142, 9148, 9161, 9162, 9191, 9201, 9207, 9208, 9209, 9213,
9217, 9218, 9220, 9227, 9228, 9229, 9230, 9231, 9234, 9236, 9237, 9239,
9255, 9258, 9267, 9299. O19's named example: 9227 «#bnb_l_19 - закрыл
треть | Без БУ | Тоже еще из старых лонгов, на 2 СП».

Stop-reference availability (measured, both CLI paths):

- **Every carrier message's negated STOP_SET fact HAS a level (43/43)** —
  all on-chart (`price=None, on_chart=True`, role stop, note «no BU
  move»); none text-priced.
- On the **default path** (no OCR): all 43 levels unread → the reference
  exists but its price is chart-only.
- On the **--charts path**: exactly **ONE** level is OCR-readable —
  **9227 → 715.1** (O19's own example is the only chart-readable stop
  reference in the whole family); the other 42 stay on-chart-unread.
- 16 of the 43 carrier deals have a ledger stop level (on-chart); none of
  those ledger levels is chart-filled in these messages either.

### Part B — stop-less placements

- **227 placement events on 225 distinct messages** (entry 74 /
  deferred_entry 66 / entry_resend 87) whose deal is in the 141-deal
  never-stop set. Current wire support of exactly those events:
  **carried 81, degraded 146**. (Post-017 shift: 10 stop-less resends
  became `entry_cancel` — resend 97→87; cancels place nothing and stay
  UNMARKED, measured 10 entry_cancel events on stop-less deals; 1 further
  placement event is unbound (`no_source_binding`) and unmarked.)
- Non-placement events of stop-less deals (take_level / exit /
  stop_statement / size / correction) are NOT marked — the ruling names
  **the failed placement**; the channel's outcome observations stay as
  they are.

### Diff-set interactions (per-task-baseline rule)

- Part A ∩ task-017 diff (112 ids, reproduced by cross-diff) = **∅**;
  Part A ∩ task-018 diff (180 ids, reproduced) = **∅**.
- Part B ∩ task-017 = **80 ids** (was 89 at draft: the 017
  resend→entry_cancel flip removed 10 stop-less resends, 9 messages left
  B); Part B ∩ task-018 = **135 ids** (size-less announcements — those
  messages now carry BOTH the 018 size_source note and the 019 marker).
  Each task's delta is measured on its own baseline — never blame
  017/018 for 019's movement or the reverse.

## Design

### Part A — projection: the suppression carriers gain two markers

In `src/analyst/domain/signals/projection.py` (where
`NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE` is attached today):

1. **Stop reference** (local note, the O14 embedded-value pattern):
   resolve per EVENT, in order:
   a. the same-message negated STOP_SET fact whose `deal_id` matches the
      event's `strategy_source_id`; if none matches and exactly one
      negated STOP_SET fact exists in the message, use it; take its first
      `role="stop"` level;
   b. fallback: the ledger deal's stop level (the deal the exit belongs
      to);
   c. neither → unknown.
   Rendering (local.notes only — the value is informational, the wire's
   stop slots belong to entries):
   - price known → `stop_ref_<repr(price)>` (e.g. `stop_ref_715.1`);
   - level exists, price `None` (on-chart, unread) → `stop_ref_on_chart`;
   - no level at all → `stop_ref_unknown`.
   Measured outcome: default path — all 43 `stop_ref_on_chart`;
   --charts — 9227 `stop_ref_715.1`, the other 42 `stop_ref_on_chart`.
2. **Divergence marker**: new note
   `divergence_channel_no_bu_broker_auto_bu` («channel: no BU after this
   take; broker law: auto-BU — BU WILL be applied») attached to EVERY
   event that carries the suppression note. It joins
   `WIRE_DOMAIN_NOTES` in `src/analyst/adapters/output/matrix.py` (a
   behavior prediction about the broker — §6-family honesty, rides
   `wire_notes`, countable).
3. `wire_support` UNCHANGED for Part A: exit rows classify on percent;
   the markers are notes, not classification. `stop_ref_*` stays local
   only (never in `wire_notes`).

### Part B — projection + matrix: stop-less placements named

1. Projection: placement-class events (`entry`, `deferred_entry`,
   `entry_resend`) whose resolved deal (fact's `deal_id`; unbound facts —
   `deal_id=None` — get NO marker, the `no_source_binding` note already
   covers them) is in the never-stop set (ledger `stop.level is None`)
   gain the local note `no_stop_in_channel` (O19's exact name).
2. Matrix (`src/analyst/adapters/output/matrix.py`): new
   `MatrixCondition.STOP_LESS` — holds iff
   `NOTE_NO_STOP_IN_CHANNEL in event.notes`. Three rows inserted BEFORE
   the kind's existing rows (first match wins):
   - `(ENTRY, STOP_LESS) → UNCARRYABLE, (GAP_BROKER_REQUIRES_STOP,)`
   - `(DEFERRED_ENTRY, STOP_LESS) → UNCARRYABLE,
     (GAP_TRIGGERED_EXECUTION_TYPES, GAP_BROKER_REQUIRES_STOP)`
   - `(ENTRY_RESEND, STOP_LESS) → UNCARRYABLE,
     (GAP_NO_EDIT_DELETE_EVENTS, GAP_BROKER_REQUIRES_STOP)`
   Rule: the kind's existing gaps KEEP their positions, the new
   `GAP_BROKER_REQUIRES_STOP = "broker_requires_stop"` (O19's exact wire
   name) is appended. Non-stop-less placements match the existing rows
   unchanged.
3. The existing None-blocker mechanism is untouched (a stop-less entry
   with `execution_type=None` still carries its
   `execution_type_none`-blocker note alongside the new gap).

### Part C — tests

Unit tests (extend the projection/matrix test modules):
- stop_ref resolution: deal-matched fact level → price rendering; single
  un-matched fact; ledger fallback; unknown; on-chart-unread rendering
  (each branch);
- the divergence marker present on every suppression carrier event,
  absent otherwise; in `wire_notes` (WIRE_DOMAIN_NOTES membership);
- `no_stop_in_channel` on placement events of never-stop deals ONLY;
  unbound placement facts unmarked; chart-stop deals' placements
  unmarked; later-stop deals' placements unmarked;
- matrix STOP_LESS rows: all three kinds → uncarryable with the exact
  gap tuples above; non-stop-less events classify as today;
- guards: 9202 byte-identical (the ltc_l_7 narrative divergence stays a
  census note, not a marker — O19's ruling covers suppressed-BU and
  no-stop, and the 9202 subordinate clause is neither).

## Expected numbers (re-measured on the landed-018 tree, 13:12 tick)

- facts 718, event count 682, event kinds, no_signal tallies, ledger:
  ALL unchanged (019 changes notes and wire classification only — no
  new facts, no new events, no ledger state).
- wire support: **291/288/103 → 210/142/330** (−81 carried, −146
  degraded, +227 uncarryable — the Part B flip).
- serialized per-message diff EXACTLY **268 ids** = 43 (Part A) + 225
  (Part B), disjoint (measured A∩B=∅). Part A messages: note-only
  changes (`local.notes` + `wire_notes` gain the markers; all 43 exit
  events are wire-DEGRADED today and STAY degraded — markers never
  classify). Part B messages: placement events gain `no_stop_in_channel`
  (local) + `broker_requires_stop` (wire) + support flip; every other
  event in those messages byte-identical.
- --charts path: same 268-id diff; 9227's exit gains `stop_ref_715.1`
  (the only OCR-readable reference — re-verified on the current tree);
  the 011 invariant holds (chart-vs-default deltas confined to
  price/notes slots).
- Both CLI pins move by design (pre-fix pins on this tree, verified
  byte-identical: default
  `92af3b9b147eee04568222e1fe9b097ad329ab30aab68bf1f1bcb311e1461e83`,
  --charts
  `3cf6c49c91c62da98ca07dd138fad45028f4cea7a64304c19c8e7ae5cdf1a8da`);
  the integrator re-pins after verification.
- Post-017/018 shift (already folded into the numbers above): stop-less
  resends re-count 97→87 (10 became entry_cancel — NOT placement,
  unmarked); 018 changes no counts; the 2 O15 breakeven stop-out deals
  are with-stop, unmarked.
- Guards: 9202 byte-identical; the 47 later-stop deals' placement events
  (69 measured) unmarked; chart-stop and priced-stop deals unmarked.

## Acceptance tallies (O19's "countable surfaces")

At integration the DRIVER updates `hermes/ACCEPTANCE.md` tallies with the
measured counts (musafir's deliverable is code + tests + report — the
docs surface rides the integration commit):
**never-stop deals 141; no-stop placement events 227 (uncarryable,
`broker_requires_stop`); suppressed-BU events 43 (divergence markers,
`stop_ref` 1 chart-readable — 9227/715.1 — 42 on-chart, 0 unknown on
this corpus).**

## Reading point for the owner (Q19, flag at the next touchpoint)

The 47 later-stop deals: their ENTRY events carry `stop_price=None` at
placement time (the stop arrives as a LATER statement — «Стоп в БУ»
after a take — which is itself uncarryable at this pin per §6.5). O19-B
is deal-scoped ("without ANY stop"), so 019 leaves them unmarked.
Measured blast radius if the owner ever wants entry-time scoping: 47
deals' placement events (re-measure then). Manager recommendation: keep
out of 019 (the ruling's wording is deal-scoped); the temporal surface
is the owner's to rule at acceptance.

## Constraints

- **No stop invention, ever** — and NO settings stop-injection in this
  task: O19 names `stop_source: settings_mds` as a possible FUTURE
  operator injection; it is a recorded design surface, not built here.
- The divergence markers never change facts, event kinds, event counts
  or ledger state; `strategy_source_id` untouched.
- stdlib only; pyright strict; ruff; no new deps; corpus files are not
  fixtures; gates green before commit.
- Integrator (driver) runs the corpus check after landing: the 268-id
  diff, the 210/142/330 tallies, both CLI pins, the 011 invariant, the
  guards (9202; the 47 later-stop entries; chart-stop deals).

## Deliverable

Branch `hermes/task-019-divergence-markers` from musafir's clone
(base = the driver-pinned HEAD at dispatch), pushed by musafir
(explicit-URL recipe). Report: files, decisions, tests, pytest last
line, commit hash. Detection: response-file-or-branch-push; watchdog
2× the 45–60 min cap.
