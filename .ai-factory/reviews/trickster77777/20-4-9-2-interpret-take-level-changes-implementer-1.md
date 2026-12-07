I added the seven `take-level change` rows to `rows/takes.py` and pinned their results in `tests/test_profile_takes.py`. `uv run pytest` (293 passed), `uv run pyright` and `uv run ruff check .` all pass. `uv run ruff format --check .` flags files I didn't touch, so I treated it as outside the gates.

**Rows.**
- `rows/takes.py` imports `LEVELS_ON_CHART` and adds the `_take_level_change` helper and four build functions: remainder take at a price, remainder take on the chart, divided-take halves, and position halves.
- The seven rows follow «по текущим» in the docs table's order, all with `role="action"` and `reference="tag"`. Their wording strings are byte-exact to the docs table.
- `interpret` now returns the expected facts for 8757, 8763, 8792, 8793 and 8948, and 8948's two facts come in the expected order, on `aero_l_1`.

**Tests.**
- The tests cover 8757 and 8792, 8763, 8793, 8948, 8702 and 8936, and 9111. Each opens with a comment naming its ruling, as the plan gives it.
- Both «(см. скрин)» wordings are checked: the row must exist with that exact wording and `fullmatch` the full wording, and a hand-built message must give a take-level change on `x_l_1` and make `interpret` return facts. With the closing `)` removed, a hand-built message gives no take-level change.
- The imports are in the order `ruff check --fix` left them.

I added three helpers to the test module that the plan didn't name: `interpreted_facts`, `assert_two_halves` and `take_level_changes`. The plan names `take_level_changes`; the other two avoid repeating the same checks across the 8757, 8792, 8763 and 8793 tests.

No deviations: the files matched the plan.