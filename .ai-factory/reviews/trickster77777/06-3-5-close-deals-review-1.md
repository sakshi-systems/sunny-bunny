## Code Review Summary

**Files Reviewed:** 3. These are `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py` and `tests/test_deal_engine_exits.py`. The rest of the diff is orchestrator artifacts under `.ai-factory/`.
**Risk Level:** 🟢 Low

I ran the gates in a separate worktree at `016f566`. `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes all 101 tests.

### Context Gates
- **Architecture:** OK. The change stays inside `domain/channel` and adds no new imports. The domain is still stdlib-only, and the shared engine has no channel-specific or provider-specific branches.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules. No code or test comment cites the plan layer; the test docstrings cite owner rulings (`O15`, `O16`, `O21`, `O22`, `O26`), as the existing test files do.
- **Roadmap:** OK. The task is the contract line **3.5 — Close deals** in `.ai-factory/roadmaps/trickster77777.md`. I read its spec, `0013-close-deals.md`, and checked the code against these sections of `docs/workloads/telegram-signals.md`:
  - Deal meaning: Exits, and Tags with no open deal.
  - Result contract: Marks.

  The behavior matches:
  - A deal closes on `final exit`, on `stop-out`, and on the cancel of all its pendings.
  - A closed deal holds no pendings.
  - A `stop-out` reports the stop the ledger holds.
  - Under an unseen tag, a `stop-out` reports `Stop("none", None, None)` and marks `stop` as uncertain. That is one of the four allowed unknowns.
  - The `redundant close` mark comes only from a close the ledger saw.

### Critical Issues
None.

I checked these runtime paths:
- **Ordering of the redundant mark.** `redundant` is read before `_dispatch`, so the close that first closes a deal is not marked. This holds for a deal just made by `create_unknown`, whose state is `open`.
- **A stop-out in the same step as the first take.** `_stop_out` calls `move_after_first_take()` itself. The end-of-step loop then calls it again on the same deal, but the stop is already `breakeven`, so the second call changes nothing and the two paths agree.
- **One shared test for "first take in this step".** `_first_take_this_step` reads `self._taken_before`, which `step` reassigns at its start. The end-of-step loop and `_stop_out` both use this helper, so the two checks cannot drift apart.
- **Validation before any ledger change.** `_stop_out` rejects non-`exit` levels before it moves the stop. A rejected fact therefore leaves the ledger unchanged.
- **Merging uncertainties.** The fact's gaps come first through `_merge_uncertainty`, the same order as the existing handlers. The test for a `triggered` stop with no timeframe checks that `stop` appears exactly once.
- **Deals closed by cancel.** Every path that closes a deal now goes through `Deal.close()`, so a deal closed by cancelling all its pendings also yields the mark on a later close.

### Positive Notes
- Moving the dispatch into `_dispatch` means the redundant mark is applied in one place. A future close class needs one entry in `REDUNDANT_CLOSE_CLASSES` and changes nothing else.
- `Deal.close()` is now the only way a deal closes, and it clears pendings as O22 requires.
- `_exit_result` builds the result before closing the deal, so the deal changes only after the result exists.
- The tests cover all 13 cases in the plan, plus a split of case 1 by share base. The same-step case (`[partial take, stop-out]` in one `step` call) would fail without the handler's own move, so it really tests that path.
- `stop-out` restates the `"no stop timeframe was announced"` uncertainty, so it does not report an unresolved `triggered` stop as settled.

REVIEW_PASS