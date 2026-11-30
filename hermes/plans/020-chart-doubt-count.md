# Task 020 — O20 fix: `chart_doubt_count: N` on chart-doubt events

**Status: DRAFT** (event-level numbers measured on the pre-017 code tree
ffef14e via its byte-identical reproduction of the pinned --charts output
— task 017 (9561750) landed mid-draft via the concurrent manager session
and changes 112 messages on both CLI paths; the fact-level probe below ran
on the same composition. Finalization re-measures every number on the
landed-018+019 HEAD and pins the base sha + pre-fix CLI pins, the
006/012/013/015/016/017/018/019 pattern).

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
- **N = 1 on all 74 doubt events today.** The 87→50 gap the owner saw in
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

## Measured on the current tree (post-017, code 9561750/83a7a99)

- Event-level (probe o20_probe_events_post017.py on this tick's
  post-017 --charts CLI output, sha256
  d682a11cee4fa2245feed843af660ca6cb66738a40be122a91f9fbd1ba7de365;
  the same numbers held on the pre-017 tree — 017's 112-id diff set
  touches exactly one doubt message, 8768, without touching its notes):

- **74 events** carry doubt notes on **62 messages**; every event carries
  exactly ONE distinct doubt flag on this corpus.
- Per-flag event notes: `no_chart_candidate` 50,
  `chart_ambiguous_candidates` 20, `chart_alignment_by_price_order` 4;
  `chart_price_unreadable` 0 (no corpus carrier).
- The 62 message ids (the exact expected --charts diff set):
  8713, 8742, 8752, 8756, 8757, 8763, 8768, 8769, 8776, 8779, 8791, 8792,
  8793, 8795, 8796, 8804, 8831, 8832, 8833, 8864, 8881, 8895, 8915, 8916,
  8917, 8930, 8931, 8942, 8948, 8981, 8985, 8990, 9003, 9007, 9010, 9016,
  9054, 9063, 9068, 9071, 9077, 9086, 9111, 9149, 9155, 9156, 9189, 9198,
  9199, 9204, 9212, 9214, 9219, 9225, 9233, 9241, 9242, 9256, 9257, 9262,
  9263, 9297.
- Fact-level (probe o20_probe_facts.py, full composition on the post-017
  tree): **111 facts carry doubt flags** — 87 `no_chart_candidate`,
  20 `chart_ambiguous_candidates`, 4 `chart_alignment_by_price_order`;
  **37 of them are negated** (all stop_set, the «без бу» family) and never
  emit → 74 events carry the notes. Every doubt fact carries exactly one
  flag occurrence (the profile's per-fact `dict.fromkeys` dedup); doubt
  fact kinds: stop_set 82, tp_change 20, deal_announced 6, size_override 2,
  entry_change 1; doubt event kinds: stop_statement 45, take_level 20,
  deferred_entry 3, entry 3, size 2, entry_resend 1.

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

- Default path: byte-identical (pre-fix pin at finalization = the
  landed-019 HEAD's default pin; on today's post-017 tree:
  be898742560340cf05e1cb5b013488a212cc2a0950a5757ffb536a16576f6830 —
  re-pinned by this tick's 017 verification; it must reproduce).
- `--charts`: exactly the 62 messages above change, note-only
  (local.notes gains `chart_doubt_count: 1` on their 74 doubt events —
  N is uniformly 1 on this corpus, see Interpretation; every other field
  byte-identical); the pre-fix pin at finalization is the landed-019
  HEAD's --charts pin (on today's post-017 tree:
  d682a11cee4fa2245feed843af660ca6cb66738a40be122a91f9fbd1ba7de365 —
  re-pinned by this tick's 017 verification); it moves by design,
  integrator re-pins.
- Sum of N over the 74 events = 74 (each event's fact carries exactly one
  doubt flag occurrence on this corpus).
- Invariants (post-017 baseline): 576 lines, 682 events (entry_resend 111
  = 101 limit + 10 None; entry_cancel 12; exit 280), no-signal tallies,
  wire tallies 291/288/103, ledger, 011 chart-vs-default invariant
  (deltas confined to price/notes slots) — all unchanged.

## Sequencing / interaction with landed + queued tasks

- Task 017 LANDED (9561750 → fast-forward 83a7a99, integrated by the
  concurrent manager session ~10:56, independently verified + pins
  re-pinned by this tick). One musafir task at a time: 020 dispatches
  after 018 and 019 land. Finalize on the landed-019 HEAD.
- Overlaps measured on today's tree: 020's 62-id set ∩ 019's 277-id
  Part-B set — exactly {9255, 9258} (their events will carry both a 019
  divergence marker and the count note; different strings, both local,
  no slot collisions). 020's diff is note-only; it never touches what
  017/018/019 change beyond coexisting notes. Finalization re-measures
  the overlap on the real landed baseline.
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
