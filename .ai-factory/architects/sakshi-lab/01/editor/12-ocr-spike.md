Writer: `ae2440cbbea07b521`, relieved 2026-12-07.

# Editor hand snapshot — offline OCR spike on the first channel's chart price tags (REPORT-ONLY round, with four coordinator additions)

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD 776a3ee. Nothing was written in the repository by the spike; this snapshot is the only repository file the hand wrote. Nothing was committed. `pyproject.toml`, `uv.lock` and `.venv` were not touched.

The round was the head's request to measure, writing nothing in the repository, whether an offline Python OCR pipeline (owner's constraint `### N1`: OCR runs fully in Python inside the service) can read the first channel's chart price tags. Four additions arrived mid-round and were answered in the same report: (a) the razor asked for a determinism run and a stale-tag analysis; (b) architect 04 asked whether tags can be found by shape and fill, with no palette; (c) navigator 03 proposed a doubtful-read rule from a fit of y against price through the axis tick labels, to be measured on the case images and on the whole export; (d) this relief order. The architect said of the report: "exactly what we needed." Predecessor snapshot: `11-phase-5-deepening.md` (it described the charts, the case images and why `onnxruntime` needs Python at most 3.14).

## Where things stand

- The spike is complete and answered. The head holds the report below as its own; the peer heads decide Phase 5 from it.
- Not decided here (the head's and the team's): the provider choice and the evidence flow; whether a stacked tag counts as confirmed (strict or stack-aware); the tolerance (4 px was fixed once, never tuned on the whole export); correcting case 9111 (see 2).
- What slips first: the scripts (the scratchpad is session-bound), the package versions, and the 4 px tolerance (three correct tags sit just outside it).
- A different editor can pick up from this file alone: sections 1 to 9 below carry the figures, and "Scripts, rerun, rebuild" names each rule's home.

## Note — the scratchpad is session-bound

The scripts live under the session scratchpad and may vanish with it:
`/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ocr/`
(throwaway venv `venv/` inside it, Python 3.12 at `/opt/homebrew/bin/python3.12`). The package versions used: `rapidocr` 3.10.0 (bundles the PP-OCRv6 detection and recognition ONNX models and the cls model; no download at run time), `onnxruntime` 1.32.0, Pillow 13.0.0, numpy 2.5.5, and `opencv-python-headless` 5.1.0.95 (came in as a `rapidocr` dependency; used for the pixel work: HSV conversion, morphology, connected components, Sobel, resize, median blur). The project's `analyst` package was imported only by `run_all.py`, through `sys.path` pointing at `/Users/Shared/sakshi-lab/testlab-sakshi/src` and `python -I`; it is stdlib-only on that path, so no pydantic was installed.

Which script holds each rule, so a successor can rebuild them:

| Rule | Home |
|---|---|
| The HSV colour classes (per-pixel masks) | `tags.py`, function `class_masks` |
| The shape priors (size, aspect, fill ratio, line removal) | `tags.py`, function `find_boxes_by_class` (the palette-free detector repeats them in `free.py`) |
| The OCR preprocessing (polarity-free crop) | `ocrtag.py`, function `prep`; the retry scales in `chartread.py`, function `read_tag` |
| The tick fit (pairwise consensus, trim) | `chartread.py`, function `fit_ticks`; tick strip OCR in `read_ticks`; axis columns in `clusters` |
| The 4 px tolerance and the strict status | `chartread.py`, function `read_image`, parameter `tol_px=4.0` |
| The stack-aware variant | `chartread.py`, function `mark_stacks` (stack groups, gap 3 px) plus the `status_stackaware` line in `read_image` |
| The current-price tag's y rule (first line of a two-line box) | `chartread.py`, function `read_image` (the `0.27 * h` offset; the `TIMER` regex) |
| The expected-tag mapping (class by role, hand-encoded exceptions) | `evaluate.py`, function `expected_tags` (constants `CYAN`, `YELLOW`) |
| The palette-free detector | `free.py`, function `free_boxes` |

Exact thresholds, in case a successor rebuilds from this text:

- **HSV classes** (OpenCV `COLOR_RGB2HSV_FULL`; hue as degrees, saturation and value as 0 to 1):
  - purple: hue 285–330, sat ≥ .8, val ≥ .85.
  - lime take green: hue 90–150, sat ≥ .8, val ≥ .85.
  - current-price muted green: hue 90–150, sat .4 to under .8, val ≥ .5.
  - red stop: hue ≤ 12 or ≥ 350, sat ≥ .8, val ≥ .85.
  - current-price salmon: hue ≤ 12 or ≥ 350, sat .4 to under .8, val ≥ .5.
  - cyan: hue 175–205, sat ≥ .8, val ≥ .5.
  - yellow: hue 50–65, sat ≥ .6, val ≥ .9.
- **Shape priors** per class mask: fill holes through external contours, then open with a 5 by 5 rectangle (removes 1-pixel price lines); keep a box if width ≥ 28 and height ≥ 11, width/height from 1.8 to 9 (from 1.0 for the two current-price classes), width ≤ 20% of the image width, component area / box area ≥ 0.85, and class pixels ≥ 40% of the box area. The box colour is the median RGB of its class pixels.
- **OCR preprocessing:** the distance of every pixel from the box's median fill colour, normalised by its maximum and scaled ×1.6, clipped, inverted to dark text on white; upscaled 3× (cubic), padded 12 px white; recognition by RapidOCR default detection plus recognition. Retry scales in order 3, 4, 2, 5 until the first text line parses as a number (a number is digits, commas, one dot, or a leading dot; any text with a space is rejected).
- **Two-line current-price boxes:** a box whose second OCR line matches `mm:ss` or `hh:mm:ss` is two-line; its y is the box top + 0.27 × box height (the first line, where the price line is); other boxes use the box centre.
- **Tick strip:** per axis column (tags clustered by left edge within 8 px), the strip is x from (column left − 6) to (column right + 4); every detected tag box (rows ± 2 px) is blanked to black; the strip is upscaled 2× and OCR'd whole; each recognised number gives a tick with y = the mean y of its text polygon / 2.
- **Tick fit:** y = a·g(price) + b with g the identity or ln. Pairwise consensus: for every pair of ticks the line through them, inliers within 2.0 px; best inlier set wins; needs ≥ 3 inliers and more than half the ticks read; least-squares refit on the inliers, trimming the worst inlier while the largest residual exceeds 2.5 px (and more than 3 remain); the better of linear and log by inlier count, then rms.
- **Confirmation:** a tag is confirmed when |y(fit at the tag's OCR price) − the tag's y| ≤ 4.0 px, otherwise doubtful; no fit on the axis means "no-fit". **Stack-aware variant:** tags whose boxes abut (vertical gap ≤ 3 px) in one axis column form a stack; a stacked tag is also confirmed when |deviation| ≤ (sum of the heights of the other tags in its stack) + 4 px.
- **Palette-free detector** (`free.py`): median blur 5; Sobel gradient magnitude, maximum over the three channels; flat where the magnitude is under 200; connected components; fill holes; open 3 by 3; same size, aspect (≥ 1.0 to 9) and fill-ratio (≥ 0.85) rules; drop boxes whose mean colour is within 40 of the image's modal coarse colour (32-level bins); require contrasting text: 3% to 60% of the box's pixels more than 120 (RGB distance) from the mean fill; report the mean RGB.

## 1. Case images (26 images, 111 tags)

- **Selection:** the case files in `reference/telegram-signals/cases/` (39 files) give 26 messages with 26 distinct images that cite a `curator chart reading`: 8700, 8701, 8719, 8720, 8722, 8742, 8748, 8749, 8753, 8757, 8763, 8768, 8769, 8774, 8779, 8790, 8792, 8793, 8804, 8808, 8833, 8884, 8936, 8948, 9111, 9227. The image path is read from the authority entry whose `ref` starts with `photos/`; the images sit in the sample export `reference/telegram-signals/ChatExport_2026-11-02_sample/photos/`.
- **Expected values:** each priced entry, take and stop level in a case result that cites a chart reading. `cancelled entry` levels are skipped (they come from an earlier image). Entry classes: purple, except cyan in 8742, 8768, 8774, 8779 and yellow in 8804. Takes are green. Triggered stops are red; the 8936 breakeven stop is yellow. Case 8936's partial take has no price in the case, so nothing is expected for it. The mapping is the hand's own.
- **Exact match** (same colour class, same number): purple 15/15, green 26/27, red 16/16, cyan 8/8, yellow 3/3; all classes 68/69.
- **The one miss:** 9111 green. The case expects 0.6077, the image tag reads 0.5644.
- **Format-only differences:** 8936 expects `77690` and `64330`; OCR reads `77,690.0` and `64,330.0` (numerically equal, counted as exact).
- **Failure kinds** (counts as run): missed tag 0; wrong colour class 0; misread digits 0; current-price tag taken for a take, entry or stop 0; case value differs from image 1 (9111).
- **Current-price tags:** found in 25 of 26 images (27 tags). 8742 and 8768 show a current-price tag at the top of the axis; 8948 shows none (not checked by eye whether one is drawn).
- **Time per image:** mean 1.53 s, median 1.38 s, min 0.89 s, max 4.26 s (8833, three panels, 12 tags); total 39.8 s for 26 images; includes the tick OCR. Model load was not timed separately.
- **Per-image tags against expected** (tags as `class:text@y`; `?` doubtful, `~` no fit; `cur-` is a current-price tag):

```
8700 [2.0s] tags: green:0.008815@144 cur-salm:0.006747@427 purple:0.006244@496 red:0.003720@842
      expects: purple:0.006244 green:0.008815 red:0.003720
8701 [1.6s] tags: green:0.008570@211 cur-salm:0.006415@548 purple:0.005999@613 red:0.003475@1008
      expects: purple:0.005999 green:0.008570 red:0.003475
8884 [1.6s] tags: green:117.70@74 cur-gree:100.34@283 purple:100.30@320? red:82.60@498
      expects: purple:100.30 green:117.70 red:82.60
8948 [1.4s] tags: green:0.4834@117 cur-gree:0.4583@259 green:0.4385@371 purple:0.3955@613
      expects: green:0.4834
8779 [1.8s] tags: purple:950.80@116 cur-salm:793.85@381 red:715.10@514 cyan:706.70@550? cyan:510.80@859
      expects: cyan:706.70 cyan:510.80
9227 [1.2s] tags: cur-gree:797.39@130 red:715.10@342 cyan:706.70@377?
      expects: red:715.10
8742 [1.1s] tags: cur-salm:87,812.2@13 cyan:84,090.0@96 cyan:71,560.0@375
      expects: cyan:84090.0 cyan:71560.0
8768 [1.2s] tags: cur-salm:84,847.3@26 cyan:81,770.0@130 cyan:69,240.0@552
      expects: cyan:81770.0 cyan:69240.0
8804 [1.9s] tags: cyan:81,770.0@119 cyan:69,240.0@424 cur-salm:67,398.1@468 yellow:64,330.0@542 yellow:50,890.0@868
      expects: yellow:64330.0 yellow:50890.0
8936 [1.8s] tags: green:77,690.0@143 green:75,640.0@203? cur-gree:75,629.9@237 cyan:69,240.0@527 yellow:64,330.0@750
      expects: green:77690 yellow:64330
8833 [4.3s] tags: red:1.7455@35 red:2,690.00@58 red:82,100.0@68 cur-salm:2,045.06@212 purple:68,450.0@216? cur-salm:1.3467@216 cur-salm:68,435.2@235 purple:1.3466@243? purple:2,045.00@247? green:1,410.00@365 green:0.9575@394 green:55,100.0@397
      expects: purple:68450.0 green:55100.0 red:82100.0 purple:2045.00 green:1410.00 red:2690.00 purple:1.3466 green:0.9575 red:1.7455
8753 [1.5s] tags: green:0.21390@54 green:0.19780@104 cur-gree:0.16848@197 purple:0.16770@234? red:0.12040@348
      expects: purple:0.16770 green:0.19780 green:0.21390 red:0.12040
8774 [0.9s] tags: cyan:2,385.00@69 cyan:1,771.00@419
      expects: cyan:2385.00 cyan:1771.00
8720 [1.3s] tags: green:0.27730@64 cur-gree:0.20222@222 purple:0.20220@260? red:0.12699@382
      expects: purple:0.20220 green:0.27730 red:0.12699
8722 [1.5s] tags: green:0.22490@149 cur-salm:0.17378@444 purple:0.17370@508? red:0.12234@742
      expects: purple:0.17370 green:0.22490 red:0.12234
8749 [1.3s] tags: green:39.590@46 cur-gree:34.445@196 purple:32.730@246 red:25.620@452
      expects: purple:32.730 green:39.590 red:25.620
8757 [1.3s] tags: green:39.590@151 green:36.685@287 purple:32.730@446? cur-salm:32.564@480
      expects: green:36.685 green:39.590
8808 [1.5s] tags: red:36.210@158 purple:26.420@293? cur-gree:26.411@314 green:21.170@396 green:16.611@470
      expects: purple:26.420 green:21.170 green:16.611 red:36.210
8790 [1.7s] tags: green:0.30450@285 cur-salm:0.28426@495 purple:0.27221@622 red:0.23930@967
      expects: purple:0.27221 green:0.30450 red:0.23930
8748 [1.4s] tags: green:0.02449@46 cur-salm:0.02052@178 purple:0.01871@240 red:0.01299@432
      expects: purple:0.01871 green:0.02449 red:0.01299
8763 [1.4s] tags: green:0.02449@104~ green:0.02287@130~ cur-gree:0.02046@169~ purple:0.01871@206~ red:0.01299@292~
      expects: green:0.02287 green:0.02449
8769 [1.1s] tags: cur-salm:117.67@83 purple:106.80@200 red:72.80@566
      expects: purple:106.80 red:72.80
8793 [1.4s] tags: green:140.30@131 green:121.49@367 purple:106.80@536? cur-gree:105.18@571
      expects: green:121.49 green:140.30
9111 [1.2s] tags: green:0.5644@64 cur-gree:0.5068@206 purple:0.4310@394
      expects: green:0.6077
8719 [1.2s] tags: green:1.9930@100? cur-salm:1.9775@120 purple:1.5190@248 red:0.9980@392
      expects: purple:1.5190 green:1.9930 red:0.9980
8792 [1.2s] tags: green:1.9930@89 green:1.7880@219 cur-gree:1.6509@303 purple:1.5190@386
      expects: green:1.7880 green:1.9930
```

(Image and case files for each message id: `stale.py` and `expected.py` print the case file and image path per id; the images are named in snapshot 11, section 4.)

Case-side expected stops and levels the per-image listing does not show (stops are in `evaluate.py`'s expected set as red or yellow entries): 8700 stop 0.003720 (1D), 8701 stop 0.003475 (1D), 8884 stop 82.60 (4H), 8720 stop 0.12699, 8722 stop 0.12234, 8749 stop 25.620, 8753 stop 0.12040, 8790 stop 0.23930, 8748 stop 0.01299, 8769 stop 72.80, 8719 stop 0.9980, 8808 stop 36.210, 8833 stops 82100.0, 2690.00, 1.7455, 9227 breakeven suppression stop 715.10 (triggered), 8936 breakeven stop 64330.

## 2. The 9111 green tag

OCR reads **0.5644** with confidence 1.0. The tick fit of the axis (8 ticks 0.5800 to 0.4000, rms 0.32 px, max residual 0.52 px, price per pixel 0.000404) puts that tag at 0.5641; the case's 0.6077 would sit at y = −44, above the top of the image. The navigator's independent fit gave 0.5643. Case file `reference/telegram-signals/cases/tia_l_4.json`, image `photos/photo_6086@13-05-2026_16-23-37.jpg` (439 × 491 px). The case's basis "the single green line 0.6077" does not match the image; this is the reference defect snapshot 11 already named (finding 1.3, item 3).

## 3. Colour classes, measured

Median fill colour of each box, over 1778 tags from all 466 export images:

| Class | n | R | G | B | Hue (deg) | Sat | Val |
|---|---|---|---|---|---|---|---|
| purple | 447 | 235–253 | 1–9 | 239–254 | 297–300.5 | .96–1 | .94–1 |
| lime take green | 535 | 11–27 | 245–254 | 1–19 | 114–119.5 | .92–1 | .96–1 |
| red | 317 | 242–254 | 17–36 | 1–10 | 2.8–8.3 | .96–1 | .95–1 |
| cyan | 20 | 2–6 | 185–188 | 207–212 | 186–187 | .97–.99 | .81–.83 |
| yellow | 4 | 252–254 | 235 | 62 | 54 | .75 | ~1 |
| current price, salmon | 182 | 219–238 | 83–104 | 79–105 | ≈0 (wraps) | .53–.67 | .86–.93 |
| current price, muted green | 273 | median 105 | median 168 | median 79 | 99–119 | .48–.56 | .65–.76 in most |

- Class centres (median): purple (242,2,251); lime (13,252,4); red (251,18,3); cyan (3,187,211); yellow (253,235,62); salmon (223,102,101); muted green (105,168,79).
- Separation: the largest within-class distance from a class centre is under 33 in RGB for every class except muted green (123, from three pale outliers). Nearest centre pairs: salmon–red 132, muted green–salmon 137, lime–muted green 145; purple's nearest is salmon at 181; cyan's nearest is muted green at 168; yellow's nearest is salmon at 142.
- Unlabelled check (greedy clustering, radius 30, of the palette-free mean RGBs): lime 525 at (15,240,7); purple 447 at (240,10,247); red 318 at (247,23,9); muted green 251 at (105,174,89) plus variants 8 at (121,176,97) and 7 at (79,191,69); salmon 173 at (228,106,104) plus 6 at (224,119,118); near-white 26 at (252,253,252) (not tags); cyan 20 at (5,180,204); yellow 4 at (249,232,61); smaller dark clusters (non-tags).
- Hue alone does not separate: salmon and red share hue ≈ 0, muted green and lime share hue ≈ 117. Saturation or value must separate them.
- A pale green outside the six classes: three tags measured about (132–175, 254–255, 128–132), val ≈ 1: `photo_5763@17-01-2026_23…` ('627.47'), `photo_5764@17-01-2026_23…` ('0.06199'), `photo_6103@17-05-2026_12…` ('0.3557'); their role is unknown (an unlabelled cluster of 2 at (141,252,137) is the same kind). They land in the muted-green class by the thresholds.
- The class ranges were derived by sampling the right-axis strips of the case images, then checked on all 1778 tags; they are the hand's own, self-labelled; the unlabelled clustering above is the independent check.

## 4. Determinism

- Case images: two full runs in separate processes gave byte-identical JSON, sha256 `33bad2f5d19a398b2a26e64890a5529ae87d9b47840feabbd05540f60baf3f56` for both (`c1.json`, `c2.json`). It holds tag texts, colour classes, boxes, y positions, ticks, fits and statuses.
- Whole export: two full runs (`all2.jsonl`, `all3.jsonl`) over all 466 images were identical in every field except the per-image seconds.
- An earlier pair of case-image runs (before the tick fit and the current-price y rule were added) was byte-identical too (sha256 `bbfb3afb…` then `cd2293d1…` after later changes); those earlier outputs are superseded.

## 5. Palette-free detection (architect 04's question)

The answer given: it finds the same tags as the colour pass, with a few extras and misses.

- Case images (111 colour-found tags): 110 matched; the one miss is the small 42 × 15 green tag in the third 8833 panel (x 1220, y 387). One box added: a white filled box (253,253,253), 62 × 45 at (275,245) in 8948.
- Whole export: colour 1778 tags, palette-free 1809 boxes; 1762 matched (matching by box overlap above 0.5), 16 colour-only, 47 free-only.
  - The 16 colour-only boxes are small or low contrast: 10 green, 4 muted green, 2 salmon (sizes include 40 × 15, 110 × 35, 40 × 20, 90 × 60, 110 × 60).
  - The 47 free-only boxes are non-tags: 26 near-white filled boxes (hand-drawn labels, text fraction about .4), 8 near-black, the rest dark chart annotations (browns, dark blues, dark greens); only 6 of the 47 reach the right 12% of the image.
  - The profile would see these as unmapped colours; OCR would also run on them unless the adapter limits detection to the axis columns.
- The shape rules (size, aspect, fill ratio) still matter; without them candles and zones qualify. They are shape priors, not a palette.
- Palette-free detection returns a mean RGB per box; colour mapping on the profile side works with ranges on saturation and value, not hue alone (see 3).
- Palette-free runtime is small (about 0.01 to 0.03 s per image).
- Tuning history that bears on a rebuild: gradient threshold 40, 120 and a raw (unblurred) image failed (JPEG chroma noise on purple and red fills breaks the flat region); a median blur of 5 plus threshold 200 and a 3 × 3 opening works.

## 6. Tick fit (navigator 03's doubtful-read rule)

- Case images: 27 of 28 axes have a fit (8833 has three axes; 8763 has only 3 ticks read and one is garbage). Ticks read per axis 3 to 14, median 7; rms median 0.31 px, max 0.81 px; max single residual 1.83 px; every fitted axis is linear; the fit used at least 3 ticks.
- Tolerance: 4 px (a choice made after seeing the case deviations, never tuned on the whole export).
  - Isolated tags (not stacked) deviate −3.15 to +0.67 px (n = 76), mean −1.34 px; the bias is a constant offset between box centre and label centre.
  - Price per pixel on the case axes runs from 6.4e-06 (8701) to 82.2 (8833).
  - Across the whole export 4 px is a median 0.29% of the tag price (p10 0.13%, p90 0.74%).
- Current-price tags need the first-line y rule (0.27 × box height); without it they fall 13–17 px off.
- Stacked tags: tags whose boxes abut are displaced by the chart, up to 64 px; strict, those correct tags come out doubtful (14 doubtful, 5 no-fit, 92 confirmed of the 111 case tags). The stack-aware variant confirms all 106 fitted case tags; its power on stacked tags is weak (it only checks that the deviation fits inside the neighbours' heights).
- Does it confirm every correct tag and reject every misread? No on both counts.
  - Rejection power, from every single-digit substitution of each correct isolated confirmed tag, whole export: place 0 (last digit) 12.4% rejected (1554 of 12546); place 1: 61.6% (7727 of 12546); place 2: 92.5% (11607 of 12546); place 3: 99.3% (12458 of 12542); places 4, 5, 6: 100% (8757 of 8757; 4059 of 4059; 405 of 405). On the case images alone: place 0 1%, place 1 24%, place 2 70%, place 3 96%, places 4 and up 100%. It guards the leading digits and cannot see an error in the last digit, nor reliably the one before it.
  - It also flags correct tags: three correct isolated reads sit just outside 4 px (4.09, 4.18, 4.25 px; one is the 8936 yellow 64,330.0); the clipped box in 5782 deviates 8 px; nine isolated current-price tags are off by 8–16 px, probably where the timer line was not read. At 5 px the three just-outside reads would be admitted and every leading-digit misread listed in 8 would still be rejected.
- Tick fit history that bears on a rebuild: the first fit was greedy drop-worst; it failed on 25 whole-export axes where one tick was misread with a big value (for example `140000` for 30.000, `4600` for 46.00, `2850` for 2.850; the decimal point lost) because the outlier pulls the least-squares line. Pairwise consensus fixed 24 of them; the trim step handles the case where all ticks are inliers of one pair's line but the least-squares residual still exceeds 2.5 px (8884's clipped first tick). Tick texts containing spaces are rejected (`40 000`, `10 000 0` had been parsed as 40000).

## 7. Whole export (466 distinct images through `SavedExportReader`)

- Images: 466, from the saved export in `reference/telegram-signals/ChatExport_2026-11-02_sample/` (576 messages, 470 photo messages; 466 distinct full-size paths). 457 images have at least one tag; 9 have none: `photo_5839@05-02-2026_…`, `photo_5847@23-03-2026_…`, `photo_5848@25-03-2026_…`, `photo_5849@25-03-2026_…`, `photo_6033@06-05-2026_…`, `photo_6034@07-05-2026_…`, `photo_6090@13-05-2026_…`, `photo_6130@28-05-2026_…`, `photo_6216@01-10-2026_…`. No image raised an error.
- Tags: 1778 found, all 1778 read as numbers. By class: green 535, purple 447, red 317, cyan 20, yellow 4, current salmon 182, current muted green 273.
- Strict rule: 1580 confirmed, 181 doubtful, 17 no fit. Of the 181 doubtful, 21 are isolated and 160 are stacked. Isolated tags: 1394 confirmed, 21 doubtful, 13 no fit. Stacked tags: 186 confirmed, 160 doubtful, 4 no fit.
- Stack-aware: 1739 confirmed, 22 doubtful (21 isolated, 1 stacked), 17 no fit.
- Tick fit: 460 of 464 axes have a fit; all linear; ticks read per axis median 8; rms median 0.35 px, max 1.28 px; at least 3 ticks used.
- Images with tags and no usable fit on any axis: **4** (two with fewer than 3 ticks read, two with ticks read but no clean fit). Images with tags and at least one axis lacking a fit: 4. Plus the 9 tagless images above (nothing to fit). Image ids from the earlier version of the fit that still fail: `photo_5811@29-01-2026_16…` (8763; 3 ticks, one garbage), `photo_5830@02-02-2026_22…` (2 ticks), `photo_5986@21-04-2026_18…` (2 ticks), `photo_6085@12-05-2026_23-32-58` (ticks 0.5, 0.4, 0.3, 0.25 at y 33.5, 327.5, 634.5, 780.25, inconsistent).
- Isolated-tag deviation: median −1.15 px, p5 −2.53, p95 +0.17; |deviation| over 3 px for 39 tags, over 4 px for 21, over 5 px for 18.
- Total time: 673.9 s of image time for 466 images in one process (second run 668.7 s). Per image: mean 1.45 s, median 1.46 s, max 4.26 s. The first run, before the tick-fit changes, took 675.8 s with 27 images without a fit.

## 8. Doubtful sample

Seven of the 21 isolated doubtful tags are real OCR misreads the fit caught (checked by eye on crops):

| Image (`photo_…jpg`) | Class | OCR | True | Fit |
|---|---|---|---|---|
| 5887@12-04-2026_21-20-39 | green | `0.997` | `0.3997` | 0.39949 |
| 5900@14-04-2026_23-40-23 | green | `0.39939` | `0.3939` | 0.39359 |
| 5961@18-04-2026_18-19-42 | red | `66800` | `0.0899` | 0.08989 |
| 6109@19-05-2026_16-17-36 | green | `5` | `0.4829` | 0.48197 |
| 6152@06-09-2026_17-48-20 | green | `00.666` | `999.00` | 996.2 |
| 6170@20-09-2026_22-37-40 | green | `1` | `0.20100` | 0.20076 |
| 6201@25-09-2026_19-07-07 | green | `107` | `0.30177` | 0.3012 |

Other isolated doubtful tags (by image and OCR text, fit price in brackets, deviation in px):

- Plausibly correct, a few pixels over tolerance: 5782 green `2.299` (2.2505, −8.16, the box is clipped at its top); 5889 green `0.0235` (0.023439, −5.82); 5911 green `4.491` (4.5165, +4.18); 5946 yellow `64,330.0` (64244, −4.25); 6193 green `0.002079` (0.0020751, −4.09).
- Current-price tags, 8–16 px off (their y is unreliable): 5791 salmon `2.087` (2.0529, −15.3); 5840 salmon `70,784.6` (69414, −9.5); 5880 muted green `0.0851` (0.083895, −15.93); 5883 salmon `2.456` (2.4449, −15.46); 5902 salmon `78.82` (78.339, −15.62); 5913 salmon `0.1965` (0.19546, −8.78); 5914 muted green `7.044` (6.967, −16.44); 5918 salmon `22.84` (22.719, −16.23); 6026 muted green `37.03` (36.779, −15.45).

Stacked doubtful samples, all correct tags displaced by the chart (strict says doubtful, stack-aware confirms): 5761 purple `12.160` (fit 11.115, −57.33); 5802 purple `0.16770` (0.15654, −35.27; this is 8753); 5850 purple `2,045.00` (1893.1, −36.37; 8833); 5893 purple `1.575` (1.5187, −36.33); 5948 purple `0.4268` (0.43445, +32.9); 6004 purple `0.001836` (0.0017613, −62.96); 6035 green `6.08380` (6.0444, −46.96); 6067 purple `0.13070` (0.12773, −19.45); 6116 current muted green `49.23` (48.668, −15.38); 6141 purple `11.921` (11.051, −65.79); 6162 purple `0.008180` (0.0076289, −37.31); 6197 green `23.88` (24.245, +18.2).

The one stacked doubtful the stack-aware rule also doubts: 5961 purple `0.5590` (fit 0.3586, −687.2): a real misread.

## 9. Stale tags in the cited images (razor's question)

"Stale" means a tag the case does not read. Case files are under `reference/telegram-signals/cases/`.

| Image | Class and tag | What the case expects |
|---|---|---|
| 8779 (`bnb_l_19.json`) | red 715.10, the only red | The stop element is not filled: `stop: none` plus a `stop` uncertainty. The basis says the red 715.10 lies above both added levels, so it cannot be their stop, and the message gives no stop. The case expects no different value. |
| 8779 | purple 950.80, the only purple | Nothing. It is the deal's existing entry; the case expects entries only from the cyan 706.70 and 510.80 (cyan, O18). |
| 9227 (`bnb_l_19.json`) | cyan 706.70, the only cyan | Nothing from cyan. The stop element is filled from the lone red 715.10 (triggered, `stop` uncertainty because the announcement lies before the export): the same tag 8779 refuses to read. |
| 8936 (`btc_l_22__btc_l_23.json`) | cyan 69,240.0, the only cyan | Nothing. The take is the green 77690 and the breakeven stop is the yellow 64330; 8936 has no red tag. |
| 8804 (same file) | cyan 81,770.0 and 69,240.0, two tags | Nothing, they are another deal's pendings ("drawn pendings of btc_l_23"); entries come from the two yellow lines; stop `none` (no stop in channel, O26); no red tag. |

- A rule "red is the stop" would fill 8779's stop wrongly. The class alone cannot decide: the same red 715.10 is read in 9227 and refused in 8779.
- Other lone purple tags that a take-level change does not read (the deal's own entry): 8757 (32.730), 8763 (0.01871), 8793 (106.80), 9111 (0.4310), 8792 (1.5190), 8948 (0.3955).
- 8948: two greens, 0.4834 and a crossed 0.4385; the case reads only 0.4834 (arrow-marked; the crossed one is ticked).

## Scripts, rerun, and what each holds

All in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ocr/` (session-bound; see the note above). Run from that directory with `venv/bin/python -I <script>`; the venv is built by `/opt/homebrew/bin/python3.12 -m venv venv` and `venv/bin/pip install rapidocr onnxruntime pillow numpy`.

- `run_cases.py OUT.json TIMES.json` — the case images through detection, OCR, tick fit and confirmation; the files used were `c1.json` and `ct1.json` (and `c2.json`, `ct2.json` for the determinism check).
- `evaluate.py CASES.json TIMES.json` — per-class exact match, failure kinds, current-price tags, tick-fit statistics, stacked-tag deviations, status counts, tolerance, the digit-place test, time.
- `report_cases.py CASES.json TIMES.json` — the per-image listing in section 1.
- `stale.py CASES.json` — the stale-tag listing behind section 9.
- `run_all.py OUT.jsonl` — every distinct photo of the export through `SavedExportReader` (the `analyst` package on `sys.path`), with the colour pass, OCR, tick fit and the palette-free detector; one JSON line per image with its wall time. Files used: `all1.jsonl` (first version; the old greedy fit), `all2.jsonl` and `all3.jsonl` (final; byte-identical apart from seconds). About 11 minutes per run; run it in the background.
- `analyze_all.py ALL.jsonl` — whole-export summary: counts, statuses, no-fit images, deviations, the doubtful sample, palette-free against colour, measured colours, unlabelled clusters. `analyze_extra.py ALL.jsonl` — digit-place rejection over the whole export, the tolerance as a fraction of price, current-green outliers, free-only boxes' position.
- `cmp_free.py` — palette-free against colour on the case images.
- `cropviz.py ALL.jsonl OUT.png IMGSUBSTR:TEXT …` — tag crops upscaled 4×, stacked, to check a read by eye.
- Library modules: `tags.py`, `free.py`, `ocrtag.py`, `chartread.py`, `expected.py` (homes in the table at the top). `pipeline.py` is the superseded first, tags-only version.
- Output files kept: `c1.json`, `c2.json`, `ct1.json`, `ct2.json`, `all1.jsonl`, `all2.jsonl`, `all3.jsonl`, `crops1.png`.

## Judgment calls the round did not pin (the head should know)

- The expected-tag mapping by role and colour (above) is the hand's own, including the 8936 breakeven stop as yellow and the exclusion of the 8936 partial take (no price in the case).
- The current-price tag's y rule (first line of a two-line box) and the stacks (gap 3 px) were added to make the doubtful rule usable; they are heuristics measured on this export only.
- The 4 px tolerance was set once, from the case-image deviations (max −3.15 px), and applied to the whole export without tuning.
- `opencv-python-headless` is a transitive dependency of `rapidocr`; the spike used it directly (the request named Pillow and numpy).
- A first full run (`all1.jsonl`) was made with the older greedy tick fit and is superseded; every figure above is from `all2.jsonl`/`all3.jsonl` and the final `c1.json`.
- The first detection pass missed tags stacked against a current-price tag and the 8833 panels; that was a defect of the spike's early union-mask pass, fixed (per-class masks and a lower aspect limit for current-price boxes) before any number above was taken.

## How the knowledge was got, and what lies in no file

- The measurement method is the scripts above and the thresholds in the table at the top; the images were also viewed by eye (the 9111 crop, 8700, 8833, 8804, 8720, 8763 and the doubtful crops in `crops1.png`) to confirm the reads and the displaced-tag geometry.
- The user's words and the owner's constraint: `### N1` of `reference/telegram-signals/owner-answers.md` ("ocr - должен полностью на питоне работать внутри сервиса") is the constraint the spike tests; the spike answers it positively for tag reading: RapidOCR runs offline with bundled models, no network.
- The coordinator's additions, verbatim in intent: the razor's two points (determinism; stale tag), architect 04's question (palette-free detection, mean RGB, profile-side mapping), navigator 03's rule (OCR the tick labels, fit y against price, treat a tag as confirmed only when its OCR price agrees with the fitted price within a few pixels' worth of price; a tag the fit does not confirm is doubtful and never becomes a price).
- Nothing in this snapshot is a verdict about Phase 5; the findings are for the head and the peers to decide on.
