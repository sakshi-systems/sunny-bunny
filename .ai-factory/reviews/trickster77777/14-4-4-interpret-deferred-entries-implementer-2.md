Both review findings are fixed in `src/analyst/profiles/traders_team/reading.py`. `uv run ruff check .`, `uv run pyright` and `uv run pytest` all pass (221 tests). I added no test for the first fix: no current row can put two action keys on one line, so none could trigger it.

1. **Nearest action row:** `read` now records the key of the last action span on a line and uses it for `last_key`. Before, it used the key that first appeared last. A qualifier line after A(k1), B(k2), A(k1) now reaches k1.
2. **`_reference_of` return type:** it now returns `Reference | Literal[True] | None`. I removed the dead `is False` check in `_candidates`.

No `DEVIATION` lines.