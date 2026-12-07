## Code Review Summary

**Files Reviewed:** 1 (`tests/test_profile_vocabulary.py`; the rest of the diff is plan, plan-review and sidecar artifacts under `.ai-factory/`)
**Risk Level:** 🟢 Low

I checked that the working tree's `tests/` and `src/` match commit `0ab5d3f`, then ran the gates on it:
- `uv run pytest`: 449 passed
- `uv run pyright`: 0 errors
- `uv run ruff check .`: clean

No file under `src/` changed.

### Context Gates
- **Architecture:** OK. The change is test-only and reads the row families through their public tuples (`ANNOUNCEMENT_ROWS`, …, `REMARK_ROWS`, `OUTCOME_ROWS`), not the private `reading._ROWS`. Those tuples are exactly what `reading._ROWS` and `profile.py` put together, so the test covers the same set of rows the profile reads.
- **Rules:** OK. No comment cites a roadmap, a plan or an `.ai-factory/` path.
- **Roadmap:** OK. The work matches contract line 4.13 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0030-close-the-first-channels-vocabulary.md`. Every bullet in the spec's **After → Tests** has a matching test. The docs back the message lists:
  - First channel text grammar lists 8908 … 9143 and 8971 for «убрал отложку», 9085 and 9238 for «у финального тейка», and 8856, 8885, 8891 and 8951 for «готово».
  - The `- **Listed remarks.**` line is the single line that `listed_remarks()` reads.
  - The rulings `### O4` and `### O7` are in `owner-answers.md`.
- **DEVIATION:** Not importing `CaseMessage` follows the plan's own condition, since no annotation uses it. This is conformance, not a finding.

### Critical Issues

1. **The 8803 test cites a ruling that doesn't state the rule it pins.** This is in `tests/test_profile_vocabulary.py`, `test_two_tag_pending_cancel_message_yields_two_facts`. The comment says:
   ```python
   # O4 — Vocabulary absent from the sample; O7 — Bulk exits: each tag of the
   # message gets its own fact
   ```
   - Neither ruling says that. O4 says that what the standard dictionary can't parse is ignored and marked not processed. O7 says bulk exits resolve by the latest states, and that «откупаю все это обратно» is not processed.
   - The rule this test pins (one `pending cancel` per listed tag) comes from a row of the First channel text grammar table: «А вот эти ⟨N⟩ лимитки снял:», read as "reference: listed tags; one `pending cancel` per tag as «снял отложку»", citing 8803.
   - The task spec requires each test to cite the rule it pins. Someone who follows this citation to O7 won't find the rule, and could think O7 is the authority for listed-tag reading.
   - The plan grouped Tests 3–5 under "O4 and O7". That fits 8712, 9202 and the file, video and poll messages. It doesn't fit 8803, which yields facts rather than an outcome, and the added gloss puts a claim into O7 that O7 doesn't make.
   - **Fix:** cite the table row instead, for example:
     ```python
     # First channel text grammar: «А вот эти ⟨N⟩ лимитки снял:» reads the listed
     # tags, one `pending cancel` per tag
     ```

### Positive Notes
- The rows are compared as sorted lists, not sets, so a duplicated row fails the test.
- The signal-case length check covers a gap in the oracle: its pairing catches extra facts but not missing ones.
- The «у финального тейка» and «готово» tests first check that the message really carries the wording (case-folded, «ё» read as «е»). A wrong message id can't pass silently.
- The media tests check that each message carries its media and make no assertion that the text is absent, as the plan required.
- The `EXPECTED` check's failure message names both the missing wordings and the extra ones.