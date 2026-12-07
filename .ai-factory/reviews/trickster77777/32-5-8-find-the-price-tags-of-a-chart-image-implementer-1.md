I added the OCR adapter package and its tests. `uv run pyright` reports 0 errors, `ruff check .` passes, and `pytest` passes all 550 tests, including the 4 new ones. I called the three tools through `.venv/bin` rather than `uv run`. The `grep` for `adapters.ocr` in `domain/`, `ports/` and `profiles/` finds nothing, and there is no `type: ignore`.

- **Package:** `src/analyst/adapters/ocr/__init__.py` re-exports `Box`, `find_boxes`, `read_tag_text` and `new_engine`. The package has no Protocol, and the module docstring cites no plan.
- **Box finder:** `find_boxes` in `tags.py` follows the seven steps of the plan, with the pixel priors as named constants and no colour list. cv2 results stay inferred, `np.hypot` takes the Sobel gradients, and only numpy-built arrays are annotated `NDArray`.
- **Reading:** `new_engine` builds RapidOCR with log level `error`. `read_tag_text` makes the grey crop, tries scales 3, 4, 2 and 5, and picks the first line that `parse_price` accepts. Otherwise it returns the first line any scale read, and `""` if none was read. The single `cast(RapidOCROutput, …)` is the only one.
- **Tests:** `tests/test_ocr_tags.py` covers the four cases, drawn as the plan pins them. No drawn text misread at any scale. Each test opens with `# N1 — the OCR provider: …`. A found box's centre is checked to within 1 px of the drawn centre.

Two things I decided where the plan was silent:
- For the "flat pixels at least 0.4 of the rectangle" check, I count the original component's flat pixels inside the box mask, not the whole rectangle.
- The text test uses the original image's pixels, as the plan says.

No `DEVIATION` points: the files matched the plan.