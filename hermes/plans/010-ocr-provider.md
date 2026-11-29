# Task 010 — real OCR provider on the chart-evidence seam (Part A: provider only)

Product roadmap Phase 5 part 2. Base: hermes/build @ 4944bf9 (009
seam landed). Grounding: `hermes/NOTES-ocr-spike.md` (stack spike,
2026-11-29 20:55 tick — read it first; every color, score and decoy
discriminator below is measured there, not guessed).

## Scope (Part A ONLY — one musafir task, 45–60 min)

Implement `RapidOcrChartReader`: the concrete `ChartReader` from
`src/analyst/domain/channel/chart.py`. NO corpus-wide run, NO CLI
wiring, NO projection changes — those are task 011 (Part B).

## Part A — the provider

### A1. New module `src/analyst/adapters/chart_ocr.py`

- Class `RapidOcrChartReader` implementing the `ChartReader`
  protocol: `read_chart(image_path: Path) -> ChartReading`.
- Pure and stateless per the protocol: construct the RapidOCR engine
  once in `__init__` (module-level lazy singleton is fine too);
  repeated calls with the same path return equal readings.
- Algorithm (spike-validated, see NOTES-ocr-spike.md):
  1. Full-image OCR once: `engine(str(path))`.
  2. Consider OCR boxes whose center x ≥ 0.8 · image width (the
     right price-axis strip).
  3. Per box: dominant saturated color of the OCR box region WITHOUT
     padding (sat > 0.45, val > 0.25; count exact pixels inside the
     box polygon's bounding rect). No saturated color → drop (plain
     axis text).
  4. Hue-bucket classification (buckets, not exact RGB): purple
     (255–330°), green (70–170°), cyan (170–200°), red (≤8° or ≥345°
     with saturation ≥ 0.9). Anything else (e.g. orange 15–70°) → not
     a signal line: drop, never a candidate.
  5. Decoy rejection — the current-price cluster: a red-bucket box
     with saturation < 0.85 OR a text matching `\d{1,2}:\d{2}:\d{2}`
     inside the same y-band stack is the current price/timer: drop.
     (Both discriminators measured: salmon (238,83,79) hue 1.5°,
     sat 0.67; stop red (255,17,0) hue 4.0°, sat 1.0.)
  6. Band merge: boxes of the same bucket whose y-ranges overlap or
     sit within 3 px form one band (the ghost double-read case:
     «960-00» 0.79 + «950.80» 1.00 in one purple band). Per band keep
     the highest-score text as `price_text`; any other text in the
     band with score ≥ 0.7 rides the line's `note` verbatim.
  7. Price parse, conservative: strip digit-group separators —
     `^\d{1,3}([,.\-]\d{3})+(\.\d{1,4})?$` (e.g. `1,000.00`) strips
     groups and keeps the decimals; otherwise the LAST of `.`/`,`/`-`
     between digits is the decimal separator (`960-00` → 960.0,
     `0.008815` → 0.008815). Parse failure or empty → price None and
     the verbatim text in `note` — NEVER a guess.
  8. Return `ChartReading(lines, notes)`: image-level doubt (e.g. no
     OCR boxes at all in the strip, unreadable image) rides `notes`
     verbatim; a chart with no signal lines returns an empty reading,
     not an error.
- Types: `rapidocr_onnxruntime` ships no stubs — isolate the import
  behind `# pyright: reportMissingTypeStubs=false` scoping or a
  `[tool.pyright]` diagnostic override for that module in
  `pyproject.toml` (record the choice in the module docstring); all
  other code stays strict-clean. cv2 is a transitive dep — never
  import it.

### A2. Dependencies (`pyproject.toml` + lock)

Add to the project deps: `rapidocr-onnxruntime`, `pillow`, `numpy`
(versions as pinned by the spike: 1.4.4 / 13.0.0 / 2.5.5 or newer
resolving; `uv add`). Python >= 3.12 unchanged — the spike verified
install + run under 3.12 AND 3.14. No other dep changes.

### A3. Tests `tests/test_chart_ocr.py`

- Real-photo tests, gated: `pytest.mark.skipif` on the two sample
  photos (`~/inbox/corpus/ChatExport_2026-11-02_sample/photos/
  photo_5759@05-01-2026_20-21-32.jpg`, `photo_5825@31-01-2026_23-06-07.jpg`)
  — on this host they exist, so the suite runs them:
  - 8700 → exactly 3 lines: purple 0.006244, green 0.008815, red
    0.003720; NO salmon/current-price line (0.006747 must not
    appear); no plain-axis prices as candidates.
  - 8779 → purple 950.80 (band-merged, the «960-00» ghost rides the
    note or is gone), red 715.10, cyan 706.70, cyan 510.80; NO
    current-price 793.85; no timer text anywhere.
  - determinism: two calls → equal ChartReading.
- Synthetic-image tests (portable, no corpus): draw a small black
  canvas with PIL, a colored horizontal line ending in a colored
  rectangle, white price text inside (a system TTF via
  `ImageFont.truetype` — skipif no font). Cases: one purple line
  (price read), a salmon two-line box with timer (rejected), plain
  white axis text (dropped), a comma-group price `1,000.00`
  (parsed 1000.0), an unreadable text (price None + note). Font
  fallback: if no truetype font exists, keep the parse-unit tests
  (pure functions) — they need no image.
- Keep the module's classification/parse helpers pure functions
  (arrays in, `ChartLine`s out) so the parse rules test without OCR.

## Integrator checks (manager, at 010 landing)

1. Gates green (pyright 0/0/0, ruff, pytest -q — quote the last line).
2. Default-path regression: `analyst events` on the corpus WITHOUT a
   reader stays byte-identical, sha256
   `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a`
   (576 lines).
3. Spot-run the provider on the two sample photos myself; expect the
   NOTES-ocr-spike.md tables (same lines, prices, decoys dropped).
4. `uv run pytest` runs the real-photo tests (host has the corpus);
   CI-portable via skipif.

## Non-goals (hard)

- NO corpus-wide run, NO per-message delta, NO CLI flag or wiring —
  task 011 (Part B) on this same spec's tail.
- NO projection/facts/ledger changes; the 009 seam is consumed as-is.
- No image writes, no caching to disk, no network (models bundle in
  the wheel).
- No second price history — chart prices are per-message evidence
  through the seam, never stored.

## Expected size

~200–300 lines module + ~200–300 lines tests. Fits the 45–60 min cap.
