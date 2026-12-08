## Code Review Summary

**Files Reviewed:** 4. These are `tests/chart_gaps.py` (new), `tests/printed_oracle.py` (new), `tests/test_case_acceptance.py` (new) and `tests/test_chart_cases.py` (modified). The `.ai-factory/` plan and review files in the diff were not reviewed, because they are run records.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** Only tests change. They use the product's public boundary: `compose`, `SavedExportReader`, `RapidOcrChartReader`, `default_registry` and `TRADERS_TEAM_IDENTITY`. Reference data stays outside `src/`, and nothing under `src/` or `pyproject.toml` changed.
- **Rules: OK.** `.ai-factory/RULES.md` is present, and the change breaks none of its conventions.
- **Roadmap: OK.** The contract line for task 6.11 in `.ai-factory/roadmaps/trickster77777.md` points to task spec 0054. The work matches the spec's "After" section:
  - the comparator's field list;
  - the five messages declared as expected to differ, with their declared fields;
  - `CHART_GAPS` moved to its own module;
  - each `unchecked` message reported by `pytest.skip` in its own test;
  - a `slow` marker on the module;
  - one OCR reader for the whole module, and a fresh engine for each case file through `compose`.

### Verification performed
I checked out commit `8c59d840` in a separate worktree, ran the checks below, then removed the worktree. The run's HEAD was not moved.
- `uv run pyright` on the changed test files: 0 errors.
- `uv run ruff check .`: clean.
- `uv run pytest tests/test_case_acceptance.py tests/test_chart_cases.py -rs`: 85 passed and 11 skipped. The skipped messages are exactly the ids the spec lists: 8766, 8794, 8807, 8863, 8870, 8967, 9014, 9020, 9045, 9103 and 9104.
- **The comparator really compares.** I ran `eth_l_19.json` through `compose`. Message 8774 differs only in `levels` and `wire_support`, which are its declared fields. I then changed `action_class`, `size` and `wire_support` in a copy of the expected result, and each change showed up as a new difference under its own field name.
- **The case files' data types fit the comparator.**
  - Prices, shares, sizes and stop levels are strings or missing, and are read as `Decimal` or `Fraction`.
  - `marks.uncertainty` entries are objects with an `element`, and `marks.wire_support` entries are strings.
  - Some results have no `deal`. As the spec says, `deal` is not compared for those.
  - No message id appears in two case files, so `DECLARED_FIELDS`, which is keyed by message id alone, cannot apply to the wrong file.
- **The implementer's `DEVIATION:` line** says the "11" count and the 11 listed ids agree. That is true, so it describes no departure from the plan, and nothing needs to change.

### Critical Issues
None.

### Positive Notes
- `compare_printed` treats a missing field as `None` on both the expected side and the printed side. For example, `{"kind": "none"}` and a printed stop with `timeframe: null` and `level: null` compare equal.
- Prices and shares are compared as `Decimal` and `Fraction`, so `"2385.00"` equals `"2385"`.
- Differences across several results are collected under one field name, and each detail carries its result index.
- `CaseFeeder` checks every id before composing and raises a `LookupError` that names the case file and the missing ids. Without that check, a message would go missing silently.
- `printed` caches by case-file name, so each file is composed once. `compose` builds a new `DealEngine` on every call, so each file gets a fresh engine as the spec requires.
- `compare_printed` refuses an `unchecked` message with a `ValueError`, so the test cannot accidentally count one as passed.
- The module-level assertion `DECLARED_FIELDS.keys() == CHART_GAPS.keys()` keeps the two tables in step.

REVIEW_PASS