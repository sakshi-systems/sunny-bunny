All three tasks are done, and the final gates pass: `uv run pyright` reports 0 errors, `uv run ruff check .` is clean, and `uv run pytest` gives 747 passed and 11 skipped.

- **Chart gap table:** `CHART_GAPS` now lives unchanged in `tests/chart_gaps.py`, and `tests/test_chart_cases.py` imports it from there. That file's tests still pass.
- **Comparator:** `tests/printed_oracle.py` holds `CaseFile`, `read_case_files`, `is_unchecked`, `parse_lines` and `compare_printed`. It takes the case-files path from `profile_oracle.CASES`. `compare_printed` raises `ValueError` for an `unchecked` message.
- **Acceptance test:** `tests/test_case_acceptance.py` is marked `slow` and composes each case file once, using the real `RapidOcrChartReader`. It has a module-level assertion that the declared fields match `CHART_GAPS`.
- **Results:** All 55 compared messages pass, including the 5 declared misses, each differing only in its declared fields. The 11 `unchecked` messages are reported as skipped: 8766, 8794, 8807, 8863, 8870, 8967, 9014, 9020, 9045, 9103 and 9104.
- **Not touched:** No file under `src/` or `pyproject.toml` changed.

DEVIATION: the plan's Verification list says "11 messages" skipped but names the ids as 8766, 8794, 8807, 8863, 8870, 8967, 9014, 9020, 9045, 9103 and 9104. Those are 11 ids, and the case files hold exactly those 11 `unchecked` messages, so the count and the ids agree.