I've finished reading the spec, the engine, the deal module and the existing tests; here is the review.

## Plan Review Summary

**Plan:** 3.5 — Close deals
**Risk Level:** 🟡 Medium

The plan matches the codebase and the spec on almost every point. One step is wrong and needs a fix: the early automatic stop move inside `_stop_out` can report the wrong stop. The case that step exists for also has no test.

### Context Gates
- **Architecture / shared pins:** OK. `Deal.close()` puts the close into the deal itself (Shared pins, **Transitions**). The engine resolves the deal, picks the transition and builds the result. The domain stays stdlib-only.
- **Rules:** OK. `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap:** OK. This matches line 3.5 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0013-close-deals.md`. The plan leaves the 3.6 work (non-closing actions under a closed tag, entries under a held tag) and the 3.7 work (non-tag references) out of scope, as it should.
- **Codebase checks:**
  - `"final exit"` and `"stop-out"` are in `ActionClass`.
  - `"exit"` is in `LevelRole` and `"stop"` is in `UncertaintyElement`.
  - `dataclasses.replace` is already imported in `engine.py` and works on the frozen, slotted `Result`.
  - `close_if_spent` only fires when `pendings` is empty, so having it call `close()` (which clears pendings) changes nothing for 3.2.
  - No existing test expects `final exit` or `stop-out` to raise `NotImplementedError`.

### Critical Issues

1. **The early move in `_stop_out` is not limited to the step of the first take, so a stop-out can report a stop the ledger does not hold.**
   - **Where:** Engine task, `_stop_out`: "Call `deal.move_after_first_take()`".
   - **What the method does:** `Deal.move_after_first_take` checks only that `first_take_made` is true, the move is not suppressed, and the stop is `triggered`. It does not check *when* the first take was made.
   - **What 3.4 does:** `DealEngine.step` runs the automatic move only for deals whose first take happened in the current step (the `taken_before` set). Spec 0012, **Automatic move**, says the same: "a deal whose `first_take_made` became true in that step".
   - **Failing case:**
     1. Step 1: `market entry` with a `triggered` stop.
     2. Step 2: `partial take`. At the end of the step the stop moves to `breakeven`.
     3. Step 3: `stop set` with `triggered` 1D 95. The ledger now holds `triggered`.
     4. Step 4: `stop-out`. `_stop_out` calls `move_after_first_take()`, sees `first_take_made` true, not suppressed and a `triggered` stop, and rewrites the stop to `breakeven`.
   - **Result:** the stop-out reports `Stop("breakeven", None, None)` while the ledger held `triggered`. That breaks 0013, **Stop-out**: "Its stop is the stop the ledger holds". It also breaks the second **Contact** point, because the reported stop is not the one the broker holds. Nothing errors or warns, so the wrong output goes unnoticed.
   - **The plan's own claim:** the plan calls the method "idempotent and acts only on a `triggered` stop when the first take is made". That is true, but the method alone cannot tell "first take made in this step" from "first take made earlier".
   - **Fix:** apply the early move only when the first take happened in the current step. For example:
     - keep `taken_before` on the engine for the length of `step`, or pass it to `_step_one`, and
     - in `_stop_out`, call `deal.move_after_first_take()` only when `deal.tag not in taken_before`.

     The end-of-step move stays as 3.4 built it.

2. **The early move is new behavior with no test.**
   - **Gap:** test case 2 ("take in one step, then step a `stop-out`") only covers the cross-step path. 3.4's end-of-step move already makes that pass without the new call, so nothing tests the reason the plan adds it.
   - **Risk:** this is a quiet-failure surface. If the call is wrong or removed, the stop-out reports the wrong stop and nothing errors.
   - **Add two cases to `tests/test_deal_engine_exits.py`, each citing `### O15`:**
     - **Same step:** step `[partial take, stop-out]` together on a deal with a `triggered` stop. The stop-out result reports `Stop("breakeven", None, None)`.
     - **Stop re-set after the move:** a take in one step, then `stop set` `triggered` in a later step, then `stop-out` in a later step. The result reports the re-set `triggered` stop, not `breakeven`. This pins the fix from issue 1.

### Positive Notes
- `redundant` is read from `deal.state` before the handler runs. A deal just made by `create_unknown` is `open`, so its first close is not marked, as Tags with no open deal requires.
- Using `dataclasses.replace(result, redundant_close=True)` on the three closing classes leaves every existing handler untouched. `step` still returns one entry per fact (O16).
- `_stop_out` never writes a stop to the ledger. It only reads one, which keeps the stop-setting handlers the only writers.
- Uncertainty on `stop` is added only when `deal.stop is None`. That keeps the mark to the "stop of a stop-out … with no known stop" from Deal meaning, and a known deal whose stop is kind `none` gets no extra mark.
- Exit levels are copied as the fact states them, with no `_split_takes` and nothing derived from the ledger. That follows the first **Contact** point of 0013 (base `remainder` on a deal with no earlier take).
- Test 6 matches the code: `_change` with `stop=None` calls `restate(..., None)` and keeps the stop it held.