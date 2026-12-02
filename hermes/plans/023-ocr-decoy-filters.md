# Task 023 — O24(b) fix: OCR decoy filters — timer/axis leaks

**Status: FINAL (2026-12-02 ~08:20, the 07:25 driver tick — drafted AND
finalized in one chunk on the landed-022 HEAD 77d63a1; nothing else in
flight).** Every number measured THIS tick with scratch probes
o23_probeA/A2/B/B2/C/C2/D on the code tree 77d63a1 (022 integrated this cycle:
gates 432 passed, the zero-delta contract verified — default pin
`8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606` and
--charts pin
`ab347df4a1de4064ba19892eeb4b8e406aa7b467576ac347e17c3cb4ebfb7cd1`
BOTH reproduced byte-identical on the integrated tree BEFORE this
spec's measurements). The owner RESUMED the mission this morning
(«снимайся с паузы, продолжаем», 07:24:55); the pause had held task
022's delivery un-integrated on origin since 06:26:33.

**This task's contract: the default path is byte-identical (no reader
without --charts); the --charts pin MOVES by design — the timer leaks
the ruling names are caught at the reader, and the count mismatches
they caused dissolve.**

## Ruling (ORACLE O24, the chart-parse-quality clause — read ORACLE.md first)

- **Chart parse quality is a separate axis**: OCR noise (leaked timer
  and axis texts, 8763/8792/9111) must be CAUGHT by the reader —
  extend the decoy filters; what slips through is flagged
  (chart_doubt) and never silently overrides text. A bad parse loses
  to text, always.
- The 018 scope ruling stands: count arbitration is the «по … линиям»
  cyan-zone family ONLY; O24(b) is PARSE QUALITY (what the reader
  offers as candidates), never new arbitration.
- O24(a) (task 022, landed): text cancels are text-authoritative and
  binding — no interaction with this task (the chart never arbitrates
  cancels either way).

## Measured corpus facts (probes o23_probeA/A2/B/C, tree 77d63a1)

1. **The defect mechanism** (probe A, single-photo reads — seconds per
   photo, the skill's single-case probe pattern):

   A timer text's bounding rect sits ON a signal-colored horizontal
   line at the right edge → `dominant_color` classifies it (GREEN at
   every measured site; colored fraction 0.56–0.63 ≥ the 0.5 gate) →
   it survives every gate today → a candidate: its own band (price
   None, note = the timer text) or a band ghost on a real line. The
   existing timer machinery (`_TIMER_RE` + the `timers` list,
   chart_ocr.py classify_boxes) feeds ONLY the red decoy belt
   (`_is_decoy`) — a green/cyan/purple-classified timer passes
   untouched. A timer text never parses as a price
   (`parse_price_text("13:18:30")` → None: `:` is not a separator), so
   it can only ever pollute candidate COUNTS and lists — never a
   price fill by itself.

2. **The ruling's named sites** (probe A raw boxes + probe A2 today's
   serialized shapes):

   | site | timer | classification | today's shape | post-fix shape |
   |------|-------|----------------|---------------|----------------|
   | 8763 | «13:18:30» y=[179,194] | green, frac 0.63 | own green line; take split 2 levels vs 3 candidates → ambiguous «0.02449, 0.02287, 13:18:30» | 2 candidates = 2 levels → 1:1 fill, both takes gain prices (0.02287, 0.02449) |
   | 8792 | «07:39:30» y=[320,345] | green, frac 0.62 | own green line; 2 levels vs 4 candidates → ambiguous «1.9930, 1.7880, 1.6509, 07:39:30» | 3 candidates > 2 levels → STILL ambiguous, candidates lose the timer |
   | 9111 | «01:37:45» y=[215,232] | green, frac 0.56 | own green line; 1 level vs 2 candidates → ambiguous «0.5644, 01:37:45» | 1 candidate = 1 level → 1:1 fill, the take gains 0.5644 |
   | 8776 | «03:06:11» y=[388,416] | green, frac 0.62 | band GHOST on the real «0.19304» line (1 px gap merges); the EVENT is unaffected (candidates list line price_texts only) | byte-identical GUARD (the line's note loses the ghost; nothing surfaces) |

   Site readings today (probe A): 8763 → purple 0.01871, green
   0.02449, green 0.02287, green(timer) None; 8792 → purple 1.519,
   green 1.9930/1.7880/1.6509, green(timer) None; 9111 → purple
   0.431, green 0.5644, green(timer) None; 8776 → purple 0.16770,
   green 0.21390/0.19780/0.19304(note «03:06:11»).

3. **Corpus-wide census** (probe B, one patched-composition pass over
   all 384 photos, the raw OCR rows recorded; the census replicates
   today's candidate gates on every box): timer-shaped candidates =
   **216 boxes on 216 photos, ALL green-classified** — 162 full
   shapes (`\d{1,2}:\d{2}:\d{2}`, the current `_TIMER_RE`) + 54
   shapes the regex MISSES (MM:SS countdowns «33:18»/«58:35»/«00:04»-
   class, and malformed OCR reads «01:20:5»/«01:46:»/«02:44:5»).
   Every one of them carries a colon BETWEEN DIGITS; no real price
   label ever does (`parse_price_text` separators are `.`/`,`/`-`
   only — a colon never parses, so these boxes can only pollute
   counts and lists, never fill a price). Unparsable NON-timer
   candidates (the axis-text leak class beyond timers): exactly ONE —
   «209.9K» cyan (photo_5849): a price-axis oddity with no colon, NOT
   a timer; it stays an unparsed flagged candidate per the ruling's
   "what slips stays flagged" letter — out of scope, documented. The
   colored-fraction gate (≥ 0.5; the module docstring's measured
   margins: plain-label leak slices 0.17–0.35 vs true label boxes
   0.77–0.91) holds the plain-axis-label class — the ruling's AXIS
   clause is satisfied by the EXISTING gate with this census as the
   measured proof; no new axis filter is built.

4. **Post-fix simulation — TWO runs, both measured** (probe B/B2:
   patched `classify_boxes` over the full corpus; probe C/C2 diff vs
   the pre-fix --charts basis `ab347df4…`). Run 1 = the universal
   rejection on the CURRENT regex (HH:MM:SS only); run 2 = the full
   colon-family shape (the regex extended AND the red belt's timers
   list widened — Part A's letter). **The two outputs are
   BYTE-IDENTICAL (cmp clean)**, and the diff vs the basis is EXACTLY
   the three ruling sites with these field-level shapes:

   - **8763** (both take_level events): `levels[0].price` None →
     0.02287 / 0.02449 (pairwise ascending); notes[0]
     `level_on_chart` → `chart_price`; notes[1]
     `chart_ambiguous_candidates: 0.02449, 0.02287, 13:18:30` →
     `chart_alignment_by_price_order`; notes[2]
     `chart_doubt_count: 1` STAYS.
   - **8792** (both take_level events): notes[1] candidates lose
     `07:39:30` → `chart_ambiguous_candidates: 1.9930, 1.7880,
     1.6509` (still ambiguous: 3 candidates > 2 levels).
   - **9111** (take_level): `levels[0].price` None → 0.5644;
     notes[0] `level_on_chart` → `chart_price`; the candidates note
     AND `chart_doubt_count: 1` VANISH (the 1:1 fill dissolves the
     doubt).

   Tallies: events 675, wire 203/142/330, no_signal 4/56/1/2 — ALL
   UNCHANGED; chart_doubt_count notes 72 → 71. Every other message —
   including 8776 and all 213 other colon-carrying photos — is
   byte-identical (probe D: the colon family surfaces in serialized
   events ONLY at the three sites; everywhere else those boxes are
   ghosts/lines that never surface).

## The change

### Part A — classify_boxes: the universal timer rejection (chart_ocr.py)

1. The strip-empty check runs FIRST, UNCHANGED — a photo whose only
   strip text is a timer still passes the strip check and answers an
   empty reading (no lines, no notes). Pin this ordering.
2. In the candidate loop, the FIRST gate becomes the timer check: a
   box whose text matches the timer family regex is a decoy in EVERY
   bucket — `continue` BEFORE the `dominant_color` measurement
   (cheapest first; a timer is never a price label, whatever color
   its rect reads).
3. The `timers` list (the red belt's y-band source) uses the SAME
   timer family regex — one coherent timer definition feeds both the
   universal rejection and the belt; the belt keeps rejecting
   NON-timer red boxes in a timer's y-band (the current-price label
   next to the timer). Measured: widening the list from HH:MM:SS to
   the colon family changes the serialized output by NOTHING (the
   two simulation runs are byte-identical).
4. The red belt itself is untouched: its own-timer clause becomes
   belt-redundant (such boxes are already dropped by the universal
   rule); the y-band clause and the saturation clause stay live.
5. `_TIMER_RE`'s pattern becomes the COLON FAMILY: `\d:\d` (a digit,
   a colon, a digit). Measured grounding: all 216 leak boxes carry
   it; no real price label does (price separators are `.`/`,`/`-`);
   it catches the full shapes (162) plus the MM:SS countdowns and the
   malformed OCR reads (54) the old regex missed. The old
   `\d{1,2}:\d{2}:\d{2}` is a strict subset — nothing that matched
   before stops matching.
6. A timer box is also never a GHOST: dropped before the band
   pipeline, it cannot ride a real line's note (8776's measured
   shape).

### Part B — docstring pinning (no code)

The module docstring's decoy-belt paragraph gains the O24(b)
sentences: timer-shaped texts — the colon family, a digit-colon-digit
substring, which no price label ever carries — are decoys in EVERY
bucket (measured sites 8763/8792/9111 own-line + the 8776 band-ghost,
216 boxes corpus-wide); the axis-text clause is held by the
colored-fraction gate with the corpus census as proof (exactly one
unparsable non-timer candidate corpus-wide, «209.9K», which stays
flagged); what slips past both is flagged chart_doubt, never a price.

### Part C — tests (tests/test_chart_ocr.py, the file's existing
`_box`/`_paint`/`_SIGNAL_RGB`/`_W` helpers; the existing 26 tests
UNTOUCHED — zero count edits; new tests appended)

1. a GREEN-painted timer box («13:18:30») → no line, no note;
2. the same for a CYAN and a PURPLE timer box (bucket independence);
3. the family shapes the old regex missed: a GREEN «33:18» (MM:SS
   countdown), «01:20:5» and «01:46:» (malformed reads) → no line
   (the colon discriminator, not the old HH:MM:SS shape);
4. a RED timer box → rejected (now via the universal rule — the
   belt's own-timer case);
5. the 8776 ghost shape: a real green label + a timer box in the same
   band (≤3 px gap) → ONE line, the real label's price, NO timer in
   the note;
6. a strip whose ONLY box is a timer → empty reading, NO notes (the
   strip-check-first ordering);
7. the red belt stays live: a NON-timer red box in a timer's y-band →
   rejected (the existing `test_pipeline_drops_red_box_with_timer_in_band`
   keeps passing unchanged);
8. real-photo corpus locks (skipif corpus-gated, the 010 style):
   8763 → lines exactly (purple 0.01871; green 0.02449; green
   0.02287); 8792 → (purple 1.519; green 1.993, 1.788, 1.6509);
   9111 → (purple 0.431; green 0.5644); 8776 → (purple 0.1677; green
   0.2139, 0.1978, 0.19304, note None — the ghost gone).

## Expected post-fix state (the integrator contract)

- **Default path: byte-identical.** Pin `8f662214…` UNMOVED (no
  reader is constructed without --charts; facts, ledger, events all
  unchanged).
- **--charts: the pin MOVES by design** (pre-fix `ab347df4…`); the
  serialized per-message diff vs the pre-fix basis EXACTLY
  {8763, 8792, 9111} — 3 level-price fills (0.02287/0.02449/0.5644)
  and 5 changed event-note lines, field-level deltas confined to
  `local.levels[].price` and `local.notes` (the 011 invariant),
  shapes exactly per the site table and the simulation item above;
  tallies events 675 / wire 203/142/330 / no_signal 4-56-1-2
  UNCHANGED; chart_doubt_count notes 72 → 71.
- Charts-path facts: the fill sites' take levels gain their prices
  (the parse-time on-chart fill mechanism, 011/018); default-path
  facts byte-identical.
- Ledger (default path): byte-identical (dump compare, sets sorted —
  the 019/020 lesson).

## Acceptance criteria (the integrator re-verifies all of this)

1. Gates green on the branch: uv sync, pyright 0/0/0, ruff clean,
   pytest (count reported verbatim; 432 + the new tests only).
2. Default-path pin `8f662214…` reproduced FIRST on the base tree and
   UNMOVED post-fix.
3. --charts post-fix output matches this spec's expected diff
   EXACTLY (the integrator re-runs the ~9-min composition and
   re-diffs against the recorded pre-fix basis).
4. The new tests present and meaningful (each Part C case); the
   existing 26 chart-ocr tests and all corpus tests untouched — zero
   count edits beyond the new tests.
5. Report: files, decisions, tests, last pytest line verbatim, commit
   hash, and the explicit pin statements (default unmoved, --charts
   moved to the spec's shape).

## Scope guards (byte-identical, never touch)

The profile/fact layer on the DEFAULT path; the projection/matrix/
serialize layers; the O19 divergence markers; the O18 zone-family
arbitration (cyan counts — no cyan timer site exists, and the family
logic is untouched either way); 8776's EVENTS byte-identical (the
ghost never surfaced in them); the live session; the CLI composition
order; the red belt's saturation and y-band clauses; `_TIMER_RE`
itself; every photo reading not named in the census.

## Constraints

No new deps (rapidocr/pillow/numpy already in); pyright strict; ruff;
corpus files are never fixtures (skipif-gated real-photo tests only);
gates green before commit; repo-local identity
`Musafir (hermes-musafir) <hermes4@users.noreply.github.com>`; branch
`hermes/task-023-ocr-decoy-filters` cut from the FINALIZED spec's
base (this tick's pushed hermes/build HEAD), pushed with the
explicit-URL GIT_SSH_COMMAND recipe. Never commit to hermes/build or
master. Task cap 45–60 min: the spec is the contract; if part of it
cannot be satisfied, STOP and report `BLOCKED:<reason>` — never
improvise around a wall.

## Deliverable

Branch pushed from musafir's own clone; report: files, decisions,
tests, pytest last line verbatim, commit hash. The integrator re-runs
gates + the independent verification (both pins, the --charts diff,
the new tests) and updates the ACCEPTANCE Q17/O24(b) row.
