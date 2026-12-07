`fill` now prices a take-level change from the green tags, and the two «повыше» rows are flagged as last-take rows. `uv run pytest` passes (546 tests), `uv run pyright` reports 0 errors, and `uv run ruff check .` is clean.

- **Last-take flag:** `Elements` in `table.py` has a new `last_take: bool = False` field with a one-line comment. In `rows/takes.py`, `_remainder_take_on_chart` returns the same fact with `last_take=True`, and the level itself is unchanged. The other three builders are untouched.
- **Fill:** `fill` in `chart.py` sends a `take-level change` to a new private helper, `_take_change_levels`. The branch comes after the breakeven suppression and before the add-on and entry-class guard. The existing no-evidence and more-than-one-axis early returns still run first.
  - The helper leaves the fact unchanged when it has no `levels` gap or when the green group is unsettled.
  - It sorts the green prices from the entry outward. A `last_take` row uses the farthest tag. Any other row needs exactly as many tags as levels.
  - Each level keeps its role, share and base, and the `levels` gap is removed.
  - It reads no red tag and sets no stop.
  - I updated the module and `fill` docstrings to state this in present tense, with no plan references.
- **Tests:** the new `tests/test_profile_chart_takes.py` covers every case in the plan's table, each citing O8 and, for the divided-take cases, O13a. It selects the `take-level change` fact by `action_class`, since 8948 and 9111 yield several facts.

The plan named the helper `_take_change_levels(elements, green, long)`. Mine takes `(elements, direction, evidence)` and reads the green group itself. That is a naming and shape choice, not a conflict with the files, so there is no DEVIATION line.