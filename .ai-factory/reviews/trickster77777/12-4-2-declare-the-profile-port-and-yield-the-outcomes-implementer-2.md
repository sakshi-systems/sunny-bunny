I applied both review fixes. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (173 tests).

1. **Outcome row without a reason:** `Row.__post_init__` in `table.py` now raises `ValueError` unless `role == "outcome"` exactly when `reason` is set. A forgotten `reason=` now fails when the module loads instead of the row silently never matching.
   - In `profile.py` the `if row.reason is None: continue` guard is now `assert row.reason is not None`. The assert only narrows the type for Pyright, since the constructor guarantees it.
   - Two new tests in `tests/test_profile_outcomes.py` pin both directions: an outcome row without a reason, and a non-outcome row with one.
2. **Invisible characters in `_EMOJI`:** the file held raw characters instead of escapes, so I rewrote the class with `\U…`/`\uXXXX` escapes as the plan specified. The covered ranges are unchanged. The only non-ASCII characters left in the pattern code are the visible separators `«»•` and the Cyrillic letters.

DEVIATION: the review's Issue 2 says the file was written with raw characters, but my edit used escapes. The file on disk held raw characters anyway. I wrote the escapes with a script and checked them in the file.

The review's deferred observation, about a separator at the start or end of a wording, is left as it was. Its fix would contradict the plan's "one or more" rule, and no current row is affected.