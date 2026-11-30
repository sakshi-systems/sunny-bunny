# Task 018 — O18 fix: the chart arbitrates zone count; size default
1 СП becomes a visible rule

STATUS: **DRAFT** (2026-11-30 09:12 driver tick, manager chunk while task
017 flies). All numbers measured this tick on `8c01ba9` (code tree =
`ffef14e`, the landed-016 HEAD; baseline facts 718 / events 682 / wire
404-187-91 / ledger 190-176-14). FINALIZE on the landed-017 HEAD (the
006/012/013/015/016 pattern): re-verify the diff sets on the post-017
tree, pin the base sha, record both pre-fix CLI pins, shift the
tallies onto the 017 baseline (events 682 with entry_resend 111 +
entry_cancel 12, wire 291/288/103 — the 017 shift table). Disjointness
vs in-flight 017 measured this tick: 018's diff sets ∩ 017's 112 ids =
∅ (both families verified programmatically).

## Ruling (ORACLE O18, verbatim essence)

- When a screenshot is present, the chart is the more reliable source
  of truth for **structure**: the colored lines the chart shows ARE the
  deal's levels. **Two cyan lines = two pendings (две отложки); the
  entry splits equally across them.** Grammar (plural «по голубым
  линиям» vs singular) no longer arbitrates — **the chart's line count
  does**.
- Size comes from the message («2 СП»); **when the message states no
  size, the default is 1 СП** (O12's default becomes a general rule).
- Text keeps owning intent and kind; the chart owns structure and
  prices (O8), now explicitly including the COUNT of zones.
- 8779 concretely: two cyan lines 706.70 / 510.80 = two add-on
  pendings, 2 СП split 1+1. Point 6 CLOSED.

## Corpus grounding (measured on 8c01ba9 this tick)

### The cyan-zone family — exactly 3 sites, the complete census

`_ZONE_LINE_RE` («(по|на) (голуб|желт)… лини…») matches exactly 3
messages corpus-wide, all with photos, and every one's chart reads
EXACTLY TWO cyan-bucket lines (RapidOcrChartReader, real reads):

| id | deal | verbatim | fact today | chart cyan lines |
|----|------|----------|-----------|------------------|
| 8742 | btc_l_23 | «📌 BTC / USDT - 1D / Новая отложка на 3 СП по голубым линиям, без тейка» | deal_announced mode=pending, size 3, levels [entry(None, «по голубым линиям»), take(tp deferred)] | 84,090.0 / 71,560.0 (no purple line at all) |
| 8779 | bnb_l_19 | «#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП / Без тейка» | size_override increment +2, levels [extra_buy(None, «по голубым линиям»)] | 706.70 / 510.80 (+ purple 950.80, red 715.10) |
| 8804 | btc_l_22 | «#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст» | size_override increment +3, levels [extra_buy(None, «по желтым линиям»)] | 81,770.0 / 69,240.0 |

Today all three serialize as UNSETTLED: 8742's entry level seeks a
purple line (role→color map), finds none → `no_chart_candidate`; the
cyan lines are never used (no extra_buy spot exists on an announcement
fact). 8779/8804's single extra_buy level hits the 009 count-mismatch
rule (m=2 > n=1) → `chart_ambiguous_candidates`, price stays None. The
defect O18 names: the chart SHOWS the two pendings and the engine
refuses to see them.

### The size-default census — 180 sites

- **178 deal_announced facts** (178 distinct messages, no multi-fact
  message) carry `size_sp=None` today: 100 current-LONG, 75
  pending-LONG, 3 hedge_short-SHORT. Each serializes an
  entry/deferred_entry event with `local.size_sp: null` today. Measured
  id list = the spec's Part D table source (o18_spec_check.py, scratch).
- **2 O12-default sites** (9015, 9118): size_override facts already
  carry `size_sp=1` from the O12 rule but with NO provenance marker —
  the default is silent today.
- The 10 announcements WITH stated sizes (8742, 8769, 8777, 8778,
  8795, 8821, 8822, 8833×3) keep everything verbatim — controls.
- The LEDGER ALREADY defaults: `_announce` sets
  `base_size = fact.size_sp if … else 1.0` — so every announced deal
  has position_size_sp today (184 set, the 6 never-announced stubs
  None). Part B changes NO ledger value (1.0 either way); it makes the
  default VISIBLE in the fact and the serialized event (the O19
  settings-source pattern: a default is an injection with an explicit
  source, never a guess).

## Design

### Part A — the cyan-zone family: chart count arbitrates (3 sites)

In `_align_chart_evidence` (profiles/traders_team.py):

1. **Cyan-family spot set**: on-chart price-None levels whose `note`
   matches `_ZONE_LINE_RE` **or** whose role is `extra_buy`. These
   levels align against the **CYAN** candidates — NOT their role's
   default color. (8742's entry level note «по голубым линиям» re-colors
   to cyan; its purple alignment and the resulting
   `no_chart_candidate` for the ENTRY disappear. Corpus effect: 8742,
   and only 8742 — the other two are already cyan-role.)
2. **Count arbitration, m > n ≥ 1**: the chart's count wins. The fact's
   family levels EXPAND to one level per candidate — price filled,
   `on_chart=True`, role and note preserved, **ascending price order**
   (the existing pairwise ordering assumption). The fact drops
   `level_on_chart` when fully settled and gains `chart_price`
   (8779/8804); a partially-settled fact keeps both (8742 — its take
   is deferred/unsettled).
3. **The equal split** rides a NEW closed-set uncertainty flag
   `chart_zone_split: <per-zone>+<per-zone>` on the fact (only when the
   fact's `size_sp` is stated — all 3 sites qualify): per-zone value =
   `size_sp / m`, formatted int-if-integral else decimal. 8779 →
   `chart_zone_split: 1+1`; 8742/8804 → `chart_zone_split: 1.5+1.5`.
   The fact's `size_sp` stays the stated TOTAL (2/3/3) — the split is
   per-zone structure, never a new size field.
4. `chart_ambiguous_candidates` **falls away** for this class (it was
   the no-arbitration marker; the chart now arbitrates).
5. **m == n** in the family: 1:1 fill, pairwise ascending (the
   existing rule; no corpus site — fixture test only). **m < n**:
   never-pick stays (no corpus site; boundary documented).
6. **Every other role/count disagreement is UNCHANGED** — take/stop/
   non-family entry levels keep the 009 rules exactly (1:1 fill,
   `no_chart_candidate`, never-pick + candidates listed, price-order
   pairing). Measured boundary evidence for Q17: 8776's take note is
   «tp level cancelled, taken at market» with 3 green candidates
   (cancelled lines stay drawn); 8763/8792/9111's candidate lists
   contain leaked timer texts («13:18:30», «07:39:30», «01:37:45»).
   The chart is NOT a reliable count source for those roles; O18's
   named case is the «по … линиям» zone family, and that is the whole
   scope.

### Part B — size default 1 СП, visible (180 sites)

In the profile (announcement construction + the O12 size path):

1. A `deal_announced` fact with `size_sp=None` gets **`size_sp=1`** and
   the NEW closed-set uncertainty flag **`size_source: default`**.
   Stated sizes gain NOTHING (their verbatim evidence is the source).
2. The existing O12 default sites (9015/9118 size_override) gain the
   same `size_source: default` flag (their size_sp is already 1).
3. The LEDGER IS UNCHANGED: `_announce` reads `float(fact.size_sp)` =
  1.0 — the value it already defaulted to. No position_size_sp,
   remaining, summary, or deal-state delta anywhere (verified: 8742's
   entry_levels are rewritten by 8768's entry_change anyway; size
   facts' levels never enter the ledger).

### Part C — the note carriers ride local.notes only

Both new flags (`size_source: default`, `chart_zone_split: …`) are
fact `uncertainty` values that must reach the serialized event's
`local.notes` (never `wire_notes`, never a wire field). Extend the
projection's fact-flag→event-notes pass with these two names (the 011
B2 `_with_chart_doubt_notes` / O14 `_with_o14_notes` pattern — a
dedicated append, verbatim, deduped, fact order). `wire_support`
classification and `wire_notes` are UNTOUCHED by both parts (size_sp
is a local field; 8742's `signal_price_none` wire note retires only
because the price exists — the classification stays degraded 6.2).

### Post-fix serialized shapes (the 3 chart sites, --charts path)

- **8742 deferred_entry**: signal_price **71560.0** (first entry level
  ascending — the single wire slot; both pendings live in levels),
  wire_notes `[6.2]` (signal_price_none retires), local.size_sp 3,
  local.levels `[entry@71560.0 «по голубым линиям»,
  entry@84090.0 «по голубым линиям», take None «tp deferred»]`,
  local.notes gain `chart_price` (signal level settled),
  `chart_zone_split: 1.5+1.5`; the entry's `no_chart_candidate` is
  GONE (cyan alignment used), the take's stays.
- **8779 size event**: local.levels `[extra_buy@510.80, extra_buy@706.70]`
  (ascending), local.notes `[chart_zone_split: 1+1]`
  (chart_ambiguous_candidates gone, fact fully settled → gains
  chart_price, drops level_on_chart); take_level event UNCHANGED
  ([level_on_chart, no_chart_candidate]); wire uncarryable
  [source_relative_size] unchanged.
- **8804 size event**: local.levels `[extra_buy@69240.0,
  extra_buy@81770.0]`, local.notes `[chart_zone_split: 1.5+1.5,
  o14_continuation_to_btc_l_23]` (the O14 note coexists); wire
  unchanged.
- **8704 entry (default-path example)**: local.size_sp null→**1**,
  local.notes +`size_source: default`. **9015/9118 size events**:
  local.notes `[no_source_binding, size_source: default]`.

## Tests (extend tests/test_chart_evidence.py, tests/test_text_profile.py,
tests/test_signals.py)

Verbatim corpus lines + fixture readers (the 009 test kit):
8704 announcement (size 1, size_source: default); 8742 stated size 3
(NO default note) + cyan expansion (2 entry levels ascending, split
1.5+1.5, signal_price 71560.0 in the projected event); 8779 (2 levels
ascending, split 1+1, ambiguous gone, level_on_chart dropped,
chart_price gained); 8804 (1.5+1.5); 9015 (size 1 + default marker +
no_source_binding); boundary fixtures: family m==n (1:1 fill), family
m<n (never-pick unchanged), non-family count mismatch (8793-style
take stays ambiguous), default path (parse_all without reader —
8779's fact keeps ONE level, no split note, size default STILL
applies — Part B is reader-independent). ~10 new tests.

## Integrator expectations (finalize on the landed-017 HEAD)

- Facts: **718**, kind histogram IDENTICAL (field deltas only: 178
  facts +size_sp 1 +flag; 2 facts +flag; 3 facts level expansion on
  the charts path only).
- Events: **682** on the 017 baseline, kind tallies IDENTICAL; wire
  tallies IDENTICAL (291/288/103 post-017); wire_notes content changes
  only on 8742 (signal_price_none retires).
- **Serialized per-message diff — default path: EXACTLY the 180 ids**
  (178 announcement ids + 9015 + 9118; each changes only its
  entry/deferred_entry event's local.size_sp null→1 and local.notes
  +size_source: default — the one stacked stop_out site 8723 changes
  its deferred_entry only, stop_out byte-identical).
- **Serialized per-message diff — charts path: EXACTLY 183 ids** = the
  180 + {8742, 8779, 8804}. Disjoint from 017's 112 (measured ∅).
- Ledger: **byte-identical** (no deal-state diff, no summary diff) —
  the strongest single check.
- 011-invariant EXTENSION (pin this): charts-vs-default deltas confined
  to price/notes slots AND the levels list (the 3 family sites expand
  level counts); no event added/removed, no kind change, one-of holds.
- Both CLI pins move by design; pre-fix pins recorded at finalization;
  integrator re-pins after verification.
- Baseline reproduction FIRST (both pre-fix pins byte-identical before
  any diff is trusted).

## Reading points (flag at the next owner touchpoint)

- **Q17** — O18's count arbitration scope: applied to the «по … линиям»
  cyan-zone family (the ruling's named class, 3 sites) ONLY; take/stop/
  non-family entry counts that disagree with the chart keep the 009
  never-pick (stale cancelled lines 8776, leaked timer texts in green
  candidate lists 8763/8792/9111). Manager recommends: keep
  family-only; extend only by a further ruling.
- **Q18** — multi-zone pending renders ONE signal_price (first level
  ascending, 8742 → 71560.0): the single wire slot; both pendings and
  the split live in local.levels/local.notes. Manager recommends: keep
  (honest: the wire cannot carry two prices; the levels carry both).

## Non-goals

No new FactKind/EventKind; no ledger semantics change; no wire-matrix
change; no per-level size field (the split rides notes); NO
generalization of count arbitration beyond the cyan-zone family; no
image reads on the default path (the regression contract: Part A is
--charts only, Part B is reader-independent).

## In-flight-017 interaction

Diff sets disjoint (measured ∅ both directions). 017's entry-family
kind reclassification (entry_change 123→111 + entry_cancel 12) does
not touch announcements, the 2 O12 sites, or the 3 chart sites; 018's
field deltas do not touch execution_type/entry_resend rendering. The
018 numbers above shift onto the 017 baseline at finalization (events
682 with the 017 split, wire 291/288/103); the diff SETS do not.
