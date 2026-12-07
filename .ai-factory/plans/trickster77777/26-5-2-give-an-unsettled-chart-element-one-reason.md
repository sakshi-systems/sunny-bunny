# Plan: Give an unsettled chart element one reason

## Context
`profiles/traders_team/gaps.py` currently has four reasons for a `levels` or `stop` gap. Interpreted facts ([docs/workloads/telegram-signals.md#interpreted-facts](docs/workloads/telegram-signals.md#interpreted-facts)) gives every such gap one reason: the chart does not settle it. This task merges the four into one constant, `CHART_NOT_SETTLED`, and uses it in every row that lists one of these gaps. The qualifier effects stop rewriting reasons and keep their other effects. Gap elements, engine results and oracle verdicts stay the same, because the engine merges reasons by element and the oracle compares elements only (per spec 0033, **Contact**).

## Settings
- Testing: yes (the task names the three test files to update)
- Logging: minimal
- Docs: no

## Tasks

### Reason constant and rows

- [ ] **Replace the four chart reasons with `CHART_NOT_SETTLED`**
  Files: `src/analyst/profiles/traders_team/gaps.py`
  - Delete `LEVELS_ON_CHART`, `ENTRY_LEVELS_ON_CHART`, `COLOUR_LINES_ON_CHART` and `STOP_ON_CHART`.
  - Add `CHART_NOT_SETTLED = "the chart does not settle it"`.
  - Leave `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED`, `DEAL_NOT_NAMED` and the module docstring unchanged. The rule stays one constant per reason text.

- [ ] **Use the constant in the announcement rows and drop the reason rewrites** (depends on the constant task)
  Files: `src/analyst/profiles/traders_team/rows/announcements.py`
  - **Gaps in the builders:** In `_deferred_entry`, `_market_entry` and `_hedge_short`, build the gaps as `Uncertainty("levels", CHART_NOT_SETTLED)` and `Uncertainty("stop", CHART_NOT_SETTLED)`. Keep the same elements in the same order. `_hedge_short` keeps its `action class` and `execution kind` gaps.
  - **`_without_take`:** This function only ever changed a reason, so it now changes nothing on a fact. Make it return `elements` unchanged, and delete the comment that says the colour reason stays. Keep the function and its row «без тейка» (role `qualifier`), because 0036 later adds the missing-take effect.
  - **`_by_colour`:** Remove the entry-class branch that added `COLOUR_LINES_ON_CHART`. Keep the `add-on` branch, which sets `execution_kind="limit"`. Every other class returns `elements` unchanged. Keep both colour rows.
  - **Imports:** Update the `..gaps` import list. `with_gap` is no longer used in this module, so drop it from the `..table` import, or Ruff will flag it as unused.
  - **No literals:** Do not write the reason as a string literal anywhere. A literal would fork the constant.

- [ ] **Use the constant in the pending and take rows** (depends on the constant task)
  Files: `src/analyst/profiles/traders_team/rows/pendings.py`, `src/analyst/profiles/traders_team/rows/takes.py`
  - In `pendings.py`, change both `Uncertainty("levels", LEVELS_ON_CHART)` gaps and the import to `CHART_NOT_SETTLED`. `DEAL_NOT_NAMED` and its `with_gap` use stay.
  - In `takes.py`, change the three `Uncertainty("levels", LEVELS_ON_CHART)` uses in the take-level-change builders and the import. `EXECUTION_KIND_NOT_STATED` stays.
  - **Check:** after the edits, a search of `src/` must find no use of the four old names.

### Tests

- [ ] **Entries tests read the constant** (depends on the announcement-rows task)
  Files: `tests/test_profile_entries.py`
  - **Imports:** Import `CHART_NOT_SETTLED` in place of the four old constants. Keep `ACTION_CLASS_NOT_STATED` and `EXECUTION_KIND_NOT_STATED`.
  - **Gap tuples:** Rebuild `DEFERRED_GAPS`, `MARKET_GAPS` and `HEDGE_GAPS` with `CHART_NOT_SETTLED` for both the `levels` and `stop` gaps. Add a comment citing the ruling `O8 — Prices`.
  - **Test 8742:** Rename `test_colour_reason_stays_where_without_take_meets_it` to something like `test_colour_row_with_without_take_keeps_the_chart_reason`. It should assert `fact.gaps == (Uncertainty("levels", CHART_NOT_SETTLED), Uncertainty("stop", CHART_NOT_SETTLED))`. Keep the size assertion and `assert_matches`. Change the comment to cite `O18 — the blue zone of message 8779`, noting that two reasons now collapse into one.
  - **Test 8769:** Rename `test_without_take_gives_the_entry_levels_reason` to something like `test_without_take_keeps_the_chart_reason`. It should assert the same two gaps with `CHART_NOT_SETTLED` and keep `assert_matches`. Cite `O8 — Prices` alongside the existing O3 comment.
  - **Hand-built «Без тейка» test:** `test_qualifier_line_acts_on_the_row_before_it` should assert `Uncertainty("levels", CHART_NOT_SETTLED) in fact.gaps`, or `fact.gaps == DEFERRED_GAPS`, since «без тейка» now changes nothing.
  - **Unchanged:** `test_qualifier_line_before_any_row_acts_on_nothing` stays as it is.

- [ ] **Takes and pendings tests read the constant** (depends on the pending-and-take-rows task)
  Files: `tests/test_profile_takes.py`, `tests/test_profile_pendings.py`
  - In both files, import `CHART_NOT_SETTLED` in place of `LEVELS_ON_CHART`, and rebuild `LEVELS_GAP = (Uncertainty("levels", CHART_NOT_SETTLED),)` with a comment citing `O8 — Prices`.
  - In `test_profile_pendings.py`, `test_add_on_by_colour_is_a_limit_add_on` keeps asserting `execution_kind == "limit"` and `gaps == LEVELS_GAP`. Its comment already cites O18 and O17.
  - Leave `tests/test_profile_oracle.py` unchanged. Its hand-built literal reason builds its own gap and does not use a constant (per spec 0033, **Contact**).

- [ ] **Run the gates** (depends on all tasks above)
  Files: none
  - Run `uv run ruff check .`, `uv run pyright` and `uv run pytest`.
  - All three must pass, and `test_profile_vocabulary.py` and the oracle tests must show no verdict changes.