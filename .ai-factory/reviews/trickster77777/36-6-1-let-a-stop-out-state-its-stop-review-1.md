## Code Review Summary

The change does what the plan and task spec ask, and I found nothing to fix. All three gates pass when I run them on the commit (605 tests passed, Pyright 0 errors, Ruff clean).

**Files Reviewed:** 4 source and test files: `src/analyst/domain/channel/engine.py`, `src/analyst/profiles/traders_team/rows/stops.py`, `tests/test_deal_engine_exits.py` and `tests/test_profile_stops.py`. The diff also contains plan and review files and a one-line `buffer.md` entry. These belong to the run, not to the product.
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. Contract line 6.1 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0043-let-a-stop-out-state-its-stop.md` are both met:
  - When the fact states a stop, the stop-out reports `_resolve_stop(fact.stop, …)`.
  - When the fact states none, it still reports the deal's stop.
  - Both stop-out rows now state `FactStop("breakeven", None)`.
  - Both guards hold: the first-take move still runs first, and the ledger's stop is not rewritten.
  - No hole mark is added; that is task 6.6.
- **Governing spec:** OK. The **Stops** paragraph of [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning) says:
  - a position that «вышла в ноль» states a `breakeven` stop;
  - the result reports the stop its fact states;
  - a stop-out that states none reports the deal's stop.

  The code does exactly this. In the grammar table, 9274's row is defined "as" 9090's row, and both rows share one builder.
- **Architecture / Rules:** no conflicts. The change stays inside the domain engine and one profile row module.

### Critical Issues
None.

### What I verified
- **`_stop_out` (`engine.py`):**
  - `_exit_levels` and the first-take move still run before the branch, so they apply to both branches.
  - The stated-stop branch makes the same `_resolve_stop(fact.stop, fact.timeframe or deal.timeframe)` call as `_set_stop`.
  - It passes `own` to `_exit_result`, which merges it through `_merge_uncertainty`. Nothing calls `deal.set_stop`.
  - The `fact.stop is None` branch is unchanged byte for byte.
- **Every route a stop-out can take** ends in `_stop_out` through `_dispatch`, so all of them get the new behavior:
  - an open deal;
  - an unseen tag, through `create_unknown`;
  - a joined deal;
  - a reply reference;
  - a redundant close on a closed deal.

  Bulk references never carry a stop-out.
- **`_resolve_stop` results:**
  - `FactStop("breakeven", None)` → `Stop("breakeven", None, None)` with no uncertainty.
  - `FactStop("triggered", 50)` on a `"1D"` fact → `Stop("triggered", "1D", 50)`.

  The new test asserts both.
- **Engine test:** the required ledger assertion narrows `Deal | None` with `assert deal is not None`, the way `state_of` does. It pins the guard that the ledger's stop stays, which would otherwise fail silently because the deal closes straight away. The three tests for a fact that states no stop are unchanged.
- **Profile test:** the assertion is inverted for both parametrized cases, 9090 and 9274. `assert_matches` still runs the oracle's `_stop_mismatches`, which now compares the `breakeven` kind against the cases, and it passes.

### Positive Notes
- The change is small: one early return keeps the two stop sources apart, divided by whether `fact.stop is None`, as the spec states. This leaves 6.6 a clean place to mark only the stop read from the ledger.
- The profile row follows the existing `_stop_move_to_breakeven` style.
- The implementer honestly said they had not re-measured the claim that only 9090 and 9274 change. That claim holds by construction: only these two rows produce stop-out facts, and both now state `breakeven`.

REVIEW_PASS