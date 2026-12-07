## Plan Review Summary

**Plan:** 5.10 — Check the chart fill on the case images
**Risk Level:** 🟡 Medium. The plan is sound and well grounded, but it has one gap that would let the cited-element check pass without checking anything, and one test expectation that can't be built as written.

### Context Gates
- **Roadmap — OK.** The plan matches task 5.10 in `.ai-factory/roadmaps/trickster77777.md`. Its prerequisite 5.9.1 is `[x]` at `35e127d`. The spec `0041-…` was read in full, including the version the rescue widened (`4023f1b`).
- **Architecture — OK.** Every change stays in `tests/` and `pyproject.toml`, which is where ARCHITECTURE.md puts the gate configuration. No product code moves.
- **Rules — OK.** RULES.md sets no project-specific rules.
- **Rulings — OK.** The headings `### O8 — Prices`, `### O18 — …8779…` and `### O24 — …level counts…` exist in `reference/telegram-signals/owner-answers.md`.

### Ground truth I checked
- **Selection.** Running the plan's rule over the case JSON gives exactly the 26 ids it lists. Every `curator chart reading` entry has a `photos/` ref and the element `levels` or `stop`.
- **8701.** The case holds `cancelled entry` 0.006244, `placed entry` 0.005999, `take` 0.008570 and a `triggered` stop at 0.003475. These match the plan's test values.
- **Domain types.** `Fact` has these fields: reference, action_class, source, message_id, time, levels, size, execution_kind, stop (`FactStop(kind, level)`), timeframe and gaps. The plan's list for the shape comparison is complete.
- **APIs.** `TradersTeamProfile.interpret(observation, evidence=None)`, `RapidOcrChartReader(root).read(photo)`, `Content.media` and `Photo.path` all match the code.
- **Text-only run.** I ran `interpret(obs)` over the 26 messages. Every one has a `Photo`. Every message yields as many facts of each class as the case has results.
- **Both branches of "filled" are needed.** A pending change lists no stop gap, and a breakeven suppression (9227) has no stop and lists no gap. Both depend on the second branch ("neither states nor lists a gap, and the filled fact states it").
- **`--strict-markers` is safe.** The existing tests use only `pytest.mark.parametrize`.
- **The pairing change only relaxes the oracle.** No existing test asserts the "no level of the case pairs" message for a pending change.

### Critical Issues

1. **A result with no paired fact drops out of the cited-element check** (Add `tests/test_chart_cases.py`, step 5).
   - **Problem:** Step 5 says "For each paired result, collect its `chart_elements`". The spec says each selected message must fill *every element its results cite*. The oracle passes a missing fact on purpose (`test_fact_with_no_partner_fails` notes "A result with no fact partner is not a failure"), and `mismatches` does not notice it either. So if the profile yields fewer facts than the case has results, that result's cited `levels` or `stop` silently leaves the check.
   - **Why it matters:** The per-message requirement exists to catch a missing fill. The selection is a rule rather than a list, so a later case could hit this. For a message in `CHART_GAPS`, it also changes whether "at least one cited element is unfilled" holds.
   - **Fix:** Collect the cited elements from **every** result of the message. A result with no paired fact counts all of its `chart_elements` as unfilled.

2. **The 8936 expectation for `chart_elements` is not a value any `CaseResult` holds** (Oracle tests).
   - **Problem:** `chart_elements` is a per-result field. Message 8936 has three results:

     | Result | `chart_elements` |
     |---|---|
     | `partial take` | `{levels}` |
     | `take-level change` | `{levels}` |
     | `stop move to breakeven` | `{stop}` |

     No single result is `{levels, stop}`, which is what the plan expects. The spec has the same ambiguity, but the plan is the work-order and needs to pin it.
   - **Fix:** State the assertion exactly. Either check the per-result tuple `[{levels}, {levels}, {stop}]` in result order, or check the union over 8936's results. The per-result form is better because it is what the slow test pairs against. 8700 and 8742 each have one result, so their expectations hold either way.

3. **What happens after a shape disagreement is not pinned** (`fill_mismatches`, Shape).
   - **Problem:** The plan says to report a count, order or action-class disagreement but does not say what comes next. If the counts differ, a zip can't pair the facts. If action classes differ, it is unclear which class pairs with the case.
   - **Fix:** Follow `_outcome_mismatches`. A different fact count, or an `Outcome` on either side, is one line and ends the check. A per-pair action-class disagreement is reported, and that pair is then excluded from the case pairing. State this so the `action class differs` test has a fixed outcome.

4. **The `_level_mismatches` instruction contradicts itself** (Pair a pending change's `entry`…).
   - **Problem:** "Change `_level_mismatches` to take the fact's action class (it already has `fact`)" reads both as a signature change and as no change.
   - **Fix:** Say "read `fact.action_class` inside `_level_mismatches`; its signature is unchanged". This avoids a needless parameter, which strict pyright and ruff would accept but which duplicates data the function already has.

### Minor notes for the implementer (no plan change needed)
- In the slow test, `filled` is typed `tuple[Fact, ...] | Outcome`. Step 5 needs an `isinstance` narrowing (for example `assert not isinstance(filled, Outcome)`) after the `fill_mismatches` assert, or strict pyright fails.
- Do not record the reader's output anywhere, including in `CHART_GAPS` reasons. The plan already says this; it restates the spec's rule.

### Positive Notes
- Putting the `entry` → `placed entry` rule in `_partner_role` and reusing it in both `_level_mismatches` and the fill check keeps that rule in one place.
- The plan carries the rescue's widened definition of "filled" faithfully, including the "states" definition (non-empty `levels`, or a `stop` that is not None).
- The selection is computed from the case file at import time rather than listed by hand, and `CHART_GAPS` is fixed to the spec's table. The gate step forbids editing it, which is the right guard against weakening the check to make the run pass.
- Registering `slow` with `--strict-markers` while still selecting it by default matches the reason in the spec's Contact section: the orchestrator's gate is `uv run pytest`.