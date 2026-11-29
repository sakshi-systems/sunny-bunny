# OCR composition — corpus-wide run record (011 grounding, manager)

Run: 2026-11-29 ~21:50 UTC, driver tick 21:27. Manager-run grounding
for task 011 (spec 010 Part B); numbers below are MEASURED on
hermes/build @ 4be22f7 (task 010 integrated), not estimated.

## Stack (from NOTES-ocr-spike.md, unchanged)

RapidOCR (rapidocr-onnxruntime 1.4.4 / onnxruntime 1.32.0, bundled
PP-OCRv4, CPU), pillow 13.0.0, numpy 2.5.5. Reader:
`analyst.adapters.chart_ocr.RapidOcrChartReader`.

## Method

Full composition `read_export → parse_all(chart_reader=…) →
DealLedger.build → project → serialize` over the 576-observation
corpus (ChatExport_2026-11-02_sample), twice: baseline with no
reader, probe with the real reader and photo hrefs resolved against
the export dir (the path-resolution rule task 011 must wire — see
the integration finding below). Scratch scripts (not versioned):
task011_corpus_run_real.py, task011_probe_paths.py, diff detail
task011-diff-detail.json.

## Results

- changed serialized lines: **294 of 576** — every one has ≥1 filled
  chart level. Honest sub-split (corrected at 011 integration; the
  original "212 price-only / 78 price+notes" buckets did not sum to
  294 even internally): 78 lines retire wire gap notes
  (signal_price_none / level-on-chart-family, always together with
  the fill), 215 lines change only local content (the `chart_price`
  provenance note + level prices), 1 line is a pure price-slot
  change.
- event keys changed: signal_price 290, local 296, wire_notes 78.
- events invariant: 689 events, kind tallies identical baseline vs
  probe (evidence-only change held).
- ledger invariant: 190 deals, 174 closed / 16 open (8 active +
  8 announced) — identical baseline vs probe.
- fact flags, baseline → probe: level_on_chart 425 → 130;
  chart_price 297 (fills); no_chart_candidate 87;
  chart_ambiguous_candidates 20; chart_alignment_by_price_order 4;
  chart_authoritative 5 (unchanged); ambiguous_ticker 35 (unchanged);
  time_interpolated 399 (unchanged).
- fills: 297 chart levels priced (mostly single entry fills; takes
  8756 0.5151/0.5451, 8757 36685/39590, 8795 2364.79, 8931 0.02455;
  stop 9227 715.1; full list in the scratch diff detail).
- readings census (384 unique photos read — exactly the photo
  messages whose facts nominate on-chart levels): 1278 candidate
  lines — purple 375 / green 637 / red 252 / cyan 14; 20 lines
  price=None; 0 images with notes; 0 charts with no lines.
- Spot checks vs the spike tables: 8700 entry fill 0.006244 ✓.
- Contracts: default path (no reader) sha256
  10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a
  (576 lines, byte-identical — re-verified this tick); probe
  (--charts path, B1 only, no doubt notes) sha256
  00f1830a1c5c7f9f0ce16dbecfc752181eadf7fdccb00673645ffea9908481b3,
  saved scratch task011-probe-output.jsonl. The FINAL --charts
  contract (with B2 doubt notes) is pinned at 011 integration.

## 011 integration record (22:37 driver tick, manager)

- Delivered: `hermes/task-011-ocr-composition` @ bcbb319 (branch push
  22:34, the 004–010 curl-death pattern — no response file);
  cherry-picked linear (author Musafir preserved) → **1531f6a** on
  hermes/build. Gates (worktree /tmp/wt011): pyright "0 errors, 0
  warnings, 0 informations", ruff "All checks passed!", pytest
  **"253 passed in 15.60s"** (14 new tests).
- Independent verification (scratch check_task011.py, 22/22 ALL PASS;
  first run 18/22 — all four fails adjudicated as check/spec
  artifacts, delivery correct, script corrected):
  - default path 576 lines, sha256 `10bc3932…` byte-identical ✓;
  - `--charts` 576 lines, **sha256
    aaf9399a0b71ca8e18939dd91cc773611128cb3546812c2c56f10deae0a7d85b**
    — THE pinned final contract (B1+B2 through the real CLI);
  - B1 reproduced exactly vs this probe file: 294 changed lines
    (78/215/1 split above), event-key deltas 290/296/78, every
    changed line has ≥1 filled level;
  - B2 delta final-vs-probe: 62 lines, ONLY local.notes change, 74
    gained notes, all closed-set doubt flags verbatim;
  - invariance: 689 events, kind and no-signal tallies identical,
    one-of everywhere, bulk closures 8712→2 / 9277→82;
  - spot checks: 8700 deferred_entry signal_price "0.006244" with
    signal_price_none retired; 8779 `chart_ambiguous_candidates:
    706.70, 510.80` verbatim on the extra_buy event, price stays
    None; takes 8756/8757/8795/8931 all filled per the table.
- Recording corrections (manager's own grounding notes, not delivery
  defects): (a) the 212/78 sub-buckets above; (b) "stop 9227 715.1"
  is a FACT-level fill only — 9227's exit event carries no levels
  (007 projection design for that exit class), so 715.1 appears
  nowhere in the serialized output; fact-level fill inherited-verified
  via the manager's run log + code identity (profiles/, channel/,
  chart_ocr, export_html byte-identical 4be22f7→1531f6a, reader
  deterministic). Reading point for the owner at acceptance.
- Fact-flag counts 87/20/4 hold at fact level (code-identity
  inheritance); at EVENT level the per-event dedup collapses
  no_chart_candidate to 50 event-notes (a fact with several unfilled
  levels carries the flag several times; the event notes it once) —
  spec 011 B2 wording "deduped", delivered as specified.
- Product roadmap Phase 5 (chart evidence) is COMPLETE; the composed
  local path now reads text + charts end-to-end through the CLI.

## Integration finding (measured, must be wired in 011)

`SourceObservation.photo_paths` are export-RELATIVE hrefs;
`parse_all` passes them to the reader unresolved. Run through the
CLI (cwd ≠ export dir) every read fails SILENTLY: 384 reads, all
empty, note "unreadable image: FileNotFoundError", serialized output
byte-identical to the default path. The 010 tests pass absolute
paths, so nothing caught it. Task 011 resolves photo hrefs against
the export dir at the composition boundary (CLI-side path-resolving
reader wrapper; the profile stays path-agnostic).

## Doubt visibility (design decision, 011 Part B2)

Unfilled chart levels are honest in the wire output already
(`price: null`, `on_chart: true`, local note `level_on_chart`) — but
the REASON (no candidate / ambiguous candidates / unreadable /
paired-by-order) stays fact-level and invisible in the serialized
events; e.g. 8779's two cyan candidates (706.70 / 510.80) appear
nowhere in its JSON line. Part B2 appends the fact's chart-doubt
flags (verbatim uncertainty strings) to the event's `local.notes` —
local extension only, wire shape untouched, default path untouched.
