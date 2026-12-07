## Code Review Summary

**Files Reviewed:** 4 code/test files: `rows/pendings.py`, `reading.py`, `tests/profile_expectations.py` and `tests/test_profile_pendings.py`. The other changed files are orchestrator run records, and I skipped them.
**Risk Level:** 🟢 Low

I ran the suite in a separate detached worktree at `2406fd3`, which I have since removed. `uv run pytest` passed all 241 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` was clean.

### Context Gates
- **Roadmap:** OK. The changes match the 4.6 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0023-interpret-add-ons-and-pending-changes.md` (Rows, Tests and Contact sections). Task 4.7 will add its rows to the same `rows/pendings.py`, so creating it now is right.
- **Governing spec:** OK. The five wordings in `PENDING_ROWS` match the «Add-ons and pendings» table in `docs/workloads/telegram-signals.md` exactly and in the same order. The facts also match: `add-on` with a levels gap; `pending change` with kind `limit`, a levels gap and no stop; and the size variant. Placing the rows between `ANNOUNCEMENT_ROWS` and `REMARK_ROWS` keeps the table-order tie-break.
- **Architecture:** OK. The new rows module sits next to `announcements.py` and `remarks.py`, and no engine or domain code changed.
- **Rules:** WARN (non-blocking). `.ai-factory/RULES.md` sets no counter-default rules.

### Critical Issues
None. The row definitions and the reader wiring are correct:
- `_size` sets the size on both new classes.
- `_by_colour` gives only the add-on the kind `limit`.
- `_without_take` leaves both classes unchanged.
- The ⟨TICKER⟩ slot is ignored, so the tag still names the deal.

### Minor Issues
1. **`tests/test_profile_pendings.py`: two test comments say O17 rules on things it does not cover.**
   - Where: the comment in `test_add_on_of_another_ticker_wording_accounts_for_the_remark_lines` says "O17 — its remark lines are accounted for". The comment in `test_add_on_ticker_slot_does_not_rename_the_deal` says "O17 — the deal of an add-on is the tag's, whatever ticker the wording names".
   - Why it's wrong: O17 in `reference/telegram-signals/owner-answers.md` rules on one thing. «поменял отложку» is a cancel plus a placement as a limit order, and «снял отложку» is a cancel only. The governing spec also uses O17 for the add-on's kind `limit` under a colour qualifier. O17 says nothing about remark lines, or about a ticker slot giving way to the tag.
   - Why it matters: a later reader will take these comments as owner rulings and treat O17 as the authority for behaviour it never set.
   - The fix:
     - For 8804, cite what O17 actually pins there: "O17 — on an add-on the colour qualifier gives kind limit". O18 ("the yellow zone of 8804") is correct, because O18 extends to «по жёлтым линиям» of l_22.
     - For the hand-built test, no owner ruling covers the slot. Point at the governing spec's grammar instead (the tag reference of the «Add-ons and pendings» table), or name the ruling only if one really covers it.
2. **`tests/test_profile_pendings.py`, `test_add_on_ticker_slot_does_not_rename_the_deal`: nothing checks that an add-on without a colour qualifier has kind `None`.**
   - Why it matters: the Contact section of task spec 0023 says "An add-on's kind `limit` comes from the colour qualifier alone; without it the fact's kind is `None`." The two export cases (8779 and 8804) both carry a colour qualifier, so the hand-built message is the only add-on without one.
   - Failure case: if `_add_on` set `execution_kind="limit"` by default, the code would put out a wrong fact with no error, and all 241 tests would still pass. That is a silent failure, so it should be tested.
   - The fix is one assertion in the existing test:
     ```python
     assert fact.execution_kind is None
     ```

### Positive Notes
- `pendings.py` follows the style of `announcements.py`: private build functions, `replace` for the size variant, gap reasons from `..gaps`, and the docs-table-order comment.
- The `EXPECTED` entry for «снова поменял отложку» is written from the docs table and not copied from the code. `test_profile_cited.py` picks it up with no edit.
- The 8779 test compares source, message_id and time with the observation, and checks the full gap tuple. So a stray stop gap or a leftover timeframe would fail the test.
- The parametrised pending-change test asserts `stop is None` together with the exact levels-only gap. This pins the Contact rule that a change carries no stop, so the engine reports the stop the deal holds.