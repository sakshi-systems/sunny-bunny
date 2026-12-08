## Code Review Summary

**Files Reviewed:** 16. These were the plan, task spec 0046, the Phase 6 note, `docs/workloads/telegram-signals.md` § Interpreted facts, `reading.py`, `profile.py`, `facts.py`, `domain/channel/__init__.py` and `ports/profile.py`. On the test side: `tests/profile_oracle.py`, `test_profile_oracle.py`, `test_profile_outcomes.py`, `test_profile_entries.py`, `test_profile_vocabulary.py` and `test_chart_cases.py`, plus a grep across the other callers of `interpret`.
**Risk Level:** 🟢 Low

I built the plan's source changes in a scratch detached worktree without touching the run's HEAD, and removed it afterwards. The changes were `MissedMessage`, the wider port, `references()` as the plan describes it, and `_not_processed`. I ran pytest and pyright before changing any test.

### Context Gates
- **Architecture — OK.** `MissedMessage` goes in `domain/channel/facts.py`. It reuses that file's single `analyst.domain.signals` import, and `domain/signals` does not import `domain/channel`, so there is no cycle. The profile still imports only the domain, and the port imports a domain value.
- **Rules — OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The plan matches the open line 6.4 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag leads to `0046-…`. The Phase 6 note's `MissedMessage` paragraph and the governing doc's rule ("read as the profile reads a fact's", "for a message that carries no tag, the message it replies to") both agree with the plan's reading.

### Critical Issues
None.

The earlier plan review asked for one fix: read only the opening tags and the tags on lone-tag lines, never a tag inside a line. The plan now does this, and the rule matches `_analyse` exactly:
- an opening tag is carried to the lines below;
- the tags of a lone-tag line are `listed`;
- the pin's `message_tag` comes from its last lone-tag line, which the lone-tag rule already covers;
- `strip_tags` removes every other tag before a row ever sees it.

### Positive Notes
- **The plan's sample claims are correct.** I ran its algorithm against the reference sample:
  - 9202 → `(ltc_l_8,)`
  - 8920 and 8921 → `(ReplyReference(8915),)`
  - 8940 → no references, so a bare `Outcome`
  - 8918 → `aero_l_1`; 9077 → `dusk_l_7`. Both carry a tag and also reply to a message, so the tag wins as the spec requires.
  - 9165 → `ReplyReference(9164)`
  - 9015 and 9118 → none
  - 8806 stays commentary.
- **The list of affected tests is complete.** With the source change alone, 26 pytest tests failed, all of them in the helpers and files the plan names:
  - `outcome_of` in `test_profile_vocabulary.py`, including the case-oracle loop on 8918, 9077 and 9165;
  - 8723, 8712, 9202 and the two `pinned(...)` vetoes in `test_profile_entries.py`;
  - 9165 in `test_profile_outcomes.py`.

  Pyright reported 99 errors. All of them are in files the plan lists: `test_chart_cases.py`, `test_profile_chart_*`, `test_profile_entries.py`, `test_profile_pendings.py` and `test_profile_oracle.py`. No source file had an error.
- **The oracle change fits the existing code.** `mismatches` already branches on `isinstance(interpreted, Outcome)`, so unwrapping to `.outcome` first is the smallest correct change. `fill_mismatches`'s "a reading is an outcome, not facts" check needs only a `not isinstance(..., tuple)` test.
- **The wrapping covers exactly the right cases.** Only the three `"outside the vocabulary"` returns go through `_not_processed`. Voice, commentary and companion-label outcomes stay bare. A text-less, non-voice message that replies to another still yields its `ReplyReference`, which follows the spec ("a message that carries no tag, the message it replies to").
- **The test plan pins what could otherwise drift.** It tests a tag inside a line (hand-built, with and without `reply_to`, and 8920/9202), a repeated tag being dropped, and tags appearing in order. Without these, the reading could silently widen back to every tag in the text.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0046-yield-the-references-of-a-message-the-profile-does-not-process.md`. The Contact section gives "112 of them name a deal reference and 52 name none", measured at ca3741e. The earlier plan review re-measured on the saved export with the helper-based reading and got 129 messages with a reference and 35 without. I did not re-measure on the full export; I checked only against the reference sample. The planner should re-measure or explain this figure in the task spec so it does not mislead later readers, such as the hole-limit measurement in § A hole in a deal's chain.

PLAN_REVIEW_PASS