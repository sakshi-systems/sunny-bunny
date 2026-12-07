I've finished checking the diff: the code and the gates are correct, and I found one small fix needed in a test comment.

## Code Review Summary

**Files Reviewed:** 7 (`gaps.py`, `rows/announcements.py`, `rows/pendings.py`, `rows/takes.py`, `tests/test_profile_entries.py`, `tests/test_profile_pendings.py`, `tests/test_profile_takes.py`)
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays inside `profiles/traders_team` (`gaps.py` and `rows/`) and its tests. It crosses no module boundary.
- **Rules:** OK. There is still one constant per reason text, as spec 0019 **Shared pins** requires. A search of `src/` and `tests/` at the iteration commit finds the text `"the chart does not settle it"` only where it is defined. None of the four old names is left anywhere.
- **Roadmap:** OK. The change matches task 5.2 in `.ai-factory/roadmaps/trickster77777.md`. I followed its `Spec:` link to spec 0033, then to [Interpreted facts](docs/workloads/telegram-signals.md#interpreted-facts) ("Every gap of levels or of a stop carries one reason, that the chart does not settle it"), then to the rulings in `reference/telegram-signals/owner-answers.md`. Everything the spec's **After** section asks for is in place:
  - one constant replaces the four;
  - the three rows «без тейка», «по голубым линиям» and «по желтым линиям» stay;
  - the colour rows still set `limit` on an add-on, and «без тейка» changes nothing on a fact;
  - the gap elements and their order are the same.
- **Gates:** I re-ran them in a detached worktree at `4fe2232`, which I removed afterwards. `ruff check .` passed, `pyright` reported 0 errors and `pytest` showed 449 passed.
- **Deviations:** Both are fine.
  - Ruff's `--fix` only re-sorted the imports in `pendings.py` and in the tests, which is a correct mechanical fix.
  - Leaving `ruff format --check` alone is right. It is not one of the gates, and the files it lists already had those differences before this change.

### Critical Issues
None. One small finding:

1. **`tests/test_profile_entries.py`, in `test_colour_row_with_without_take_keeps_the_chart_reason`:** the comment still cites the wrong ruling.
   - The new comment reads `# O18 — the blue zone of 8742: ...`. The ruling's heading in `owner-answers.md` is `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`, and spec 0033 **Rulings** names it the same way.
   - The plan said to change this citation to `O18 — the blue zone of message 8779`, and the plan review had already flagged "the blue zone of 8742" as wrong.
   - The diff changed this comment but kept the wrong citation. The implementer's answer says only that it "cites O18", so the miss is not visible there. The comment now points readers to a blue zone of message 8742, but the ruling is about the blue zone of message 8779.
   - Suggested comment:
     ```python
     # O18 — the blue zone of message 8779: the colour reason and the «без тейка»
     # reason collapse into the one chart reason
     ```

### Positive Notes
- `_by_colour` keeps only the add-on branch. `_without_take` stays as a no-op, so its row still waits for 0036, as the spec says.
- `with_gap` was dropped from the `..table` import in `announcements.py`. `ENTRY_CLASSES` and `replace` are still used, so no import is left unused.
- `test_qualifier_line_acts_on_the_row_before_it` now asserts `fact.gaps == DEFERRED_GAPS`, which is stricter than the old membership check.
- No reason is written as a literal in `src/`, so the constant cannot fork. The engine merges gaps by element and the oracle compares elements only, so results and verdicts do not change, and the oracle tests confirm this.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0036-read-the-colour-a-text-names.md` — Now that «без тейка» changes nothing on a fact, `test_qualifier_line_acts_on_the_row_before_it` and `test_qualifier_line_before_any_row_acts_on_nothing` give the same result. The first test therefore no longer shows that a qualifier acts on the row before it. Spec 0033 accepts this on purpose. Only 0036's missing-take effect can tell the two cases apart again, so 0036 should make the hand-built «Без тейка» test assert that effect.