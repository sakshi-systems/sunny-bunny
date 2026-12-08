## Code Review Summary

**Files Reviewed:** 2 (`src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_binding.py`). The orchestrator artifacts under `.ai-factory/` are run bookkeeping.
**Risk Level:** 🟢 Low

The selector change is correct and matches the governing spec. One small docstring problem needs fixing in the new tests.

### Context Gates
- **Roadmap:** OK. Task 6.2 in `.ai-factory/roadmaps/trickster77777.md` is still open. The diff does what its contract line and task spec `0044-reach-only-the-deals-whose-entry-the-engine-knows.md` ask for in the After, Tests and Contact sections.
- **Governing spec:** OK. In `docs/workloads/telegram-signals.md` § Deal meaning, the "Bulk selectors" paragraph says `tickers by exception` reaches only deals an entry fact opened. It also says an empty selection still returns its result, and a bulk exit that finds nothing carries `redundant close`. The code does all of this, and the docs needed no change.
- **Architecture:** OK. The change stays inside `DealEngine._select` in the domain engine. No module boundary moves, and `DealLedger`, `Deal` and `create_unknown` are untouched, as the Contact section requires.
- **Rules:** OK. `RULES.md` has no rule that this change touches. No comment cites the plan layer.

### Verification performed
- **Gates:** I ran them in a temporary worktree at `c760f7dd`. `tests/test_deal_engine_binding.py` passed 17/17. The full `uv run pytest` passed 608. `uv run pyright` reported 0 errors and `uv run ruff check .` passed.
- **Selector:** The `all remaining pendings` branch returns before `side` is built, so it is unaffected. The `named tickers` branch is separate code. The filter keeps the order of `ledger.open_deals()`.
- **Empty selection:** `_route_bulk` sets `redundant_close=not selected` for `bulk exit` and `False` for `pending cancel`, so no change was needed there.
- **New tests fail without the change:**
  - In test 1, `TAG_B` (`1000pepe_l_26`) has the same ticker and the same long side as `TAG_A`. The exception list is empty, so the old code would have selected both deals and `result.deals == (TAG_A,)` would have failed.
  - Test 2 would have selected the deal, so `result.deals == ()` and `redundant_close` would both have failed.
  - Test 3 pins the unchanged `all remaining pendings` behaviour on a prior-unknown deal that holds a live pending.
- **Other paths:** A `pending cancel` by exception now also skips prior-unknown deals. This is correct, because the spec states the rule for the selector whatever the action.

### Critical Issues
None.

### Minor Issues
1. **`tests/test_deal_engine_binding.py`: test 1's docstring cites the wrong owner ruling.** `test_bulk_exit_by_exception_reaches_only_deals_an_entry_opened` cites `(O7, O16)`.
   - O16 is the ruling on redundant closes (`reference/telegram-signals/owner-answers.md`, "O16 — redundant closes"). This test closes `TAG_A`, so its result has no redundant close.
   - The governing spec bases the rule this test pins on O7 alone ("is not selected (O7, «по последним состояниям»)").
   - The sibling test `test_bulk_exit_by_exception_over_only_a_stop_move_deal_is_a_redundant_close` has the opposite problem. It pins both the rule that the deal is not reached (O7) and the redundant close (O16), but cites only `(O16)`.
   - Why it matters: neighbouring tests use these citations to trace each behaviour to its ruling, so a wrong number sends the next reader to the wrong ruling.
   - Fix: cite `(O7)` on test 1 and `(O7, O16)` on test 2.

### Positive Notes
- The selector change is as small as it can be. It reads one flag where the task spec says the rule lives and leaves the ledger, `_route_bulk` and the other two selectors alone.
- The tests pin both sides of the rule: prior-unknown deals are excluded from `tickers by exception` but still reached by `all remaining pendings`. They also check the stated result fields (`deals`, `redundant_close`, `execution_kind`) and the deal states before and after.
- The tests reuse the existing helpers and follow the file's docstring style ("Bulk selectors: …").