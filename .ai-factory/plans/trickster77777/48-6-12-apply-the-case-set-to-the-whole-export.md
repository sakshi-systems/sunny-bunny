# Plan: 6.12 — Apply the case set to the whole export

## Context
Task 6.11 checks each case on its own, through a fresh engine. Nothing yet runs the whole saved export through one engine, so nothing checks what the export's own context does to a case message. This task adds an opt-in `export` acceptance test to `tests/test_case_acceptance.py`. It uses the same comparison as the slice test: the same declared misses, and the same rule that unchecked messages are reported and never counted. The test stays out of the default gate because it reads every chart of the export (466 images, about 12 minutes). Spec: `.ai-factory/specs/trickster77777/0055-apply-the-case-set-to-the-whole-export.md`.

Assumptions and facts read from the code and notes:
- 6.11.1 (spec 0056) has landed at `a9da49f`. Spec 0055's Contact section and the earlier escalation trace show it removes the only two failures in whole-export mode, 8741 and 9274. The expected result is: 55 compared, 50 pass, 5 declared misses differ only in their declared fields, 11 skipped.
- The working tree holds no leftover changes from the earlier failed attempt.
- No `src/` change is in scope.
- This repo uses pytest 9.2.0, which refuses marks on fixtures. Only test functions get marks.

## Settings
- Testing: yes (the deliverable is a test)
- Logging: minimal
- Docs: no

## Tasks

### Gate configuration

- [ ] **Register the `export` marker and leave it out of the default run**
  Files: `pyproject.toml`
  In `[tool.pytest.ini_options]`:
  - Set `addopts = "--strict-markers -m 'not export'"`.
  - Keep the `slow` entry and add `"export: runs the whole saved export through the real OCR reader"` to `markers`.

  Leave everything else in the file unchanged. Per spec 0055's Contact section, the last `-m` wins, so `pytest -m export` overrides the `addopts` filter.

### Whole-export acceptance test

- [ ] **Add the `export` test to the acceptance module** (depends on Register the `export` marker)
  Files: `tests/test_case_acceptance.py`
  Reuse what the module already has: `SAMPLE`, `DECLARED_FIELDS`, `CHART_GAPS`, `CHECKED`, `UNCHECKED`, the module-scoped `reader` fixture, `parse_lines` and `compare_printed`.

  1. **One unmarked fixture for the export's lines.** Add a plain `@pytest.fixture(scope="module")` named `export_printed(reader)`. Do not put any `pytest.mark` on it: pytest 9 refuses marks on fixtures and would stop collecting the whole module. The fixture:
     - returns `parse_lines(compose(SavedExportReader(SAMPLE), TRADERS_TEAM_IDENTITY, reader, default_registry()))`;
     - is typed `dict[int, list[dict[str, object]]]`.

     pytest builds a fixture only when a selected test requests it, so a bare run never reads the whole export. Under `-m export`, the export is read once, in original order, through one engine.

  2. **Shared comparison helper.** Move the body of `test_case_message_matches` into a private helper, `_assert_matches_case(case_name, message_id, expected, lines)`:
     - compute `differences = compare_printed(expected, lines)`;
     - for a message in `DECLARED_FIELDS`, keep the existing check: it must differ, and only inside its declared fields, and the `CHART_GAPS` rule appears in the assertion text;
     - for any other message, assert no difference.

     `test_case_message_matches` then calls the helper with `printed(case_name).get(message_id, [])`, which is exactly what it compares today. Its behaviour, parameters and assertion texts stay the same.

  3. **Checked cases in export mode.** Add `@pytest.mark.export` and `test_export_case_message_matches(export_printed, case_name, message_id, expected)`, parametrized over `CHECKED`. It:
     - asserts `message_id in export_printed`, with the message `f"message {message_id} of {case_name} printed no line in the whole export"`;
     - then calls `_assert_matches_case(case_name, message_id, expected, export_printed[message_id])`.

  4. **Unchecked cases in export mode.** Add `@pytest.mark.export` and `test_export_unchecked_message_is_reported(case_name, message_id)`, parametrized over `UNCHECKED`. It calls `pytest.skip(...)` with a message that names the whole-export mode. It never compares, so an unchecked message is never counted as passed.

  5. **Mark interaction.** Keep the module-level `pytestmark = pytest.mark.slow`. It also lands on the two export tests, which is fine:
     - `-m export` still selects only them;
     - `-m "not slow"` and the default `addopts` both exclude them.

     `-m slow` alone would also pull in the export tests. Do not use it as a cheap check.

  6. **Static checks.** Keep the code within strict Pyright and Ruff. `SavedExportReader`, `compose`, `TRADERS_TEAM_IDENTITY` and `default_registry` are already imported. No comment may mention roadmap or phase numbers.

### Verification

- [ ] **Run the gates and the export mode** (depends on Add the `export` test)
  Files: none (commands only)
  1. `uv run pytest -q`, the bare default gate. It runs the slice acceptance tests through the refactored helper, along with every other non-export test. Expect them all to pass or skip as before. The summary should report the new export items as deselected, which confirms that a bare run leaves out `export`.
  2. `uv run pyright` and `uv run ruff check .`: both clean.
  3. `uv run pytest -q -m export`: allow about 15 minutes and wait for it to finish. Expected result:
     - only the export tests run, and the rest are deselected;
     - every checked case message passes, with the five declared misses (8763, 8768, 8774, 8833, 8936) differing only in their declared fields;
     - the 11 unchecked messages are skipped;
     - no failures.

  If a message other than these fails in either mode, do not edit cases, `DECLARED_FIELDS`, `CHART_GAPS` or `src/` to make it pass. Report the difference instead. Per the case-set doc, a case changes only on its own ground, and a new miss is declared with the rule that causes it, which is outside this task's authority.