## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/adapters/ocr/__init__.py`, `src/analyst/adapters/ocr/tags.py`, `tests/test_ocr_tags.py`). I also read the spec and buffer edits that came into the same commit.
**Risk Level:** 🟢 Low

I reran the gates on the iteration's tree:
- `pyright`: 0 errors.
- `ruff check`: clean.
- `pytest`: 550 passed, including the 4 new tests.
- The `adapters.ocr` grep over `domain/`, `ports/` and `profiles/` finds nothing.
- The code has no `type: ignore` and only one `cast`.

### Context Gates
- **Architecture: OK.** `adapters/ocr/` is the module ARCHITECTURE.md lists for chart evidence. It imports only `analyst.domain.signals` and third-party libraries, declares no Protocol, and no inner layer imports it.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** Contract line 5.8 in `.ai-factory/roadmaps/trickster77777.md` names spec 0039. Ruling `### N1 — the OCR provider` exists in `reference/telegram-signals/owner-answers.md`. The behaviour matches 0039's "Finding boxes" and "Reading a box's text" steps.
- **WARN (not a finding):** the iteration commit also carries the rescue's edits to specs 0039 and 0040 and to the architect buffers 01 and 04. These came from rescue 0005, not from the implementer. They match the plan this iteration was run against.

### Critical Issues

None at runtime. Two issues remain inside this task's file boundary:

1. **The labels and stats from `cv2` are compared, and one slice is typed as `NDArray`, without the `np.asarray` conversion the Typing pin requires.** This is in `src/analyst/adapters/ocr/tags.py`, `find_boxes` and `_judge`.
   - Spec 0039's Typing pin says:
     - "A `cv2` return value, and any slice of it, stays inferred as `MatLike` and is never annotated `NDArray`."
     - "Before any Python arithmetic or comparison on a `cv2` result, it is converted with `np.asarray(x, dtype=...)`."
   - Three places break this:
     - `labels == index` in `find_boxes`
     - `sub_labels == sub` in `find_boxes`
     - `sub_stats[sub]`, passed to `_judge(..., rect: NDArray[np.int32], ...)`
   - I checked this with `reveal_type` under the installed stubs:
     - `stats[1]` is `Any`.
     - `labels == 1` is `Any`.
   - So pyright passes only because `Any` flows into the `NDArray[np.int32]` parameter and into `mask: NDArray[np.bool_]` unchecked. Those annotations are claims nothing verifies. This is the hole rescue 0005 tightened the pin to close.
   - Fix: convert once, right after each `connectedComponentsWithStats` call. Every later comparison, index and annotation then works on a real numpy array:
     ```python
     count, raw_labels, raw_stats, _ = cv2.connectedComponentsWithStats(flat, connectivity=4)
     labels = np.asarray(raw_labels, dtype=np.int32)
     stats = np.asarray(raw_stats, dtype=np.int32)
     ...
     sub_count, raw_sub_labels, raw_sub_stats, _ = cv2.connectedComponentsWithStats(opened, connectivity=4)
     sub_labels = np.asarray(raw_sub_labels, dtype=np.int32)
     sub_stats = np.asarray(raw_sub_stats, dtype=np.int32)
     ```
     This also covers the plan's examples `(labels == i).astype(np.uint8)` and `(sub_labels == j) & (comp == 1)`, because they then run on numpy-built arrays.

2. **The `fill.shape[0] == 0` guard in `_judge` (`src/analyst/adapters/ocr/tags.py`) can never be true.**
   - Just before it, the box is rejected unless `inside.sum() / area >= _MIN_FLAT_SHARE` (0.4).
   - `area` is at least 28·11 > 0, because the minimum size check runs first.
   - So `inside.sum() > 0`, and `fill = image[inside]` always has rows.
   - The branch suggests an empty-fill case that cannot happen. Remove it, or turn it into an assertion with a comment explaining why the fill is never empty.

### Positive Notes
- The pixel priors are named module constants, and the module holds no colour list, as the guard requires.
- The background centre is computed once per image with a clean `bincount` over a 512-cell key.
- Flatness uses `np.hypot` on the Sobel outputs, as pinned. The blurred image only decides flatness; the fill colour and text share read the original image, as the plan settled.
- `read_tag_text` follows the three-tier choice exactly: a line that parses wins, else the first line any scale read, else `""`. The single `cast` is confined to `_first_line`.
- I checked RapidOCR's `build_final_output`. With detection and recognition on, it returns `RapidOCROutput()` with `txts=None` when nothing is read, so the `None` and empty-tuple handling is correct.
- The tests pin the geometry well: Pillow's inclusive end point, a centre tolerance of 1 px instead of the inset rectangle, exact `Colour` equality, and `zip(..., strict=True)` against the `(top, left)` order. Each test opens with the N1 ruling citation and no plan reference.