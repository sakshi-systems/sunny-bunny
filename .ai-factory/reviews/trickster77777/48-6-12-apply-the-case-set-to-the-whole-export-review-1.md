I've run the diff and checked test collection, Pyright and Ruff. Here is the review.

## Code Review Summary

**Files Reviewed:** 2 (`pyproject.toml` and `tests/test_case_acceptance.py`). The other 16 changed files are orchestrator and architect run records under `.ai-factory/`, so they are not product code.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. Only the test module and the pytest settings change. `src/` is untouched, as the guard in task 6.12 requires.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules. No new comment mentions roadmap or phase numbers.
- **Roadmap:** OK. The work matches the 6.12 roadmap line in `.ai-factory/roadmaps/trickster77777.md` and its spec, `0055-apply-the-case-set-to-the-whole-export.md`:
  - `addopts` and the `export` marker text match the spec word for word.
  - The test runs `SavedExportReader(SAMPLE)` through `compose` with the real reader. It reuses the module's `reader` fixture, which is `RapidOcrChartReader(SAMPLE)`, so it is the same reader the spec names.
  - It compares case messages with the same declared misses and the same unchecked rule as the slice test.
  - It asserts that each case message printed at least one line.

### Critical Issues
None.

Checked and found correct:
- **Default run leaves the export test out.** `--collect-only` on the module collects 66 items and deselects 66. Across the repo, `-m export` collects 66 and deselects 765. This matches the implementer's numbers: 55 checked plus 11 unchecked export items.
- **No marks on fixtures.** `export_printed` is a plain module-scoped fixture. It is built only when a selected export test asks for it, so a bare run never reads the whole export.
- **Slice test is unchanged.** `_assert_matches_case` keeps the old comparison body exactly, including both assertion texts and the `CHART_GAPS` rule in the message. `test_case_message_matches` still passes `printed(case_name).get(message_id, [])`.
- **Missing messages fail clearly.** In export mode, the presence assertion runs before the comparison. A message that printed no line fails with a clear message instead of reaching the declared-miss path with an empty list.
- **Unchecked messages never count as passed.** `test_export_unchecked_message_is_reported` always skips, and its message names the whole-export mode.
- **Static checks are clean.** `uv run pyright` on the module reports 0 errors, and `uv run ruff check .` passes.

### Positive Notes
- Moving the comparison into `_assert_matches_case` means both modes judge a message by one rule, so the declared-miss logic cannot drift between them.
- The export result is parsed once per session through one engine in the export's original order. This is the "export's own context" the spec describes.
- The implementer reports the expected result for export mode: 55 passed and 11 skipped, with only the five declared misses (8763, 8768, 8774, 8833, 8936) differing, and only in their declared fields. Cases, `DECLARED_FIELDS`, `CHART_GAPS` and `src/` were not touched to get it.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0055-apply-the-case-set-to-the-whole-export.md` — The spec says the test asserts "that every case message appears among the lines". The implementation checks this only for the 55 checked messages; the 11 unchecked ones are skipped without a presence check. This follows the plan and the "unchecked is never compared" rule, so it is not a defect in this diff. Whether an unchecked message must still be shown to print a line in whole-export mode is a choice for the spec's author to state.

REVIEW_PASS