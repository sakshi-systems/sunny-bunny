I've checked the plan against the code, the case files and a real run, and it holds; the review follows.

## Plan Review Summary

**Plan:** 5.10 — Check the chart fill on the case images
**Risk Level:** 🟢 Low. I ran the real reader and profile over all 26 selected messages, and every rule in the plan gives the result the spec expects.

### Context Gates
- **Roadmap — OK.** The plan matches task 5.10 in `.ai-factory/roadmaps/trickster77777.md`. Its prerequisite 5.9.1 is done at `35e127d`. I read spec `0041-…` in full, including the wider "filled" definition from the rescue commit `4023f1b`.
- **Architecture — OK.** All changes are in `tests/` and `pyproject.toml`, which is where ARCHITECTURE.md puts gate configuration. No product code changes.
- **Rules — OK.** `RULES.md` has no project-specific rules.
- **Rulings — OK.** The headings `### O8 — Prices`, `### O18 — the blue zone of message 8779 …` and `### O24 — how far the chart arbitrates level counts …` all exist in `reference/telegram-signals/owner-answers.md`.
- **Previous plan review — OK.** All four critical issues from plan-review-1 are fixed in this plan:
  - cited elements are now collected over every result;
  - the 8936 check is a per-result tuple;
  - what happens after a shape mismatch is now defined;
  - `_level_mismatches` keeps its signature.

### Ground truth I checked
- **Selection.** Applying the plan's rule to the case JSON gives exactly the 26 ids the plan lists.
- **Real run.** I ran `RapidOcrChartReader` and `TradersTeamProfile` over all 26 messages, in a script outside the repo. It took about 43 seconds including the model load.
  - **Shape fields.** No pair of text-only and filled readings differs in reference, source, message id, time, size, execution kind, timeframe or action class. The two readings always have the same length.
  - **`mismatches` today.** Only 8701 fails, with "entry level #1: no level of the case pairs with this one". The `_partner_role` change fixes exactly that.
  - **Messages outside `CHART_GAPS`.** Every one fills each cited element. Every count matches, including 8742's 2 entries, 8753's 2 takes, 8769's single entry and 8808's 2 takes. Every price and every triggered stop level matches the case.
  - **Gap messages.** Each `CHART_GAPS` message has at least one cited element that stays unfilled:
    - 8763, 8768 and 8774 keep their levels gap;
    - 8833's three entries keep both gaps;
    - 8936's text-only fact already states both elements, so they are not "filled".

    Each of these gets `fill_mismatches == ()`, because elements that are not filled are skipped.
  - **Both branches of "filled" are used.** 8701's stop and 9227's breakeven suppression stop count as filled only through the second branch ("neither states it nor lists a gap on it").
- **Oracle-test values.**
  - 8700's text-only fact has a levels gap and a stop gap.
  - 8700's case holds entry 0.006244, take 0.008815 and a triggered stop at 0.003720.
  - 8701's case holds placed entry 0.005999, take 0.008570 and a triggered stop at 0.003475.
  - The per-result `chart_elements` of 8936 are `({levels}, {levels}, {stop})`.
- **APIs.** All of these match the code:
  - `TradersTeamProfile.interpret(observation, evidence=None)`;
  - `RapidOcrChartReader(root).read(photo)`;
  - `Content.media` and `Photo.path`;
  - the `Fact` fields;
  - `FactStop(kind, level)`.

  All 26 observations carry a `Photo`.
- **`CaseResult` construction.** `CaseResult` is only built in `_read_result`, with positional arguments, so adding the new field last is safe.
- **`--strict-markers`.** The existing tests use only `pytest.mark.parametrize`.

### Critical Issues
None.

### Notes for the implementer (no plan change needed)
- **Build 8701's filled fact from the text-only fact.** For the 8701 oracle test, derive it with `dataclasses.replace(text_only[0], levels=…, stop=…, gaps=())` rather than with the `fact(...)` builder. The shape check compares `reference`, `execution_kind` (`limit`), `timeframe` (None) and `size` (None). A hand-built fact that gets any of these wrong would fail for a reason the test isn't about. The same applies to the 8700 count tests.
- **Some fill-check lines overlap with `_level_mismatches`.** The fill check's "extra level" and price lines report some of the same disagreements, such as "no level of the case pairs". That is fine, because `fill_mismatches` is meant to work on its own. Just reuse `_partner_role` so the pairing rule stays in one place, as the plan already says.

### Positive Notes
- `_partner_role` holds the `entry` → `placed entry` rule in one place, and both `_level_mismatches` and the fill check use it.
- The fill check's ending checks and the exclusion of pairs whose action class differs follow how `_outcome_mismatches` works. That makes each shape test's expected line count definite.
- The selection is computed from the case file. `CHART_GAPS` holds only the spec's rule text and nothing the reader outputs. The gate step forbids editing the table or weakening a check to make the run pass. Together these keep the case file as the only oracle.
- `slow` is registered under `--strict-markers` but stays selected by default. That matches the spec's reason: the orchestrator's gate is `uv run pytest`.

PLAN_REVIEW_PASS