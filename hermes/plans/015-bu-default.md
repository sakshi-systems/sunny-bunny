# Task 015 — O15 fix: «вышла в ноль» → stop_out at breakeven + auto-BU default

STATUS: **FINAL** (2026-11-30 06:24 driver tick). Base: `6c0097c` (pushed
hermes/build HEAD; code tree identical to the task-014 integration 9fd517e —
`git diff 9fd517e 6c0097c -- src tests` is empty). Every number below
re-measured on that tree this tick (CLI JSONL re-read + engine dump +
single-message probes); the in-flight-014 interaction is RESOLVED (014
landed, diff-set disjointness proven — see the section at the end).

Base for the original draft numbers: `8fb3193` (pre-014); superseded by
the recompute above.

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

## Corpus grounding (measured on 8fb3193 2026-11-30 05:12; RE-VERIFIED
unchanged on 6c0097c by the 06:24 finalize tick — 014's proven diff set
{8774, 8794, 8804, 8936, 8941, 9166, 9277} touches none of these ids)

- **9274** `#ada_l_18 - эта также спустя долгое время наконец-то вышла в
  ноль (одна из нескольких оставшихся старых сделок с начала года) \n\n
  Оба ранее поставленных тейка актуальны`. Current output (re-verified
  06:24): one `exit` event, `percent="1.0"`, `wire_support=carried`,
  notes `full_close_is_cancel_then_exit_100` +
  `reading_point_exit_at_breakeven_vs_price_returned`; profile fact
  `exit_final` with `levels=[]` (probed directly); ledger: ada_l_18
  closed `["exit_final", 9274, "2026-10-05T16:17:23+06:00"]`,
  `takes=[]` (old deal — take history outside the export window), stop
  `{level: null, deferred: false, breakeven: false}`,
  `remaining_share=0.0`. **The auto-BU default does NOT apply to it (no
  in-window take); the phrase itself carries the meaning.**
- Current stop_out events: exactly 3 — 8723 `#xmr_l_2 - выбил остатки в
  БУ`, 8871 `#dash_l_6 - этот выбил остатки в БУ`, 9090 `#dusk_l_7 -
  оставшаяся треть вылетела в БУ`. All serialize `wire_support=
  uncarryable` + `wire_notes=[broker_side_execution_report]`,
  `stop_kind=None`, `percent=None`, no notes (re-verified 06:24). **Gap:
  the text states «в БУ» but the event carries no stop_kind — O15's
  event shape covers them.** (9090 also still carries its second
  `exit`/1.0/carried event — that is O16's target, untouched here.)
- «ноль»-family census: 13 messages. **Only 9274 is position-subject**
  («вышла», feminine — the deal/position exited itself). Corpus-wide
  «вышла» census: 2 hits — 9274 and one non-deal commentary («вышла с
  этим взломом Бинанс»). The other 12 stay OUT of scope (see §Reading
  point Q14): trader-subject exact «вышел/закрыл в ноль» — 8807, 9014,
  9020, 9045; approximate «около ноля»/«микро-» — 8766, 8794, 8863,
  8870 (×3 deals), 8967, 9103, 9104; 9173 is commentary (no events).
- Auto-BU population (RECOMPUTED on the post-014 engine dump, 06:24):
  82 deals with ≥1 take (was 81 — task 014 routed btc_l_23's 8936 take;
  btc_l_23 is EXCLUDED here: its stop 64330.0 is `fixed at averaged
  entry` = already at breakeven); 43 with a «без бу» suppression note;
  the candidates with takes≥1 + no explicit БУ (no `stop.breakeven`,
  stop level note ≠ `fixed at averaged entry`) + no «без бу» =
  **exactly 6 deals: comp_l_2, dusk_l_4, strk_l_2, uni_l_9, vvv_l_1,
  zec_l_11** — identical to the draft set; these six have NO stop level
  at all (stop.level=null). The other 32 with-takes non-«без бу» deals
  all carry `fixed at averaged entry` stops (already БУ — excluded per
  B2 bullet 3).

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
   path and the same 4 lines on `--charts`; events 688 total with
   exit −1 / stop_out +1; facts 719 (count unchanged — 9274's fact
   changes kind and gains one level); one-of invariant everywhere; no
   new note kinds. Both sha pins move — the integrator re-pins after
   verification.

## Integrator expectations (FINAL — recomputed on 6c0097c, 2026-11-30 06:24;
every number re-derived from the post-014 CLI JSONL + engine dump)

- Facts: 719 (unchanged count); 9274 `exit_final` (levels []) →
  `STOP_OUT` with one `at breakeven` stop level.
- Events: 688 total (unchanged) — exit 287→286, stop_out 3→4; 9274
  `carried` → `uncarryable`.
- Wire tallies: carried 411→410, degraded 187, uncarryable 90→91.
- Ledger: closed_total 176 (unchanged) — exit_final 74→73, stop_out
  2→3; bulk_keep 83, exit_bulk 17 unchanged; open 14 unchanged;
  ada_l_18 `closed=("stop_out", 9274, "2026-10-05T16:17:23+06:00")`,
  `remaining_share=0.0`, `takes=[]`.
- B2 population: exactly 6 — comp_l_2, dusk_l_4, strk_l_2, uni_l_9,
  vvv_l_1, zec_l_11 (recomputed; corpus test pins this set).
- Serialized per-message diff: exactly {8723, 8871, 9090, 9274} on both
  paths; 8723/8871/9090 = `local.stop_kind` `null`→`"БУ"` ONLY; 9274 =
  kind/percent/notes/wire per A3.
- Default-path and `--charts` CLI sha256 pins both move by design (4
  lines each). Pre-fix reference pins on this base: default
  586c6c1d8dd33833d50c3530a54e5e87b98e0222d533f2938d10ab42998257ae,
  --charts
  6d9da89d40e1ff00418e9985938e3da7c187a34fa0b04fd7c6f561f42ea9f84d
  (the 05:47 task-014 integration record). The integrator re-pins both
  after verification.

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

## In-flight-014 interaction (RESOLVED at the 05:47 integration)

Task 014 (dispatched 04:31, base 4b04f81) predates O15 — it has now
LANDED: musafir 9108a35 → cherry-picked 9fd517e on hermes/build and
independently verified by the 05:47 tick (gates "305 passed in 15.76s";
87/87 checks). Every point this section required is CONFIRMED:
- The 014 per-message diff set {8774, 8794, 8804, 8936, 8941, 9166,
  9277} does NOT intersect {8723, 8871, 9090, 9274} (proven exact diff
  set at integration).
- 014's expectations hold on its own tree: facts 719, events 688
  (exit 287), closed 176 (exit_final 74 / bulk_keep 83 / exit_bulk 17 /
  stop_out 2), open 14, untargeted 10, percents 180×1.0/95/12, wire
  411/187/90 — re-derived from the archived post-014 CLI JSONL and
  engine dump this tick.
- Part B's new StopState/DealState fields do not collide with 014's
  additions (position_size_sp / remaining_size_sp /
  FactApplication.applied_deal_id — different slots; the 05:47
  verification exercised the 014 fields with green gates).

## O16 interaction (ruled 05:20, after this draft)

SEQUENCING DECIDED (05:47 + this tick): 015 dispatches FIRST — 9090's
delta within 015 is the `stop_kind` flip on its surviving stop_out ONLY
(its exit 1.0 event stays until task 016 removes it; 016 measures its
own delta on its own baseline).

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

## O19 interaction (ruled mid-tick 06:29, commit 2283083 — AFTER this
spec's numbers were finalized; reconciliation by the 06:24 tick)

O19 (mirror-and-law: divergence markers, no invented stops) does NOT
change this task's scope or expectations:

- None of {8723, 8871, 9090, 9274} carries an auto-BU suppression note
  or gains a stop-less-deal marker within 015 — the per-message diff
  set stays EXACTLY the four ids.
- A2's at-breakeven level carries `price=None` — no stop price is
  invented; O19-B's "never invent a stop" holds by construction.
- B3's wording about `auto_bu_suppression_requested_not_carryable`
  ("keeps its exact current meaning") stays TRUE for THIS task: O19-A's
  extension of that note (stop_ref + the divergence marker «channel:
  no BU after this take; broker law: auto-BU — BU WILL be applied»)
  lands as DEDICATED task 019 on its own baseline (43 suppression
  notes, stop-less deals incl. the B2 six — `no_stop_in_channel` +
  `broker_requires_stop`, uncarryable; acceptance tallies for both
  counts). 015 must not preempt that surface.

## Corpus census addendum (06:24 tick, finalize re-check)

Corpus-wide breakeven-exit family = exactly 5 lines: the 3 known
stop_outs (8723/8871/9090 «выбил/вылетела … в БУ»), 9274 («вышла в
ноль»), and **9202** (`📌 LTC/USDT - 1D\n\nС текущих (т.к. прошлый
#ltc_l_7 выбил последнюю треть в БУ)\n\n#ltc_l_8`). 9202 is OUT OF
SCOPE for 015: the clause is a subordinate retrospective reference
inside ltc_l_8's ANNOUNCEMENT — the profile produces only ltc_l_8's
entry fact there (verified on the current tree: stop_out events stay
exactly {8723, 8871, 9090}); O16's retrospective→COMMENTARY principle
covers it. **Finding for the acceptance re-check (owner-facing, not a
015 defect):** the channel's own narrative at 9202 says ltc_l_7's last
third exited at БУ, while the ledger reconstruction holds ltc_l_7 as
`bulk_keep` closed @9277 with `remaining 1/3` — a mirror-vs-narrative
divergence to surface (O19 countable-marker spirit), not to silently
re-parse. 015 leaves 9202 byte-identical.
