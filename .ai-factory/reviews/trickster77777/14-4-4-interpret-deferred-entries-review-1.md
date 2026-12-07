## Code Review Summary

**Files Reviewed:** 14 (12 source/test files plus the 0021 and 0022 spec edits)
**Risk Level:** 🟢 Low

I reviewed the change in a separate worktree at `d8a8ff01` and did not move the run's HEAD. All three gates pass there: `uv run pyright` reports 0 errors, `uv run ruff check .` is clean, and `uv run pytest` passes 221 tests.

I also ran these checks:
- **Remarks against the docs:** I compared the 50 entries in `rows/remarks.py` with every «…» wording in the docs' "Listed remarks" paragraph by script. The order and bytes match exactly.
- **Whole sample through `interpret`:** every message that now gives facts is a pinned «Отложка» / «Новая отложка» / «Здесь поставил…» / «Поставил новую отложку по дневке» announcement, and each has the right tag, ticker, timeframe, size and gap reasons. That includes the commodity pins 8892, 9095 and 8929, and 8742 and 8769. The only message where `read` finds a fact but `accounted` vetoes it is 8795, because «пока» is left over. That matches the implementer's note.
- **Hand-built edge probes:**
  - a qualifier line after a remark line;
  - a line that opens with its own tag beside the message-ending tag (two facts, keyed correctly);
  - two «Отложка» lines for one tag, merged into one fact with the size applied;
  - the alias combined with an explicit size;
  - a pin line with whitespace around it;
  - a lone tag line holding two tags;
  - «(см. скрин)» on the action line;
  - an uppercase tag `#VET_L_5`, read as `vet_l_5`.

  All behave as the spec describes.

### Context Gates
- **Architecture (`.ai-factory/ARCHITECTURE.md` § Dependency Rules):** OK. The profile modules import only `analyst.domain.channel`, `analyst.domain.signals` and the stdlib. Moving `ENTRY_CLASSES` into `domain/signals/results.py` keeps the domain free of any profile import, and the engine now imports it from `analyst.domain.signals`.
- **Rules (`.ai-factory/RULES.md`):** not present. WARN (optional file missing).
- **Roadmap:** OK. The 4.4 line in `.ai-factory/roadmaps/trickster77777.md` names spec 0021, and the work matches it: lowercase tag, the `ENTRY_CLASSES` move, `reading.py`, `rows/announcements.py`, `rows/remarks.py` and both test files. The spec changes in the commit (merge of same-class rows, entry classes, overlap ties, the domain move, the lone tag line definition) are what the plan was written against. The matching edit to 0022 is wording only.
- **Spec 0021 § Shared pins:** the code conforms to Lines, Tag, Pin, Facts, Merge, Entry classes, Overlap ties, Gaps, Remarks and Outcome rows. The gap texts in `gaps.py` match the pin exactly.

### Critical Issues
None.

### Minor Issues

1. **The "nearest action row before it" is taken from the wrong key** (`src/analyst/profiles/traders_team/reading.py`, `read`, the line `last_key = keys[-1]`).
   - `keys` lists the line's fact keys in order of first appearance, with duplicates removed. So `keys[-1]` is the key that *first* appeared last, not the key of the line's last action span.
   - The spec says "a qualifier line acts on the nearest action row before it in the message". Take an action line whose spans are A(k1), B(k2), A(k1), followed by a qualifier line. The nearest row is the second A, so the qualifier should reach k1, but the code applies it to k2.
   - Nothing in the sample triggers this today, because every current action row builds `deferred entry` and a line has one reference, so a line holds one key at most. But this matcher is shared with 4.5–4.7, which add other classes («С текущих», «Хэдж-шорт», add-ons, pending rows). The bug is in this diff and the fix is one line, so I am listing it as a finding.
   - Fix: take the key of the line's last action span, for example by recording `key` on every action span in the loop and setting `last_key` to the last one recorded.

2. **`_reference_of` has an over-wide return type and a dead branch** (`src/analyst/profiles/traders_team/reading.py`, `_reference_of` / `_candidates`).
   - The return type is `Reference | None | bool`, but the function never returns `False`. That makes `if resolved is None or resolved is False` in `_candidates` dead code, and it is there only to narrow the type.
   - Typing the sentinel as `Literal[True]`, so the return type is `Reference | None | Literal[True]`, removes the `is False` check and makes the docstring's three outcomes (a value, absent, no value needed) visible in the type.
   - This is a maintainability issue only; behaviour does not change.

### Positive Notes
- The `__post_init__` order is exactly as planned. The reason check runs first, so `test_non_outcome_row_rejects_a_reason` still gets its "reason" message. Then build/effect consistency is checked per role, and each check raises `ValueError` naming the wording.
- `_accept` follows the Overlap ties pin exactly: longer span first, then earlier start, then table order with remarks last. Swallowing the qualifier «на ⟨N⟩ СП» inside the longer remark «Тоже еще из старых лонгов, на ⟨N⟩ СП» is the intended effect of "the longer applies".
- Clause splitting in `_clauses` protects accepted spans, the dots of «см.» and «т.к.», and a `.` or `,` between digits. That avoids the failure the spec warns about, where a `.` inside a price remark would split it into words no row accounts for.
- The colour reason and «без тейка» stay independent of order. Colour always replaces the reason, and «без тейка» never replaces a colour reason. 8742 proves this on real data.
- The pin check (a literal `📌` prefix, then a `fullmatch` of the rest) correctly rejects `⚠️`, `•` and a doubled `📌📌`, and each case has a test.
- `test_profile_cited.py` builds its checks from the docs table through the oracle, so a missing or renamed wording fails loudly, and it covers 8723 through `no_fact_at`.
- No comment cites the plan layer. Tests cite only owner rulings (O3, O4, O5, O12, O18, O22).