# Plan 009 — chart evidence seam (product Phase 5, part 1)

Ninth task. First half of product roadmap Phase 5 (extract the first
channel's chart evidence): the provider PORT and the evidence→fact
enrichment seam, exercised with a fixture-driven reader. The REAL image
OCR provider (color-line detection + price-label OCR; stack per the
owner's word fully Python in-service — RapidOCR/onnxruntime candidate,
decided by the manager before task 010) is task 010 on this same seam —
do NOT build any image decoding in 009. Executor: musafir, branch
`hermes/task-009-chart-evidence` cut from `origin/hermes/build` HEAD at
dispatch (base recorded in STATE; the landed HEAD carries task 008:
48ac708). Read `hermes/ORACLE.md`, `hermes/CHANNEL-RULES.md`,
`references/domain-rules.md` (chart-color sections) first — they
outrank this spec.

## Grounding — what the charts actually are (manager corpus analysis, 2026-11-29)

- 470 observations carry exactly ONE photo each; every one also has
  text (photo↔message pairing is 1:1; photos never stand alone).
- 412 messages nominate 431 on-chart levels (roles: entry 310, stop 94,
  take 25, extra_buy 2); 388 of those messages have photos; 82 photo
  messages nominate no on-chart level (outcome screenshots, context).
- Alignment shape: per message per role, text-level count vs
  chart-candidate count is 1:1 in EVERY corpus case except the two
  extra_buy messages (8779/8804 «по голубым линиям» — plural blue
  lines: 8779's chart carries TWO cyan lines 706.70/510.80 against ONE
  extra_buy fact → ambiguity, stays uncertain by rule below).
- Chart anatomy (visual survey of 8700 and 8779): dark
  TradingView-style candlestick charts, price axis on the right. The
  channel's signal levels are BOLD horizontal lines, each ending in a
  COLORED LABEL BOX on the axis that carries the price text (purple =
  entry, green = TP, red = SL, cyan = extra-buy). Decoys the real
  provider must reject (task 010): faint orange/tan dotted pivot lines
  labeled R1–R4/S1–S4/P (shorter, stop mid-chart); the DOTTED
  current-price line with a countdown timer under its label; curved
  indicator bands (incl. blue Bollinger/channel lines weaving through
  candles — not horizontal); shaded navy channels. Symbol and timeframe
  are NOT in the image (cropped) — the message text carries them and
  the profile already parses them.
- Price text forms: plain decimals («0.008815») and
  thousands-separated («950.80», «1,000.00» gridlines); a label box may
  cover the gridline behind it.

## Part A — the port + domain types (`src/analyst/domain/channel/`)

- `ChartColor` (StrEnum): PURPLE / GREEN / RED / CYAN — the channel's
  four signal colors (CHANNEL-RULES; blue-block convention = CYAN).
- `ChartLine` (frozen dataclass): `color: ChartColor`,
  `price: float | None`, `price_text: str | None`, `note: str | None`
  (provider uncertainty, verbatim).
- `ChartReading` (frozen dataclass): `lines: tuple[ChartLine, ...]`
  (CANDIDATES only — the provider excludes decoys),
  `notes: tuple[str, ...]` (image-level uncertainty).
- `ChartReader` (typing.Protocol): `read_chart(image_path: Path) ->
  ChartReading`. Pure, stateless; the profile reads each message's
  photo at most once (local memo per parse_all call). NOTHING
  image-decoding lives in this task — the port is provider-agnostic.

## Part B — profile enrichment (`src/analyst/profiles/traders_team/`)

`parse_all(observations, chart_reader: ChartReader | None = None)`
(backward-compatible default None; the signature change must not
alter the default path by one byte). When a reader is present AND the
message has photo_paths AND its facts nominate on-chart levels: read
the message's (single) photo once, then align PER ROLE:

Color nomination (CHANNEL-RULES): purple→entry, green→take, red→stop,
cyan→extra_buy. The FACT's role wins over color when they disagree —
color nominates candidates, the message settles meaning (a purple line
aligned to an entry fact fills that entry; a cyan candidate never
fills a take fact).

- counts match (fact levels n == candidates m): fill level.price :=
  candidate price. For n == m == 1 (every corpus case except
  extra_buy): straightforward. For n == m > 1 (none in this corpus):
  order BOTH sides by price ascending and fill pairwise, note
  `chart_alignment_by_price_order` (the ordering assumption explicit).
- fact count 1, candidates > 1: price stays None; note
  `chart_ambiguous_candidates` listing candidate prices verbatim —
  NEVER pick (8779: two cyan lines vs one extra_buy fact).
- candidates 0 for a nominated role: price stays None; note
  `no_chart_candidate`.
- candidate price None (unreadable): level price stays None; note
  `chart_price_unreadable` + the provider's per-line note.
- Every FILLED level gains the note `chart_price` (provenance: price
  from image evidence, not stated in text) — source honesty per
  domain-rules.

Level.on_chart stays True (the level IS chart-nominated); only price
fills. With reader None: facts byte-identical to today (the default
path never touches images).

## Part C — projection + serialization consume settled prices

- `deferred_entry`: signal_price := the pending level's price when
  settled — the None-blocker wire note naming signal_price disappears
  for those events; execution_type stays "limit", the degraded class
  stays (§6.2 unchanged — price data never re-classifies).
- `entry` / `entry_resend`: signal_price := the entry level's price
  when settled (chart-level entry prices ride signal_price, never
  local-only).
- `stop_price` (entries, stop_statement): := the stop level's price
  when settled.
- take_level and all local levels: the settled price is visible in the
  `local` levels' `price`; the `level_on_chart` note stays ONLY for
  UNSETTLED chart levels — settled ones carry `chart_price` instead.
- Exit/percent logic, EventKind tallies, no-signal classes,
  wire-support classes, the percent rules: UNCHANGED. Prices add data;
  they never re-classify an event.

## Integrator checks

1. DEFAULT regression (strongest, manager-run at integration):
   `analyst events <corpus>` output with NO reader wired must be
   BYTE-IDENTICAL to the 48ac708 baseline — 576 JSON lines, sha256
   `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a`
   (manager-computed on 48ac708, 2026-11-29). One byte off = reject.
   Musafir cannot run this against 48ac708 (the code moved); the
   fixture-level identity below is your half, the hash is mine.
2. Fixture-reader tests (constructed only — corpus files are not
   fixtures): every Part B rule — 1:1 fill with the chart_price note;
  ambiguous (2 candidates, 1 fact) stays None + listing note;
   no candidate; unreadable candidate; n == m > 1 pairwise ordering +
   assumption note; color-role disagreement (fact role wins — a cyan
   candidate must not fill a take fact); reader None → facts identical
   to a reader-absent parse; photo message with NO on-chart-level
   facts → reader never called.
3. Part C tests: settled deferred signal_price + wire-note change;
   settled entry/stop prices; unsettled keeps level_on_chart; event
   tallies and wire-support classes unchanged with prices present.
4. All 197 existing tests stay green; gates green
   (`uv run pyright`, `uv run ruff check .`, `uv run pytest -q`).

## Non-goals (hard)

- NO image decoding, NO Pillow/numpy/onnxruntime/rapidocr, NO new
  deps — stdlib only (the real provider + stack choice is task 010).
- No second lifecycle: chart evidence flows through the SAME profile →
  facts → ledger → projection; no separate chart-fact stream, no
  stored readings (nothing persists between calls).
- No price invention: ambiguous/unreadable stays None with notes —
  chart colors nominate candidates, the reader reads prices,
  uncertainty stays explicit (domain-rules).
- No changes to event kinds, tallies, wire-support classes, percent
  rules, no-signal classes.
- No CLI flag yet — the default path IS the regression contract; real
  provider wiring is task 010.

## Constraints

Same as 002–008: stdlib only, pyright strict, ruff, no new deps, no
invented values, frozen dataclasses. Gates green before the push;
branch `hermes/task-009-chart-evidence` pushed from musafir's own
clone (explicit-URL recipe, repo-local identity); report with the
fixture-rule check results, pytest last line verbatim, commit hash.
