# Confirm tags on the price axis and read a photo

## Now

*Find the price tags of a chart image* has landed ([0039](0039-find-the-price-tags-of-a-chart-image.md), **Shared pins**). `src/analyst/adapters/ocr/tags.py` holds `Box`, `find_boxes`, `read_tag_text` and `new_engine`: the boxes of an image with their measured colour, and a box's first OCR line. A box is not yet evidence: nothing groups boxes into price axes, reads the axes' tick labels, fits price against position or confirms a tag, and no code reads a photo file into `ChartEvidence` ([0034](0034-declare-the-chart-evidence-and-map-its-colours.md), **Shared pins**).

[Confirming a tag, Several charts and Chart evidence](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) state the price axis rule, the tick fit, the 4 px tolerance with a stack's neighbours, what several axes mean and what the evidence holds; [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media) states the photo reference the adapter resolves against a root; [ARCHITECTURE](../../ARCHITECTURE.md) (What varies, Chart evidence) states the port this adapter implements.

## After

**Reader.** `RapidOcrChartReader(root: Path)` in `reader.py` builds the engine once with `new_engine()` and holds `read(photo: Photo) -> ChartEvidence | None`. It resolves the file as `root / photo.path`.

- A path that is not a file raises `FileNotFoundError`, a fact of composition, before any decoding.
- A file Pillow cannot decode, which is `PIL.UnidentifiedImageError` or an `OSError` from a truncated file, gives `None`. No other exception is caught.
- A decoded image whose boxes include no price axis gives `ChartEvidence(())`.

The order of work is: find the boxes, group them into columns, read each column's tick strip, decide which columns are price axes and drop the boxes of the others, read the texts of the axis columns' boxes, fit each axis, confirm each tag. The evidence holds a `PriceTag(colour, text, y, axis, confirmed)` per box of an axis column, ordered by `(axis, y)`: `colour` is the box's colour, `text` the text `read_tag_text` gives, `y` the box's top plus half its height as a `float`, `axis` the index among the axis columns counted from the left, and `confirmed` the rule below.

**Typing.** `axis.py`, `reader.py` and their tests follow the Typing pin of [0039](0039-find-the-price-tags-of-a-chart-image.md) (**Shared pins**).

**Columns.** `axis.py` groups the boxes into columns. The boxes are taken in order of their left edge; a box joins the first column whose first member's left edge is within 8 pixels of the box's and whose first member's right edge is within 40 pixels of the box's right edge, and otherwise starts a column. A column's `x0` is the least left edge and its `x1` the greatest right edge of its members, and the columns keep the order in which they were started, which is left to right.

**The price axis.** For each column the tick strip is the image from `x0 - 6` to `x1 + 4`, clipped to the image, over the full height.

1. Every box `find_boxes` returned whose rectangle overlaps the strip's x range is blanked to black over its rows from 2 pixels above to 2 pixels below the box, across the strip.
2. The strip is resized by 2 with cubic interpolation and read by the engine in one pass.
3. Each line whose text `parse_price` accepts as a positive number is a tick, its `y` the mean of the y coordinates of the line's text polygon divided by 2.

A column is a price axis only when its strip reads at least 3 ticks; its boxes are tags and the boxes of every other column are dropped. The tag texts are read only after the axes are decided.

**The fit.** `fit_ticks(ticks)` in `axis.py` fits position against price for one axis as `y = slope * g(price) + offset`, where `g` is the identity (linear) or the natural logarithm (log), and returns the fit or `None`. For each of the two:

1. For every pair of ticks with distinct `g(price)`, the line through them; a tick is an inlier when its distance from the line in `y` is at most 2.0 pixels. The pair with the most inliers wins, the earlier pair on a tie.
2. The candidate stands only when it has at least 3 inliers and more than half of the ticks read are inliers.
3. The line is refitted by least squares on the inliers. While the greatest residual exceeds 2.5 pixels and more than 3 inliers remain, the inlier with the greatest residual is dropped and the line is refitted.
4. The candidate is accepted only when its greatest residual is at most 2.5 pixels.

Of the accepted candidates the one with more inliers wins, and with equal inliers the lower root-mean-square residual. No accepted candidate means the axis exists and confirms nothing.

**Confirmation.** A tag is confirmed when `parse_price(text)` is positive, its axis has a fit, and the distance between the fit's `y` at that price and the tag's `y` is at most 4.0 pixels plus the stack allowance. A stack is a run of the axis column's boxes, taken in order of their top, in which each box's gap to the previous one, its top minus the previous box's top plus height, is at most 3 pixels; a box in a stack of more than one has as its allowance the sum of the heights of the other boxes of its stack, and any other box has none. A text that does not parse, a price of zero or less and an axis with no fit leave a tag unconfirmed.

**Tests.** `tests/test_ocr_reader.py`, on charts drawn with Pillow under the pins of [0039](0039-find-the-price-tags-of-a-chart-image.md), written to a temporary directory and read through `RapidOcrChartReader` with that directory as the root, each citing the ruling it pins. A drawn chart holds tick labels in plain light text down a column and tag boxes at the rows its prices give. The cases:

- one axis with linear ticks: each tag is confirmed, with its colour, text and `y`, `axis` 0 and the order of `(axis, y)`;
- a tag whose text prices it more than 4 pixels from where it is drawn is unconfirmed, and the tags drawn right are confirmed;
- a numbered box away from the axis column makes no second axis and is not in the evidence;
- two axis columns give `axis` 0 for the left one and 1 for the right one;
- a column whose strip reads fewer than 3 ticks is no axis and its boxes are dropped;
- two boxes abutting with a gap of 3 pixels, one drawn off its price by the other's height, are confirmed, and the same displacement of a box that stands alone is not;
- ticks that no line fits give an axis whose tags are all unconfirmed;
- a log-scaled axis confirms its tags;
- a drawing with no box gives `ChartEvidence(())`;
- a photo whose file does not exist raises `FileNotFoundError`, and a file of random bytes gives `None`.

**Rulings.**

- `### N1 — the OCR provider`

In [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A tag the fit does not confirm is doubtful and never becomes a price. The check guards the leading digits of a price and not the last one: the docs state how often a wrong last digit passes.
- The reader returns every box of an axis column, the two current-price classes and the colours that map to no class among them; the profile ignores what it does not read.
- The axis rule is measured with the palette-free boxes on the export's 466 chart images. The colour pass finds 464 axes, and the boxes give 29 images with more columns than that, 39 stray columns in all, of which only 3 sit in a true axis column. None of the 39 reads 3 ticks: 37 read none, and the two others, both in the photo of message 9265, read 2 and 1. 462 of the 464 true axes read 3 ticks or more, and the other 2 read 2, so those two axes and their tags are dropped. The tick reading with the finder's boxes blanked on the true axes is not measured, only on the stray columns.
- The fit is measured on the same export: 460 of the 464 axes fit. A greedy fit that dropped the worst tick failed on 25 axes because of one misread tick, `140000` for 30.000 among them, and the pairwise consensus fixed 24 of the 25. A tick text with a space does not parse and is no tick.
- The 4 px tolerance was fixed once on the cases, whose greatest deviation is 3.15 px, and not tuned on the whole export.
- The reader is deterministic, so a test needs no recorded output. It reads a chart in 1.45 seconds on average, the case images in about 40 seconds, and the export's 466 images in about 11 minutes.
- The port `ChartEvidenceProtocol` over this one method is declared with the flow that consumes it, so the class names no Protocol; [0041](0041-check-the-chart-fill-on-the-case-images.md) builds it directly.
