# Task 015 — O15 fix: «вышла в ноль» → stop_out at breakeven + auto-BU default

STATUS: **DRAFT** (2026-11-30 05:12 driver tick). NOT dispatched — task 014
is in flight (one musafir task at a time). Finalize on the LANDED 014 HEAD:
pin the base sha, re-run every number in §Integrator expectations on that
tree, re-verify both CLI sha pins against the 014 integration record.

Base for the draft numbers below: `8fb3193` (current hermes/build; pre-014
delivery).

## Ruling (ORACLE O15, verbatim essence)

- «вышла в ноль» = the breakeven stop was hit — zero loss. Event shape:
  **stop_out with stop_kind=breakeven** («БУ»), NOT a market exit, NOT
  price-returned commentary. The stop at the entry point triggers by
  itself; the engine records the outcome.
- **Default (engine semantics)**: after the FIRST take is taken, the stop
  automatically sits at breakeven — always — unless the channel said
  otherwise («тэйк без бу пока что» family; O3 already defines it as
  take-now + no BU move). Matches the broker's own automatic
  stop-to-breakeven (CONTRACTS §6 explicit-unsupported: the signal cannot
  suppress it).
- Acceptance reading point 2 CLOSED by this ruling.

## Corpus grounding (measured on 8fb3193, 2026-11-30 05:12)

- **9274** `#ada_l_18 - эта также спустя долгое время наконец-то вышла в
  ноль (одна из нескольких оставшихся старых сделок с начала года) \n\n
  Оба ранее поставленных тейка актуальны`. Current output: one `exit`
  event, `percent=1.0`, notes `full_close_is_cancel_then_exit_100` +
  `reading_point_exit_at_breakeven_vs_price_returned`; profile fact
  `exit_final` (no levels); ledger: ada_l_18 closed `exit_final` @9274,
  `takes=0` (old deal — take history outside the export window), stop
  level `None`. **The auto-BU default does NOT apply to it (no in-window
  take); the phrase itself carries the meaning.**
- Current stop_out events: exactly 3 — 8723 `#xmr_l_2 - выбил остатки в
  БУ`, 8871 `#dash_l_6 - этот выбил остатки в БУ`, 9090 `#dusk_l_7 -
  оставшаяся треть вылетела в БУ`. All serialize `wire_support=
  uncarryable` + `wire_notes=[broker_side_execution_report]`,
  `stop_kind=None`, `percent=None`, no notes. **Gap: the text states «в
  БУ» but the event carries no stop_kind — O15's event shape covers
  them.**
- «ноль»-family census: 13 messages. **Only 9274 is position-subject**
  («вышла», feminine — the deal/position exited itself). Corpus-wide
  «вышла» census: 2 hits — 9274 and one non-deal commentary («вышла с
  этим взломом Бинанс»). The other 12 stay OUT of scope (see §Reading
  point Q14): trader-subject exact «вышел/закрыл в ноль» — 8807, 9014,
  9020, 9045; approximate «около ноля»/«микро-» — 8766, 8794, 8863,
  8870 (×3 deals), 8967, 9103, 9104; 9173 is commentary (no events).
- Auto-BU population: 81 deals with ≥1 take; 48 with explicit БУ stop
  state; 43 with a «без бу» suppression event; **6 deals where the
  default newly applies** (takes ≥1, no explicit БУ, no «без бу»):
  comp_l_2, dusk_l_4, strk_l_2, uni_l_9, vvv_l_1, zec_l_11. (Measured
  via projection-note → deal mapping; recompute on the landed code at
  finalize.)

## Part A — profile + projection: the breakeven stop-out

**A1 (grammar).** A line matching the position-subject breakeven exit

```
_BREAKEVEN_POS_SUBJ_RE = r"\b(?:вышла|вышло|вышли)\b[^\n]{0,30}?\bв\s+ноль\b"
```

classifies as `stop_out` (the existing early-return slot beside
`_STOP_OUT_RE` — before exit classification, so the exit-verb matcher
«вышла\w*» at the exit path never fires for it). Guards keep their order
(`_NEG_INTENT_RE` still kills the line first). Boundary, pinned:
trader-subject «вышел/закрыл(ся) в ноль» (masculine, the trader acted)
and approximate «около ноля» (genitive «ноля», not accusative «ноль») do
NOT match — they stay exits. Corpus coverage: exactly 9274.

**A2 (level note).** A stop_out fact whose evidence line states the
outcome at breakeven — «в БУ» (the выбил/вылетел family) or the A1 «в
ноль» — carries a stop level:

```
Level(price=None, on_chart=False, role="stop", note="at breakeven")
```

New note token `_NOTE_AT_BREAKEVEN = "at breakeven"`, mapped in the
projection's `_stop_kind` → `"БУ"` (beside `fixed at averaged entry`).
No price is invented — «в ноль»/«в БУ» state the OUTCOME, not a level
price; `price=None`, `on_chart=False` (text-stated semantics, no chart
read involved).

**A3 (projection).** 9274's event becomes the standard stop_out shape:
`kind=stop_out`, `stop_kind="БУ"`, `percent=None`, `stop_price=None`,
`notes=()` — the `full_close_is_cancel_then_exit_100` note (an
exit-family note) and the `reading_point_exit_at_breakeven_vs_price_
returned` note (RESOLVED by O15) are both dropped; the note's regex
attachment in `_exit_event` no longer sees an exit fact anyway.
8723/8871/9090 change ONLY `local.stop_kind`: `null` → `"БУ"` (A2
level). `wire_support` stays `uncarryable` with
`broker_side_execution_report` — the stop executes itself (O15;
CONTRACTS §6); no signal-side wire action exists.

**A4 (ledger).** The existing stop_out application closes the deal:
ada_l_18 `closed=("stop_out", 9274, time)`, `remaining_share=0.0`. No
new ledger rule; `takes` stays `()`.

## Part B — ledger: the auto-BU default (state only, NO serialized change)

**B1 (suppression state).** `StopState` gains `no_bu_requested: bool =
False`. The ledger sets it when a `stop_stays` fact (the negated
`STOP_SET` the profile emits for «без бу», O3) applies to the deal; an
explicit stop statement at breakeven (`stop_in_bu`) or a
`BREAKEVEN_MOVE` clears it — last writer wins, the temporal reading of
O15's "unless the channel said otherwise". Update the `StopState`
docstring accordingly (it currently says breakeven tracks
BREAKEVEN_MOVE only).

**B2 (derived default).** `DealState` gains a read-only derived property
`stop_at_breakeven_by_default: bool`:

- `len(self.takes) >= 1` (after the FIRST take), AND
- no explicit stop statement/move was APPLIED AFTER the first take
  (statements before it — the announcement stop — are superseded by the
  default, per O15 "always"), AND
- not `stop.breakeven` and the stop level is not already БУ
  (`fixed at averaged entry` / `at breakeven`), AND
- not `stop.no_bu_requested`.

Ordering basis: the ledger's application log (FactApplication message
ids/times) — first take vs last stop-family fact. Implementation shape
is the implementer's; the SEMANTICS above are pinned.

**B3 (exposure).** `LedgerSummary` gains the auto-breakeven count (tests
and verification only). NOTHING in `project`/`serialize` changes from
Part B: the broker's auto-BU is not signal-side action — it is already
on the CONTRACTS §6 explicit-unsupported list ("no suppression of the
broker's automatic stop-to-breakeven after the first take") and the
existing `auto_bu_suppression_requested_not_carryable` note keeps its
exact current meaning (the channel ASKED; the wire cannot carry the
request; the engine honors it locally per O15's unless-clause).

## Part C — tests

1. Grammar units (synthetic lines): «#tag - наконец-то вышла в ноль» →
   STOP_OUT fact + `at breakeven` level; «вышло в ноль»/«вышли в ноль»
   likewise; «вышел в ноль» → exit (trader-subject); «закрыл в ноль» →
   exit; «около ноля» → exit; «выбил остатки в БУ» → STOP_OUT + `at
   breakeven`; «выбило по стопу» (no BU/ноль) → STOP_OUT without the
   level (today's shape); negated-intent guard still kills the line.
2. Projection: 9274's event shape exactly per A3 (kind, stop_kind,
   percent None, empty notes, uncarryable); 8723/8871/9090 stop_kind
   flip only; the reading-point note appears NOWHERE after the fix.
3. Ledger: ada_l_18 closes stop_out (remaining 0.0, takes ()); B1/B2
   unit tests — suppression set/clear, statements-after-first-take
   block the default, announcement-only stop does not, «без бу» deals
   excluded; corpus population test = the finalize-time pinned set
   (draft: 6 ids).
4. Corpus invariants (both CLI paths): per-message serialized diff vs
   the pre-fix run is EXACTLY {8723, 8871, 9090, 9274} on the default
   path and the same 4 lines on `--charts`; events 689 total with
   exit −1 / stop_out +1; facts 719 (count unchanged — 9274's fact
   changes kind and gains one level); one-of invariant everywhere; no
   new note kinds. Both sha pins move — the integrator re-pins after
   verification.

## Integrator expectations (DRAFT on 8fb3193 — RECOMPUTE at finalize)

- Facts: 719 (unchanged count); 9274 `exit_final` → `STOP_OUT` with one
  `at breakeven` stop level.
- Events: 689 → exit 288→287, stop_out 3→4; 9274 carried→uncarryable.
- Wire tallies (on 8fb3193): carried 412→411, degraded 187, uncarryable
  90→91. On the post-014 baseline (carried 411 per spec 014): 411→410.
- Ledger: closed exit_final 71→70, stop_out 2→3; open unchanged; B2
  population 6 (draft ids; recompute).
- Serialized per-message diff: exactly {8723, 8871, 9090, 9274} on both
  paths; 8723/8871/9090 = `local.stop_kind` only.
- Default-path and `--charts` CLI sha256 pins both move (4 lines each);
  re-pin in the integration record.

## Reading point Q14 (flag at the next owner touchpoint, with LIVE data)

The zero-exit phrase boundary: 12 corpus messages say near-zero exits
without the position-subject form — 8807/9014/9020/9045 «вышел/закрыл в
ноль» (trader-subject, exact zero) and 8766/8794/8863/8870×3/8967/9103/
9104 «около ноля»/«микро-» (approximate). Options: (a) all stay market
exits — the manager's recommendation, O15's rationale (the stop triggers
by itself, position-subject wording) does not transfer to a trader's
manual close; (b) trader-subject exact «в ноль» also becomes
stop_out@БУ; (c) the whole family does. Present with each message text
+ the engine's current event; the owner's answer becomes the next
O-number.

## In-flight-014 interaction (for the landing review)

Task 014 (dispatched 04:31, base 4b04f81) predates O15. On landing,
its review must confirm: the 014 per-message diff set {8774, 8794,
8804, 8936, 8941, 9166, 9277} does NOT intersect {8723, 8871, 9090,
9274}; 014's expectations (facts 719, events 688, closed 176/…,
untargeted 10, percents 180×1.0/95/12, wire 411/187/90) still hold on
its own tree; Part B's new StopState/DealState fields do not collide
with 014's additions (position_size_sp/remaining_size_sp/
FactApplication.applied_deal_id — different slots, but verify). Then
this spec's numbers get recomputed on the 014-landed HEAD at finalize.

## O16 interaction (ruled 05:20, after this draft)

O16 (redundant closes) landed mid-draft as commit 3f92267. 9090 sits
in BOTH specs' blast radius: O16 removes its false exit 1.0
(retrospective framing → COMMENTARY; the single stop_out is the
closer), this spec flips the same message's stop_out stop_kind to БУ.
Sequencing: whichever lands first, the other's 9090 delta shrinks to
its own field (016: the exit removal; 015: the stop_kind flip on the
surviving stop_out). At finalize, recompute on the then-current HEAD —
if 016's fix has landed, 015's 9090 delta is stop_kind ONLY and the
exit tally moves by 016's delta, not 015's (015's own delta stays
exit −1 from 9274 / stop_out +1). The 014 scope-guard property of
9090 (byte-identical after 014) is 014-scoped and pre-O16 — measure
each task's delta on its own baseline. O16's `ledger_redundant_close`
note does not touch 9274 (its exit IS the closure, not redundant).
