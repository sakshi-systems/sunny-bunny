## Code Review Summary

**Files Reviewed:** 3 code files: `tests/profile_oracle.py`, `tests/profile_expectations.py` and `tests/test_profile_oracle.py`. The rest of the diff is orchestrator plan and review files.
**Risk Level:** 🟢 Low

I ran the gates in a separate worktree at `392bea6`. The run's HEAD was not moved and stays at `9919579`.
- `uv run pytest tests/test_profile_oracle.py`: 15 passed.
- `uv run pyright tests`: 0 errors.
- `uv run ruff check .`: clean.

### Context Gates
- **Architecture: OK.** All changes are test-side helpers and tests under `tests/`, and nothing under `src/` changed. The registry imports only the literal types of `analyst.domain.signals` and the standard library, as the plan requires.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work matches contract line 4.3 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0020-project-the-case-set-and-the-tables-citations-into-checks.md`. That spec's *After* section is covered:
  - the case reader;
  - pairing by action class, where a fact with no partner fails;
  - the gap-aware comparison of reference, execution kind, size, levels (cancelled roles dropped) and stop;
  - the outcome comparison;
  - the table reader;
  - the empty `EXPECTED` registry;
  - all seven listed test cases.

  The O18 and O24 rulings are cited in the tests.

### Verified against ground truth
- **Case files.** `read_cases()` returns 60 messages (52 `signal`, 5 `no signal`, 3 `not processed`).
  - Prices are parsed as `Decimal` from the file text, so `Decimal('706.70')` is kept and compares equal to `Decimal('706.7')`.
  - The 8702, 8703, 8742, 9014 and 8779 results match the plan's grounding.
- **Docs table.** `read_table()` returns 86 rows: Announcements 12, Add-ons and pendings 11, Takes 21, Stops 9, Exits 30, Outcomes without a fact 3.
  - No wording captured a stray `«`, `»` or `|`.
  - Every quoted table line has exactly three cells.
  - The bold lines that are not sections (`**Reading the table.**`, `**Repeating wordings with no row.**`, `**Aliases.**`) are skipped, and no table follows the last two.
  - The unquoted voice row is skipped.
- **Outcome tests.** The reasons of 8787 (`voice message`) and 9280 (`companion label`) differ from the `commentary` used as the wrong reason. Both cases are `no signal`, so the `not processed` variant really is a disagreement of kind.
- **Pending change and pending cancel.** Dropping `cancelled entry` and `cancelled take` from the case result never strands a fact level in the current table:
  - «поменял отложку» carries a levels gap;
  - «снял отложку» and the bulk cancel state no levels.

### Critical Issues
None.

### Findings
1. **`tests/test_profile_oracle.py`, helper `partial_take`: the `# type: ignore[arg-type]` is unnecessary and hides type errors on its line.**
   - `return replace(base, **kwargs)  # type: ignore[arg-type]` is mypy syntax, but the project's checker is Pyright, which treats the comment as a blanket suppression of every error on that line.
   - I removed the comment in my worktree and re-ran `uv run pyright tests/test_profile_oracle.py`: 0 errors. typeshed declares `dataclasses.replace(obj, /, **changes: Any)`, so `**kwargs: object` already type-checks.
   - The suppression does nothing today, and in strict mode it would silently hide any future error on that line.
   - Fix: delete the comment.

     ```python
     return replace(base, **kwargs)
     ```

### Positive Notes
- The JSON narrowing is clean. Each closed set has a small typed function, every path is traced in the error messages, and `ValueError`s name the file and the message id as the plan asks.
- The pairing logic stays short and readable. Each rule has a one-line comment naming it, and no comment refers to plan-layer artifacts.
- The implementer added tests beyond the plan where they pin real edges: splitting case ids from export ids (including the `;` form), the reply and tag reference comparison, a fact carrying another message's id, and tolerating a case result with no fact partner.
- `profile_expectations.py`'s docstring states why its literals must not come from the profile's rows, which is the independence the spec's *Contact* section asks for.