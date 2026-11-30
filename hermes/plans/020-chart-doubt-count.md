# Task 020 — O20 fix: `chart_doubt_count: N` on chart-doubt events

**Status: FINAL (2026-11-30 14:24, delivery reactor — finalized on the
landed-019 tree, code e92e863, in the same cycle as 019's integration,
per the no-defer rule).** Every number re-measured on the landed tree:
event level on the new pinned --charts output `3574d3c2…` (integrator
probe o19_verify_charts.py); fact level by a fresh full-composition probe
(o20_probe_facts_post019.py, in the verification worktree); overlap with
019's landed 268-id diff measured on landed data (see Sequencing — the
13:41 derived 5-id overlap claim is CORRECTED there). Pre-fix pins
reproduced byte-identical by the integrator before any change: default
`d58cb53d65dca62123fa63e7a0ab3fd95f712828d09d49c1c57f39388c47fb15`,
--charts
`3574d3c22cda184a8809a31480520df06e48729f0812c52a8bbe6c13a663009b`
(020 moves ONLY the --charts pin; the default output stays
byte-identical). History: the original draft numbers 74/62/50-20-4 were
pre-018 — task 018's zone-count arbitration resolved the two `size`-kind
ambiguities.

## Ruling (ORACLE O20, verbatim authority)

- Event-level dedup of chart-doubt flags STAYS: one summary note per event
  (clean wire), not 1:1 per fact.
- The event's local notes gain `chart_doubt_count: N` — the fold is honest:
  one note, visible count of doubtful facts behind it.

## Interpretation (pinned here; verify at acceptance)

"Count of doubtful facts behind it" is realized as **the count of
chart-doubt flag occurrences on the fact that produced the event**
(multiplicity as they sit in `fact.uncertainty`). Measured grounds,
current tree (post-017):

- One event is built from exactly ONE fact (`_fact_events`); bulk-resolved
  events have no fact. No event aggregates multiple facts — measured, and
  the code says so.
- The profile already dedups a fact's alignment notes per flag kind
  (`dict.fromkeys` at `traders_team.py:1101`), so a fact carries at most
  one instance of each flag; on this corpus every doubt fact carries
  exactly ONE flag kind (87 no_chart_candidate facts / 20 ambiguous / 4
  alignment; 111 total).
- **N = 1 on all 72 doubt events today (post-018; was 74 pre-018 — the
  zone arbitration resolved the two `size`-kind ambiguities).** The 87→50
  gap the owner saw in
  the pre-ruling row is NOT a fold: 37 of the 87 no_chart_candidate facts
  are NEGATED stop_sets (the «без бу» family) that never emit anything
  (O3/O4; exactly O19's divergence-marker surface) — 87 − 37 = 50.
- The count is the general-case honesty: a fact CAN carry several DISTINCT
  flags (e.g. the constructed fact in
  `tests/test_ocr_composition.py::test_doubt_flags_dedupe_and_keep_fact_order`)
  and the live path may produce them — then N is the true fold count.
- Reading point for acceptance: the count is uniformly 1 on this corpus;
  if the owner wants the negated-doubt visibility (the 87 vs 50), that is
  O19's surface (the 37 are «без бу» stop statements), not this task's.

If the owner reads N differently at acceptance, it is a one-line change
with the same blast radius.

## Today's behavior (code, verified)

- `src/analyst/domain/signals/projection.py`:
  `_with_chart_doubt_notes(event, fact)` appends the fact's chart-doubt
  flags to `event.notes`, **deduped by exact string, in fact order**
  (`_chart_doubt_notes` dedupes within the fact; the extend skips strings
  already in the event's notes). Bulk-resolved events (no fact) carry none.
  Local extension only — `wire_notes` matches its own closed set.
- Flag closed set `_CHART_DOUBT_FLAGS` (constants from
  `domain/channel/facts.py`): `no_chart_candidate`,
  `chart_ambiguous_candidates` (payload after ": "),
  `chart_price_unreadable` (payload after ": "),
  `chart_alignment_by_price_order`.
- Existing tests pin the dedup: `tests/test_ocr_composition.py`
  `test_doubt_flags_dedupe_and_keep_fact_order` (4 occurrences → 3 distinct
  notes), `test_two_listings_with_different_payloads_both_ride`,
  `test_no_chart_candidate_rides_the_event_notes`,
  `test_ambiguous_listing_rides_the_event_notes_verbatim`, the CLI
  end-to-end assertions on local.notes.

## Measured on the current tree (post-018, code 05e2515; re-measured 13:41)

Event-level (probe `o20_remeasure_post018.py` on the post-018 --charts CLI
output, sha256
`3cf6c49c91c62da98ca07dd138fad45028f4cea7a64304c19c8e7ae5cdf1a8da`,
verified byte-identical on disk; default path
`92af3b9b147eee04568222e1fe9b097ad329ab30aab68bf1f1bcb311e1461e83`,
also byte-identical — reproduced fresh at 13:15 by the 019 finalization):

- **72 events** carry doubt notes on **61 messages**; every event carries
  exactly ONE distinct doubt flag on this corpus (histogram {1: 72}).
- Per-flag event notes: `no_chart_candidate` 50,
  `chart_ambiguous_candidates` 18, `chart_alignment_by_price_order` 4;
  `chart_price_unreadable` 0 (no corpus carrier).
- Doubt event kinds: stop_statement 45, take_level 20, deferred_entry 3,
  entry 3, entry_resend 1 (`size` is gone — see the 018 delta).
- Default path carries ZERO doubt notes (measured on the pinned default
  JSONL) — the default output stays byte-identical under 020.

**Delta vs the pre-018 basis (data, both pins reproduced):** task 018's
zone-count arbitration resolved exactly the two `size`-kind ambiguous
events — 8779's size event carried `chart_ambiguous_candidates:
706.70, 510.80` and 8804's carried `… 81,770.0, 69,240.0`; both cyan
pairs became real levels (split 1+1 / 1.5+1.5), the ambiguity flags fell
away. 8779 STAYS in the diff set (its take_level `no_chart_candidate`
predates 018 and is untouched); **8804 drops out entirely**. Events
74→72, messages 62→61, ambiguous 20→18; `no_chart_candidate` and
alignment counts unchanged.

- The 61 message ids (the exact expected --charts diff set):
  8713, 8742, 8752, 8756, 8757, 8763, 8768, 8769, 8776, 8779, 8791, 8792,
  8793, 8795, 8796, 8831, 8832, 8833, 8864, 8881, 8895, 8915, 8916, 8917,
  8930, 8931, 8942, 8948, 8981, 8985, 8990, 9003, 9007, 9010, 9016, 9054,
  9063, 9068, 9071, 9077, 9086, 9111, 9149, 9155, 9156, 9189, 9198, 9199,
  9204, 9212, 9214, 9219, 9225, 9233, 9241, 9242, 9256, 9257, 9262, 9263,
  9297.
- Fact-level (RE-MEASURED on the landed-019 tree, probe
  o20_probe_facts_post019.py, full composition): **109 facts** carry
  doubt flags — 87 `no_chart_candidate`, 18
  `chart_ambiguous_candidates`, 4 `chart_alignment_by_price_order`; 37
  of them negated (all stop_set, the «без бу» family) never emit.
  Doubt fact kinds: stop_set 82, tp_change 20, deal_announced 6,
  entry_change 1, size_override 0 (the derived post-018 shift held
  exactly). No fact carries a flag with multiplicity > 1 (occurrence
  counts == facts-with-flag counts) — N is the true fold count,
  uniformly 1 on this corpus.
- 019 is LANDED (43bf315 → e92e863, verified 14:24) and touched no
  doubt flags — the 72/61/50-18-4 event numbers held verbatim on the
  landed-019 tree (re-measured by the integrator on the new pinned
  output).

## Part A — the count note (projection, minimal)

- In `_with_chart_doubt_notes`: count ALL chart-doubt flag occurrences on
  the fact (the non-deduped multiset — one helper pass, e.g. extend
  `_chart_doubt_notes` to also return the occurrence count, or a sibling
  counter over `fact.uncertainty` with the same `_is_chart_doubt_flag`).
- When the fact has ≥1 doubt occurrence, append exactly ONE
  `chart_doubt_count: N` note to the event's `local` notes, AFTER the
  doubt-flag notes it summarizes (fact order preserved for the flags; the
  count note is last of the doubt block). N = the occurrence count,
  rendered as a plain integer (no padding).
- The note is appended even if every distinct flag was already present in
  the event's notes (the fold still happened — that is the point); the
  count note itself is appended at most once.
- Events whose fact has zero doubt occurrences gain nothing (bulk-resolved
  events, plain events: byte-identical).
- **Local extension only**: `wire_notes`, wire shapes, classification,
  event kinds, event counts, ledger state, `strategy_source_id` — all
  untouched. The count note must NOT enter the wire-notes closed set.
- Default path (no reader wired): no doubt flags exist → no count notes →
  output byte-identical. Only the `--charts` path changes.

## Part B — tests (tests/test_ocr_composition.py, B2 style)

- Update every existing B2 assertion to include the new trailing note
  (e.g. `test_doubt_flags_dedupe_and_keep_fact_order` gains
  `chart_doubt_count: 4` — its fact carries 4 occurrences; the
  two-listings test gains `chart_doubt_count: 2`).
- New cases: single occurrence → count 1; repeated same flag (2×) → one
  flag note + count 2; mixed flags with multiplicity (alignment + 2×
  no_chart_candidate + unreadable-with-payload) → 3 flag notes + count 4;
  zero doubt flags → notes unchanged, NO count note; a doubt flag already
  present in the event's notes → count still appended, flags not
  duplicated.
- CLI end-to-end local.notes assertions updated accordingly.
- No full-corpus OCR test in pytest (integrator-only, as ever).

## Expected corpus delta (re-measure at finalization)

- Default path: byte-identical (pre-fix pin on the landed-019 tree:
  `d58cb53d65dca62123fa63e7a0ab3fd95f712828d09d49c1c57f39388c47fb15`,
  reproduced by the integrator on the integrated HEAD e92e863; 020 does
  NOT move the default pin, the doubt surface is charts-only).
- `--charts`: exactly the 61 messages above change, note-only
  (local.notes gains `chart_doubt_count: 1` on their 72 doubt events —
  N is uniformly 1 on this corpus, see Interpretation; every other field
  byte-identical); pre-fix pin on the landed-019 tree:
  `3574d3c22cda184a8809a31480520df06e48729f0812c52a8bbe6c13a663009b`
  (reproduced by the integrator); it moves by design, integrator
  re-pins.
- Sum of N over the 72 events = 72 (each event's fact carries exactly one
  doubt flag occurrence on this corpus).
- Invariants (post-018 baseline): 576 lines, 682 events (entry_resend 111
  = 101 limit + 10 None; entry_cancel 12; exit 280), no-signal tallies,
  wire tallies 291/288/103, ledger, 011 chart-vs-default invariant
  (deltas confined to price/notes slots) — all unchanged.

## Sequencing / interaction with landed + queued tasks

- Tasks 017 (9561750 → 83a7a99), 018 (c0ca952 → 05e2515) and 019
  (43bf315 → e92e863, verified 14:24) are LANDED. One musafir task at a
  time: 020 dispatches NOW, finalized on the landed-019 HEAD (landing
  never defers dispatch — the 13:05 rule).
- Overlaps MEASURED ON THE LANDED-019 DIFF (268 ids = 43 A + 225 B):
  020's 61-id set ∩ 019 Part A (43) = **∅**; 020's 61-id set ∩ 019
  Part B = exactly **{8752, 8769, 8833}** — those messages' events
  carry both a 019 marker and (after 020) the count note (different
  strings, both local, no slot collisions). CORRECTION of the 13:41
  derived claim (five ids incl. 8742/8768): that shortcut derived
  never-stop tags as "all tags − the 49 stop-statement deal tags" and
  so misclassified btc_l_23 — 8742's and 8768's placement events bind
  to btc_l_23, a WITH-stop deal (ledger stop 64330.0, «fixed at
  averaged entry», text-priced; it emits no stop_statement events,
  which the shortcut keyed on). The landed 019 marking follows the
  spec's ledger rule (stop.level is None) and leaves 8742/8768
  unmarked — measured and verified at the 019 integration. 020's diff
  is note-only; it never touches what 017/018/019 change beyond
  coexisting notes.
- Per-task baseline rule (O16's own wording): measure 020's delta on
  020's baseline only.

## Non-goals (hard)

- No changes to facts, uncertainty values, the flag closed set, the
  reader/OCR, the profile, the CLI composition.
- No wire_notes/wire-shape/classification changes; no new deps; stdlib
  only; pyright strict; ruff; no corpus fixtures in tests.

## Deliverable

Branch `hermes/task-020-chart-doubt-count` from musafir's clone (base =
the driver-pinned HEAD at dispatch), pushed by musafir (explicit-URL
recipe). Report: files, decisions, tests, pytest last line, commit hash.
Detection: response-file-or-branch-push; watchdog 2× the 45–60 min cap.
