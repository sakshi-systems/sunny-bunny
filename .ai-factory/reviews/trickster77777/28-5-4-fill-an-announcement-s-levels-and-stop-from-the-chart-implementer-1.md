All three tasks are done. `fill` now takes entry levels, take levels and the triggered stop from chart evidence, and `read` applies it after the qualifiers. All 515 tests pass, and `uv run pyright` and `uv run ruff check .` are clean. I didn't run `ruff format`; 9 files already fail the format check.

- **`chart.py`:** the new `fill` follows the plan.
  - Entry levels come from purple tags and take levels from green tags.
  - The stop comes from the one red tag, only if it lies on the loss side of the entries.
  - The group reader is a single public helper, `settled_prices(tags, colour)`, so later tasks can reuse it. It returns `None` when the group is empty or any tag in it is unconfirmed or doesn't parse.
- **`reading.py`:** `read` calls `fill(elements, reference.direction, evidence)` after the qualifier loop, only for a fact whose reference is a `TagReference`. I updated the module and `read` docstrings. `profile.py` is untouched.
- **`tests/test_profile_chart_entries.py`:** 25 cases cover the plan's list: 8700, 8720 and 8808, the long and short orderings, each stop failure, unsettled groups, ignored colours, and no usable evidence. Tests for a short and the ordering cases use hand-built messages.

DEVIATION: the plan said to read the spec `0035` and the Fill rules in `0034` for the rules. The files `.ai-factory/specs/0034*` and `0035*` don't exist in this repo; `specs/` holds only `0001`–`0003` plus a `trickster77777` subdirectory I didn't open. I implemented from the plan text and the First channel chart grammar doc instead.