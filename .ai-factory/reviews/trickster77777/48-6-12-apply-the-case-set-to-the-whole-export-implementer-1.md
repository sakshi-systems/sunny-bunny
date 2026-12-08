The `export` acceptance test is in place, and the whole-export run came out as the plan expected.

- **Gate configuration:** in `pyproject.toml`, `addopts` is now `--strict-markers -m 'not export'`. The `export` marker is registered next to `slow`.
- **Acceptance module:** `tests/test_case_acceptance.py` has these changes:
  - **Fixture:** a new unmarked module-scoped fixture, `export_printed(reader)`, runs the whole saved export through one engine.
  - **Helper:** the comparison body moved into `_assert_matches_case(case_name, message_id, expected, lines)`. `test_case_message_matches` calls it, and its behaviour and assertion texts are unchanged.
  - **New tests:** `test_export_case_message_matches` is marked `export` and covers the checked cases. `test_export_unchecked_message_is_reported` is marked `export` and always skips, so unchecked messages are never counted as passed.

Results:
- **Default gate:** `uv run pytest -q` gave 754 passed, 11 skipped and 66 deselected (the 55 checked and 11 unchecked export items). `uv run pyright` and `uv run ruff check .` are clean.
- **Export mode:** `uv run pytest -q -m export` gave 55 passed, 11 skipped, 765 deselected, in 11 minutes 54 seconds. The five declared misses (8763, 8768, 8774, 8833, 8936) differ only in their declared fields, and nothing failed.

I did not touch the cases, `DECLARED_FIELDS`, `CHART_GAPS` or `src/`. The first two attempts to start the long run in the background died on launch, so I started it a third way. This has no effect on the result.

No file disagreed with the plan, so there are no `DEVIATION` lines.