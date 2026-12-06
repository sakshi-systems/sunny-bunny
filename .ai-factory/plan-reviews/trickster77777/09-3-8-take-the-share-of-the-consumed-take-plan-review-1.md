## Plan review: 3.8 — Take the share of the consumed take

**Risk level:** 🟢 Low. One change to the test steps is needed before this passes.

### Context gates
- **Roadmap:** OK. The plan matches contract line 3.8 in `.ai-factory/roadmaps/trickster77777.md`, the next open task at the seam.
- **Task spec** (`specs/trickster77777/0016-take-the-share-of-the-consumed-take.md`): OK. The plan covers the four test cases listed under "After", and its engine steps answer the first, third and fourth hazards listed under Contact.
- **Governing spec:** OK. The Takes paragraph under Deal meaning in `docs/workloads/telegram-signals.md` already states the new rule: "takes the share of the ledger take it consumes … with no ledger take, the equal split of the fact's take levels applies". The setting "Docs: no" is correct.
- **Rulings:** OK. `### O2 — Shares` and `### O13 — …` exist in `reference/telegram-signals/owner-answers.md`.
- **Architecture:** OK. The change stays inside `domain/channel/`.
- **Rules:** OK. `RULES.md` has no project-specific rules.

### Claims checked against the code
- **Every ledger take has a share.** True. `Deal.takes` is filled only by `DealLedger.open` (from `_open`, through `_split_takes`) and `Deal.restate` (from `_change` and `_move_takes`, both through `_split_takes`). `create_unknown` starts with no takes, and `add_steps` never touches takes. `_split_takes` keeps stated shares and fills the unstated ones, so no held take has `share=None`.
- **Only two messages say "is not handled yet".** True. They are at engine.py:116 (the `HANDLED_CLASSES` guard in `_step_one`) and engine.py:278 (the final raise in `_dispatch`). No test checks either message.
- **Read the share from what `make_take` returns.** Correct. `make_take` removes the first take and returns it, so reading `deal.takes` afterwards would give the next take. Calling `make_take` before building the levels is safe, because the levels come only from `fact.levels`.
- **Other test files are unaffected.** True. Every partial take in `_exits`, `_stops`, `_lifecycle` and `_reused_tags` either has no levels and runs at market (a take closed by hand) or states its share (reused_tags line 139, 4/5 on `position`).
- **The existing test must be rewritten.** True. With three held takes at 1/3 each, the first step of `test_partial_take_splits_shares_equally` would now give 1/3 rather than 1/2. Changing it to `market_entry(engine)` with no takes keeps it about the no-ledger case. In the second step `make_take` still returns `None`, so both the 1/3 values and the sum of exactly 1 hold.
- **Baseline:** `uv run pytest` passes, 142 tests.

### Critical issues
1. **The test that the base carries over is optional, so nothing would catch a wrong base.** The fourth hazard under Contact in the spec says a consumed take on `remainder` keeps base `remainder` and the engine does not rewrite it. In the plan, this is the only test that would fail if the base were wrong. Every required case consumes a take on `position`. An implementation that wrote `share_base="position"`, or reused `_split_takes`' base, would pass all of them. This is exactly the silent-failure kind of surface that test-philosophy says to test.

   **Fix:** make the test required and spell out its setup. For example:
   - `market_entry(engine)`
   - a `take-level change` with `(take_level("110", Fraction(1, 2), "remainder"),)`
   - a `partial take` with `(take_level("110"),)`

   The result should be `[(Fraction(1, 2), "remainder")]` and no held takes. The docstring cites Deal meaning (Takes) and O2.

### Positive notes
- The plan says plainly why the share must come from what `make_take` returns and not from `deal.takes`. That heads off the most likely mistake.
- It keeps the take closed by hand and `_split_takes` unchanged, which protects `_open`, `_change` and `_move_takes` and answers the spec's hazard about the take closed by hand.
- It limits the message rename to exactly the two messages and leaves the per-role and per-reference messages alone.
- Keeping stated shares as they are, base included, while unstated levels take the consumed take's share and base matches both O2 and the Takes rule.

## Deferred observations
- Affects: unknown (a later task under Phase 3, or the Takes rule in the governing spec) — An ordinary partial take always consumes exactly one ledger take, however many levels it has. A fact with two price-only levels against three held takes reports two levels of 1/3, but only one held take is removed. The governing spec reads per consumed take, and this task's spec also gives every unstated level the consumed take's share. So this plan conforms. Whether a multi-level partial take should consume one held take per level is a question for the docs, outside this task's scope.