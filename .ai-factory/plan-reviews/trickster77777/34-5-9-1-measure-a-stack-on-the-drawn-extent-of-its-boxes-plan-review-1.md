I've finished checking the plan against the code, the task spec and a live run of the box finder. Review follows.

## Code Review Summary

**Files Reviewed:** 6 (`src/analyst/adapters/ocr/tags.py`, `axis.py`, `reader.py`, `__init__.py`; `tests/test_ocr_reader.py`, `tests/test_ocr_tags.py`), plus spec 0042, the Typing and Drawn-images pins of 0039, and the governing doc § "Confirming a tag"
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays inside `adapters/ocr/`. Making `BOX_INSET` public in `tags.py` and importing it into `axis.py` follows the existing `from .tags import Box, read_lines` edge, and adds no new dependency direction.
- **Rules:** OK. `.ai-factory/RULES.md` has no project-specific rules.
- **Roadmap:** OK. The plan matches contract line **5.9.1** in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md`. The plan covers every "After" item in the spec: the inset constant and its comment, the grown-extent gap and summed heights, the unchanged gap limit, tolerance and `y`, the docstring, the two tests, and the reworded existing comment.
- **Governing spec:** OK. `docs/workloads/telegram-signals.md` § "Confirming a tag" states the rule as abutment. The plan is right that no docs change is needed.

### Critical Issues
None.

I checked the plan's assumptions against the code and against the real finder, drawing images under the 0039 Drawn-images pin on a 640×480 canvas:
- **Touching boxes** (tops 100 and 121): `find_boxes` returns tops 101 and 122, height 19 each. Today's allowances are 19 and 19. With the grown extent they become 21 and 21. So `BOX_INSET = 1` holds, and test 1's assertion of 21 is achievable as written.
- **Boxes 6 rows apart** (tops 100 and 127): `find_boxes` returns tops 101 and 128. The grown gap is 6, which is over the limit of 3, so both allowances are 0, as test 2 expects.
- **Existing stack test** (tops 360 and 382): the grown gap is 1, so the boxes still stack. The allowance rises from 19 to 21, so the tolerance becomes 25 against a displacement of 21. The lone purple box keeps an allowance of 0. The existing assertions still hold.
- **`reader.py`:** it looks allowances up with `allowances[box]` on the found boxes and computes `y` from the found box, so it needs no change. `stack_allowances` has no other callers.
- **Typing and test imports:** the arithmetic is plain `int`, so it passes strict pyright. Importing `stack_allowances` from `analyst.adapters.ocr.axis` uses a public name in a public module, so pyright's private-usage check doesn't apply. Leaving `BOX_INSET` out of `__init__.py` matches the spec.

### Positive Notes
- The plan keeps allowances keyed by the found `Box` objects and leaves the tag's `y` unchanged, which is the narrowest change that fixes the bug.
- It forbids a literal `1` for the inset in `stack_allowances`, so the inset has one home, as the spec's "Contact" section asks.
- The fallback is correct: if test 1 gets 20 or 22, the implementer reports it rather than loosening the assertion. That keeps the test tied to the inset instead of fitting it to whatever the finder returns.
- Splitting `save` into a draw step and a save step reuses the file's existing drawing code instead of copying it from `test_ocr_tags.py`.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md` — Neither of the spec's two test cases checks whether a stack forms in the case the task fixes. Boxes drawn touching already measure a gap of 2 under today's rule, so they already stack; test 1 only catches the change through the allowance value (19 today, 21 after). Boxes drawn 6 rows apart form no stack under either rule, so test 2 passes before and after the change. The case that fails today is boxes drawn 2 rows apart (tops 100 and 123): the finder measures a gap of 4, so they form no stack and get 0. Under the grown extent the gap is 2 and each box gets 21. If the spec added that case, a test would pin how stacks form, not only the size of the allowance. The plan's Context also misstates this: it says tags that touch as drawn form no stack, but only boxes drawn about 2 rows apart fail to stack today. None of the plan's steps depend on that sentence.

PLAN_REVIEW_PASS