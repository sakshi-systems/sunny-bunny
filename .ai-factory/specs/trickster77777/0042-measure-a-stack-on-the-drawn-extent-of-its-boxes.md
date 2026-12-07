# Measure a stack on the drawn extent of its boxes

## Now

*Confirm tags on the price axis and read a photo* has landed ([0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md)), so `stack_allowances` in `src/analyst/adapters/ocr/axis.py` forms stacks and sums heights on the boxes `find_boxes` returns ([0039](0039-find-the-price-tags-of-a-chart-image.md)). The finder returns a box's flat interior: the median blur and the opening of its steps leave a found box about 1 pixel inside the drawn box on every side, and 0039's tests pin only that a found box's centre is within 1 pixel of the drawn centre. Two boxes drawn about 2 pixels apart therefore measure 4 apart, and two drawn touching measure 2 apart. The stack rule's gap limit is 3, so abutting boxes drawn 2 pixels apart form no stack and their tags get no allowance.

[Confirming a tag](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) states the rule as behaviour: a tag whose box abuts a neighbour is displaced by the chart, so its tolerance gains the heights of its neighbours. The rule speaks of the boxes as the chart draws them.

## After

**The inset.** `src/analyst/adapters/ocr/tags.py` declares the finder's inset as one public named constant beside `find_boxes`, `BOX_INSET = 1`, with a comment that the blur and the opening inset a found box by about that many pixels on every side of the drawn box. `axis.py` imports it, and no literal 1 stands for it in `stack_allowances`.

**The drawn extent.** `stack_allowances` takes each found box grown by the inset on every side: its top is `top - BOX_INSET` and its height `height + 2 * BOX_INSET`. Both the gap between boxes taken in order of their top and the summed heights of a stack's other boxes are measured on the grown boxes. Everything else of the rule stays as [0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md) states it: the gap limit of 3 pixels, the tolerance of 4.0 pixels plus the allowance, and the tag's `y` as the found box's centre. The allowances stay keyed by the found boxes, and the docstring of `stack_allowances` states that a stack is measured on the drawn extent.

**Typing.** `tags.py`, `axis.py` and their tests follow the Typing pin of [0039](0039-find-the-price-tags-of-a-chart-image.md) (**Shared pins**).

**Tests.** In `tests/test_ocr_reader.py`, the file of 0040's axis and reader tests, on images drawn under the pins of [0039](0039-find-the-price-tags-of-a-chart-image.md) and read by the real `find_boxes`, each test's comment opening `# N1 — the OCR provider:` as 0040's tests do. The cases:

- two boxes drawn touching form a stack, and `stack_allowances` gives each the other's drawn height, 21;
- two boxes drawn 6 pixels apart form no stack, and each has no allowance.

The comment of the existing test `test_stacked_tag_is_allowed_its_neighbour_height` in the same file is reworded to state the rule on the drawn extent and no longer says "measured pixels"; its assertions stay unchanged.

The 8720 and 8779 tags are covered by the slow cases of [0041](0041-check-the-chart-fill-on-the-case-images.md).

**Rulings.**

- `### N1 — the OCR provider`

In [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The inset has one home, `BOX_INSET`. A change to the finder's kernels moves the inset, and the stack rule follows it through the constant.
- The defect shows on two case images. In 8720 the purple entry 0.20220 abuts the current-price tag and measures 4 pixels from it, so it forms no stack; and even as a stack the found heights would give an allowance of 34 and a tolerance of 38 against a deviation of 38.94. In 8779 the cyan 706.70 stands against the red 715.10 at a measured gap of 4. The spike's tags, taken from the colour pass, included the edge pixels, which is why its stack-aware status confirmed both.
- Measured on the saved export's 466 chart images, with the reader's own steps: of 1761 tags on a price axis, 1419 are confirmed under the found-box rule and 1457 under the drawn extent, and the doubtful fall from 342 to 304. No tag loses its confirmation. The 38 newly confirmed tags read as the spike read them, and the spike's stack-aware rule confirmed each of them. 8720's purple is confirmed with a margin of 1.06 pixels and 8779's cyan with 14.24; the smallest margin among all confirmed case-cited tags is 0.75 pixels, an isolated tag the rule does not touch. The one real misread of the spike that the reader reproduces, 6152's `00.666`, stays unconfirmed.
- The method is two scripts in the builder's scratchpad folder `ed16/probe/`, which is bound to the session: `run_export.py` runs the reader's steps over the export's images and `analyse.py` recomputes the stack rule on the saved boxes.
- A stack of three or more boxes reaches an allowance of up to 73 pixels on the export; the check guards the leading digits of a price and not its last digit, which the docs state.
- The stack test of 0040 draws its boxes one row apart and stays a stack under the drawn extent.
- The docs state the rule as abutment; the measure of the boxes is the code's, so no docs change.
