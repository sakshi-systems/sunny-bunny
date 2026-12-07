## Code Review Summary

**Files Reviewed:** 4 (`chart.py`, `rows/announcements.py`, `table.py`, `tests/test_profile_chart_colours.py`)
**Risk Level:** 🟢 Low

Both earlier issues are fixed, and I found no new ones. The only source changes between `42fb5db` and `7323dcb` are the module docstring in `chart.py` and two comment lines in the test file. `fill`, the row effects and the `Elements` fields are byte-identical to the previous pass. I checked those three areas against task spec `0036` in that review.

In a separate worktree at `7323dcb`, without moving the run's HEAD: `uv run pytest` passed 522 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` was clean.

### Previous findings

1. **`chart.py` module docstring said an entry-only fact takes no stop: Fixed.** The text now reads:
   > "An entry-class fact takes, when it lists a stop gap, the triggered stop of the one red tag; one that is not entry-only also takes the take levels of the green tags. An entry-only fact and an add-on do not read the green tags; an add-on takes entry levels only and never a stop, so it never reads a red tag."

   The stop now applies to every entry-class fact that lists a stop gap. That matches `fill`, which runs `_triggered_stop` unless the fact is an add-on or lists no stop gap. It also matches the 8769 test, where an entry-only fact gets `FactStop("triggered", Decimal("72.80"))`.

2. **Test comment cited a ruling heading that does not exist: Fixed.** `test_a_yellow_add_on_reads_the_yellow_tags` now starts with:
   > `# O18 — the blue zone of message 8779: «по желтым линиям» reads the yellow tags the same way`
   > `# O17 — entry resends and execution_type`

   Both cite real headings in `reference/telegram-signals/owner-answers.md`. The new comment line is 95 characters long. That is not a problem, because the Ruff rules selected in `pyproject.toml` (`E4`, `E7`, `E9`, `F`, `I`) do not include E501, the line-length check.

### Context Gates
- **Architecture:** OK. The profile still imports only the domain and the standard library. `EntryColour` lives in `table.py`, which keeps the existing `chart → table` direction.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. Task 5.5 is the open seam in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag resolves to `0036`. A pending change gets `entry_colour` but is not filled yet; spec `0037` (task 5.6) does that.

### Critical Issues
None.

### Positive Notes
- The docstring fix uses the suggested wording, so the module's description of the stop rule now matches the code and the spec's "the stop rule is unchanged".
- The fix stayed narrow: no logic was touched, and every existing test still passes unchanged.

REVIEW_PASS