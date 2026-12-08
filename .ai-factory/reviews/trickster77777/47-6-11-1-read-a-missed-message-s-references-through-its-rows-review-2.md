## Code Review Summary

**Files Reviewed:** 2 code files: `src/analyst/profiles/traders_team/reading.py` and `tests/test_profile_outcomes.py`. The rest of the diff is run bookkeeping under `.ai-factory/`.
**Risk Level:** 🟢 Low

Both findings from the previous review are fixed, and I found no new issues. The fix commit changes only `reading.py`; the tests are the same as in the first iteration.

I ran the gates on `ff8c368` in a separate git worktree, since removed:
- `uv run pytest`: 754 passed, 11 skipped.
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: clean.

### Verdicts on the previous findings

1. **The fact pass filters for the type twice — Fixed.** The dict now admits only the two carried types, and the return no longer filters a second time. Current `references` in `reading.py`:
   ```python
   named: dict[TagReference | ReplyReference, None] = {}
   for fact in read(observation):
       if isinstance(fact.reference, TagReference | ReplyReference):
           named.setdefault(fact.reference)
   if named:
       return tuple(named)
   ```
   The rule that skips bulk references now lives only in the loop over the facts. `Reference` is still used by `FactKey` and `_Span`, so leaving its definition and the `BulkReference` import in place is correct.

2. **The "opens with a pin" condition sat at both call sites — Fixed.** The helper now owns the condition. Current `_pin_tag`:
   ```python
   def _pin_tag(raw: list[str], pin_index: int | None) -> TagReference | None:
       """The tag that ends a pinned message: its last non-blank line, when it holds only tags."""
       if pin_index is None:
           return None
       last = [index for index, line in enumerate(raw) if line.strip()][-1]
       return read_tag(raw[last]) if _is_lone_tag_line(raw[last]) else None
   ```
   Both callers now call it without a guard of their own: `ending = _pin_tag(raw, pin_index)` in `references`, and `message_tag = _pin_tag(raw, pin_index)` in `_analyse`.
   - **No more `IndexError`:** a pin index exists only when a non-blank pin line exists, so the `[-1]` is always safe.
   - **`_analyse` is unchanged:** when there is no pin, `message_tag` is `None` exactly as before.
   - **Deviation checked:** the implementer's `DEVIATION:` line says the signature now matches the plan's `_pin_tag(raw, pin_index)`. It does.

### Context Gates
- **Architecture: pass.** The change stays inside `profiles/traders_team/reading.py` and its tests. `profile.py`, the engine and `app/` are untouched.
- **Rules: pass.** `.ai-factory/RULES.md` has no rule this change breaks.
- **Roadmap: pass.** 6.11.1 is the first open task in `.ai-factory/roadmaps/trickster77777.md`. The "After" section of task spec `0056-read-a-missed-messages-references-through-its-rows.md` is met: the reading, the boundary, the named tests and the docstrings.

### Critical Issues
None.

### Positive Notes
- Each rule now has one home: the bulk-reference skip is in the fact loop, and the pin condition is inside `_pin_tag`.
- The fix stays inside `reading.py` and leaves the tested behaviour unchanged; the full suite passes as before.

REVIEW_PASS