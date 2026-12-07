All four chart reasons are now one constant, `CHART_NOT_SETTLED`. The three gates pass: `uv run ruff check .` is clean, `uv run pyright` reports 0 errors, and `uv run pytest` shows 449 passed. That includes the vocabulary and oracle tests, with no verdict changes.

**Source (`src/analyst/profiles/traders_team/`)**
- **`gaps.py`:** I deleted the four old constants and added `CHART_NOT_SETTLED = "the chart does not settle it"`. The other three reasons and the docstring are unchanged.
- **`rows/announcements.py`:**
  - The three builders now use `CHART_NOT_SETTLED` for both the `levels` and `stop` gaps, in the same order. `_hedge_short` keeps its `action class` and `execution kind` gaps.
  - `_without_take` returns `elements` unchanged, and the colour-reason comment is gone. The function and its «без тейка» row stay.
  - `_by_colour` keeps only the `add-on` branch that sets `execution_kind="limit"`. Both colour rows stay.
  - `with_gap` is dropped from the `..table` import because nothing uses it any more.
  - The reason appears nowhere as a string literal.
- **`rows/pendings.py` and `rows/takes.py`:** all the `levels` gaps and both imports use `CHART_NOT_SETTLED`. `DEAL_NOT_NAMED` and its `with_gap` use stay, and so does `EXECUTION_KIND_NOT_STATED`.
- **Search check:** `src/` and `tests/` have no use of the four old names. The only match for the new constant's text is its definition.

**Tests**
- **`tests/test_profile_entries.py`:**
  - The imports and the `DEFERRED_GAPS`, `MARKET_GAPS` and `HEDGE_GAPS` tuples use the new constant. The tuples carry an `O8 — Prices` comment.
  - Test 8742 is now `test_colour_row_with_without_take_keeps_the_chart_reason`. It asserts both gaps equal `CHART_NOT_SETTLED`, and its comment cites O18 and the two reasons collapsing into one.
  - Test 8769 is now `test_without_take_keeps_the_chart_reason`. It asserts the same two gaps and cites O3 and O8.
  - `test_qualifier_line_acts_on_the_row_before_it` asserts `fact.gaps == DEFERRED_GAPS`.
- **`tests/test_profile_takes.py` and `tests/test_profile_pendings.py`:** both import the constant and rebuild `LEVELS_GAP` with an `O8 — Prices` comment.
- **Oracle tests:** `tests/test_profile_oracle.py` is untouched.

DEVIATION: plan said the gates would pass as written / `ruff check` flagged import order in `pendings.py` (`DEAL_NOT_NAMED, CHART_NOT_SETTLED` is no longer sorted) and in the test imports / I ran `ruff check . --fix`, which reordered those imports and touched no other files.

DEVIATION: plan listed only ruff check, pyright and pytest / `ruff format --check` reports 28 files that would be reformatted (mostly `.ai-factory` markdown snippets) / I left them alone because they were already like that and aren't part of the gates.