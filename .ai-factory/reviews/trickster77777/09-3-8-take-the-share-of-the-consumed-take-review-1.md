## Code Review Summary

**Files Reviewed:** 2 (`src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_takes.py`). The planning artifacts and doc edits in the same range were read for context only.
**Risk Level:** 🟢 Low

I ran the gates on `e0894d5` in a throwaway worktree. `uv run pytest` passed all 144 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` reported all checks passed.

### Context Gates
- **Architecture: OK.** The change stays inside the common deal engine (`domain/channel/`). It adds no channel-name or provider-name branch, so the profile and engine boundary in `.ai-factory/ARCHITECTURE.md` holds.
- **Rules: OK.** `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap: OK.** Task 3.8 in `.ai-factory/roadmaps/trickster77777.md` names `engine.py`, `tests/test_deal_engine_takes.py` and the task spec `0016-take-the-share-of-the-consumed-take.md`. The code meets every "After" item in that spec:
  - A level with no stated share takes the share and base of the consumed take.
  - With no ledger take, the levels split equally.
  - A stated share is kept.
  - The take closed by hand is unchanged.
  - Exactly the two "is not handled yet" messages were renamed.
- **Governing spec: OK.** The new "Takes" paragraph in `docs/workloads/telegram-signals.md#deal-meaning` says a partial take with no stated share takes the share of the ledger take it consumes, and falls back to the equal split when no take is held. The code does exactly this. Rulings O2 and O13 exist in `reference/telegram-signals/owner-answers.md`.

### Critical Issues
None.

### Minor Issues
1. **`engine.py`, `DealEngine._take`, the levels branch: the variable name says the opposite of what the value is.** `held = deal.make_take()` gets the take that `make_take` has just removed from `deal.takes` (`self.takes.pop(0)`). That take is no longer held.
   - The plan named this variable `consumed`, and so do the task spec and the governing spec ("the ledger take it consumes").
   - The test module uses "held" for the takes that remain after the call (`held_takes(engine)`), the opposite meaning.
   - The take-closed-by-hand branch a few lines above already calls the same return value `consumed`.

   Mixing the two words is exactly what the spec's Contact section warns about: reading the remaining takes instead of the returned one gives "the next take's share". A later reader could make that mistake. The fix is a rename. Using `consumed` in both branches type-checks, because both get `Level | None`:
   ```python
   else:
       consumed = deal.make_take()
       if consumed is None:
           levels = _split_takes(fact.levels)
       else:
           levels = tuple(
               level
               if level.share is not None
               else replace(
                   level, share=consumed.share, share_base=consumed.share_base
               )
               for level in fact.levels
           )
   ```

### Positive Notes
- **Correct take read.** The share and base are read from the return value of `make_take()`, not from `deal.takes` after the call, so a level never gets the next take's share.
- **Base kept.** The consumed take's base is never rewritten to `position`. `test_partial_take_carries_consumed_take_base` is the one test that fails if the code writes `position` or reuses `_split_takes`' base.
- **Same side effects as before.** `make_take()` now runs before the level computation, but `_split_takes` is pure, and `make_take()` still runs exactly once on every path and still sets `first_take_made`, so the move to breakeven and the replay at message boundaries behave as before.
- **Takes closed by hand untouched.** That branch did not change, and both of its tests still pass.
- **Equal-split test fixed honestly.** The rewritten test opens with no held takes, so it checks the fallback the spec describes, not the new rule.
- **Docstrings cite their rulings** (O2, O13, Deal meaning (Takes)), in the module's existing style.

## Deferred observations
- Affects: governing spec `docs/workloads/telegram-signals.md#deal-meaning` (Takes) / a future Phase 3 task. A partial take that has several unstated levels while the ledger holds takes still consumes only one ledger take. Every unstated level copies that one take's share, so two price-only levels against three held takes report 1/3 each (2/3 in total) but remove only one take. The plan rules this out of scope and defers whether each level should consume its own held take to the governing spec. Settling it changes the spec first, then a later task.