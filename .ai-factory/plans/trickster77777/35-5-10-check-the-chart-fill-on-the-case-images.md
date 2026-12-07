# Plan: 5.10 — Check the chart fill on the case images

## Context
The oracle in `tests/profile_oracle.py` only compares what a fact states, so a chart fill that is missing or short still passes. This task adds a fill check to the oracle and a `slow` test module that runs the real `RapidOcrChartReader` and `TradersTeamProfile` over every case image cited by a `curator chart reading`. The spec is `.ai-factory/specs/trickster77777/0041-check-the-chart-fill-on-the-case-images.md`. Its prerequisite 0042 / roadmap 5.9.1 has landed (commit `35e127d`).

Ground truth checked while planning:
- **Which cases the selection catches.** In the case JSON, every authority entry with `flag: "curator chart reading"` has a `ref` under `photos/…` and an element of `levels` or `stop`. The selection rule therefore catches 8700, 8701, 8719, 8720, 8722, 8742, 8748, 8749, 8753, 8757, 8763, 8768, 8769, 8774, 8779, 8790, 8792, 8793, 8804, 8808, 8833, 8884, 8936, 8948, 9111 and 9227.
- **8701's levels.** Case 8701, a pending change, holds `cancelled entry` 0.006244, `placed entry` 0.005999 and `take` 0.008570, plus a `triggered` stop at 0.003475.
- **8936's results.** Case 8936 has three results:

  | Result | Chart elements cited |
  |---|---|
  | `partial take` | `levels` |
  | `take-level change` | `levels` |
  | `stop move to breakeven` | `stop` |

- **`CaseResult` today.** It has no authority field. `_read_result` ignores `authority`.
- **pytest config.** `pyproject.toml` `[tool.pytest.ini_options]` holds only `testpaths`.
- **The API this task uses.** `TradersTeamProfile.interpret(observation, evidence=None)`, `RapidOcrChartReader(root).read(photo) -> ChartEvidence | None`, `Content.media: Photo | …`, and `Photo.path` relative to the export root.

**Assumption.** The spec says "`chart_elements` of 8936 is `levels` and `stop`". This plan reads that as the per-result tuple shown above, in result order. That is the form the slow test pairs against.

## Settings
- Testing: yes (the spec requires oracle tests and slow case tests)
- Logging: minimal
- Docs: no

## Tasks

### Oracle

- [ ] **Read `chart_elements` into `CaseResult`**
  Files: `tests/profile_oracle.py`
  - Add the field `chart_elements: frozenset[UncertaintyElement]` to `CaseResult` as its last field.
  - In `_read_result`, read `entry.get("authority", [])` with `_items` and `_obj`. Keep the `element` of each entry whose `ref` starts with `"photos/"` and whose `flag` is `"curator chart reading"`, but only when the element is `levels` or `stop`. Validate it through `_element`.
  - No comparison in `mismatches` reads the field.

- [ ] **Pair a pending change's `entry` with `placed entry`** (depends on the previous task)
  Files: `tests/profile_oracle.py`
  - Add a helper `_partner_role(action_class, role) -> LevelRole`. It returns `"placed entry"` when the class is `pending change` and the role is `entry`. Otherwise it returns the role itself.
  - Inside `_level_mismatches`, read `fact.action_class` and leave the signature unchanged. A fact level's partners are the kept, non-cancelled case levels whose role equals `_partner_role(fact.action_class, level.role)`, taken in order.
  - Keep the per-fact-role position counter and the existing message wording.
  - The fill check reuses `_partner_role`, so the pairing rule has one home.

- [ ] **Add `filled_elements` and `fill_mismatches(observation, text_only, filled, case)`** (depends on the pairing task)
  Files: `tests/profile_oracle.py`
  - **`filled_elements(text_only_fact, filled_fact) -> frozenset[UncertaintyElement]`** is a public helper over `{"levels", "stop"}`. An element counts as filled in either of two cases:
    - the text-only fact lists a gap on it and the filled fact does not;
    - the text-only fact neither states it nor lists a gap on it, and the filled fact states it.

    "States" means a non-empty `levels`, or a `stop` that is not None.
  - **`fill_mismatches`** returns `tuple[str, ...]`, one readable line per disagreement. Labels follow the `message N, <class> #k` style that `_fact_mismatches` uses. First check the observation's identity as `mismatches` does.
  - **Ending checks.** Each of these returns exactly one line and ends the check, following `_outcome_mismatches`:
    - either reading is an `Outcome`;
    - the two readings hold different numbers of facts.
  - **Per pair.** Zip the two readings in order.
    - If a pair's action classes differ, report one line for it. Exclude that pair from the comparisons that follow and from the case pairing.
    - For every other pair, compare `reference`, `source`, `message_id`, `time`, `size`, `execution_kind` and `timeframe`, and report each one that differs.
  - **Pairing with the case.** Among the pairs that are not excluded, the k-th filled fact of a class pairs with the k-th case result of that class, the same rule as `_fact_mismatches`. A fact with no partner gives a mismatch line.
  - **Checks on a filled `levels`.** These apply when `levels` is in `filled_elements` and the filled fact lists no `levels` gap.
    - For each of the roles `entry` and `take`, the filled fact must carry as many levels of that role as the paired result holds levels of `_partner_role(class, role)`. Cancelled levels are never counted.
    - Prices must agree in order under the same pairing, compared where the price is stated.
    - Report one line per short count, extra level or disagreeing price.
  - **Checks on a filled `stop`.** These apply when `stop` is filled and not listed as a gap.
    - The stop's kind must be `triggered`.
    - Its level must equal the paired result's stop level.
    - A result with no stop is a mismatch.
  - **Skip.** An element on which the filled fact still lists a gap is skipped.

- [ ] **Oracle tests** (depends on the fill-check task)
  Files: `tests/test_profile_oracle.py`
  - Follow the existing style: module fixtures `sample` and `cases`, the `fact(...)` builder, `dataclasses.replace`. Each test carries a comment naming the ruling (`O8 — Prices`, `O18 …`, `O24 …`) or the oracle rule it pins.
  - **`chart_elements`.**
    - 8700's single result is `{levels, stop}`.
    - 8742's single result is `{levels}`.
    - For 8936, `tuple(r.chart_elements for r in cases[8936].results)` equals `({levels}, {levels}, {stop})`.
  - **Counts on 8700's deferred entry.**
    - The text-only fact carries a levels gap and a stop gap.
    - The correctly filled fact has entry 0.006244, take 0.008815 and a triggered stop at 0.003720. It passes.
    - A filled fact missing one take fails.
    - A filled fact with an extra entry level fails.
  - **8701's pending change.** The filled fact has `entry` 0.005999, `take` 0.008570 and a `triggered` stop at 0.003475. It passes both `mismatches` and `fill_mismatches`.
  - **Stop.**
    - A filled stop of kind `breakeven` fails.
    - A triggered stop with a disagreeing level fails.
  - **Shape.**
    - A filled fact whose action class differs from the text-only fact gives exactly one line.
    - A filled fact whose size differs fails.
    - Readings of different lengths give exactly one line.
  - **Skip.** An element still listed as a gap on the filled fact gives `()`.
  - Use `TradersTeamProfile().interpret(observation)` for the text-only side where it is simplest. Otherwise use hand-built facts with gaps such as `Uncertainty("levels", ...)`.

### Slow case run

- [ ] **Register the `slow` marker**
  Files: `pyproject.toml`
  - Extend `[tool.pytest.ini_options]` with `addopts = "--strict-markers"` and `markers = ["slow: runs the real OCR reader over images"]`. Keep `testpaths = ["tests"]`.
  - Do not deselect `slow` by default.

- [ ] **Add `tests/test_chart_cases.py`** (depends on the oracle tasks and the marker task)
  Files: `tests/test_chart_cases.py`
  - Set `pytestmark = pytest.mark.slow`.
  - `SAMPLE` is the root `reference/telegram-signals/ChatExport_2026-11-02_sample`, following `test_profile_oracle.py`.
  - **Module fixtures.**
    - The observations from `SavedExportReader(SAMPLE)`, keyed by message id.
    - `read_cases()`.
    - One `RapidOcrChartReader(SAMPLE)`, wrapped in a small cache that maps `Photo.path` to `ChartEvidence | None`.
  - **Selection is a rule, not a list.** Parametrize over the ids of case messages that have at least one result with a non-empty `chart_elements`. Compute the ids at import time from `read_cases()`, sorted.
  - **`CHART_GAPS`.** A `dict[int, str]` holding exactly 8763, 8768, 8774, 8833 and 8936, each with the rule text from the spec's table. It records no reader output.
  - **Per message:**
    1. Take the observation and assert that its `content.media` is a `Photo`.
    2. Get its evidence from the cache.
    3. Compute `text_only = PROFILE.interpret(obs)` and `filled = PROFILE.interpret(obs, evidence)`.
    4. Assert `fill_mismatches(obs, text_only, filled, case) == ()` and `mismatches(obs, filled, case) == ()`.
    5. Narrow `text_only` and `filled` with `assert not isinstance(..., Outcome)` so strict pyright accepts what follows.
    6. Work out what is cited over **every** result of the message. Pair the facts with the results by class position, as the oracle does. For each result, take its `(result index, element)` pairs from `chart_elements`:
       - an element is filled when the result has a paired fact pair and the element is in that pair's `filled_elements`;
       - a result with no paired fact counts all of its cited elements as unfilled.
    7. If the message is not in `CHART_GAPS`, every cited element must be filled. The assert message names the unfilled elements by result.
    8. If the message is in `CHART_GAPS`, at least one cited element must be unfilled, and the assert message quotes the gap's rule. A gap message that fills fails.
  - No output of the reader is recorded as an expectation. The case file is the only oracle.

- [ ] **Run the gates** (depends on all the tasks above)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. The slow cases take about 40 seconds plus the model load.
  - Also run `uv run pytest -m "not slow"`, which must deselect the new module.
  - If a selected message outside `CHART_GAPS` fails, or a gap message fills, investigate before you touch the oracle. Do not edit `CHART_GAPS` or weaken a check to make the run pass: the table is fixed by the spec, and a change to it is a spec change.
  - The existing tests of the engine and the profile that call `interpret(observation)` must stay unchanged.