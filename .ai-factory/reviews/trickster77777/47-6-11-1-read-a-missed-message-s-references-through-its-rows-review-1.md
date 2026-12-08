## Code Review Summary

**Files Reviewed:** 2 code files: `src/analyst/profiles/traders_team/reading.py` and `tests/test_profile_outcomes.py`. The rest of the diff is run bookkeeping under `.ai-factory/`.
**Risk Level:** 🟢 Low

I checked the change against the plan, task spec 0056 and contract line 6.11.1 in `.ai-factory/roadmaps/trickster77777.md`. I also checked out the iteration commit in a separate git worktree, which I have since removed, and ran these there:
- `uv run pytest`: 754 passed, 11 skipped.
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: clean.
- A probe on the sample export:
  - 8978 names its three listed tags.
  - 9077 names `dusk_l_7` once, so de-duplication works.
  - 9202, 8918 and 8920 keep their earlier references.

The behaviour matches the spec's four-step fallback. References come from the facts, skipping bulk references; else from the message's own tag (the tag that opens a line with more than tags, plus a pin's ending tag); else from the reply; else nothing. Two small cleanups inside `reading.py` remain.

### Context Gates
- **Architecture: pass.** The change stays inside the profile package (`profiles/traders_team/reading.py`) and its tests. Nothing in `profile.py`, the engine or `app/` changes, which keeps the boundary in `ARCHITECTURE.md`.
- **Rules: pass.** `.ai-factory/RULES.md` has no project-specific rule this change breaks.
- **Roadmap: pass.** 6.11.1 is the first open task in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag names `0056-read-a-missed-messages-references-through-its-rows.md`. That spec's "After" section is met in full:
  - **Reading:** done as described.
  - **Boundary:** only `reading.py` and tests change.
  - **Tests:** all named messages are covered, including 8811 from the spec. The lone-tag test is renamed and its expectation changed.
  - **Docstrings:** the module docstring and the docstring of `references` are rewritten.

### Critical Issues
None.

### Findings

1. **The fact pass filters for the type twice** (`reading.py`, `references`, the `named` dict). `named` is typed `dict[Reference, None]`, which also admits `BulkReference`. The return then runs a second `isinstance(reference, TagReference | ReplyReference)` filter over `named`, but the loop already admits only those two types, so this filter never drops anything. Pyright narrows `fact.reference` inside the `isinstance` branch. I checked this in the worktree: with the change below, `uv run pyright` still reports 0 errors.
   ```python
   named: dict[TagReference | ReplyReference, None] = {}
   for fact in read(observation):
       if isinstance(fact.reference, TagReference | ReplyReference):
           named.setdefault(fact.reference)
   if named:
       return tuple(named)
   ```
   Then the bulk-reference rule lives in one place instead of a check plus an unreachable repeat.

2. **The "opens with a pin" condition of the pin-tag rule sits at both call sites, not in `_pin_tag`** (`reading.py`: `_pin_tag`, its call in `references`, and `message_tag` in `_analyse`).
   - The plan moved the pin's ending-tag computation into one helper so the rule has one home, and suggested `_pin_tag(raw, pin_index)`.
   - The implementation is `_pin_tag(raw)`. Each caller repeats `None if pin_index is None else _pin_tag(raw)`.
   - So one part of the rule ("for a message that opens with a pin") is still written twice. The helper also breaks if called without that guard: on blank-only text, `[...][-1]` raises `IndexError`.
   - Both callers guard today, so nothing fails now. But the helper's docstring promises "the tag that ends a pinned message" while it does not check whether the message is pinned.
   - The implementer reported "No deviations" while the signature differs from the plan's.
   - Fix: let the helper own the guard.
   ```python
   def _pin_tag(raw: list[str], pin_index: int | None) -> TagReference | None:
       """The tag that ends a pinned message: its last non-blank line, when it holds only tags."""
       if pin_index is None:
           return None
       last = [index for index, line in enumerate(raw) if line.strip()][-1]
       return read_tag(raw[last]) if _is_lone_tag_line(raw[last]) else None
   ```
   Both callers then become `_pin_tag(raw, pin_index)`.

### Positive Notes
- The order of the facts is kept by an insertion-ordered dict, so the tag order in 8734 holds and 9077's two facts on one tag collapse to one reference.
- The own-tag pass skips lone-tag lines with the same test `_analyse` uses for its carried tag. A list of tags is therefore read the same way for a fact and for a missed message, which is the spec's central requirement.
- The pin's ending tag is still added after the opening tags. Since it is always the message's last non-blank line, line order matches the earlier reading.
- The new tests are on real export messages and cover each case the spec lists, including a closing list that falls back to its reply (9171) and tags on one line separated by «|» (8811). The renamed hand-built test states the new rule directly.
- The docstrings describe behaviour in the present tense and do not mention the plan.