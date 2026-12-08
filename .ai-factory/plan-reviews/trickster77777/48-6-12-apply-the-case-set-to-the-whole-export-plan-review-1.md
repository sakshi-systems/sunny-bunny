I've finished reading the code and checked one pytest behaviour directly; here is the review.

## Code Review Summary

**Files Reviewed:** 2 targeted (`pyproject.toml`, `tests/test_case_acceptance.py`), plus `tests/printed_oracle.py`, spec 0055, the rescue trace and the case-set doc
**Risk Level:** 🟡 Medium

### Context Gates
- **Architecture:** OK. The change stays inside `tests/` and the gate configuration. No `src/` change, which matches the architecture's statement that tests protect the product through its public boundaries.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches the 6.12 contract line in `.ai-factory/roadmaps/trickster77777.md` and spec 0055 (§ After, § Contact). Its dependency, 6.11.1 (`a9da49f`), is `[x]` and is HEAD. The plan correctly predicts that the two earlier whole-export failures, 8741 and 9274, go away, as spec 0055's third Contact bullet says.
- **Tree state:** OK. The rescue trace says the earlier implementer's uncommitted `pyproject.toml` and test edits "were left as they were". The working tree is now clean apart from the untracked plan files, so the plan is right that nothing is left over.

### Critical Issues

1. **Putting a mark on the `export_printed` fixture breaks collection of the whole module (pytest 9.2.0).**
   Step 1 of "Add the `export` test" says the fixture should be "marked so it only runs under the export test". This repo uses pytest 9.2.0, which refuses marks on fixtures. I checked it with this repo's interpreter:
   ```
   ERROR test_m.py - Failed: Marks cannot be applied to fixtures.
   Interrupted: 1 error during collection
   ```
   If an implementer follows that sentence literally and adds `@pytest.mark.export` on the fixture, every test in `test_case_acceptance.py` stops collecting, the slice tests included. A plain `@pytest.fixture(scope="module")` is enough. pytest builds a fixture only when a selected test requests it, so a bare run never reads the whole export.
   **Fix:** remove "marked so it only runs under the export test" and say that only the two test functions get `@pytest.mark.export`.

2. **The verification never runs the slice test after its body is refactored.**
   Step 2 moves the body of `test_case_message_matches` into `_assert_matches_case` and requires that "the slice test's behaviour must not change". None of the verification commands checks this:
   - `-m "not slow"` deselects the whole module, because of the module-level `pytestmark = pytest.mark.slow`.
   - `-m export` selects only the new tests.
   - `--collect-only` runs nothing.

   So a mistake in the extracted helper could break the slice test unnoticed. Examples: a lost `.get(message_id, [])` default, swapped arguments, or a wrong `CHART_GAPS` lookup. Bare `uv run pytest` is the orchestrator's default gate (see `CLAUDE.md` § Commands), and it would also go unchecked. Note that `-m slow` is not a cheap substitute: the module-level `slow` mark also lands on the export tests, so `-m slow` would pull in the 12-minute run as well.
   **Fix:** add bare `uv run pytest -q` to the verification. With the new `addopts` it runs the slice and chart-case tests and leaves out `export`. Expect the earlier full count plus the new deselected export items. That one run checks both the refactor and the "a bare run deselects export" guard, so it can replace the `--collect-only` step or sit beside it.

### Positive Notes
- The `addopts`, marker name and marker description match spec 0055 exactly, and the plan correctly relies on "the last `-m` wins".
- Moving the declared-miss comparison into one shared helper keeps a single home for the declared-miss rule across both modes. It also avoids copying the 6.11 assertions.
- Asserting `message_id in export_printed` before comparing is a meaningful addition. In whole-export mode the slice test's `.get(..., [])` fallback would otherwise hide a message that printed nothing behind a generic field difference.
- The unchecked rule is kept as `pytest.skip` with no comparison, so an unchecked message is never counted as passed. This matches the case-set doc.
- The rule for unexpected failures is correct and stays within the task's authority: report them, and never edit cases, `DECLARED_FIELDS` or `src/` to make them pass.
- The plan works through how the module-level `slow` mark interacts with `export` instead of quietly removing the mark.