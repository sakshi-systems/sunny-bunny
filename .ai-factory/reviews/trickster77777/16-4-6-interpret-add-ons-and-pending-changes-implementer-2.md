I applied both review fixes in `tests/test_profile_pendings.py`. `uv run pytest` passes (241 tests), and `uv run pyright` and `uv run ruff check .` are clean.

1. **O17 comments:**
   - The 8804 comment now says "O18 — the yellow zone of 8804; O17 — on an add-on the colour qualifier gives kind limit".
   - The hand-built test no longer cites O17. Its comment says the add-on row's tag reference names the deal whatever ticker the wording carries.
2. **Silent-failure check:** I added `assert fact.execution_kind is None` to the hand-built add-on test, which is the only add-on without a colour qualifier. If `_add_on` defaulted to `limit`, this test would now fail. The comment also notes that the kind stays unset without a colour qualifier.

DEVIATION: none; the files matched the review.