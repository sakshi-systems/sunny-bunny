I added the output adapter and its tests. `uv run pyright` (0 errors), `uv run ruff check .` and `uv run pytest` (680 passed) all pass.

- **Adapter:** `src/analyst/adapters/output/__init__.py` re-exports `serialize` and `wire_support`. `serializer.py` imports only the standard library and `analyst.domain.signals`.
- **Wire support:** `wire_support` applies the six rules in the fixed order. Rules 4 and 6 share one private limit-condition helper, and a result that meets no rule gets `()`.
- **Serialize:** `serialize` prints a `Result` or `Outcome` as one JSON line with the key order from the task spec. A `Decimal` prints through `format(value, "f")`, a `Fraction` through `str`, and an absent value as `null`, so no value passes through `float`.
- **Domain:** `domain/signals/results.py` is unchanged.
- **Tests:** `tests/test_output_serializer.py` has 18 tests covering every boundary the plan lists. I used `dataclasses.replace` on a base `Result` as the `_result(**overrides)` factory.

While formatting I ran `ruff format src`, which reformatted 12 unrelated files. I reverted them with `git checkout`, and `git status` now shows only the new adapter and test file.

DEVIATION: plan said dispatch with `isinstance` or `match` ending in `assert_never` / file showed Pyright strict reports `reportUnnecessaryIsInstance` on the second `isinstance` of the union / done with `match entry: case Result() … case Outcome() … case _: assert_never(entry)`.