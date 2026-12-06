## Plan review: 3.5 Close deals

**Files checked:** the plan, `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/facts.py` and `src/analyst/domain/signals/results.py`. I also checked `tests/test_deal_engine_stops.py` and searched all of `tests/` for anything that expects `NotImplementedError`. Specs read: 0013, plus 0009's **Shared pins** and 0012. In `docs/workloads/telegram-signals.md` I read Deal meaning (Exits, Stops, Tags with no open deal) and Result contract (Marks). In owner-answers I read O15, O16, O21, O22 and O26.
**Risk level:** 🟢 Low

### Context gates
- **Roadmap:** OK. The plan matches line 3.5 of `.ai-factory/roadmaps/trickster77777.md`, and that line's `Spec:` tag points to `0013-close-deals.md`, which the plan follows. It leaves the closed-tag handling of other classes and entries under a held tag to 3.6, and non-tag references to 3.7. That split matches the 3.6 contract line and 0009 **Resolution**.
- **Architecture:** OK. The changes stay in `domain/channel` and use the standard library only. The close transition belongs to `Deal`, as 0009 **Transitions** requires, and the engine adds no branches on channel or provider names.
- **Rules:** OK. `.ai-factory/RULES.md` has no project-specific rules.

### Critical issues
None.

I checked these points against the code:
- **Close transition.** `Deal.close()` clearing `pendings` agrees with 0013 **Open and closed** and O22. `close_if_spent` already requires empty `pendings`, so sending it through `close()` changes nothing for 3.2's cancel path or its tests.
- **Shared step snapshot.** The engine keeps `taken_before` as `self._taken_before`, and `_first_take_this_step` serves both the end-of-step loop and the stop-out. This removes the risk of the two checks drifting apart.
- **Moving the stop inside the stop-out.** `move_after_first_take` does nothing when called again: once the stop is `breakeven`, its `triggered` check fails. So the end-of-step loop runs it again with no effect. Case 3 (`[partial take, stop-out]` in one step reports `breakeven`) needs this move.
- **Stop re-set after the move (case 4).** Step 1 makes the take and the move. Step 2's `stop set` resolves to `Stop("triggered", "1D", 95)` with the deal's timeframe. Step 3 finds the tag in `_taken_before`, so nothing moves and the result reports the re-set stop.
- **Stopless pending change (case 9).** `_change` calls `deal.restate(..., None)` when the fact states no stop, so the ledger keeps the original triggered stop.
- **Redundant mark.** It is read from `deal.state == "closed"` after `create_unknown` runs. A deal created under an unseen tag starts `open`, so its first close is unmarked and the second is marked, as 0013 **Redundant close** and Tags with no open deal require.
- **Rebuilding the result.** `dataclasses.replace` works on the frozen, slotted `Result`.
- **Types.** The literals the tests need (`"exit"` role, `"remainder"`/`"position"` bases, `"final exit"`/`"stop-out"` classes) all exist in `results.py`. `open_deal(stop=..., timeframe=...)` and `make_fact(...)` in the stops test file have the signatures the plan relies on.
- **Existing tests.** No test expects `final exit` or `stop-out` to raise `NotImplementedError`, so nothing breaks.

Two points the implementer should handle without the plan's help (neither blocks the plan):
- The current dispatch ends with `return self._suppress_breakeven(...)` as its catch-all. `final exit` and `stop-out` need their own branches ahead of that line. The dispatch must also keep the handler's result in a variable so it can be wrapped with the redundant mark. The task "Mark redundant closes" implies this.
- The three closing classes are written as an inline tuple. Naming it as a constant next to `EXIT_CLASSES` would follow the file's existing pattern.

### Positive notes
- The plan does not rely on the parts of the spec that are silent. Its assumptions state those points openly: the stop-out ignores the fact's stop (O15); the stop-out restates the missing-timeframe uncertainty, because the ledger does not keep it; and a known `none` stop gets no added uncertainty, because only an unknown stop does (Tags with no open deal).
- The 13 test cases cover every case 0013 **Tests** lists. They add the same-step move, the stop re-set after the move and the missing timeframe, which are the paths most likely to give a wrong answer without an error.
- Copying exit levels unchanged, with no remainder worked out from the ledger, keeps the case set's shape, as 0013 **Contact** requires.

## Deferred observations
- Affects: 3.6 / `.ai-factory/specs/trickster77777/0014-join-a-reused-tag-to-its-open-deal.md`. Under 3.5, a redundant `partial take` on a closed deal still calls `make_take`. If the deal closed before any take, this sets `first_take_made`, and the end-of-step loop may then move the closed deal's stored stop to breakeven. No result shows this. It is harmless while closed records are never read again. 3.6, however, resolves a fact under a closed tag to the open deal of the same ticker and direction, so it should decide whether a closed record's counters and stop may still change.

PLAN_REVIEW_PASS