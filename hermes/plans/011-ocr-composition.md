# Task 011 — OCR composition: path resolution, CLI wiring, doubt notes (spec 010 Part B)

Product roadmap Phase 5 part 3 (final). Base: hermes/build @ 4be22f7
(task 010 integrated). Grounding: `hermes/NOTES-ocr-composition.md`
(manager corpus run, MEASURED numbers — read it first) and
`hermes/NOTES-ocr-spike.md`.

## Scope (one musafir task, 45–60 min)

Wire the real OCR reader into the composed local path and surface
chart-read doubt in the serialized output. Three parts, all small.

## Part B1 — path resolution + CLI wiring

### B1.1 Path-resolving reader wrapper

- Measured finding (NOTES-ocr-composition.md): photo hrefs are
  export-RELATIVE; `parse_all` passes them unresolved, and through
  the CLI every read fails silently (empty reading, "unreadable
  image: FileNotFoundError") — the reader never sees a real file.
- Add a small wrapper (placement: `adapters/chart_ocr.py` or the CLI
  module — your call, record the choice in the docstring) that
  implements `ChartReader` and resolves: `image_path` relative →
  `base_dir / image_path`; absolute → unchanged. `base_dir` = the
  export directory. Nonexistent resolved path → delegate to the
  inner reader as-is (its graceful empty-reading behavior stands).
- The profile (`parse_all`) is NOT changed — path-agnostic per the
  009 seam; the memo keys stay whatever the profile passes.

### B1.2 CLI flag

- `analyst events <export_dir> [--limit N] [--charts]`.
  Without `--charts`: the reader is never constructed — the default
  path is byte-identical (hard contract: sha256
  `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a`,
  576 lines).
  With `--charts`: `TradersTeamTextProfile().parse_all(observations,
  chart_reader=<wrapper(RapidOcrChartReader(), export_dir)>)`; the
  rest of the composition is unchanged.
- `--limit` semantics unchanged (caps PRINTED lines only).

## Part B2 — chart-read doubt in `local.notes`

- Today an unfilled chart level is honest but mute about the reason
  (8779: price null, on_chart true, note `level_on_chart`; the two
  cyan candidates 706.70 / 510.80 appear nowhere in its line).
- Projection change (minimal): when building an event from a fact,
  append the fact's chart-doubt uncertainty flags to the event's
  `local.notes`, verbatim and in fact order, deduped:
  `no_chart_candidate`, `chart_ambiguous_candidates: <listing>`,
  `chart_price_unreadable: <provider note>`,
  `chart_alignment_by_price_order`. These strings are the exact
  fact-uncertainty values (constants in `domain/channel/facts.py`;
  the ambiguous listing carries the candidate price texts verbatim).
  Do NOT touch wire_notes, wire shapes, event kinds, or
  classification; do NOT add notes to facts (they already exist).
- Default path: these flags only exist when a reader is wired —
  no-reader output is untouched (contract above holds).
- Expected corpus tallies (measured, B1-only probe + B2 on top):
  events invariant 689 (identical kinds), ledger invariant
  (190 deals, 174 closed / 16 open); 294 lines change on fills
  (signal_price 290, local 296, wire_notes 78 — gap notes retired
  where prices fill); fact flags with doubt: no_chart_candidate 87,
  chart_ambiguous_candidates 20, chart_alignment_by_price_order 4;
  B2 adds local notes on the events of exactly those facts (some
  already among the 294 — 8756/8757/8795 carry the alignment flag).
  Spot checks: 8700 entry fill 0.006244 (wire_notes loses
  `signal_price_none`); 8779 line gains the two cyan candidates
  verbatim in local.notes on its extra_buy event; 9227 stop 715.1.

## Part B3 — tests

- Wrapper unit tests (fixture inner reader, tmp_path files):
  relative resolves against base, absolute passes through, missing
  file delegates (inner reader's answer).
- CLI wiring tests (tmp export with a photo href, monkeypatched
  reader class): `--charts` constructs the reader and calls
  read_chart with the RESOLVED path; without `--charts` read_chart is
  never called and output equals the no-reader run.
- B2 projection tests: fact with `no_chart_candidate` → event
  local.notes contains it; fact with ambiguous candidates → listing
  verbatim; fact with no doubt flags → local.notes unchanged; a
  filled level still swaps level_on_chart→chart_price per 009.
- NO full-corpus OCR test in pytest (15 min run — integrator-only);
  real-photo skipif tests from 010 already cover the reader itself.
- Gates green as always (pyright strict — the wrapper is typed; no
  new stub issues).

## Non-goals (hard)

- No reader/OCR changes (010's module is consumed as-is).
- No profile/parse_all signature changes; no fact-model changes.
- No wire_notes/wire-shape changes; no classification changes.
- No second price history, no caching, no network.
- No corpus run in the test suite.

## Integrator checks (manager, at 011 landing)

1. Gates (fresh worktree, uv sync): pyright 0/0/0, ruff, pytest -q.
2. Default path: `analyst events` sha256 pinned 10bc3932… (576 lines).
3. `analyst events --charts`: full run against the corpus — event
   and ledger invariance, the 294-fill delta per the notes, B2
   local-notes on the 87/20/4 doubt facts, 8700/8779/9227 spot
   checks; final sha pinned and recorded in NOTES-ocr-composition.md
   (the run is the manager's, ~8 min).
4. Task size honored (≤ 60 min expected).

## Expected size

~80–120 lines wrapper+CLI+projection note mapping + ~150–250 lines
tests. Fits the cap.
