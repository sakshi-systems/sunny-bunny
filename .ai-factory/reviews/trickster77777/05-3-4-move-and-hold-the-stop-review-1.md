## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_stops.py`)
**Risk Level:** 🟢 Low

I ran the gates on a detached worktree at `9422b12`. `uv run pytest` passed all 87 tests. `uv run pyright` found 0 errors. `uv run ruff check .` passed.

### Context Gates
- **Roadmap:** OK. The change matches the contract line for task 3.4 in `.ai-factory/roadmaps/trickster77777.md`. That line's `Spec:` tag points to `0012-move-and-hold-the-stop.md`, and the change matches the spec's **After** section:
  - The deal gains `breakeven_suppressed`.
  - The three stop classes are handled.
  - The automatic move runs at the end of the step and yields no result.
  - No stop is invented (O19), and the mid-term label exempts no deal (O10).
- **Shared pins (0009):** OK.
  - **Transitions:** the deal owns `set_stop`, `move_to_breakeven`, `suppress_breakeven` and `move_after_first_take`. The engine only picks the transition and builds the result, and it never assigns deal fields directly.
  - **Stop resolution:** `fact.timeframe or deal.timeframe` goes through `_resolve_stop`. A missing timeframe on both is marked uncertain.
- **Rulings:** OK. The suppression handler leaves `takes` and `first_take_made` alone, and the move waits for the end of the step, so a suppression fact read after the take in the same step still holds the stop. This matches O3 and O15. A `none` or missing stop is never moved (O19).
- **Architecture / Rules:** No issues found. The domain stays stdlib-only, and no comment cites the plan layer.

### Critical Issues
None.

### Findings
1. **Two tests cite no ruling (`tests/test_deal_engine_stops.py`).** These are `test_stop_set_triggered_takes_the_deal_timeframe` and `test_stop_set_without_any_timeframe_is_uncertain`.
   - **What the spec and plan require:** the spec's **Tests** section requires tests "each citing the ruling it pins". The plan requires that each test's docstring or name cite the heading it pins. The implementer's answer says every test does.
   - **What the two tests do:** neither docstring cites anything. Both pin the `triggered`-stop timeframe rule. That rule lives in the spec's **Stop kinds** paragraph, which points to the **Stop resolution** shared pin in 0009 and to Stops in [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning).
   - **Why it matters:** these are the only tests with no link back to the rule they protect. If that rule changes, nothing ties these two tests to it.
   - **Fix:** cite the authority the same way `test_stop_set_breakeven_keeps_its_level` does. For example:
     ```python
     """Stop resolution; Deal meaning, Stops: a triggered stop with no timeframe of its own takes the deal's."""
     ```
     and
     ```python
     """Stop resolution; Deal meaning, Stops: with no timeframe on the fact or the deal, the stop is marked uncertain."""
     ```

### Positive Notes
- **The "first take in this step" check is reliable.** `step` records which deals had already taken before the step, then compares after it. This also covers deals created during the step with `create_unknown`. A second take in a later step never fires the move again.
- **The full move check lives in one place.** `Deal.move_after_first_take` holds all of it: first take made, not suppressed, stop is `triggered`. The engine only decides which deals had their first take in this step.
- **One shared result builder.** `_stop_result` builds the result for all three handlers, so their fields (`levels=()`, `execution_kind=None`, `size=None`, `redundant_close=False`) cannot drift apart.
- **`set_stop` is a separate method from `restate`.** It can store a `Stop("none", …)`, which `restate` skips on `None`.
- **The tests cover the timing risk.** Two cases are the ones most likely to fail without any error: the suppression in the same step with the take first (test 2), and the move yielding no result (test 3).