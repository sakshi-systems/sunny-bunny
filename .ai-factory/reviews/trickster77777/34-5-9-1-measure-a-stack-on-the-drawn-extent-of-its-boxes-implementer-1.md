`stack_allowances` now measures each stack on the drawn extent of its boxes. The two new tests pass, and the first one gets the allowance of 21 the spec fixes, so the inset of 1 holds. `uv run pytest tests/test_ocr_reader.py tests/test_ocr_tags.py` passes all 16 tests, `uv run pyright` reports 0 errors, and `uv run ruff check .` is clean.

- **`tags.py`:** `BOX_INSET = 1` is declared as a public constant, with a comment saying the median blur and the opening inset a found box by about that many pixels on every side. It sits after the private pixel priors, just above `Box`, and `find_boxes` and the other constants are untouched. I did not export it from `adapters/ocr/__init__.py`.
- **`axis.py`:** the import is now `from .tags import BOX_INSET, Box, read_lines`.
  - `stack_allowances` takes the gap and the summed heights from each found box grown by the inset, through two small helpers, `_drawn_top` and `_drawn_height`. No literal `1` stands for the inset.
  - It still returns a dict keyed by the found `Box` objects, and a box alone in its stack still gets 0.
  - `_STACK_GAP`, `_TOLERANCE`, `confirm` and `reader.py` are unchanged.
  - The docstring of `stack_allowances` now says a stack is measured on the drawn extent, and the module docstring now reads "the other boxes of a stack that abut it".
- **`tests/test_ocr_reader.py`:**
  - I split the drawing part of `save` into `draw_canvas`, which returns the PIL image; `save` calls it and writes the PNG.
  - `test_touching_boxes_form_a_stack_on_their_drawn_extent` draws boxes at tops 100 and 121, finds two boxes and expects an allowance of 21 for each.
  - `test_boxes_six_pixels_apart_form_no_stack` draws boxes at tops 100 and 127 and expects 0 for each.
  - The comment of `test_stacked_tag_is_allowed_its_neighbour_height` now states the rule on the drawn extent, without "measured pixels"; its assertions are unchanged.

No file disagreed with the plan, so there are no `DEVIATION:` lines.