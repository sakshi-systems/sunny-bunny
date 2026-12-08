Writer: `a4153223711063193`, relieved 2026-12-08.

# Editor hand snapshot — Phase 6 amendments and the 6.12 escalation trace

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`. I (editor-19) committed nothing. Predecessors: `17-phase-6-measurements-docs-and-decomposition.md` (editor-17), and editor-18 (`ae4084f2624f2cc6f`), stopped mid-order with no snapshot. HEAD at my last round: `c65b73e` (6.11 landed; Phase 6 tasks 6.1 to 6.11 committed one by one by the orchestrator). The scratch folder is session-bound and may vanish: `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` (`ed17/` below is under it).

## Round 1 — the Phase 6 amendments (APPLY-EDIT, applied; later committed by the architect)

What editor-18 left in the tree: the Bulk selectors sentence in `docs/workloads/telegram-signals.md` (names `tickers by exception`), a half-done ARCHITECTURE `config/` line, the 13-line roadmap block and specs 0043 to 0055. I kept those and did the rest:

1. 6.2 and spec 0044 narrowed to `tickers by exception`; 0044's Contact bullet on `named tickers` removed (a fence around a neighbour); `all remaining pendings` guard kept (ambiguous in the order: I read "its sub-rule" as the `named tickers` skip, not the pendings guard; the coordinator confirmed keep).
2. Spec 0049 folded into 0052 and deleted (file numbers stay); line 6.7 folded into the merged 6.9; later tasks renumbered by a one-pass mapping from the original numbers (8→7, 9→8, 10→9 merged, 11→10, 12→11, 13→12). Final list: 6.1 stop-out states its stop (0043), 6.2 reach (0044), 6.3 outcome deals and repeated announcement (0045), 6.4 MissedMessage (0046), 6.5 hole (0047), 6.6 mark after a hole (0048), 6.7 chart port and flow (0050), 6.8 serializer and wire support (0051), 6.9 composition with the reader's identity (0052), 6.10 CLI (0053), 6.11 slice acceptance (0054), 6.12 whole-export acceptance (0055).
3. Tree counts removed from lines ("Expected: 50 of 55 …", "112 of the export's 164"); counts remain only in specs' Contact sections as ca3741e measurements.
4. `Deal.record_hole()` is the method (my name choice; the order pinned none), named in the 6.5 line; `step_missed` calls it.
5. ARCHITECTURE `config/` line: "the source mode and the channel identity; the profile is selected by the registry in composition".
6. Note 07: one bullet — `app` exports flow and composition together, composition imports the OCR adapter at its top, so importing the flow loads the adapters; Phase 7 decides it with the `adapters/telegram` exports.
7. Follow-up: note 06 Contracts now says "the `tickers by exception` selector skips …"; line 6.9 trimmed to about 785 characters plus the `Spec:` tag.

Gates after round 1: `pytest -q -m "not slow"` 575 passed, 30 deselected; pyright 0 errors; ruff clean. Method note for edits: roadmap and specs edited by small python scripts with `assert count == 1` on each old string; a one-pass mapping for the renumbering.

## Round 2 — the 6.12 escalation (REPORT-ONLY, answered)

Escalation file: `.ai-factory/reviews/trickster77777/47-6-12-apply-the-case-set-to-the-whole-export-implementer-1.md`. The whole-export run (`pytest -m export`, about 12 minutes) fails on `ada_l_18.json:9274` (printed uncertainty {deal, levels}, expected none) and `btc_l_22__btc_l_23.json:8741` (printed {levels}, expected none); slice mode passes both; 53 passed, 11 skipped, 2 failed. The implementer's uncommitted `pyproject.toml` and `tests/test_case_acceptance.py` were left as they were.

### Method (reusable) — scripts in `ed17/`

- `landed.py`: replay of the LANDED profile and engine over the whole export with the cached OCR evidence from `ed16/probe/compose.jsonl` (no OCR). The src diff ca3741e..HEAD touches no OCR file, so the cache is valid. It mirrors `ObservationFlow.step` (profile `interpret`, then `step`, `step_missed` or the outcome as is). `run(ids=None)` returns `(per-message record dict, engine)`; each record holds kind (`facts`, `missed`, `outcome`), results, `refs` for a missed message, the deals `ledger.concerned(id)` as (tag, serial, state, hole, prior_unknown). Running it as a script prints the two messages' results. It reproduced both of the implementer's failures exactly.
- `landed_trace.py`: for a deal tag, every message that touched it, with results, uncertainty, `refs` and concerned deals (`show("ada_l_18")`, `show("btc_l_22")`).
- `landed_ablate.py`: monkeypatches `TradersTeamProfile.interpret` to turn a `MissedMessage` of chosen ids into its plain outcome and prints the two messages' uncertainty for DROP in {}, {8712}, {9173}, {8712, 9173}.
- `old/` = `git archive ca3741e src | tar -x -C old` (the ca3741e source). `sim_old.py` = `sim.py` with the src path pointed at `old/src`; `simcheck_old.py` and `simdbg.py` run it (whole export, flags F8 BULK REP HOLE V1). `sim.py` itself cannot run against HEAD: the profile now returns `MissedMessage`, which `sim.interpret` does not iterate. `refdiff.py` (writes `refs_sim.json`: the Sim's references of the 164 outside-the-vocabulary messages) and `refdiff2.py` (diff against the landed `references`).

### What I found

- 9274: the chain is 8777 (deferred entry, `ada_l_18` serial 31, a live pending), 8791, 9001 (`all remaining pendings` cancel spends the pending, `close_if_spent` closes the deal; the engine learns no fills), 9173 (commentary ending in the bare tag lines `#btc_l_23 #sol_l_24 #ada_l_18 #eth_l_20 #link_l_11`; a `MissedMessage`; `_resolve_missed` returns the closed `ada_l_18` since no ada long is open; `record_hole()`), then 9274 stop-out under the closed tag: the `REDUNDANT_CLOSE_CLASSES` branch of `_route` sets `redundant_close=True`, and `_mark_hole` adds `deal` (redundant close) and `levels` (remainder exit level) with the reason "an earlier message of this deal was not processed"; no `stop` mark since the fact states `breakeven`.
- 8741: the deal `btc_l_22` (serial 1, prior_unknown, made by 8702's take under an unseen tag); 8712 («Вышел из всех лонгов, кроме:» plus seven bare tag lines, outside the vocabulary) is a `MissedMessage` whose references resolve `btc_l_22`, `zen_l_1`, `dash_l_5`, `xmr_l_2` (all open; btc_l_22 is an EXCEPTED deal) and holes them; the final exit 8741 has a remainder exit level, so `levels`.
- Ablation: 9274's marks depend only on 9173, 8741's only on 8712; dropping both gives no marks on either (9274 still prints `redundant_close`, uncompared, and docs-conformant).
- The mark rule itself equals the docs' three rules. The defect is where the hole is recorded. Landed `reading.references` reads every tag of every lone-tag line in any message; the ca3741e scratch helper `refs_of` skipped lone-tag lines (using the last lone line only as the tag of content lines under a pin). Measured on the 164 outside-the-vocabulary messages: scratch 112 with a reference (the figure in spec 0046's Contact, and the source of the docs' "5 of 34 name no deal"), landed 129; 20 messages differ. Groups: pin plus lone tag announcements (8835, 8893, 8946, 9294, 9295, 9298; the landed reading follows spec 0046's "a pinned message yields the tag of its lone tag line"); unpinned lists (8712, 8734, 8760, 8785, 8811, 8957, 8958, 8978, 9023, 9119, 9130, 9171, 9173; spec 0046's helper list reads a lone tag line only with a pin, so this goes beyond the spec); 8723 gains `#xmr_l_3`.
- Docs tension (my reading, reported; the coordinator and the heads decide): the rule text in "A message the profile does not process" and the grammar's "listed tags" support the landed reading; the limit sentence in "A hole in a deal's chain" says a bulk exception list and a status list name no deal, and the case files (slice lists carry neither 8712 nor 9173) agree with it. The docs settle the RESULT for these two messages (no mark) but give no rule the profile can apply: an exception list, a status list and a closing list («Закрыл эти лонги», 8734 and others, where a hole is right) all look the same to a lone-tag reader. The case's empty expectation is right in the slice; in the whole export it holds only if 8712 and 9173 leave no hole.

### Verification of the replay

Replay at HEAD: 9274 {deal, levels} + redundant, 8741 {levels}, equal to the implementer's output. Sim at ca3741e source: 9274 and 8741 print no uncertainty (reproducing the old 50 of 55). Both done in scratch, nothing written in the repo.

## What lies in no file

- The coordinator asked for no proposals beyond what the docs settle; I made none. The open fork is for the heads: (a) decide in the docs which unprocessed lists name deals, with a rule the profile can apply, then settle 6.12 (declare, change the case's slice list, or fix the reading); (b) spec 0046's Contact count (112 of 164, 89 resolved) is stale against the landed reading (129 of 164) — a count in a spec, to be read as an order of magnitude and not reconciled; (c) the docs limit sentence's "26 of 190 deals, 34 messages, 5 name no deal" was measured under the scratch reading.
- Two judgment calls of mine in round 1 that the order did not pin: the method name `record_hole`; keeping the `all remaining pendings` guard in 0044 and 6.2.
- Note 06 Contracts was stale after the narrowing (fixed in the follow-up); 0044's Now still describes `named tickers` as the code's present behaviour (true of the code).
- The 6.9 line was 1,284 characters after the merge before the follow-up trim; other lines run about 650 to 820.
- My context at relief: a few hundred thousand tokens; I did not compact.
