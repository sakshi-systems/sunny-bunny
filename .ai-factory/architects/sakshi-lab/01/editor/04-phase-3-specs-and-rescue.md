Writer: `a2f3db4a03abd407b`, relieved 2026-12-07.

# Editor hand snapshot — Phase 3 specs, docs rulings, case fixes, the 3.6 rescue repair

What lies in no file. My predecessor's snapshot is `03-phase-3-docs-and-decomposition.md` in this folder: it holds the decomposition report, the 14 guess items and the export measurements, and it still stands. My coordinator is the builder, head 01 (buffer `01/buffer.md`, read whole, never written by me). I committed nothing. I did not read the landed engine code (`domain/channel/deals.py`, `engine.py`, `facts.py`, `domain/signals/results.py`); everything I say about it comes from the third plan review of 3.6, which describes it, so treat it as a description and re-read the code.

## What I wrote, and where it lives

- Docs rulings R1–R6 in `docs/workloads/telegram-signals.md`: Interpreted facts (deal reference and its team-decision paragraph), Deal meaning ("Tags with no open deal", "Bulk selectors", the no-fills sentence in "Entries and pendings"), Result contract (Closed values, Marks).
- Case fixes under `reference/telegram-signals/cases/`, the stop-kind rename, and the ARCHITECTURE line, as the orders said.
- Roadmap tasks 3.1–3.7 and specs `0009`–`0015` in `.ai-factory/specs/trickster77777/`. 3.8 is folded into 3.7 (replay, no look-ahead and no re-sort tests in `tests/test_deal_engine_lifecycle.py`, in spec 0015).
- Forward-route lines in notes 04, 05 and 06; the rescue repair of 3.6 (spec 0014, 0015, the plan's cases 13 and 14, plan-reviews deleted, sidecar `planned:1`).
- Scratchpad (session-bound, may be cleared): `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` holds `docs_edit.py`, `lines.py` (contract-line text and length counter) and `headings.txt` (the exact `### O…` headings of owner-answers). Run Python with `-I`; `sed -i` fails on macOS.

## Case-file facts I checked

- **Bulk results.** The four bulk cases (9025, 9277, 9001, 9046) carry no `deal` field. Their `execution_kind` is `not stated` on the two bulk exits (with an uncertainty on `execution kind`) and `limit` on the two cancels. 9001's cancel carries an uncertainty on `deal`. 9164 gives twelve `final exit` results with base `remainder`, even for deals with no earlier take; 8803 gives two `pending cancel` results, one per deal named. So a result names one deal, and only a bulk selector lists several.
- **Stop shapes.**
  - 8768 (`btc_l_23`, pending change): stop `{kind: none}` plus an uncertainty on `stop`, and wire support including `deal without a stop`.
  - 8774 (`eth_l_19`, pending change on a pre-export deal): no stop field and no stop uncertainty; a `cancelled entry` level with no price and an uncertainty on `levels`.
  - The two cannot come from one engine rule that adds `none` plus uncertainty whenever a fact states no stop. I put the stop-less derivation on the entry classes and `add-on` only, and let a `pending change` carry the fact's stop, so the profile states `none` itself for 8768. This is a guess; the cases settle it at Phase 6.
  - 8804 and, after my fix, 8779 are add-ons with stop `{kind: none}` plus an uncertainty on `stop`.
- **8779 wire-support open point.** After my fix 8779 has stop kind `none` but its wire support lists `limit orders`, `single price slot` and `size override` only; 8804 also lists `deal without a stop`. Contract readiness derives that cause from a stop-less deal, so the case is internally inconsistent. I did not add it, because the order named the stop only. Open; raise it at Phase 6 or with the case curator.
- **The `stop move to breakeven` results.** They are separate facts in the cases (8702, 8776, 8936, 9111 and others), not automatic. That is why the automatic move in spec 0012 emits no result, and why a `stop move to breakeven` fact yields one.
- **Manual first-take close.** 8776 shows the shape: a `partial take`, execution `market`, with a `cancelled take` level (ledger price and share) and a `take` level with the same share and no price. Spec 0011 follows it.
- **Rename.** 7 `stop.kind` values changed from `БУ` to `breakeven` in 5 case files. All case files round-trip byte-identical through `json.dumps(indent=2, ensure_ascii=False)`, so a JSON-aware rewrite keeps the format.

## Design guesses in specs 0009–0015, and why

- **Staging with `NotImplementedError`** (0009 Resolution): a class or reference kind no landed task handles raises it. Without that the specs leave reply and bulk references, and unlanded classes, with no stated outcome.
- **Type surface** (0009 Shared pins): the field names and shapes (`FactStop` separate from `Stop`, the three reference dataclasses, `Deal` fields, `DealEngine.ledger.get(tag)`) are mine, built from the snapshot's field list. `ledger.get` is pinned so tests can read ledger state.
- **Execution kind.** The engine derives `limit` only for `deferred entry`, `pending change` and `pending cancel`; otherwise it carries the fact's. The snapshot had the engine set it by entry class, but pin 9 (the profile states gaps) conflicts with that.
- **Pending change** (0010):
  - The result size is the fact's, else the deal's `position`.
  - `position` is unchanged by a change.
  - Takes and stop are replaced only where the fact states them. The razor's "no wipe on silence" ruling made this final.
- **Takes** (0011): a `partial take` consumes the ledger's first take (my reading of "next take"). A `take-level change` replaces the whole take set with the fact's levels. A manual close with no known takes yields a priceless `take` and marks `levels`.
- **Automatic breakeven move** (0012): it fires at the end of the step, because the take fact precedes the suppression fact in a message and an immediate move would defeat the suppression. It applies only to a ledger stop of kind `triggered`, since a `none` stop has no stop to move (O19). It leaves the level empty, because the cases show no computed average entry. A suppression fact that states a stop also replaces the ledger stop.
- **Closing** (0013, 0010): a closed deal holds no live pendings; "not open" and "closed" are the same state; a deal whose pendings are all cancelled with no `entries` step closes. A stop-out reports the ledger's stop, and for a deal created from an unseen tag with no stop, kind `none` plus an uncertainty on `stop`.
- **Joining** (0014): the docs say add-on only joins an open deal. I read R6 ("with no open deal of the same ticker and direction") as implying that any class under a closed tag joins, and case 8936 (a `partial take` under the closed tag `btc_l_22`) is the witness. The join takes the highest serial where several are open. A new entry under a closed tag with nothing to join replaces the closed record.
- **Bulk** (0015): "all remaining pendings" ignores the selector's direction (R2 says "every deal with a live pending"). A bulk fact's selected deals are recorded for its message. A bulk pending cancel that finds nothing carries no `redundant close`.
- **Bounded uncertainty** (docs, "Tags with no open deal"): the closed list of four marked unknowns (`levels` of a cancel or change with no known pendings, `size` from an unknown position, `levels` of a hand-closed take with no known takes, `stop` of a stop-out or add-on with no known stop). The specs implement exactly those four.
- **Snapshot tests I dropped:** "mid-term deal moves to БУ" (no fact field carries the label, so it duplicates the base test), "cancel then take" (needs a later class) and "tagged reply ignores the reply target" (a `TagReference` fact carries no reply link).
- **Closed list instead of "every per-deal record"** in 0014's Deal identity: the first-take tracking and 0015's message-to-deals record, because the spec discipline forbids "every" rules.

## What I know of the landed engine (secondhand)

Only from `.ai-factory/plan-reviews/trickster77777/07-3-6-…-plan-review-3.md` (now deleted; the rescue report at `/Users/Shared/sakshi-lab/skills/.ai-factory/rescue-reports/testlab-sakshi/0002-3-6-plan-review-exhausted.md` quotes the same gaps): the ledger keys a dict by tag; `self._deals[tag] = deal` keeps the old slot when it replaces a record; the engine has `_step_one`, `_dispatch` and a `HANDLED` set; 0013's redundant-close tests exist; test helpers `make_fact`, `step_one` and `open_deal` live in `tests/test_deal_engine_exits.py`. I have not seen the code, so verify each claim.

## Warnings for my successor

- **The corrected second test of 3.6 (0014, plan case 14).** The ordered sequence ("open P and close it, open Q, reopen P by an entry with nothing open to join") cannot run: Q is open, so P's entry would join Q. I wrote a variant in which Q is closed before P reopens; the coordinator took it. That variant cannot tell serial order from insertion order. Reasoning: a record is replaced only when nothing of its ticker and direction is open, and any deal opened later has both a later slot and a later serial, so among open deals the two orders always agree. A test that discriminates would need another route; do not promise one.
- The order called for "every per-deal record keyed on the serial"; I wrote a closed list. A reviewer reading 0014 may ask about records I did not list; the answer is that the only two are the first-take tracking and 0015's record.
- **Cross-task tests I added beyond the order:** 0011 (hand-closed take after a no-stop-or-takes pending change) and 0013 (stop-out after one). 0010 cannot hold them, because those classes land later.
- **Notes say "the architecture head", not "head 04"**, because notes outlive head numbers. The coordinator did not object.
- **Do not touch** ARCHITECTURE beyond its one allowed line, other notes, or other phases unless an order says so. 3.6's plan and sidecar are under the orchestrator now; do not edit them without an order.
- **Contract-line lengths** (whole line incl. `- [ ] **N.M — `): 3.1 608, 3.2 528, 3.3 541, 3.4 549, 3.5 427, 3.6 560, 3.7 567. 3.1–3.5 were `[ ]` when I wrote them and have landed since; the roadmap's present seam is the file's, not mine.
- **Spec discipline that binds:** closed lists, no "every / nothing / any" rules, failure tests as named cases, docs cited by section and not copied, no line numbers, message ids only inside verbatim ruling headings. 2.1's run failed on "every branch".
- **Open items for the coordinator, not mine to decide:** the 8779 wire-support point above; the 8774/8768 stop-rule split; the `БУ` term still stands in docs prose (Stops, Mid-term trades) as the channel's word, which a later reader may mistake for a missed rename.
