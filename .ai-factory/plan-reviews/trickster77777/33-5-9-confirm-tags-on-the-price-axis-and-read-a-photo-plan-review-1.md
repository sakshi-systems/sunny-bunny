## Code Review Summary

**Files Reviewed:** 9 — the plan; specs 0039 and 0040; `src/analyst/adapters/ocr/tags.py` and `__init__.py`; `domain/signals/evidence.py`; `domain/channel/observations.py` and `__init__.py`; `tests/test_ocr_tags.py`; `rapidocr.utils.output.RapidOCROutput`. I also skimmed `pyproject.toml`, ARCHITECTURE.md and the docs section on confirming a tag.
**Risk Level:** 🟡 Medium

I ran two probes outside the repo to test the plan's assumptions:
1. **Drawn charts through `find_boxes`.** A box drawn with `rectangle([500, 100, 569, 120])` comes back as `Box(left=501, top=101, width=68, height=19)`. The finder trims one pixel off every side. The measured centre still matches the drawn centre exactly.
2. **The planned `read_lines` plus the tick strip.** I blanked the box rows, doubled the strip's size and read it once. All four drawn tick labels came back (`0.0300 @ 59.75`, `0.0250 @ 140.125`, `0.0200 @ 219.875`, `0.0150 @ 299.875`), each within 0.25 px of where it was drawn. Strict `pyright` passes on the cast-plus-`np.asarray(output.boxes, dtype=np.float64)` shape with 0 errors.

### Context Gates

- **Architecture — OK.** The plan follows ARCHITECTURE.md's row for the chart evidence port. The adapter imports only `analyst.domain` and third-party packages, declares no Protocol (it is declared with the flow that consumes it), and takes the root from composition.
- **Rules — OK.** RULES.md sets no project-specific rules.
- **Roadmap — OK.** The plan matches task 5.9 in `.ai-factory/roadmaps/trickster77777.md`, the next open task after 5.8. That task's `Spec:` note (0040) and the shared pins of 0039 both match what the plan restates.
- **Governing spec — OK.** The fit, the 4 px tolerance and the stack allowance agree with the spec's **Columns**, **The price axis**, **The fit** and **Confirmation** sections. They also agree with "Confirming a tag" in `docs/workloads/telegram-signals.md`.

### Critical Issues

1. **Test case 6 as planned cannot pass: the 3 px gap is drawn, but the rule applies to measured boxes.**
   - The spec's **Confirmation** rule measures the gap on found boxes: `top - (prev.top + prev.height) <= 3`.
   - `find_boxes` trims one pixel off each edge of a drawn box (probe 1: drawn 100–120 → found `top=101, height=19`). So a drawn gap of *g* px is measured as *g* + 2 px.
   - The plan's "Two boxes with a 3 px gap" therefore measures 5 px. The two boxes never form a stack, the box shifted by 21 px gets no allowance and comes out unconfirmed, and the test fails. An implementer would be left to fiddle with constants without knowing why.
   - **Fix:** in the Tests task, pin the drawn layout to the measured rule. Draw the second box at `top_b = top_a + 21 + 1`, a 1 px drawn gap that measures 3 px, exactly the limit. State that the allowance is the neighbour's *measured* height, 19. A 21 px displacement then satisfies 21 ≤ 4 + 19 = 23 and is confirmed. The same 21 px on a lone box gives 21 > 4 and is unconfirmed, which still matches the spec.
   - Also add a sentence on this to the drawing helper. Blanking covers the measured box rows ±2, which is the drawn box rows ±1, so the helper's "more than 2 px" rule for tick labels is safe but stricter than needed. The helper should not assume that drawn geometry equals measured geometry anywhere else either.

2. **Test case 10's "random bytes" must be deterministic.**
   - If the bytes come from an unseeded source, a rare run will start with a format's magic number (e.g. `BM` for BMP, about 1 in 65,536). The test then flips between `None` and a different exception.
   - **Fix:** pin the content in the plan, e.g. `bytes(range(256)) * 4` or `random.Random(0).randbytes(1024)`.
   - Fixed bytes also guarantee the test exercises `UnidentifiedImageError`, which is the `OSError` path the reader's `except` is written for.

3. **Close the Pillow file handle in the reader.**
   - The File handling step says to run `Image.open(path)` and `.convert("RGB")` inside the `try`, but it never closes the image.
   - Use `with Image.open(path) as image: rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)` inside the `try`. This keeps the `except OSError` boundary the same and releases the file on both paths.
   - Pillow usually closes single-frame files after `load()`, but that is not guaranteed for every format. The context manager is the documented way to avoid `ResourceWarning`s.

4. **"Byte-identical" `_first_line` is slightly overstated.**
   - Today `_first_line` returns `txts[0]` whenever `txts` is non-empty. The planned `read_lines` returns `()` when `boxes` is `None`.
   - These differ only when detection is turned off, and `new_engine()` keeps the default detection on. So nothing changes in practice.
   - The plan should still say "unchanged under the default engine", or `read_lines` should return `()` only on an empty `txts` and treat missing `boxes` as its own explicit case. That way the claim the gate step checks is actually true.

### Positive Notes

- **One cast, shared.** Moving the cast into a single `read_lines` in `tags.py` is the right reading of the Typing pin. The second OCR reader, the tick strip, then needs no second `cast`, and strict pyright passes (probe 2).
- **Exception boundary.** The plan correctly notes that `FileNotFoundError` and `UnidentifiedImageError` are both `OSError`s. That is why `is_file()` has to run before the `try`, and the plan handles it.
- **Order of work.** Tag texts are read only after the axes are decided, which matches the spec's **Reader** section and skips OCR on stray boxes.
- **Edge cases the spec leaves open.** The plan guards the degenerate refit and states the strip's clipping bounds and blanked row range (`top - 2` through `top + height + 2`, exclusive end).
- **Fit-case data.** The log case (10/20/40/80 evenly spaced) works: no linear pair gets 3 inliers, and the log fit is exact.