# DRAFT (manager) — remaining profile-layer rulings: O16, O17, O18

> Input for the driver's task sequencing (016+). Numbering belongs to
> the driver queue — 014/015 are already its (ledger O14; breakeven O15).
> Content: the profile-side fixes not yet carried by any landed task.

First of two fix tasks carrying the acceptance rulings into the code.
Touches the PROFILE and the FACT CONTRACT only. Executor: musafir in
`~/projects/testlab-musafir` on the driver-assigned branch. Read
`hermes/ORACLE.md` O14–O20 first.

## Changes

1. **O16 — retrospective framing is COMMENTARY** (profiles/
   traders_team.py): markers «тем не менее», «большая часть … закрыта»,
   past-tense praise with ✔ never produce exit facts. Control: corpus
   msg 9090 («оставшаяся треть вылетела в БУ. Тем не менее, бОльшая
   часть сделка закрыта с профитом ✔️») yields its stop_out fact and NO
   exit fact.
2. **O17 — «снял отложку» becomes cancel-only** (facts.py +
   profile): new `FactKind.ENTRY_CANCEL`; «снял (эту) отложку» /
   «снял отложку» → ENTRY_CANCEL (no entry_change, no place half);
   «поменял отложку» stays ENTRY_CHANGE (the LIMIT rendering is 015).
   Control: 8706/8716 → ENTRY_CANCEL; 8701 → ENTRY_CHANGE.
3. **O18 — size defaults to 1 СП** (profile): an announcement or
   add-on that states no size gets `size_sp = 1` with a local note
   `size_source: default` (visible injection, not a guess; O19's
   settings-source pattern). Stated sizes keep their verbatim source.
4. **O15 — «вышла в ноль» is a stop-out at breakeven** (profile):
   the phrase family («вышла в ноль», «вышла в БУ», «вылетела в БУ»
   when closing) maps to a stop-out fact with stop_kind breakeven, not
   an exit fact. (The auto-BU DEFAULT after first take is engine-side —
   015.) Control: 9274 («вышла в ноль») → single stop-out-breakeven
   fact.

## Tests (tests/test_text_profile.py, extend)

Verbatim corpus lines: 9090 (no exit fact), 8706/8716 (ENTRY_CANCEL),
8701 (ENTRY_CHANGE), an announcement without size (size 1, source
default), a stated-size announcement (verbatim source), 9274
(stop-out breakeven). ~7 new tests.

## Constraints

stdlib only; pyright strict; ruff; no new deps; corpus files are not
fixtures; gates green before commit. Integrator runs the corpus check
after landing (expect: no exit fact on 9090; ENTRY_CANCEL present;
sizes defaulted where absent; 9274 stop-out).

## Deliverable

Branch pushed from musafir's clone (GIT_SSH_COMMAND recipe), report:
files, decisions, tests, pytest last line, commit hash.
