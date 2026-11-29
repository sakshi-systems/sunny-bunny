# Plan 004 — profile hardening (residual action shapes)

Fourth stage of the text profile. Driver: the O4 coverage audit of
2026-11-29 (driver tick, numbers in `hermes/JOURNAL.md`): all 574 text
messages yield ≥1 fact and the pure-O4 class (no dictionary vocabulary)
is empty, but 69 non-announcement messages carry action-zone lines with
vocabulary that produced no fact. Classified: 14 tag-only residuals
(documented first-tag attribution — unchanged), ~41 correct drops
(outcome prose, market/hedge talk, status statements — unchanged), and
7 real gaps below. Executor: musafir in `~/projects/testlab-musafir`,
branch `hermes/task-004-profile-hardening` cut from `origin/hermes/build`.
Base: tasks 002+003 (`profiles/traders_team.py`, contract in
`domain/channel/facts.py`, oracle `hermes/ORACLE.md`).

## Contract change (`domain/channel/facts.py`)

- Add `FactKind.SIZE_REPORT` — a deal-size statement from the text
  («на 2 СП», «В сделке 2 СП», «в сделке было 2СП»): carries `size_sp`,
  evidence verbatim, NO engine action (it reports the denominator the
  engine's share math needs; it is not a size directive — that stays
  `SIZE_OVERRIDE`).

## Parser changes (`profiles/traders_team.py`)

1. **Mixed-action multi-tag messages (8803 — the engine-relevant fix).**
   Current: `len(own) >= 2` turns any exit into EXIT_BULK for ALL own
   tags. Corpus truth for 8803: `#link_l_11 - этот откупился` (exit of
   ONE deal) + `А вот эти 2 лимитки снял:` + tag lines `#zec_l_10`
   `#trx_l_9` (pending orders CANCELLED — an entry-family action).
   Rules:
   - «снял/убрал … лимитк» (cancel verb + «лимитк», mirroring the
     «отложк» shapes, either word order) is an ENTRY action; a bare
     «лимитк» mention without a cancel verb stays a non-action
     (unchanged, 002).
   - When the exit line itself carries a tag, that exit attributes to
     THAT tag (EXIT_PARTIAL, откуп family, 002 semantics), not to all
     own tags; the cancel line's following tag lines each get an
     ENTRY_CHANGE (pending cancelled).
   - EXIT_BULK for all own tags stays ONLY when the exit line carries
     no tag of its own (the 002 bulk shape, e.g. one «закрыл всё» line
     + a tag list).
   Expected: 8803 → EXIT_PARTIAL(link_l_11) + ENTRY_CHANGE(zec_l_10) +
   ENTRY_CHANGE(trx_l_9); EXIT_BULK count 37 → 34.
2. **Future-tense entry verbs (8794).** «Поменяю отложку» is a dropped
   ENTRY_CHANGE: extend the entry-action vocabulary with future forms
   (поменяю, переставлю, выставлю when beside «отложк»/«лимитк»).
   Attribution follows the standard rule (message deal — here
   eth_l_19); the under-resolution (text does not name the deal whose
   pending changes) rides the evidence, nothing invented.
3. **Deal-size statements (9175, 9227, 9255).** Extend size extraction
   beyond «на N СП»: «В сделке N СП», «в сделке было N СП» → one
   SIZE_REPORT fact (`size_sp=N`) attributed to the message's resolved
   deal. «+1.5 СП» (taken amount) stays evidence-only — no invented
   fields; `size_sp` stays `int` (corpus deal sizes are integers).
4. **Deferred levels on non-announcements (9166, 8779).** O3 defers TP
   only on announcements; the same state appears on action messages:
   - 9166 «Пока что без стопа и тейка, выставлю позже» → TP_CHANGE
     with `Level(None, True, "take", note="tp deferred")` + STOP_SET
     with `Level(None, True, "stop", note="stop deferred")`; the note
     is the honesty carrier (no level exists yet; `LEVEL_ON_CHART`
     would lie — the level is not on the chart, it is not set).
   - 8779 «Без тейка» on a non-announcement → TP_CHANGE with the same
     deferred take level (revises the 003 decision «no extra fact»).
   - Extend the «без …тейка» matcher to «без стопа и тейка».
5. **Strong-final variant (8843).** «Готов ✔️» joins `Готово` /
   `Well Done` / `Сделка закрыта` in the strong-final vocabulary
   (`Готов\b` — «Готово» already matches; the bare form does not).
   8843 keeps its one exit fact; a standalone «Готов ✔️» message now
   parses as EXIT_FINAL (construct the test — the corpus has none
   standalone).
6. **Remainder-share statement (9077, minor).** «на руках осталась 1/3
   позы» on an exit message: include the line in that exit fact's
   evidence (exit-adjacent info; no new field, no computed share).
7. **Keep-list exception on entry (9001, minor).** «* Кроме товарки»
   beside a pending-cancel: append the exception line to the
   ENTRY_CHANGE evidence (no new flag; the closed uncertainty set
   stays).

## What must NOT change (regression locks)

Outcome prose («Сняли +N% роста», «в мини-профит/убыток», 9221/9238/
9266 family), status statements («Оба ранее поставленных тейка
актуальны», 9274), hedge prose (O5, 8811/8806), position listings
(9173), market talk — stay dropped/COMMENTARY. Tag-only residuals in
single-action multi-tag messages keep first-tag attribution. The
UNPROCESSED set stays as 003 left it (9165 and its family); the O4
COMMENTARY-vs-UNPROCESSED labeling question is a reading point for the
owner at acceptance, NOT a code change (the class is empty at message
level in this corpus).

## Tests (`tests/test_text_profile.py`, extend; ~8 new)

Verbatim corpus examples per rule: 8803 (three-fact mix, no EXIT_BULK),
8794 (future-tense entry), 9175/9227/9255 (SIZE_REPORT, size_sp, taken
amount evidence-only), 9166 (two deferred facts, notes), 8779 (deferred
take on add-on message), 8843 (Готов variant; standalone construction),
9077 (remainder line in evidence), 9001 (exception line in evidence).
Plus one regression: a true bulk message (one verb line + tag list)
still emits EXIT_BULK for every tag.

## Integrator corpus check (expectation)

~716 facts (709 − 3 EXIT_BULK + 1 EXIT_PARTIAL + 3 ENTRY_CHANGE + 2
TP_CHANGE + 1 STOP_SET + 3 SIZE_REPORT); EXIT_BULK 34; SIZE_REPORT 3;
no change to UNPROCESSED (1) or COMMENTARY (48); covered message_ids
stay 574/574.

## Constraints

Same as 002/003: stdlib only, pyright strict, ruff, no new deps, no
invented prices/times/shares/levels, corpus files are not fixtures.
Deliverable: branch pushed from musafir's own clone (explicit-URL push
recipe), report with files, decisions, tests, pytest last line
verbatim, commit hash.
