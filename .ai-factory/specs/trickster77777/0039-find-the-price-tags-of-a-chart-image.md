# Find the price tags of a chart image

## Now

*Fill a take-level change from the chart* has landed ([0038](0038-fill-a-take-level-change-from-the-chart.md)), so the profile fills every chart element it reads from hand-built evidence. `src/analyst/adapters/` holds `telegram/` and no OCR code. The five libraries are declared ([0032](0032-cap-python-and-add-the-ocr-dependencies.md)), `Colour` lives in `analyst.domain.signals` ([0034](0034-declare-the-chart-evidence-and-map-its-colours.md)), and nothing in `src/` imports a provider.

[Chart evidence and Colour classes](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) state what a price tag is and what the adapter returns, and its Detection limit states what the finder can lose; [Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary) states the provider's kind; [ARCHITECTURE](../../ARCHITECTURE.md) (Dependency Rules, Layer/Module Communication) states what an adapter may import.

## After

**Shared pins.** The spec of the reader that follows ([0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md)) and the spec of the real-image check link here for the adapter.

- **Package.** `src/analyst/adapters/ocr/` holds `__init__.py` and `tags.py` here, and `axis.py` and `reader.py` in [0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md). It holds functions and concrete classes and declares no Protocol: the port is declared with the flow that consumes it. The adapter imports `analyst.domain` and third-party libraries, and nothing in `domain/`, `ports/` or `profiles/` imports it.
- **Image.** An image is an RGB array, `NDArray[np.uint8]` of height by width by 3.
- **Engine.** `new_engine() -> RapidOCR` in `tags.py` returns `RapidOCR(params={"Global.log_level": "error"})` with the library's default detection and recognition. A reader builds it once and passes it on; it is read-only at inference, and its output is identical across runs, so no output is recorded for a test.
- **Typing.** The adapter and its tests pass strict pyright, with no `# type: ignore` and no relaxation of the pyright settings:
  - A `cv2` return value, and any slice of it, stays inferred as `MatLike` and is never annotated `NDArray`.
  - Before any Python arithmetic or comparison on a `cv2` result, it is converted with `np.asarray(x, dtype=...)`, or a numpy function such as `np.hypot` takes it directly.
  - Only arrays that numpy operations build are annotated `NDArray[...]`.
  - `RapidOCR.__call__` returns a union of which some members have no `txts`; its output is narrowed once, with the one `cast` the adapter holds, to `RapidOCROutput` of `rapidocr.utils.output`.
- **Drawn images.** The tests of the adapter draw their images with Pillow: a background of (19, 23, 34), boxes of 70 by 21 pixels drawn with `ImageDraw.rectangle([x, top, x + 69, top + 20])`, whose end coordinate is inclusive, and the font `ImageFont.load_default(size=16)`.
- **Provenance.** The shape numbers below are priors in pixels; none names a colour or a channel. The spike over the saved export set them by sampling the right-axis strips of the case images and checked them on all 1778 tags of the export's 466 chart images, which the colour pass labelled itself. The gradient threshold 200 was chosen after thresholds 40 and 120 and an unblurred image failed on the JPEG's chroma noise, and the sizes are bound to the export's screenshot scale, 425 to 1280 pixels wide; no other channel's charts were tried.

**Box.** `Box(left: int, top: int, width: int, height: int, colour: Colour)`, a frozen, slotted dataclass in `tags.py`.

**Finding boxes.** `find_boxes(image: NDArray[np.uint8]) -> tuple[Box, ...]` finds the flat filled boxes by shape alone, in the order of `(top, left)`, and the module holds no colour list.

1. The image is median-blurred with a 5 pixel kernel. The blurred image only decides which pixels are flat; the fill colour and the text share are read from the original image.
2. For each channel the Sobel gradient of size 3 in x and in y is taken in `float32`, its magnitude is `sqrt(gx² + gy²)`, and a pixel is flat where the maximum of the three magnitudes is under 200.
3. The 4-connected components of the flat pixels are the first candidates. A component is kept for the next step when its width is at least 20, its height at least 7, its width at most 0.2 of the image width and its height at most 0.4 of the image height.
4. Each kept component's mask has its holes filled through its external contours, is opened with a 3 by 3 rectangle, and its 4-connected components are the boxes to judge, each with its bounding rectangle.
5. A box is kept when all of these hold:
   - its width is at least 28 and its height at least 11;
   - its width over its height is from 1.0 to 9;
   - its width is at most 0.2 of the image width;
   - its filled area over its rectangle's area is at least 0.85;
   - the flat pixels of the original component inside it number at least 0.4 of its rectangle's area;
   - it is not the background: the image's background colour is the centre of the modal 32-level cell of its pixels (each channel integer-divided by 32, the cell's centre `cell * 32 + 16`), and the box is rejected when the greatest channel difference between its fill colour and that centre is under 40;
   - it carries text: the share of the rectangle's pixels farther than 120 from the fill colour, as a distance in RGB, is from 0.03 to 0.6.
6. The fill colour of a box is the median of the flat fill pixels of the box, channel by channel, rounded to integers; the background test and the text test use this colour, and it is the `Box.colour`.

**Reading a box's text.** `read_tag_text(engine: RapidOCR, image: NDArray[np.uint8], box: Box) -> str` reads the box's rectangle.

1. Each pixel's distance in RGB from `box.colour` is divided by the greatest distance in the rectangle (at least 1), multiplied by 1.6 and clipped to 1; the grey value is 255 minus 255 times that, dark text on white whatever the tag's polarity.
2. For the scales 3, 4, 2 and 5 in that order, the grey image is resized by the scale with cubic interpolation, padded with 12 white pixels on every side, converted to RGB and read by the engine; the text is the first line it reads.
3. The first scale whose first line `parse_price` accepts gives the text. When no scale gives such a line, the text is the first line of the first scale that read any line, and the empty text when none read one.

A box whose text does not parse is kept with its text, and the reader marks it unconfirmed. A box of two lines, the price and a timer, reads its first line.

**Tests.** `tests/test_ocr_tags.py`, on images drawn as the pins state. Each test's comment opens `# N1 — the OCR provider:` and names the behaviour it pins. The canvas is 640 by 400 and every box stands in one column at `x` = 500. A found box's centre is within 1 pixel of the drawn box's centre, and its colour and text are exact. The cases:

- a purple box (242, 2, 251) with white «0.5644», a lime box (13, 252, 4) with black «117.70», a red box (251, 18, 3) with white «82.60» and a muted-green box (105, 168, 79) with white «0.02200», drawn apart: `find_boxes` returns each with its drawn colour exactly and `read_tag_text` its drawn text;
- a lime box with black «0.02345» directly over a muted-green box with white «0.02200», with no gap between them: both are found, each with its colour and its text;
- an image with no box returns `()`, and a box in the background colour merges with the background and is not found.

**Rulings.**

- `### N1 — the OCR provider`

In [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The detector loses tags on the real charts, and the docs state it (Detection limit). On the saved export it finds 1762 of the colour pass's 1778 tags by overlap, and 7 of its boxes each hold two colour-pass tags: always a take green abutting a current-price muted green, so 7 take tags are lost into a box of the current-price colour with no signal. The colour pass's 1778 tags give 1755 found, after those 7 and 16 missed tags (10 green, 4 muted green and 2 salmon, of sizes about 40 by 15, 110 by 35, 40 by 20, 90 by 60 and 110 by 60 pixels). None of the case images holds a merge, and in the cases the one miss is a 41 by 13 green tag in the third panel of 8833, which holds several charts and keeps its gaps.
- The detector also returns 47 boxes the colour pass does not call a tag: 45 of a colour that maps to no class, one red box of 74 by 70 pixels at (575, 403) in the photo of message 8938 and one purple box of 46 by 18 pixels at (353, 206) in the photo of message 9243, which reads 8.230. Of the 47, 11 read as a number, so a numeric text alone does not exclude a stray box; the price axis of [0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md) does.
- The clean drawn image separates a lime box from the muted green under it, and JPEG noise on a real image fuses them, so the fusion is not reproducible on a drawn image.
- The spike measured a box's colour as the mean of its fill pixels; the median is exact on a drawn box, where the mean of the lime box reads (12, 232, 4), and the class thresholds of the palette come from medians.
- A box's centre `y` is the rectangle's centre; the timer line of a current-price box would need its own position, and the profile ignores that tag.
