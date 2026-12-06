## Plan Review Summary

**Plan:** 3.5 — Close deals
**Risk Level:** 🟡 Medium

This revision fixes both issues from plan review 1:
- The early automatic move in `_stop_out` now runs only when the deal's first take was made in the current step. The check is `_first_take_this_step` over `self._taken_before`, the same test the end-of-step loop uses.
- Tests 3 and 4 cover the same-step case and the case where the stop is set again after the move.

Everything else matches the codebase. One gap remains: a stop-out that reports a `triggered` stop with no timeframe carries no uncertainty.

### Context Gates
- **Architecture / Shared pins:** OK.
  - `Deal.close()` puts the close in the deal itself (0009 **Shared pins**, **Transitions**). The engine resolves the deal, picks the transition and builds the result.
  - The domain stays stdlib-only.
  - `close_if_spent` only fires when `pendings` is already empty, so sending it through `close()` does not change 3.2's behavior.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project rules.
- **Roadmap:** OK.
  - The plan matches line 3.5 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0013-close-deals.md`.
  - The section of 0014 that describes the state before 3.6 says: "a `partial take`, `final exit` or `stop-out` is emitted with `redundant_close`, and the other classes act on the closed record". That is exactly what this plan leaves for 3.6. Non-tag references stay with 3.7.
- **Codebase checks:**
  - `"final exit"`, `"stop-out"`, the level role `"exit"`, the share base `"remainder"` and the uncertainty element `"stop"` all exist in `results.py`.
  - `dataclasses.replace` is already imported in `engine.py`.
  - The `make_fact`, `open_deal` and `step_one` helpers in `tests/test_deal_engine_stops.py` support the cases. `open_deal` defaults to a `triggered` stop at 90 on `"1D"`, which matches test 5's expected value.
  - All four rulings named in the spec (O15, O16, O21, O22) exist under the heading text it cites. So does O26, which test 8 cites.
  - The gates pass before the change: 87 tests pass, pyright reports 0 errors, and ruff is clean.
- **Checked by hand, all consistent:**
  - In a single step of a partial take then a stop-out, the move happens early and the end-of-step loop then does nothing.
  - A take, then a stop set again, then a stop-out in three steps reports the stop that was set again.
  - In a single step of a take, then a stop set, then a stop-out, the stop-out reports `breakeven`. 3.4 already gives the same ledger result through its end-of-step move.
  - A redundant partial take sets `first_take_made` on the closed record. That is the "acts on the closed record" behavior the plan accepts.

### Critical Issues

1. **A stop-out that reports a `triggered` stop with no timeframe gives no sign that the stop is unresolved.**
   - **Where:** the Engine task, `_stop_out`: "Set the stop to `deal.stop`. If it is `None`, use `Stop("none", None, None)` and add the own uncertainty…". The plan adds uncertainty only when `deal.stop is None`.
   - **Where the gap comes from:**
     - The ledger stores the stop exactly as `_resolve_stop` produced it. A deal opened or given a stop with no timeframe, from the fact or the deal, holds `Stop("triggered", None, level)`.
     - When that stop was first set, its result carried `Uncertainty("stop", "no stop timeframe was announced")`. The ledger keeps only the `Stop`, not the uncertainty.
     - So a later stop-out reports `Stop("triggered", None, Decimal("90"))` with `uncertainty == ()`.
   - **What it conflicts with:**
     - 0009's **Shared pins**, **Stop resolution**: a triggered stop with no timeframe from the fact or the deal "is marked uncertain".
     - Deal meaning, Stops: "If the timeframe is absent, the stop is unresolved".
     - Result contract, Marks (Uncertainty): every unsettled element is named.
   - **Why it matters:** every other result in the engine that reports a `triggered` stop marks a missing timeframe: `_open`, `_change`, `_set_stop` and `_suppress_breakeven` all do. The stop-out would be the only result that reports an unresolved stop as if it were settled. Nothing raises an error, so the wrong output goes unnoticed.
   - **How to reproduce:**
     1. `open_deal(engine, timeframe=None)`.
     2. Step a `stop-out` with no earlier take.
     3. The result's `uncertainty` is empty.
   - **Fix:**
     - In `_stop_out`, after reading the ledger stop, also add `Uncertainty("stop", "no stop timeframe was announced")` when `stop.kind == "triggered" and stop.timeframe is None`. Reuse the same reason text as `_resolve_stop`.
     - Merge it through `_merge_uncertainty` so the fact's gaps still come first.
     - Add a test case citing `### O15`: a deal opened with a `triggered` stop and `timeframe=None`, then a `stop-out`. The result reports `Stop("triggered", None, Decimal("90"))` and its `uncertainty` names `stop` once.
     - State the decision in the plan's **Stop-out stop (O15)** assumptions next to "Known stop of kind `none`", so both cases of a known stop are covered explicitly.

### Positive Notes
- The `_first_take_this_step` helper is shared by `_stop_out` and the end-of-step loop, so the two checks cannot drift apart. This is a clean fix for the plan review 1 issue.
- `redundant` is read from `deal.state` before the handler runs, and a deal just made by `create_unknown` is `"open"`. So the first close under an unseen tag is not marked and the second one is (Tags with no open deal; test 11).
- Using `dataclasses.replace(result, redundant_close=True)` on the three closing classes leaves every existing handler unchanged. `step` still returns one entry per fact (O16).
- `_stop_out` never writes the fact's stop to the ledger. Its only ledger write is the same-step automatic move, which the end of the step would make anyway.
- Exit levels are copied as the fact states them, with no `_split_takes` and nothing derived from the ledger. This follows the first **Contact** point of 0013, and test 1 pins it for both `remainder` and `position`.
- `close()` clears `pendings`, so "a closed deal holds no live pendings" is built into the transition rather than left to each caller (test 12).