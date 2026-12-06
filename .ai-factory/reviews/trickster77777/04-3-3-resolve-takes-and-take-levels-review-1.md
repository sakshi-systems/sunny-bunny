## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_takes.py`). The orchestrator artifacts in the diff (plan, plan review, sidecar, implementer answer) were read for context.
**Risk Level:** 🟢 Low

I checked the iteration commit `3858c6f` in a temporary worktree, which I removed afterwards. `uv run pytest` passed all 77 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` passed.

### Context Gates
- **Architecture:** OK. The change stays inside `domain/channel` and imports only `analyst.domain.signals` and the standard library. The engine has no branch on a channel or provider name. Takes are counted by the deal itself (`Deal.make_take`), and the engine only picks the transition and builds the result. This matches the **Transitions** pin in 0009.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. Task 3.3 in `.ai-factory/roadmaps/trickster77777.md` links `Spec: .ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md`. I read the spec in full, along with 0009's **Shared pins** and **Opening** and the Takes, Tags with no open deal and Result contract sections of `docs/workloads/telegram-signals.md`.
  - **Partial take:** the code matches the spec's After section. Take levels keep a stated share with its base, and an unstated share is split equally on base `position`. The result carries the fact's execution kind and size, the first held take is consumed, and `first_take_made` is set.
  - **Take closed by hand:** a market `partial take` with no levels gives a `cancelled take` level and then a `take` level with no price. When the deal holds no takes it gives a bare `take` level and an uncertainty on `levels`.
  - **Take-level change:** the fact's levels replace the held takes entirely. The result has no execution kind, stop or size, and `first_take_made` is not set.

### Critical Issues
None.

### Positive Notes
- **Shared dispatch:** `_step_one` sends the pending and take classes through one path. A tag the ledger has not seen gets its deal from `create_unknown` once, with no duplicated code, and the existing `NotImplementedError` fallbacks are unchanged.
- **Ownership of takes:** `Deal.make_take()` is the only place that consumes a take and counts it. It sets `first_take_made` even when no take is held, as the plan's "Counting on an empty `takes`" assumption requires. That flag is what the stop task (3.4) will read.
- **Take-level change reuses `restate`:** `_move_takes` calls `Deal.restate(takes, None)`. An empty list still replaces the takes, and `None` leaves the stop alone, so no new transition was needed.
- **Uncertainty handling:** the own uncertainty goes through `_merge_uncertainty`, so the fact's gaps come first and each element is listed once (O20).
- **Tests:**
  - All 10 planned cases are present, and every state is built through `DealEngine.step`.
  - Shares are compared exactly as `Fraction` values, and each docstring cites its ruling.
  - The moved-take test (O8) checks both that the old take is replaced and that a later take closed by hand cancels the new price. This is the failure the spec's Contact section warns about.
  - The pending-change test checks that a change with no take levels leaves the held take for a later take closed by hand.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md` — For an ordinary `partial take`, the count n for an unstated share is the number of take levels in the fact, not the number of takes the deal holds. The spec and plan both say this (After, Partial take). With takes 110/120/130 held, a `partial take` fact carrying only `Level("take", 110, None, None)` gets share `Fraction(1)` on base `position`. A broker would read that as closing the whole position. The governing doc's Takes section says "each take closes an equal share of the original position", which here means 1/3. The consumed ledger take already holds that 1/3 share, but the ordinary path ignores it. The code follows the spec, so the gap sits between the spec and `docs/workloads/telegram-signals.md` (Takes). It needs a decision, before the Phase 4 profile starts emitting price-only partial takes, on one of two things: whether an unstated share on a partial take should come from the consumed ledger take, or whether the profile must always state the share.
- Affects: `docs/workloads/telegram-signals.md` (Deal meaning, Tags with no open deal) / 0011 — The `levels` uncertainty on a take closed by hand fires whenever `takes` is empty, including on a known deal announced «без тейка». This is what the spec asks for. `_change` and `_cancel` mark only when `prior_unknown` is set, and the doc lists "the `levels` of a take closed by hand with no known takes" among the four marks for tags with no open deal. The doc should say explicitly whether this mark also applies to known deals, so the take path and the pending paths follow one rule.

REVIEW_PASS