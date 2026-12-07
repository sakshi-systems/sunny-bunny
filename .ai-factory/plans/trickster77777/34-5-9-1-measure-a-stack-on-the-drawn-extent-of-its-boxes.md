# Plan: Measure a stack on the drawn extent of its boxes

## Context
`find_boxes` returns each box about 1 px inside the box the chart draws. Because of that, tags that touch as drawn measure 2–4 px apart. `stack_allowances` uses a gap limit of 3, so it forms no stack for them, and the tags on case images 8720 and 8779 stay unconfirmed. This task declares the finder's inset once as `BOX_INSET` in `tags.py`. `stack_allowances` then measures both the gap and the summed heights on each found box grown by that inset. The gap limit (3), the tolerance (4.0) and the tag's `y` (the found box's centre) do not change. The full requirements are in `.ai-factory/specs/trickster77777/0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md`. No docs change is needed: the governing spec already states the rule as abutment.

## Settings
- Testing: yes (the task spec names two cases)
- Logging: minimal
- Docs: no

## Tasks

### Inset and stack rule

- [ ] **Declare the finder's inset as `BOX_INSET`**
  Files: `src/analyst/adapters/ocr/tags.py`
  - Add a public module constant `BOX_INSET = 1` next to `find_boxes`, near the `Box` dataclass and `find_boxes`. Keep it apart from the private `_`-prefixed pixel priors.
  - Give it a comment: the median blur and the opening inset a found box by about this many pixels on every side of the drawn box.
  - Do not change `find_boxes` or any other constant.
  - Do not add it to `adapters/ocr/__init__.py`. The spec only asks that `axis.py` import it.

- [ ] **Measure stacks on the grown boxes** (depends on Declare the finder's inset)
  Files: `src/analyst/adapters/ocr/axis.py`
  - Change the import to `from .tags import BOX_INSET, Box, read_lines`.
  - In `stack_allowances`, measure each box with its grown extent:
    - grown top = `box.top - BOX_INSET`
    - grown height = `box.height + 2 * BOX_INSET`
  - Sort by top as now. A box joins the current stack while `grown_top(box) - (grown_top(prev) + grown_height(prev)) <= _STACK_GAP`.
  - Compute the allowance as the total of grown heights in the stack minus the box's own grown height. A box alone in its stack still gets 0.
  - Use small local helpers or inline expressions; no literal `1` may stand for the inset.
  - The returned dict stays keyed by the found `Box` objects. `reader.py` keeps looking allowances up by found box and keeps `y = box.top + box.height / 2`, so `reader.py` needs no change.
  - Keep `_STACK_GAP = 3`, `_TOLERANCE = 4.0` and `confirm` as they are.
  - Reword the docstring of `stack_allowances` to say that a stack is measured on the drawn extent: each found box grown by `BOX_INSET` on every side, for both the gap and the summed heights.
  - Optionally adjust the module docstring's phrase "the other boxes of a stack that touch it" to match.
  - Typing follows the Typing pin of spec 0039 (strict pyright, no `type: ignore`). The changes here are plain int arithmetic.

### Tests

- [ ] **Add the drawn-extent stack tests and reword the existing stack comment** (depends on Measure stacks on the grown boxes)
  Files: `tests/test_ocr_reader.py`
  - **Getting an image array.** The tests need an RGB array that the real `find_boxes` can read.
    - Preferred: split the drawing part of the existing `save` helper into a helper that returns the `PIL.Image`, or an `np.asarray(canvas, dtype=np.uint8)`. `save` then calls that helper and saves the PNG.
    - Alternative: add a small `draw_boxes(boxes: list[Drawn]) -> NDArray[np.uint8]` helper modelled on `draw` in `tests/test_ocr_tags.py`, at `AXIS_LEFT` on `CANVAS`.
  - **Imports.** Import `find_boxes` from `analyst.adapters.ocr`, `stack_allowances` from `analyst.adapters.ocr.axis`, plus `numpy` and `NDArray` as needed.
  - **New test 1: touching boxes form a stack.**
    - Draw two 21-row boxes touching, e.g. tops 100 and 121, with LIME/BLACK and MUTED_GREEN/WHITE plus price texts.
    - `find_boxes` should find two boxes.
    - Assert that `stack_allowances` gives each box an allowance of 21, the other box's drawn height.
  - **New test 2: boxes 6 px apart form no stack.**
    - Draw two boxes 6 rows apart, e.g. tops 100 and 127.
    - Assert that both boxes are found and each allowance is 0.
  - **Comments.** Each new test's comment opens with `# N1 — the OCR provider:`, as the existing tests do. Do not add phase or spec numbers.
  - **Existing test.** In `test_stacked_tag_is_allowed_its_neighbour_height`, reword the comment to state the rule on the drawn extent. For example: boxes drawn one row apart abut on their drawn extent and form a stack. Remove the words "measured pixels". Leave its assertions unchanged.
  - **Gates.** Run `uv run pytest tests/test_ocr_reader.py tests/test_ocr_tags.py`, `uv run pyright` and `uv run ruff check .`.
  - **If test 1 gets 20 or 22 instead of 21.** The spec fixes the expected allowance at 21: a found height of 19 plus `2 * BOX_INSET`. If the real finder returns a different height, the inset is not 1. Report this rather than loosening the assertion.