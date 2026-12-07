## Code Review Summary

**Files Reviewed:** 3: `src/analyst/adapters/ocr/tags.py`, `src/analyst/adapters/ocr/axis.py` and `tests/test_ocr_reader.py`. I also checked them against task spec 0042, `reader.py` (the only caller of `stack_allowances`) and the run's plan artifacts.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** The change stays inside `adapters/ocr/`. `axis.py` already imported from `tags.py`, and it now imports `BOX_INSET` the same way. No new dependency direction is added.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work matches contract line **5.9.1** in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag points to `0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md`, and every "After" item in that spec is implemented:
  - one public `BOX_INSET = 1` with the blur-and-opening comment
  - the gap and the summed heights both measured on the grown boxes
  - gap limit 3, tolerance 4.0 and the tag's `y` unchanged
  - allowances still keyed by the found boxes
  - the reworded docstring
  - the two named tests
  - the reworded comment on the existing stack test, with its assertions unchanged
- **Governing spec: OK.** `docs/workloads/telegram-signals.md` already states the rule as abutment, so no docs change is needed, as the spec says.

### Verification
I ran the gates in a separate worktree at `46dc3189`, without moving the run's HEAD:
- **Tests:** `uv run pytest tests/test_ocr_reader.py tests/test_ocr_tags.py` passes all 16 tests.
- **Types:** `uv run pyright` reports 0 errors and 0 warnings.
- **Lint:** `uv run ruff check .` passes.
- **Formatting:** `ruff format --check` would reformat 3 files. The base commit `4023f1b5` gives the same result, the project does not use formatting as a gate, and this diff makes it no worse.

I also checked the logic by hand:
- **`stack_allowances`:** `_drawn_top(box) - (_drawn_top(prev) + _drawn_height(prev))` simplifies to the old gap minus `2 * BOX_INSET`. Touching drawn boxes therefore measure a gap of 0 instead of 2, and boxes drawn 2 rows apart measure 2 instead of 4, which now forms a stack. The total minus the box's own grown height equals the summed grown heights of the other boxes. A box alone in its stack still gets 0.
- **Existing stack test:** the boxes are drawn at tops 360 and 382, one row apart. The grown gap is 1, so they still stack. The allowance rises from 19 to 21, which still confirms the displaced box, and the lone box keeps 0.
- **Test 1:** it fails on the old rule, which gives allowances of 19 and 19, so it does pin the inset. The expected value `HEIGHT` (21) is the drawn height, as the spec requires.
- **`reader.py`:** it still reads allowances by found box and computes `y` from the found box, so it needs no change.
- **Dict order:** the tests compare `.values()` against identical pairs (`[21, 21]` and `[0, 0]`), so their result does not depend on the order of the dict.

### Critical Issues
None.

### Positive Notes
- The inset has one home. `axis.py` uses it only through `_drawn_top` and `_drawn_height`, and no literal `1` stands for it. If the finder's kernels change, the stack rule follows through the constant, as the spec's "Contact" section intends.
- The helper names (`_drawn_top`, `_drawn_height`) use the same "drawn extent" wording as the spec and the docstring.
- Splitting `save` into `draw_canvas` plus a save step reuses the file's existing drawing code instead of copying `draw` from `test_ocr_tags.py`.
- The new test comments are accurate. "Returns them about 2 pixels apart" matches what the finder returns: tops 101 and 122, height 19. They open with `# N1 — the OCR provider:` and cite no plan-layer numbers.

REVIEW_PASS