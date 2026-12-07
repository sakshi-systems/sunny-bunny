## Code Review Summary

**Files Reviewed:** 4 code/test files: `rows/pendings.py`, `reading.py`, `tests/profile_expectations.py` and `tests/test_profile_pendings.py`. Between `2406fd3` and `857a3dbe` only `tests/test_profile_pendings.py` changed among them; the other changes are orchestrator run records.
**Risk Level:** 🟢 Low

I checked out `857a3dbe` in a separate detached worktree, which I have since removed. `uv run pytest` passed all 241 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` was clean.

Running the gates there also changed the shared `.venv`: its editable install of `tradeoxy-analyst-signals` was left pointing at the temporary worktree. I restored it with `uv sync --frozen --reinstall-package tradeoxy-analyst-signals`, and `analyst` now imports from `/Users/Shared/sakshi-lab/testlab-sakshi/src` again. The run's HEAD stays at `164d1a7`, and its index and working tree were not touched.

### Previous findings

1. **Two test comments said O17 rules on things it does not cover: Fixed.**
   - In `test_add_on_of_another_ticker_wording_accounts_for_the_remark_lines`, the comment now reads:
     > `# O18 — the yellow zone of 8804; O17 — on an add-on the colour qualifier gives kind limit`

     This matches the «по голубым линиям» row of the governing spec, which says "on an add-on, execution kind `limit` (O17)".
   - In `test_add_on_ticker_slot_does_not_rename_the_deal`, the comment no longer cites a ruling:
     > `# The tag reference of the add-on row names the deal, whatever ticker the wording`
     > `# carries; without a colour qualifier the add-on's kind stays unset`
2. **Nothing checked that an add-on without a colour qualifier has kind `None`: Fixed.** The hand-built test now ends with:
   > `assert fact.execution_kind is None`

   If `_add_on` defaulted the kind to `limit`, this test would now fail.

### Context Gates
- **Roadmap:** OK. The changes match the 4.6 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0023-interpret-add-ons-and-pending-changes.md`, including the Contact rule that an add-on's kind comes from the colour qualifier alone. That rule is now tested.
- **Governing spec:** OK. The five wordings and their facts match the «Add-ons and pendings» table in `docs/workloads/telegram-signals.md`, and the rows keep the table-order tie-break.
- **Architecture:** OK. No module boundary changed.
- **Rules:** WARN (non-blocking). `.ai-factory/RULES.md` sets no counter-default rules.

### Critical Issues
None. No new issues in this iteration.

### Positive Notes
- The fix stays inside the test file and leaves the row logic alone, which was already correct.
- The hand-built test now covers the one way an add-on could go wrong without any error: a missing colour qualifier.
- The ruling citations now match the governing spec and the owner-answer records.

REVIEW_PASS