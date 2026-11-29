# Plan 003 — profile completions (stacking, negation semantics, unprocessed rule)

Second stage of the text profile, driven by the owner's oracle
(`hermes/ORACLE.md` — read it first; every rule below cites its O-number).
Executor: musafir in `~/projects/testlab-musafir`, branch
`hermes/task-003-profile-completions` cut from `origin/hermes/build`.
Base: task 002 (`profiles/traders_team.py`, contract in
`domain/channel/facts.py`).

## Changes to the contract (`domain/channel/facts.py`)

- Add `FactKind.UNPROCESSED` — a message the standard dictionary cannot
  parse (O4): one fact, evidence carries the text, no engine action.
- Add uncertainty flag `time_interpolated` (O6).
- Add uncertainty flag `chart_authoritative` for levels whose price came
  from text decimals (O8: text price is secondary evidence).
- `Level` gains nothing else; `tp_deferred` state (O3) is expressed as
  `Level(None, True, "take", note="tp deferred")` on announcement facts.

## Parser behavior (profiles/traders_team.py)

1. **Stacking (116 messages carry ≥2 actions)**: a message emits ALL its
   actions, not just the dominant one. Order: announcement → mode lines →
   action markers found in text order. `—`-divider tails stay COMMENTARY.
2. **Negation semantics per O3**:
   - «Без БУ» / «без бу» → EXIT_PARTIAL (market, share from text if
     stated) + STOP_SET stays-fact (note "no BU move"; NOT a breakeven
     move).
   - «Стоп в БУ пока что НЕ» → EXIT_PARTIAL + stop-stays fact.
   - «без тейка» in an announcement → the take level carries
     note="tp deferred".
   - plain «БУ» (no negation) → BREAKEVEN_MOVE as in 002.
   - «выставил 2 равных тейка» → TP_CHANGE facts: two take levels,
     share 1/2 each, prices on chart (Level(None, True, "take")).
3. **Unprocessed rule (O4/O5/O7)**: when a message matches NO standard
   pattern and is not recognizable commentary (reasoning tail, market
   talk, meta), emit a single UNPROCESSED fact with the full text as
   evidence. «откупаю всё это обратно» and hedge-prose («возможно
   захэджируюсь») are UNPROCESSED, not actions. Known vocabulary that
   stays actionable: СЛ, ГП (same as БУ → BREAKEVEN_MOVE), «на всю
   малину» (→ SIZE_OVERRIDE, size = 1 СП standard).
4. **«первый тейк закрыл вручную» (O9)**: EXIT_PARTIAL (market) + a
   TP-cancellation fact (TP_CHANGE with note "tp level cancelled, taken
   at market").
5. **Bulk exits (O7)**: keep emitting EXIT_BULK with bare tickers (as
   002); resolution to latest-open deals is engine work — add the
   `bulk_target_unclear` flag ONLY when a listed ticker has no known
   open deal in the profile's deal map (pass-1 knowledge).
6. **Time interpolation (O6)**: continuations (time=None) get
   `time` = linear interpolation between the previous and next
   block-head timestamps (same pass), flag `time_interpolated=True`;
   when there is no next head, keep the previous head's time (still
   flagged). Non-continuation facts keep exact times, no flag.
7. **Text decimals (O8)**: levels parsed from text decimals keep the
   price but get `chart_authoritative` — the engine will prefer OCR.

## Tests (`tests/test_text_profile.py`, extend)

Verbatim corpus examples per rule: «Без БУ» message (two facts),
«Стоп в БУ пока что НЕ» (one, not in example set — construct from the
corpus line), «без тейка» announcement (deferred note), «выставил 2
равных тейка» (two 1/2 shares), «откупаю всё это обратно»
(UNPROCESSED), hedge prose (UNPROCESSED), stacking message
(announcement + БУ in one), interpolation across a joined block
(interpolated flag + value), bulk with unknown ticker
(bulk_target_unclear), «первый тейк закрыл вручную» (market exit +
tp-cancel), «на всю малину» (SIZE_OVERRIDE 1 СП). ~12 new tests.

## Constraints

Same as 002: stdlib only, pyright strict, ruff, no new deps, no invented
prices/times/shares, corpus files are not fixtures. The integrator runs
the real-corpus check: expect UNPROCESSED count > 0 (O4 active), stacked
multi-fact messages (116-ish), interpolated times on continuations.

## Deliverable

Branch pushed from musafir's own clone (GIT_SSH_COMMAND recipe), report:
files, decisions, test list, pytest last line, commit hash.
