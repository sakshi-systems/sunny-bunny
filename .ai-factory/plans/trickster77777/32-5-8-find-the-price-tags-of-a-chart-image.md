# Plan: 5.8 — Find the price tags of a chart image

## Context
This task adds the first image-extraction code. A new `analyst.adapters.ocr` package gets a `tags.py` module that finds flat, filled price-tag boxes in an RGB chart image by shape alone. It gives each box the median colour of its fill pixels and reads each box's first OCR line with one RapidOCR engine that is built once. The axis confirmation and the photo reader come next, in 5.9.

Behaviour, numbers and test cases come from `.ai-factory/specs/trickster77777/0039-find-the-price-tags-of-a-chart-image.md`, and this plan follows that spec. The governing rules are in `docs/workloads/telegram-signals.md`, under "Product boundary" and "First channel chart grammar" (Chart evidence, Detection limit, Colour classes).

The spec leaves three things open, and the plan settles them:
- The fill colour and the text test read the original image. The blurred image only decides which pixels are flat.
- The test canvas has a fixed size, and the drawn coordinates follow Pillow's inclusive end point.
- Typing follows the spec's Typing pin: a cv2 result keeps its inferred `MatLike` and is never annotated `NDArray`; it goes through `np.asarray` or a numpy function such as `np.hypot` before any arithmetic or comparison; only numpy-built arrays are annotated `NDArray`; one `cast` narrows the RapidOCR result.

## Settings
- Testing: yes (the task names `tests/test_ocr_tags.py`)
- Logging: minimal
- Docs: no

## Tasks

### Adapter package and box finder

- [ ] **Create the OCR adapter package and the `Box` type**
  Files: `src/analyst/adapters/ocr/__init__.py`, `src/analyst/adapters/ocr/tags.py`
  - `__init__.py` re-exports `Box`, `find_boxes`, `read_tag_text` and `new_engine` in the `from .tags import X as X` style of `adapters/telegram/__init__.py`.
  - The package holds only functions and concrete classes, and no Protocol.
  - It imports only `analyst.domain.signals` (`Colour`, `parse_price`), `numpy`, `cv2` and `rapidocr`. Nothing in `domain/`, `ports/` or `profiles/` imports it.
  - `Box(left: int, top: int, width: int, height: int, colour: Colour)` is a `@dataclass(frozen=True, slots=True)`, in the style of `domain/signals/evidence.py`.
  - The module docstring describes behaviour only. It cites no phase or task number, no roadmap and no `.ai-factory` path.
  - The image type is `NDArray[np.uint8]`, from `numpy.typing`: an RGB array of height × width × 3.

- [ ] **Implement `find_boxes`** (depends on the package and `Box`)
  Files: `src/analyst/adapters/ocr/tags.py`
  `find_boxes(image: NDArray[np.uint8]) -> tuple[Box, ...]` follows the spec's "Finding boxes" steps exactly. The pixel priors are named module-level constants, and the module holds no colour list.
  1. **Blur.** Blur the image with `cv2.medianBlur(image, 5)`. The blurred image is used only to decide which pixels are flat.
  2. **Flatness.** For each channel of the blurred image, take `cv2.Sobel` with ksize 3 and `cv2.CV_32F` in x and in y, and compute the magnitude with `np.hypot(gx, gy)`, never with Python operators on the `cv2` results. Where other arithmetic or a comparison is needed on a `cv2` result, first convert it with `np.asarray(x, dtype=...)`. A pixel is flat when the largest of the three channel magnitudes is under 200.
  3. **First candidates.** Take the 4-connected components of the flat mask with `cv2.connectedComponentsWithStats` (connectivity 4). Keep a component when its width is at least 20, its height at least 7, its width at most 0.2·W and its height at most 0.4·H.
  4. **Boxes to judge.** For each kept component:
     - fill its holes by drawing its external contours filled, with `cv2.findContours` (`RETR_EXTERNAL`) and `cv2.drawContours` (thickness `-1`);
     - open the result with a 3×3 rectangle, using `cv2.morphologyEx` (`MORPH_OPEN`);
     - take the 4-connected components of that, each with its bounding rectangle.
  5. **Fill colour.** Take the median, channel by channel, of the original `image` pixels that are flat in the component and lie inside the box mask. Round each channel to an `int` and build a `Colour`. This colour is used by the background test, by the text test, and as `Box.colour`.
  6. **Keep a box** only when all of these hold:
     - its width is at least 28 and its height at least 11;
     - its width over its height is between 1.0 and 9, inclusive;
     - its width is at most 0.2·W;
     - its filled area is at least 0.85 of its rectangle's area;
     - the original component's flat pixels inside it are at least 0.4 of its rectangle's area;
     - **it is not the background.** Compute the background colour once per image, from the original image: integer-divide each channel by 32, find the most common cell, and take its centre, `cell*32+16`. Reject the box when the largest channel difference between its fill colour and that centre is under 40.
     - **it carries text.** Over the box's rectangle in the original `image`, the share of pixels whose RGB Euclidean distance from the fill colour is above 120 is between 0.03 and 0.6, inclusive.
  7. **Result.** Return the boxes sorted by `(top, left)`, or `()` when none is found.
  - **Strict pyright** (no second `cast`, no `type: ignore`):
    - **cv2 results stay `MatLike`.** Never annotate a cv2 return value as `NDArray[...]`: this applies to the results of `medianBlur`, `Sobel`, `connectedComponentsWithStats`, `morphologyEx` and the other cv2 calls. Under the installed stubs, `MatLike` is not assignable to `NDArray[np.uint8]`, so such an annotation is itself an error. Let these values be inferred. Where a name or a helper's return type must be annotated, use `cv2.typing.MatLike`.
    - **numpy-built arrays get `NDArray` annotations.** Annotate `NDArray[...]` only on arrays that numpy operations build, for example:
      - `comp: NDArray[np.uint8] = (labels == i).astype(np.uint8)`
      - `inside: NDArray[np.bool_] = (sub_labels == j) & (comp == 1)`
      - `fill: NDArray[np.uint8] = image[inside & flat]`
    - **Scalars.** Convert `stats` values with `int(...)` and `np.median` results with `float(...)`, then round.

### OCR reading

- [ ] **Implement `new_engine` and `read_tag_text`** (depends on `Box`)
  Files: `src/analyst/adapters/ocr/tags.py`
  - `new_engine() -> RapidOCR` returns `RapidOCR(params={"Global.log_level": "error"})`, with the library's default detection and recognition. It is imported with `from rapidocr import RapidOCR`.
  - `read_tag_text(engine: RapidOCR, image: NDArray[np.uint8], box: Box) -> str` works as follows.
    1. **Grey crop.** `_grey_crop` is built with numpy and returns `NDArray[np.uint8]`:
       - crop the box's rectangle from the original image;
       - take each pixel's RGB Euclidean distance from `box.colour`;
       - divide it by the greatest distance in the crop, using at least 1;
       - multiply by 1.6 and clip to 1;
       - the grey value is `255 - 255*that`, as `uint8`, which gives dark text on white for either tag polarity.
    2. **Scales.** Try the scales 3, 4, 2 and 5, in that order. For each scale:
       - resize with `cv2.INTER_CUBIC`;
       - pad 12 white pixels on every side, with `cv2.copyMakeBorder` (constant 255);
       - convert grey to RGB with `cv2.cvtColor`;
       - call the engine.

       Leave these cv2 results inferred as `MatLike`; none of them is annotated `NDArray`.
    3. **Narrowing.** `_first_line` narrows the engine's output once, with `cast(RapidOCROutput, engine(rgb))`, importing `RapidOCROutput` from `rapidocr.utils.output`. Use no `# type: ignore` and do not relax the pyright settings.
       - `txts` is `Optional[Tuple[str]]`. `None` or an empty tuple means no line was read; otherwise the first line is `txts[0]`.
    4. **Choice.** The text is chosen in this order:
       - the first line of the first scale that `parse_price` accepts;
       - otherwise, the first line of the first scale that read any line;
       - otherwise, `""`.
  - A box whose text does not parse is still returned with its text. Confirming it belongs to the reader that follows.

### Tests

- [ ] **Add `tests/test_ocr_tags.py` on images drawn with Pillow** (depends on `find_boxes` and `read_tag_text`)
  Files: `tests/test_ocr_tags.py`
  - **Canvas.** The helper draws `PIL.Image.new("RGB", (640, 400), (19, 23, 34))`, so W=640 and H=400. This keeps a 70×21 box inside 0.2·W and 0.4·H.
  - **Box coordinates.** Each box is 70×21 px and is filled with `ImageDraw.rectangle([x, top, x + 69, top + 20], fill=...)`, because Pillow's end point is inclusive. Every box uses x = 500.
  - **Separate boxes** sit at tops 40, 120, 200 and 280.
  - **Text** uses `ImageFont.load_default(size=16)` and is centred in the box.
  - **Conversion.** The image is converted with `np.asarray(image, dtype=np.uint8)`.
  - **Engine fixture.** One module-scoped fixture returns `new_engine()` and is annotated `-> RapidOCR`.
  - **Position.** Exact rectangles are not asserted, because a found box comes back inset by 1 px on each side. Instead, assert that each found box's centre, `left + width/2` and `top + height/2`, is within 1 px of the drawn centre `x + 35`, `top + 10.5`.
  - **Ruling citation.** Each test opens with a comment that cites the ruling it pins, as `tests/test_profile_chart_takes.py` does: `# N1 — the OCR provider: <the behaviour pinned>`. N1 is the ruling in `reference/telegram-signals/owner-answers.md`. The comments cite no plan or roadmap reference.
  - **Cases:**
    1. **Four separate boxes:**
       - purple (242, 2, 251) with white «0.5644»;
       - lime (13, 252, 4) with black «117.70»;
       - red (251, 18, 3) with white «82.60»;
       - muted green (105, 168, 79) with white «0.02200».

       `find_boxes` returns exactly four boxes in `(top, left)` order. Each has its drawn `Colour` exactly and its centre within 1 px, and `read_tag_text` returns each drawn text.
    2. **Two touching boxes.** A lime box with black «0.02345» at top 100, `[500, 100, 569, 120]`, sits directly on a muted-green box with white «0.02200» at top 121, `[500, 121, 569, 141]`, with no gap. Both are found, each with its colour, its centre within 1 px and its text.
    3. **No box.** An image that is only background: `find_boxes` returns `()`.
    4. **Box in the background colour.** A box filled with (19, 23, 34) and carrying text is not found. Its comment states what it pins: such a box merges with the background region and is not found. It does not claim to test the background-centre check.

### Gates

- [ ] **Run the project gates** (depends on all of the above)
  Files: none (verification only)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`, and fix any findings in `tags.py` or in the test.
  - Pyright must pass with the single `cast` and no `type: ignore`. If an assignability error names `MatLike`, remove the `NDArray` annotation from that cv2 result, or annotate it `cv2.typing.MatLike`. If an Unknown-type error comes from arithmetic on a cv2 result, convert the result with `np.asarray(x, dtype=...)` or use a numpy function such as `np.hypot`, and do not annotate the result. If an Unknown-type error comes from a numpy-built array, annotate that array as `NDArray[...]`.
  - Check that `grep -rn "adapters.ocr" src/analyst/domain src/analyst/ports src/analyst/profiles` finds nothing.
  - If a drawn text misreads at all four scales, report it rather than tuning the priors. The spec's Provenance fixes the thresholds and the scales.