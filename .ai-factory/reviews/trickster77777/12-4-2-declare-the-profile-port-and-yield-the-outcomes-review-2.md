## Code Review Summary

**Files Reviewed:** 9. These are the 7 source and test files plus the empty `profiles/__init__.py` and `rows/__init__.py`. Since the last pass, `table.py`, `profile.py` and `tests/test_profile_outcomes.py` changed.
**Risk Level:** 🟢 Low

I ran `uv run pyright`, `uv run ruff check .` and `uv run pytest` in a separate worktree at `832d1f1`. Pyright reported 0 errors, Ruff passed, and 173 tests passed. Running the profile over the whole sample export gives the same results as before. Five messages are `no signal`: 8787 and 9284 as voice messages, 8806 and 8941 as commentary, and 9280 as a companion label. The other 571 are `not processed` / `outside the vocabulary`.

### Verdicts on the previous review

1. **An outcome row with no `reason` is accepted and then silently never fires — Fixed.**
   - `src/analyst/profiles/traders_team/table.py`, `Row.__post_init__` now reads:
     ```python
     if (self.role == "outcome") != (self.reason is not None):
         raise ValueError(
             f"Row {self.wording!r}: a reason is required on an outcome row "
             "and only there"
         )
     object.__setattr__(self, "pattern", compile_wording(self.wording))
     ```
   - `src/analyst/profiles/traders_team/profile.py` now reads:
     ```python
     for row in OUTCOME_ROWS:
         assert row.reason is not None  # Row guarantees it on an outcome row
     ```
   - I ran `Row("x", role="outcome", reference="none")` on the new commit, and it now raises `ValueError: Row 'x': a reason is required on an outcome row and only there`.
   - The new tests `test_outcome_row_requires_a_reason` and `test_non_outcome_row_rejects_a_reason` check both directions.
   - The `assert` is only there so Pyright knows `reason` is set, because `Row` cannot be built without it.

2. **Invisible characters are written literally in `_EMOJI` — Fixed.**
   - `src/analyst/profiles/traders_team/table.py` now reads:
     ```python
     _EMOJI = (
         "\U0001f000-\U0001faff"
         "\u2600-\u27bf"
         "\u2190-\u21ff"
         "\u2300-\u23ff"
         "\u2b00-\u2bff"
         "\u203c\u2049"
         "\u20e3\ufe0f\u200d"
     )
     ```
   - A byte check (`LC_ALL=C grep -c '[^ -~]'`) finds no non-ASCII characters in the `_EMOJI` block. The ranges are the same as the plan's.

### Context Gates
- **Architecture — OK.** The fixes add no imports. The profile still imports only `analyst.domain.*` and its own package modules, and nothing in `domain/`, `ports/` or `adapters/` imports `profiles`.
- **Rules — OK.** `RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The task is line 4.2 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to spec 0019.
  - The new check in `Row` enforces the shared pin "a `ReasonCategory` on an outcome row, else `None`" when a row is built.
  - The implementer's deviation note says the file held raw characters even though their earlier edit used escapes. It is accepted: the current file holds escapes, which is what the plan asked for.

### Critical Issues
None.

### Positive Notes
- The reason rule now fails when the module loads, the same way an unknown slot already does. A row authored with a missing or misplaced `reason` stops the import instead of being skipped without notice.
- The tests check the rule in both directions: an outcome row without a reason, and a non-outcome row with one.
- The emoji class is now readable and safe to edit.

## Deferred observations
- Affects: the later Phase 4 tasks that add rows whose wording ends in a separator (for example «Закрыл все оставшиеся лонги, КРОМЕ:» and «Открыл хэдж-шорты на ⟨TF⟩-ТФ:») — `compile_wording` turns a separator run at either end of a wording into `[…]+`, so the text must contain at least one separator there. A line that ends in «КРОМЕ» without the colon does not match `compile_wording("КРОМЕ:")`. This follows the plan's "one or more" and no current row is affected, so changing it now would contradict the plan. The task that first adds such a row should decide whether a separator at the start or end of a wording may be absent at a line boundary. § "Reading the table" says separators count "in the wording and in the text alike" and does not settle this.

REVIEW_PASS