# Task 016 — O16 fix: redundant closes (emit + annotate) and
non-action exit framing

STATUS: **FINAL** (2026-11-30 07:29 driver tick). Base: `3d5a223` (pushed
hermes/build HEAD — task 015 INTEGRATED this tick; every number below
re-measured on the landed-015 tree: CLI JSONL + engine dump + the
baseline probes listed in the integrator table). The draft's pre-015
measurements (06:58 tick, on 063f50f) are superseded; the
in-flight-015 interaction is RESOLVED (section at the end).

## Ruling (ORACLE O16, verbatim essence)

- A close event for an already-closed position is a NORMAL outcome:
  the consumer treats the broker's "nothing to close" error as
  CONFIRMATION of closure, not a failure. The engine NEVER suppresses
  a close event on ledger grounds — the ledger is a reconstruction
  that can drift (O14's lesson), so it may only ANNOTATE, never veto.
- Retrospective framing («тем не менее», «большая часть была закрыта
  с профитом», past-tense praise) is COMMENTARY — no exit fact is born
  from it. 9090's closer is the single stop_out (O15); the false exit
  1.0 must not appear.
- Event-level: when the ledger's own math says remaining = 0 at
  emission, the event carries `ledger_redundant_close` in local notes
  — visible, informational, non-suppressing.
- Acceptance reading point 4 CLOSED by this ruling.

## Corpus grounding (measured this tick on 063f50f)

### A. Non-action exit framing — the measured diff set is EXACTLY 6

Corpus-wide census over all exit-family facts (regex families +
prefix-ledger replay + manual adjudication of every hit):

| id | defect line (verbatim) | defect grammar | today | after fix |
|----|------------------------|----------------|-------|-----------|
| 9090 | «Тем не менее, бОльшая часть сделка закрыта с профитом ✔️» | concessive + partitive retrospective summary | exit_final (bound dusk_l_7) + stop_out | stop_out ONLY — O16's named case |
| 8855 | «…поэтому часть сделок можно будет закрыть с небольшим убытком…» | modal-conditional future, unbound | exit_final (deal=None) | COMMENTARY (fallthrough) |
| 8710 | «…единичные альты начали закрывать разрыв от 10 октября…» | third-party subject, non-position object («разрыв»), unbound | exit_final (deal=None) | COMMENTARY (fallthrough) |
| 8955 | «…сейчас так и будем прыгать от "открыто" к "закрыто" и обратно…» | quoted STATE words (strait open/closed), unbound | exit_final (deal=None) | COMMENTARY (fallthrough) |
| 9167 | «Неудачно конечно получилось с ранним закрытием, но…» | instrumental verbal noun «закрытием», unbound | exit_final (deal=None) | COMMENTARY (fallthrough) |
| 9301 | «…буду смотреть как закроется неделя…» | future-reflexive + time-period subject, unbound | exit_final (deal=None) | COMMENTARY (fallthrough) |

All six currently emit `exit` events: `percent="1.0"`,
`wire_support=carried`, notes `full_close_is_cancel_then_exit_100`
(+ `no_source_binding` on the five unbound). 9090 also carries its
`stop_out` event (uncarryable, `broker_side_execution_report`) — that
one STAYS.

**Legitimate families that must stay byte-identical (scope guards):**

- Bound passive completion echo: «Сделка закрыта (в полный
  профит)? ✔/✅» — corpus evidence lines 9049, 9051, 9062, 9072,
  9073, 9261, 9264 carry exit_final on the passive line ALONE, bound
  to a deal (the channel's completion report style). Passive status +
  deal binding is a REAL final close. 33 further sites pair the echo
  with a first-person action line (8834, 8856, 9019 … 9296).
- Third-person ASSET subject closing a POSITION SHARE: «серебро
  закрыло последний тейк» (8891), «медь … закрылся единственный тейк»
  (9056), «серебро … закрыло финальный тейк» (9094) — the object is a
  take/remainder, the deal is bound. NOT the 8710 pattern (object
  «разрыв» = a price gap, no deal).
- Strong-final markers: «готово ✔️» / «Готов» (8941's exit comes from
  «готово», NOT from the trailing musing «можно было и подождать») —
  control for the modal guard.
- Praise-with-✔ AFTER a real action line (the 34-hit family): the
  ACTION line carries the fact; the praise line itself never matches
  exit grammar. Unchanged.

**Correction of the manager draft** (draft-remaining-oracle-profile-
fixes.md said «praise-with-✔ produce no exit facts»): the census
refines it — praise/passive lines birth exits ONLY when bound to a
deal; the measured non-action set is the 6 above, no ✔-family site
changes. The draft was input; this table is the contract.

### B. Redundant closes — prefix-ledger replay (remaining at emission)

Replay: for each fact-level exit/stop_out fact, the ledger built from
the facts strictly before it; bulk closures likewise (prefix at the
closing message). Result on 063f50f:

- **Fact-level, remaining=0.0 before application: exactly 2** —
  8962 (`#neo_l_3 - закрыл все в остаточный профит`, applied to
  neo_l_3; takes 8915 0.5 + 8930 0.5 consumed the whole share BEFORE
  the message — a genuine author action arriving after the ledger's
  math says 0: emit + annotate) and 9090 (its exit fact is removed by
  Part A grammar — NOT by the note; the note never suppresses).
- **Bulk-resolved closures, remaining=0.0 before the closing message:
  0 of 100.**
- **Stop_out facts with remaining=0.0 before: 0** (9090's stop_out had
  1/3 remaining — it IS the closer).

Post-fix, exactly ONE event carries the note: **8962**.

## Part A — profile: exit grammar requires author-as-actor (or the
bound completion echo)

Implement as minimal negative guards in the existing exit matcher
family (placement and regex shape are the implementer's; the
BEHAVIOR is pinned). One guard per measured grammar, each with its
control:

- **A1 concessive/partitive retrospective**: a line containing «тем
  не менее» OR «большая/бОльшая часть … закрыт(а)» never yields an
  exit fact. Corpus: 9090. Controls: 9049/9051/9062/9072/9073/9261/
  9264 (bound passive echo, byte-identical).
- **A2 modal-conditional**: «можно (было |будет |бы )?…(закрыть |
  закрываться)» never yields an exit fact. Corpus: 8855. Control:
  8941 («готово» carries the exit).
- **A3 non-position object**: exit verb with object «разрыв» («…
  закрывать разрыв») never yields an exit fact. Corpus: 8710.
  Controls: 8891/9056/9094 (asset-subject closing a take).
- **A4 instrumental verbal noun**: «закрытием» / «открытием» never
  yields an exit fact (extends the 006 genitive «до закрытия» rule;
  this is the musafir-recorded gap from the 19:18 review, now
  confirmed in corpus). Corpus: 9167.
- **A5 future-reflexive time subject**: «закроется /закроются» never
  yields an exit fact (a week/day/candle closes, not a position).
  Corpus: 9301.
- **A6 quoted state words**: «"открыто" /"закрыто"» in quotes never
  yields an exit fact. Corpus: 8955.

Post-fix classification path: the five UNBOUND sites fall through the
existing `_fallthrough` (market talk → COMMENTARY fact, evidence =
message line 1 — today's shape); 9090 keeps its stop_out fact (the
stacked-action path) and yields NO fact for the retrospective line
(non-action lines never yield their own facts in the stacking design).

## Part B — projection/ledger: `ledger_redundant_close` (emit + annotate)

- **B1 (state at emission).** The ledger exposes, per application,
  the applied deal's `remaining_share` BEFORE the fact applied (e.g.
  a `remaining_share_before: float | None` field on FactApplication,
  None when no deal / unknown — implementation shape is the
  implementer's; the SEMANTICS are pinned). The projection needs no
  replay: prefix state rides the application log.
- **B2 (the note).** For every emitted `EXIT` event (fact-level AND
  bulk-resolved), when the applied deal's math says `remaining_share
  == 0.0` before the closing fact: `local.notes` gains
  `ledger_redundant_close`. Informational — `wire_support` and
  `wire_notes` UNCHANGED (the consumer treats "nothing to close" as
  confirmation — O16). The note NEVER gates, drops, or rewrites
  anything: no suppression exists anywhere in this task. Stop_out
  events take no note (execution reports, not close requests; census:
  0 candidates anyway).
- **B3 (post-fix census).** Exactly 1 event carries the note: 8962's
  exit (all fields as today, plus the note). Bulk exits: 0.
- **B4 (ledger).** 9090's exit_final removal changes dusk_l_7's
  ledger outcome: it closes via its stop_out (the O15/O16 single
  closer) — `closed=("stop_out", 9090, time)`, `reopened=False`
  (today the exit_final reopens it: `reopened=True`, closed by
  exit_final@9090). The five unbound removals leave the untargeted
  list. No other deal state moves.

## Part C — tests

1. Grammar units (synthetic lines): each guard's defect line → no
   exit fact; each control line → today's exit fact (bound echo,
   «готово» + musing, «серебро закрыло последний тейк»); negation
   guards unchanged.
2. Projection: 8962's exit event = today's fields + the
   `ledger_redundant_close` local note (nothing else moves on the
   line); 9090 emits ONLY its stop_out event; 9049/9051 byte-identical.
3. Ledger: dusk_l_7 closes stop_out@9090, reopened=False, remaining
   0.0; neo_l_3 unchanged (closed exit_final@8962 — the note does not
   alter ledger state).
4. Corpus invariants (both CLI paths): per-message serialized diff vs
   the pre-fix run is EXACTLY {8710, 8855, 8955, 8962, 9090, 9167,
   9301}; 8962 = note-only; the other six = exit event gone (five →
   no_signal commentary, 9090 → stop_out only); one-of invariant
   everywhere; no new note kinds beyond `ledger_redundant_close`.

## Integrator expectations (FINAL — measured on the landed-015 tree
`3d5a223`, 2026-11-30 07:29 tick)

Baseline probes re-measured this tick on 3d5a223: exit-event percents
179×"1.0" / 95 fractional / 12 None; dusk_l_7 `closed=("exit_final",
9090, …)`, `reopened=True`; neo_l_3 `closed=("exit_final", 8962, …)`,
`reopened=False`; re_announced 4 (incl. dusk_l_7); untargeted 10;
no_signal commentary 51 / voice 2 / unprocessed 1 / channel_meta 4;
the 7 sites' serialized shapes exactly as the draft table (9090's
stop_out now carries `local.stop_kind="БУ"` — baseline, 015).

After the fix (on 3d5a223):

- Facts: 719 → 713 (exit_final 78 → 72; commentary 51 → 56).
- Events: 688 → 682 (exit 286 → 280; stop_out 4 unchanged — 9090's
  stop_out stays).
- no_signal: commentary 51 → 56 (voice 2, unprocessed 1, channel_meta
  4 unchanged).
- Wire: carried 410 → 404; degraded 187; uncarryable 91.
- Exit percents: 173×"1.0" / 95 fractional / 12 None (was 179/95/12).
- Ledger: closed 176 (exit_final 73 → 72, stop_out 3 → 4, bulk_keep
  83, exit_bulk 17); open 14; untargeted 10 → 5; re_announced 4 → 3
  (chz_l_4, axs_l_2, dusk_l_4 remain; dusk_l_7 drops out);
  dusk_l_7 `closed=("stop_out", 9090, …)`, `reopened=False`,
  `remaining_share=0.0`; neo_l_3 unchanged.
- `ledger_redundant_close` events: exactly 1 (8962).
- Serialized per-message diff: exactly {8710, 8855, 8955, 8962, 9090,
  9167, 9301} on BOTH CLI paths; 8962 = note-only; five → no_signal
  commentary; 9090 → stop_out only (with its БУ stop_kind).
- Both CLI sha pins move by design; pre-fix pins on this tree (re-pinned
  at the 015 integration, 07:29 tick): default
  bc37b6f8925ab9e55a046e5f4b54259028d5e56d3aeb0d1fbfc38b300c53635c,
  --charts
  9acde17f9f874802de3523f4ef9d8a2a5b0ec901fc3b5e3e67134b50770d3051;
  the integrator re-pins both after verification.

## In-flight-015 interaction (RESOLVED at the 07:29 integration)

Task 015 LANDED: musafir 71cfb53 → cherry-picked 3d5a223 on
hermes/build, independently verified by the 07:29 tick (gates "325
passed in 16.64s" / "325 passed in 36.46s"; 34/34 + charts checks;
JOURNAL 07:29). Every pin this section required is CONFIRMED on the
landed tree: the 7-id diff set is disjoint from 015's except the
shared 9090; 9090's stop_out carries `local.stop_kind="БУ"` (015's
baseline, not 016's delta — 016's 9090 delta is the exit removal
ONLY); the fact-count baseline is exit_final 78 / commentary 51
(9274's fact is a STOP_OUT since 015). The integrator table above is
measured on 3d5a223.

- 9090 sits in BOTH tasks' blast radius: 015 flips its stop_out's
  `stop_kind` to «БУ»; 016 removes its exit fact. Sequencing is
  already pinned (spec 015 §O16 interaction): 015 first, 016 on its
  baseline; 016's 9090 delta = the exit removal ONLY (stop_kind is
  baseline).
- 015's B1/B2 (StopState.no_bu_requested, DealState property) do not
  collide with B1 here (a FactApplication field — different slot).
- 015's diff set {8723, 8871, 9090, 9274} ∩ 016's {8710, 8855, 8955,
  8962, 9090, 9167, 9301} = {9090} — the per-task-baseline rule (O16
  wording) governs: each delta measured on its own baseline.
- If 015's landing changes any number this spec pinned (it should not
  — see the shift table), the finalize tick re-derives ALL of them
  before dispatch.

## Scope guards (byte-identical after the fix)

- 9202 — the subordinate retrospective «(т.к. прошлый #ltc_l_7 выбил
  последнюю треть в БУ)» inside ltc_l_8's announcement yields no exit
  fact TODAY (verified this tick: only ltc_l_8's announcement fact);
  the guards change nothing there. The ltc_l_7 mirror-vs-narrative
  divergence finding (06:24) stays owner-facing, task 019's surface.
- 8941, 8891, 9056, 9094, 9049, 9051, 9062, 9072, 9073, 9261, 9264,
  8856 — the legitimate-family controls above.
- The 9277 bulk family (82→81 after 014) — no bulk redundancy
  candidates (census: 0 of 100).

## Task shape

Executor: musafir, own clone, branch `hermes/task-016-redundant-
closes`, base = the landed-015 hermes/build HEAD at dispatch. One
task (profile guards + note plumbing + tests ≈ task-006/014 scale,
within the 45–60 min cap). Constraints: stdlib only, no new deps,
pyright strict, ruff, corpus files never fixtures, gates green before
push; report files, decisions, pytest last line, commit hash.
