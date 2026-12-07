## Code Review Summary

**Files Reviewed:** 1 (`tests/test_profile_vocabulary.py`; the rest of the diff is plan, review and sidecar artifacts under `.ai-factory/`)
**Risk Level:** 🟢 Low

The previous finding is fixed, and the full review turned up nothing new. Between the previous review's commit `0ab5d3f` and this one, `20feb59`, the only change in `tests/` and `src/` is the two-line comment the finding asked for.

I checked that the working tree's `tests/` and `src/` match `20feb59`, then ran the gates:
- `uv run pytest`: 449 passed
- `uv run pyright`: 0 errors
- `uv run ruff check .`: clean

No file under `src/` changed.

### Previous findings

1. **The 8803 test cited a ruling that doesn't state the rule it pins: Fixed.** The comment in `test_two_tag_pending_cancel_message_yields_two_facts` now reads:
   ```python
   # First channel text grammar: «А вот эти ⟨N⟩ лимитки снял:» reads the listed
   # tags, one `pending cancel` per tag
   ```
   That row is in `docs/workloads/telegram-signals.md` under First channel text grammar: `| «А вот эти ⟨N⟩ лимитки снял:» | reference: listed tags; one `pending cancel` per tag as «снял отложку» | 8803 |`. The comment now cites the rule this test pins. O4 and O7 stay only on the multi-tag layouts and on the file, video and poll tests. Those tests check the rule that a message whose text no row accounts for is not processed, which is what O4 and O7 state.

### Context Gates
- **Architecture:** OK. The change is test-only. It reads the rows through the public family tuples, which together are the same rows `reading._ROWS` and `profile.py` use.
- **Rules:** OK. No comment cites a roadmap, a plan or an `.ai-factory/` path.
- **Roadmap:** OK. The work matches contract line 4.13 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0030-close-the-first-channels-vocabulary.md`. Each bullet under the spec's **After → Tests** has a matching test.
- **DEVIATION:** The implementer cited the docs table row for 8803 instead of O4 and O7. That follows the docs and is what the previous finding asked for, so it is conformance, not a finding.

### Critical Issues
None.

### Positive Notes
- The fix touches only the comment the finding named and nothing else.
- Each test's comment now cites the rule that test actually checks.

REVIEW_PASS