# OCR stack spike — task 010 grounding (manager, 2026-11-29 20:55 tick)

Owner's word (2026-11-29): OCR is fully Python, in-service, no external
vision APIs. Candidates were RapidOCR/onnxruntime, PaddleOCR, EasyOCR.
PaddleOCR needs the Paddle framework (heavy, GPU-oriented); EasyOCR
pulls PyTorch (~GB). **Choice: RapidOCR via `rapidocr-onnxruntime`** —
pure onnxruntime CPU inference, bundled models, no framework, and the
spike below reads the channel's price labels at score ≥0.96.

## Provenance (spike venv, NOT the repo)

- venv: `~/.hermes/cache/scratch/ocr-spike-venv` (Python 3.12) and
  `ocr-spike-py314` (Python 3.14) — **the full stack installs and runs
  under both**; repo `requires-python = ">=3.12"` stays valid, no pin.
- Versions: rapidocr-onnxruntime 1.4.4, onnxruntime 1.32.0,
  opencv-python 5.1.0.95 (transitive, never imported by us), pillow
  13.0.0, numpy 2.5.5, pyclipper 1.4.0, shapely 2.2.0.
- Bundled models (inside the wheel, no network at run time):
  ch_PP-OCRv4_det_infer.onnx (4.7 MB), ch_PP-OCRv4_rec_infer.onnx
  (10.9 MB), ch_ppocr_mobile_v2.0_cls_infer.onnx (0.6 MB).
- Perf on this host (CPU): 1.5–2.4 s per chart full-image OCR;
  470 corpus photos ≈ 10–15 min one-off run. Acceptable.
- Spike scripts: `~/.hermes/cache/scratch/ocr_spike{,2,3}.py`
  (workspace-local, disposable).

## Evidence — sample chart 8700 (photo_5759@05-01-2026_20-21-32.jpg, 1280×1022)

Full-image OCR read EVERY axis price at score 0.98–1.00. The signal
label boxes (dominant saturated color inside the OCR box region):

| y     | text       | dominant RGB | hue° | meaning |
|-------|-----------|--------------|------|---------|
| 132   | 0.008815  | (0,255,0)    | 120  | TP green |
| 416/440 | 0.006747 + 09:39:12 | (223,88,84) | 1.7 | current-price + timer (DECOY) |
| 483   | 0.006244  | (255,0,255)  | 300  | entry purple |
| 828   | 0.003720  | (255,17,0)   | 4.0  | stop red |

## Evidence — sample chart 8779 (photo_5825@31-01-2026_23-06-07.jpg, 980×991)

| y     | text       | dominant RGB | hue° | meaning |
|-------|-----------|--------------|------|---------|
| 89/102 | 960-00 (0.79) / 950.80 (1.00) | (255,0,255) | 300 | purple box (ghost double-read — see below) |
| 369/398/426 | 793.85 / 06:54:4 / 760.00 | (238,83,79) | 1.5 | current-price cluster (DECOY) |
| 500   | 715.10    | (255,17,0)   | 4.0  | red box |
| 535   | 706.70    | (0,190,218)  | 187  | cyan extra-buy |
| 846   | 510.80    | (0,189,211)  | 187  | cyan extra-buy |

NEW vs the 20:23 census: 8779's chart also carries a purple box
(950.80) and a red box (715.10) besides the two cyan extra-buys —
likely other deals' levels. The reader returns ALL as candidates; the
profile's color-role alignment already handles it (cyan fills
extra_buy only; a red candidate never fills the take level — fact role
beats color). 8779's own take fact will get `no_chart_candidate`
(green): a reading point for the owner at acceptance.

## Validated provider algorithm (spec 010 Part A)

1. Full-image OCR once per photo (RapidOCR path mode) — crop-OCR was
   tried (spike 2) and misread the same texts the full image reads
   perfectly; positions + full image win.
2. For each OCR text box in the right-axis strip (x ≥ 0.8·w): compute
   the dominant saturated color of the box region (sat > 0.45, val >
   0.25). No saturated color → plain white-on-black axis text → drop.
3. Classify by hue bucket + saturation: purple ≈ (255,0,255) entry /
   green ≈ (0,255,0) take / red ≈ (255,17,0) stop / cyan ≈ (0,190,218)
   extra_buy. Buckets, not exact RGB — JPEG and theme drift.
4. Reject decoys: the current-price cluster — hue ≈ 1.5 vs stop 4.0,
   saturation ≈ 0.67 vs stop ≈ 1.0, AND a `\d{2}:\d{2}:\d{2}` timer
   text in the stack (two discriminators, use both); dotted pivot
   R1–R4/S1–S4 labels sit mid-canvas, never in the right-axis strip
   (strip membership already excludes them).
5. Merge OCR boxes into colored bands by y-overlap; keep the
   highest-score text as `price_text`; a second ≥0.7-score text in the
   same band rides the line's `note` verbatim (the 960-00/950.80 ghost
   case).
6. Parse `price` conservatively: strip digit-group separators
   (`1,000.00` → 1000.0; `960-00` → 960.0); any parse failure keeps
   price None with the verbatim text in `note` — never a guess.

## Pitfalls recorded

- Pad-bleed (spike 3): sampling the box region with a ±3 px pad
  pollutes neighbors with the adjacent box's color (680.00/520.00 read
  as cyan). Classify the OCR box region WITHOUT padding, or require a
  minimum colored-pixel fraction inside the exact box.
- `rapidocr_onnxruntime` ships no type stubs → pyright strict will
  flag the import; the adapter module must isolate it (import-ignore
  with a recorded pyright override in pyproject, everything else
  stays strict).
- opencv-python arrives transitively (rapidocr needs it) but is never
  imported by our code — no typing surface.
- Full-image OCR ALSO returns the axis text and pivot labels; the
  color+strip filter is what makes candidates signal-only.
