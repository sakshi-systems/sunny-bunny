## Code Review Summary

**Files Reviewed:** 1 changed since the last pass, `tests/test_profile_oracle.py`. Nothing changed in `tests/profile_oracle.py`, `tests/test_chart_cases.py` or `pyproject.toml` between `3263b73b` and `5062ec1a`. The other changes are `.ai-factory/` run artifacts.
**Risk Level:** 🟢 Low

Both findings from the previous review are fixed, and I found no new issues.

I ran the gates on a working tree that matches `5062ec1a` for `tests/`, `src/` and `pyproject.toml`:
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: all checks passed.
- `uv run pytest -m "not slow"`: 568 passed, 26 deselected.

I did not re-run the slow cases. Their module and the oracle they call are byte-identical to the previous pass, where the full `uv run pytest` passed 594 tests.

### Verdicts on the previous findings

1. **A comment cites ruling O24 for something O24 does not say: Fixed.**
   The comment in `test_filled_levels_agree_in_count_and_price_with_the_case` now reads:
   > `# The comparison passes an omission by design; the fill check's count notices it.`

   It names the oracle's own rule and no longer cites an owner ruling. The O24 and O8 citations at the top of the test stay. They cover the counts-and-prices claim the spec lists them for.

2. **A setup step in the skip test does nothing: Fixed.**
   `test_element_still_listed_as_a_gap_is_skipped` now reads:
   > ```python
   > text_only = text_only_fact(obs)
   > assert text_only.gaps == (LEVELS_GAP, STOP_GAP)
   > assert fill_mismatches(obs, (text_only,), (text_only,), case) == ()
   > ```

   The no-op `replace` is gone. The assertion uses the local `text_only` and no longer calls the profile again.

   The implementer's DEVIATION is correct. `LEVELS_GAP` and `STOP_GAP` are test-module constants, and their reason text matches what the profile emits. Comparing against them is equivalent to the old inline values. `Uncertainty` is still used by those constants, so no import is left unused, which ruff confirms.

### Context Gates
- **Architecture: OK.** The change is confined to `tests/`.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work still matches 5.10 in `.ai-factory/roadmaps/trickster77777.md` and spec `0041-check-the-chart-fill-on-the-case-images.md`.

### Critical Issues
None.

### Positive Notes
- The fixes are minimal and confined to the two cited spots.
- The skip test now states its starting point directly: both gaps are still listed, and the result is `()`. The `wrong` case below it pins the actual skip.

REVIEW_PASS