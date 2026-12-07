# Plan: 5.9 — Confirm tags on the price axis and read a photo

## Context
Turn the boxes found by `find_boxes` (5.8) into chart evidence:
- group boxes into columns;
- keep only the columns whose tick strip reads at least 3 prices;
- fit each axis's price against position;
- confirm each tag within 4 px plus its stack allowance.

Expose this as `RapidOcrChartReader(root).read(photo) -> ChartEvidence | None`.

Where the rules come from:
- **Task spec.** `.ai-factory/specs/trickster77777/0040-confirm-tags-on-the-price-axis-and-read-a-photo.md`. Every number and order below comes from it. Its **Columns**, **The price axis**, **The fit**, **Confirmation** and **Reader** sections are authoritative.
- **Adapter pins.** Package, Image, Engine, Typing and Drawn images are in **Shared pins** of `.ai-factory/specs/trickster77777/0039-find-the-price-tags-of-a-chart-image.md`.
- **Domain types.** `Colour`, `PriceTag`, `ChartEvidence` and `parse_price` are in `src/analyst/domain/signals/evidence.py`. `Photo(path: str)` is in `src/analyst/domain/channel/observations.py`.

Assumptions and facts the plan relies on:
- **One cast.** The Typing pin allows exactly one `cast` in the whole adapter, and the tick strip also needs the engine's line polygons. So `tags.py` gets one private helper that holds the existing cast, and both readers go through it. `axis.py` never casts.
- **Exception boundary.** `PIL.UnidentifiedImageError` and `FileNotFoundError` are both subclasses of `OSError`. So the `is_file()` check runs before the `try`, and the `except OSError` covers only Pillow decoding.
- **Drawn vs measured geometry.** The stack gap, allowance, blanking and `PriceTag.y` all work on the *measured* boxes, and the tests lay out their drawings to fit that.
  - **Trim.** `find_boxes` trims 1 px off every edge of a drawn box. Drawn rows 100–120 come back as `top=101, height=19`, with the centre unchanged.
  - **Merging.** Two boxes of the **same** fill colour drawn 0–2 px apart come back as one merged box. Same-colour boxes therefore separate only at a measured gap of 5 px or more.

## Settings
- Testing: yes (the task spec requires `tests/test_ocr_reader.py`)
- Logging: minimal
- Docs: no

## Tasks

### Shared OCR line reading

- [ ] **Expose the engine's lines with their y positions from `tags.py`**
  Files: `src/analyst/adapters/ocr/tags.py`
  - **The cast.** Add a private `_run(engine: RapidOCR, rgb: NDArray[np.uint8]) -> RapidOCROutput`. It holds the adapter's single `cast(RapidOCROutput, engine(rgb))`.
  - **`_first_line`.** Rewrite it to call `_run`, keeping its present logic exactly: `txts` that is `None` or empty gives `None`, otherwise `txts[0]`. Its behaviour is unchanged, so `read_tag_text` and `tests/test_ocr_tags.py` are unaffected.
  - **`read_lines`.** Add a public `read_lines(engine: RapidOCR, rgb: NDArray[np.uint8]) -> tuple[tuple[str, float], ...]`, built on `_run`.
    - It returns each line the engine reads, in engine order, as `(text, mean of the y coordinates of the line's text polygon)`.
    - It converts the polygons with `np.asarray(output.boxes, dtype=np.float64)`, which has shape n×4×2.
    - It returns `()` when `txts` or `boxes` is `None` or empty.
  - No `# type: ignore`, and no second cast anywhere in the package.

### Axis module

- [ ] **Columns of aligned boxes** (depends on Shared OCR line reading)
  Files: `src/analyst/adapters/ocr/axis.py`
  - Give the module a docstring in the style of `tags.py`, describing behaviour.
  - Add a frozen, slotted `Column(x0: int, x1: int, boxes: tuple[Box, ...])`.
  - Add `group_columns(boxes: Sequence[Box]) -> tuple[Column, ...]`:
    - Take the boxes in a stable sort by `left`.
    - A box joins the first column whose *first member* has `abs(left - box.left) <= 8` and `abs((left + width) - (box.left + box.width)) <= 40`. Otherwise it starts a new column.
    - `x0` is the minimum left edge of the members, and `x1` is the maximum right edge (`left + width`).
    - Columns keep the order they were started in, which is left to right.

- [ ] **Tick strip reading** (depends on Columns)
  Files: `src/analyst/adapters/ocr/axis.py`
  - Add a frozen, slotted `Tick(price: Decimal, y: float)`.
  - Add `read_ticks(engine, image, column, boxes: Sequence[Box]) -> tuple[Tick, ...]`, where `boxes` is every box `find_boxes` returned:
    1. **Strip.** The strip covers x from `max(0, x0 - 6)` to `min(width, x1 + 4)`, over the full height. It is a numpy copy of the image slice; the image itself is never changed.
    2. **Blanking.** For every box whose `[left, left + width)` overlaps the strip's x range, set to 0 the strip rows from `max(0, top - 2)` to `min(h, top + height + 2)` (end excluded), across the whole strip.
    3. **Read.** Resize with `cv2.resize(..., fx=2, fy=2, interpolation=cv2.INTER_CUBIC)`, then apply `np.asarray(..., dtype=np.uint8)` per the Typing pin. Read the result once with `read_lines`.
    4. **Ticks.** Each line whose `parse_price(text)` is not `None` and is `> 0` becomes `Tick(price, y / 2)`. A text with a space does not parse and is no tick.

- [ ] **Consensus fit** (depends on Tick strip reading)
  Files: `src/analyst/adapters/ocr/axis.py`
  - Add a frozen, slotted `Fit(slope: float, offset: float, log: bool, inliers: int, rms: float)` with `y_at(price: Decimal) -> float`.
    - `g` is `float(price)`, or `math.log(float(price))` when `log` is true.
    - `inliers` is the number of inliers left **after** the refit loop. It is the same set the accepted line and its `rms` are computed on, so both numbers that **Choose** compares come from one set.
  - Add `fit_ticks(ticks: Sequence[Tick]) -> Fit | None`. It builds one candidate for the linear `g` and one for the log `g`, exactly per the spec's **The fit**:
    1. **Pairs.** Take pairs `(i, j)` with `i < j` in read order, skipping pairs with equal `g`. Each pair gives a line, and a tick is an inlier when `|y - line| <= 2.0`. The pair with the most inliers wins, and the earlier pair wins a tie.
    2. **Stand.** The candidate stands only with at least 3 inliers and more inliers than half of the ticks read.
    3. **Refit.** Refit the line by least squares (closed form, or `np.polyfit` on numpy-built arrays). While the greatest residual is above 2.5 and more than 3 inliers remain, drop the inlier with the greatest residual and refit.
    4. **Accept.** Accept the candidate only when its greatest residual is at most 2.5.
    5. **Choose.** Among accepted candidates, the one with more inliers (post-refit) wins, and with equal inliers the lower RMS.
  - Guard the degenerate refit: when all remaining inliers share one `g`, reject the candidate rather than divide by zero.
  - When no candidate is accepted, return `None`.

- [ ] **Stack allowance and confirmation** (depends on Consensus fit)
  Files: `src/analyst/adapters/ocr/axis.py`
  - Add `stack_allowances(boxes: Sequence[Box]) -> dict[Box, int]`, per the spec's **Confirmation**, on measured boxes:
    - Sort the boxes by `top`. A box continues the previous box's stack when `top - (prev.top + prev.height) <= 3`.
    - A box in a stack of more than one gets the sum of the heights of the other boxes in its stack. Any other box gets 0.
    - A parallel tuple is acceptable instead of the dict if it reads more simply.
  - Add `confirm(text: str, y: float, fit: Fit | None, allowance: int) -> bool`. It is true only when all of these hold:
    - `parse_price(text)` is positive;
    - `fit` is not `None`;
    - `abs(fit.y_at(price) - y) <= 4.0 + allowance`.

### Reader

- [ ] **`RapidOcrChartReader`** (depends on the Axis module)
  Files: `src/analyst/adapters/ocr/reader.py`, `src/analyst/adapters/ocr/__init__.py`
  - **Class.** `class RapidOcrChartReader` takes `__init__(self, root: Path)`, stores the root and builds the engine once with `new_engine()`. It holds `read(self, photo: Photo) -> ChartEvidence | None`. It declares no Protocol: per the spec's **Contact**, 0041 builds it directly.
  - **Missing file.** Resolve `path = root / photo.path`. If `not path.is_file()`, raise `FileNotFoundError(path)` before any decoding.
  - **Decoding.**
    - Inside a `try`, decode with `with Image.open(path) as image: rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)`.
    - On `except OSError`, return `None`. Catch nothing else.
  - **Work order**, per the spec's **Reader**:
    1. Find the boxes with `find_boxes`.
    2. Group them with `group_columns`.
    3. Run `read_ticks` for each column.
    4. Columns with at least 3 ticks are axes, numbered from 0 in column order. The boxes of all other columns are dropped.
    5. Only then run `read_tag_text` on the axis columns' boxes.
    6. Run `fit_ticks` for each axis.
    7. Run `stack_allowances` for each axis column.
  - **Tags.**
    - Build each tag as `PriceTag(colour=box.colour, text=text, y=box.top + box.height / 2, axis=index, confirmed=confirm(...))`.
    - Sort the tags by `(axis, y)` and return `ChartEvidence(tuple(...))`.
    - An image with no axis gives `ChartEvidence(())`.
  - **Exports.** Add `RapidOcrChartReader` to `__init__.py` in the existing `from .x import Y as Y` style.
  - **Imports.** The adapter imports only `analyst.domain` and third-party packages (Package pin).

### Tests

- [ ] **`tests/test_ocr_reader.py` on drawn charts** (depends on Reader)
  Files: `tests/test_ocr_reader.py`
  - **Fixtures.** Follow `tests/test_ocr_tags.py`:
    - The Pillow canvas uses background (19, 23, 34) and `ImageFont.load_default(size=16)`.
    - Boxes are 70×21, drawn with `rectangle([x, top, x + 69, top + 20])`.
    - A module-scoped `RapidOcrChartReader` fixture is built over a `tmp_path_factory` directory. Each chart is saved there as a PNG and read through `reader.read(Photo(name))`.
  - **Drawing helper.**
    - **Tick labels.** Draw them in plain light text, e.g. (200, 200, 200), left-anchored inside the column's x range. Keep each label more than 2 px clear of every box's drawn rows. The blanked band is the measured rows ±2, which is the drawn rows ±1.
    - **Tag boxes.** Draw a box at `top = round(y(price) - 10.5)` for a linear or log `y(price)`.
    - **Return value.** The helper returns the file name to read.
    - **Measured geometry.** Never assume drawn geometry equals measured geometry. A drawn box of 21 px measures 19 px, and a drawn gap of *g* px measures *g* + 2.
    - **Lone tags.** A tag meant to stand alone needs a measured gap over 3 px to every neighbour, which means a drawn gap of at least 2 px. Otherwise it picks up an allowance. Keep the tags of cases 1, 2 and 4 and the lone box of case 6 well apart, e.g. ≥ 10 px.
    - **Same-colour boxes.** Boxes of the same fill colour must be drawn at least 3 px apart, or `find_boxes` merges them into one box.
  - **Comments.** Every test's comment opens `# N1 — the OCR provider:` and names the ruling it pins.
  - **Cases** (from the spec's **Tests** list):
    1. **One linear axis.** All tags are confirmed, with exact colour and text, `y` within 1 px of the drawn centre, `axis == 0`, and ordered by `(axis, y)`.
    2. **Mispriced tag.** A tag whose text prices it well over 4 px from where it is drawn (e.g. 10 px or more) is unconfirmed. The tags drawn at their prices are confirmed.
    3. **Stray box.** A numbered box far from the axis column, with no tick labels in its strip, makes no second axis and is absent from the evidence.
    4. **Two axes.** Two axis columns, e.g. at x = 250 and x = 500, give `axis == 0` for the left one and `axis == 1` for the right one.
    5. **Too few ticks.** A column whose strip has fewer than 3 tick labels is no axis, and its boxes are dropped.
    6. **Stack.** Two **contrasting** fills are pinned, as in the touching-boxes test of `test_ocr_tags.py`: box A is lime (13, 252, 4) with black text, box B is muted green (105, 168, 79) with white text.
       - Draw B at `top_b = top_a + 22`. That 1 px drawn gap measures 3 px, exactly the stack limit.
       - Draw B 21 px off its price. Its allowance is A's measured height, 19, so 21 ≤ 4 + 19 and B is confirmed.
       - A is drawn at its own price and is confirmed.
       - A lone box with the same 21 px displacement stands well apart from every other box. Its allowance is 0 and 21 > 4, so it is unconfirmed.
    7. **No fit.** Ticks that no line fits, e.g. prices in scrambled order down evenly spaced rows, give an axis whose tags are all unconfirmed.
    8. **Log axis.** A log-scaled axis, e.g. 10/20/40/80 evenly spaced, confirms its tags.
    9. **No box.** A drawing with no box gives `ChartEvidence(())`.
    10. **Bad files.** A missing file raises `FileNotFoundError`. A file of fixed bytes, `bytes(range(256)) * 4`, gives `None` through Pillow's `UnidentifiedImageError` path.
  - The tests pass strict pyright with no `type: ignore` (Typing pin).

- [ ] **Run the gates** (depends on the tests)
  Files: none
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`, and fix anything they report in the files above.
  - Confirm `tests/test_ocr_tags.py` still passes without changes.
  - Confirm `grep -rn "cast(" src/analyst/adapters/ocr` shows exactly one cast.