# Acceptance — the composed product against the corpus and the action classes

Roadmap Phase 8. This report accepts the composed product — the saved-export reader, the first channel's
profile over the chart extractor, the temporal deal engine and the JSON output adapter, assembled by
`analyst.app.compose` — against the agreed action classes and the accepted corpus, on the local input
boundary and on the live boundary. Every table between the two `acceptance` markers is rendered from an
actual run by `tests/acceptance_report.py`, and `tests/test_acceptance.py` renders it again from the composed
run and fails if the committed text differs; the summary below the command is likewise held to the run by a
test. The prose around the tables is read by hand against the same records.

**Verdict of this acceptance, in one paragraph.** The composed product passes: all 100 cases of the accepted
corpus pass the harness (88 field for field, 12 over declared differences, each named with its cause and the
rule or ruling the engine follows where one decides it — none is an expectation corrected to match the
engine), the run is reproducible, the fake-client live suite is green, the live smoke against the test channel
was performed, and the three gates pass. The corpus, the engine, the profile and the live path were realigned to
the owner's answers to the closing card (O37–O44) before this measure: 27 cases were re-derived, re-marked or
added under them. **The live smoke was performed on 2026-12-10**, against «Mozart Analyst Test», in session D, at
`784ffa9`: the eight probes read — nine observation lines with the edit — five photos fetched and read, eleven
result lines; the deal `inj_l_5` was led from its announce to its final take, and the edit's warning was logged.
The evidence is in [docs/live-smoke.md](live-smoke.md). What is *not* verified is stated in the last section and
is not small: the owner's verdict on the built product was never given (N3), a deletion cannot be observed on the
Bot API path, everything only a real channel in production delivers is unshown, and acceptance still carries
places where the product answers «uncertain» where a reader of the channel would act, or words one thing beside
another — each is written down with the message ids and a proposed follow-up, none was guessed away; two of the
four found at the first acceptance were settled by those answers.

## 1. The run

```sh
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary --out results.jsonl
```

| | |
|---|---|
| Input | the saved export, 576 observations (470 photo references, 466 files; 422 charts read) |
| Output | 792 lines, one JSON object per result, in the observations' original order |
| Wall time | **4 min 33 s** (`/usr/bin/time -v`: 4:33.52; 273.1 s in-process) — the machine otherwise idle |
| Chart reads | 422 images, 271.6 s, **0.64 s per image** (0.65 s on the second run of the same tree) — the run is the OCR's cost |
| Peak memory | 476,084 kB (465 MiB) |
| Run at | 2026-12-10, 13:48:43 → 13:53:16 UTC, on a 4-core machine |
| Tree | `f82e129`'s tree — the owner gate's record (O46): the rulings file, the contract and the tests; no line of the engine and no corpus record moved — measured after its commit, on a clean tree; this report's own edit is the next commit. The committed tree is bound to this report by `tests/test_acceptance.py` |
| `results.jsonl` | SHA-256 `afccfc0d376e15b3b157cd95e326639c3cbc68d1e58c7f0035e1ed4c9ca26427` — the previous render's own file, byte for byte |

**Reproducible — the same input gives an identical output.** Three independent checks:

1. The command was run twice, back to back, each in its own process, on `f82e129`'s clean tree — the owner
   gate's record (O46), which moves no line of the engine and no corpus record. The second run (13:53:16 →
   13:57:53 UTC, 4:36.41 wall, 275.9 s in-process, 0.65 s per image) wrote a file with the same SHA-256
   (`afccfc0d…6427`): byte for byte identical, 792 lines each. The two summaries are equal except the measured
   `seconds` and the chart timing. The table above and the summary below are from the first of the two runs.
2. The acceptance harness replays the recorded OCR readings instead of the models. Its fold of the whole export
   equals the real-OCR run **record for record: 792 of 792 lines identical** — so everything the suite asserts
   is asserted on the run's own output.
3. Asserted in tests: `tests/test_acceptance.py::test_the_same_input_gives_an_identical_output_on_a_bounded_slice`
   reads the first 13 observations by two fresh composed pipelines, charts on, and holds the lines equal — and
   equal to the first lines of the whole export's run (the engine never looks ahead, O26);
   `tests/test_cli.py::test_the_same_command_run_twice_gives_an_identical_output` runs the command twice in two
   processes and holds the result files byte-identical and the summaries equal.

Before the rulings update this report was measured three times — on `8994f01`'s tree and, after the review
round, on `e01c0af` and `675baf7` — with one SHA-256 (`2267e6d9…96d0`, 793 lines). The update (MUSA-15)
changed the output: an unpriced take is a market close at the current price of its chart (O37), the
unborn-deal records are logged as important (O44), 8795's announce is a warning (O43), and `chr_l_5` no
longer reaches the bulk exit of 9277 (O38) — so the file above is a new one: measured twice on `1d4d908` and
twice more after the review round, on `f96fcea` and on `025a95e` — four measures with one SHA-256. The review
round changed no record of the export: it holds no edit, no announce over an unattributable panel and no entry
change with media that is no photo — the paths the round touched. The owner gate's record (MUSA-19) changed no
record either — it moves no line of the engine — so the two measures on `f82e129` give that SHA-256 again: six
measures of one file.

The summary of the measured run, as the command printed it:

<!-- acceptance:summary -->
```json
{"observations":576,"context_observations":0,"results":792,"signals":{"total":715,"by_action":{"entry_market":106,"entry_deferred":79,"entry_change":98,"entry_cancel":43,"entry_filled":21,"add":1,"take":123,"take_plan_change":15,"stop_set":50,"stop_suppress":41,"exit":133,"stop_out":4,"retraction":1}},"no_signals":{"total":77,"by_reason":{"commentary":54,"unhandled":4,"voice_not_signal":2,"duplicate_announcement":4,"unborn_deal":13}},"important":18,"unhandled_messages":4,"support":{"supported":305,"unsupported":384,"informational":26},"uncertainty":{"level_unresolved_chart":5,"candidates_not_picked":3,"chart_doubt":1,"reading_contested":1,"panel_mapping_unsettled":3,"entry_kind_not_stated":6},"anomaly_markers":{"ledger_redundant_close":12,"share_above_free_remaining":0,"never_announced_deal":0,"context_before_window":17,"ledger_no_open_position":30,"no_stop_in_channel":4},"markers":{"context_before_window":17,"ledger_no_open_position":30,"ledger_redundant_close":12,"late_report":2,"auto_bu_suppressed":41,"no_stop_in_channel":4,"withdrawn":41,"reactivated":1,"timeframe_changed":4,"stop_price_unresolved":1,"level_unresolved_chart":8,"timeframe_unresolved":1,"candidates_not_picked":3,"chart_doubt":1,"chart_gives_no_level":1,"message_not_processed":4,"ignored_extra_text":208,"size_note":3,"reconciliation_note":3,"reference_price_approximate":1,"bulk_targets_outside_ledger":2,"manual_activation":10,"reading_contested":1,"panel_mapping_by_order":3,"price_from_text_overrides_chart":1},"divergences":{"broker_requires_stop":4,"auto_bu_will_be_applied_by_broker":41},"deals":{"announced":5,"open":11,"closed":147,"withdrawn":21,"members":1},"deletes":0,"charts":{"images":422,"seconds":271.625,"per_image_seconds":0.6437},"seconds":273.066}
```

`signals.total` counts the one `retraction` record beside the 714 signals; `results` (792) is the whole stream.
`important` is 18 — the warning log (RES-8): the thirteen unborn-deal records (O44), the four bulk records whose
targets stay unclear (8712, 8940, 9025, 9277 — O33) and 8795's announce over a chart of another grammar (O43).
The ledger at the end holds 147 closed, 21 withdrawn, 11 open and 5 announced deals, and one tag joined to a
position by an add (`btc_l_22`, a member of `btc_l_23`, O14). With charts off the run takes about 1.3 seconds
and yields 793 results — one more than with charts on, and it falls at **9277**, the only message whose record
count differs (21 → 22). 9175's «второй тейк» yields one record either way: with its chart it is the
second take — at market, at the current price 11.748 (O37): 50 % of the original, 100 % of the free
remainder — and it closes `link_l_11`; with the levels
unresolved it is a take with no price and no share that closes nothing, so the deal is still open when 9277's
bulk exit reaches it and is closed there, as `exit link_l_11`. 9175's own record — the take that closes
nothing — is logged as important since the close-out: a close the engine cannot size does not pass silently
(RES-8, O46). It is the charts-off run's eighteenth beside its thirteen unborn-deal records and four bulk
records (8795's warning, O43, needs its chart); the bulk exit that closes the deal carries none, and no
message of the charts-on run is such a close. The text alone says less than the chart, as O8
says.

<!-- acceptance:begin — generated by `uv run python tests/acceptance_report.py`; edit the script, not these lines -->
## The run's tables

### Results by action class, beside the corpus

| Action class | Results over the export | Messages | Corpus cases | Corpus records: exact · declared | Representative export messages (deal) |
|---|---|---|---|---|---|
| `entry_market` | 106 | 104 | 9 | 9 · 4 | 8704 (zen_l_1), 8808 (hype_s_1), 8809 (xrp_s_1), 8821 (xaut_l_1), 8833 (btc_s_6), 8835 (bnb_s_6), 8896 (algo_l_8), 9008 (sei_l_12) … (+1 more) |
| `entry_deferred` | 79 | 79 | 8 | 10 · 1 | 8700 (1000pepe_l_25), 8723 (xmr_l_2), 8732 (dusk_l_4), 8742 (btc_l_23), 8795 (eth_l_20), 8865 (ton_l_9), 8909 (comp_l_3), 8946 (uko_l_1) |
| `entry_change` | 98 | 98 | 2 | 2 · 0 | 8701 (1000pepe_l_25), 8768 (btc_l_23) |
| `entry_cancel` | 43 | 20 | 11 | 9 · 7 | 8700 (1000pepe_l_25), 8716 (dusk_l_4), 8752 (chz_l_4), 8755 (jto_l_3), 8782 (scrt_l_2), 8786 (dusk_l_5), 8788 (zro_l_1), 8803 (link_l_11) … (+3 more) |
| `entry_filled` | 21 | 20 | 6 | 8 · 7 | 8752 (chz_l_4), 8755 (jto_l_3), 8803 (link_l_11), 8843 (zec_l_11), 9056 (xcu_l_1), 9113 (xag_l_3) |
| `add` | 1 | 1 | 1 | 1 · 0 | 8804 (btc_l_22) |
| `take` | 123 | 123 | 19 | 33 · 4 | 8713 (xmr_l_2), 8776 (cc_l_1), 8843 (zec_l_11), 8915 (neo_l_3), 8920 (neo_l_3), 8925 (ton_l_9), 8947 (chr_l_5), 8951 (chr_l_5) … (+10 more) |
| `take_plan_change` | 15 | 15 | 9 | 12 · 3 | 8752 (chz_l_4), 8756 (jto_l_3), 8757 (hype_l_8), 8763 (rose_l_8), 8791 (ada_l_18), 8792 (xrp_l_16), 8793 (sol_l_24), 8936 (btc_l_22) … (+1 more) |
| `stop_set` | 50 | 50 | 8 | 16 · 2 | 8713 (xmr_l_2), 8776 (cc_l_1), 8915 (neo_l_3), 8920 (neo_l_3), 8936 (btc_l_22), 9066 (inj_l_5), 9068 (fil_l_3), 9077 (dusk_l_7) |
| `stop_suppress` | 41 | 41 | 6 | 13 · 0 | 8925 (ton_l_9), 8991 (rune_l_11), 9032 (chr_l_7), 9050 (dusk_l_7), 9113 (xag_l_3), 9255 (sol_l_24) |
| `exit` | 133 | 67 | 14 | 40 · 6 | 8704 (zen_l_1), 8712 (bnb_l_19), 8734 (zen_l_1), 8807 (xrp_l_16), 8811 (hype_s_1), 8833 (btc_s_6), 8936 (btc_l_22), 8937 (xrp_s_2) … (+8 more) |
| `stop_out` | 4 | 4 | 3 | 3 · 1 | 8723 (xmr_l_2), 9090 (dusk_l_7), 9274 (ada_l_18) |
| `retraction` | 1 | 1 | 2 | 5 · 0 | 8713 (xmr_l_2), 8920 (neo_l_3) |
| `commentary` | 54 | 54 | 15 | 15 · 0 | 8710, 8800, 8806 (btc_l_22), 8810 (xrp_s_1), 8813, 8921 (neo_l_3), 8941 (btc_l_22), 8955 … (+7 more) |
| `unhandled` | 4 | 4 | 3 | 3 · 0 | 8996 (xag_l_2), 9165 (icp_l_4), 9166 (icp_l_4) |
| `voice_not_signal` | 2 | 2 | 2 | 2 · 0 | 8787, 9284 |
| `duplicate_announcement` | 4 | 4 | 4 | 8 · 0 | 8866 (ton_l_9), 8897 (algo_l_8), 8910 (comp_l_3), 9009 (sei_l_12) |
| `message_deleted` | 0 | 0 | 1 | 1 · 0 | 8716 (dusk_l_4) |
| `unborn_deal` | 13 | 9 | 6 | 8 · 1 | 8702 (btc_l_22), 8703 (btc_l_22), 8706 (wlfi_l_1), 8741 (btc_l_22), 8774 (eth_l_19), 8779 (bnb_l_19), 8794 (eth_l_19) |

Over the export the run holds **792 results**. The corpus pins **165 expected results in 100 cases** (88 cases field for field, 12 over a declaration): **142 records exact, 23 declared**. Every case passes the harness (`uv run pytest tests/test_acceptance.py`); the declared differences are below.

### Declared differences — the cases that pass over a declaration

A declaration is a field on which the composed run departs from the accepted corpus, with its cause. The harness fails when a declared difference disappears, so the table is evidence, not a blanket. No expectation in `cases.json` was edited to match the engine.

| Case | Record | Field | The cause |
|---|---|---|---|
| `bulk-cancel-9001` | [0] `entry_cancel`  · 9001 | `scope` | the scope's kind and exceptions equal; its note is the profile's one wording where the corpus writes a note per message |
| `bulk-cancel-9046` | [0] `entry_cancel`  · 9046 | `scope` | the scope's kind and exceptions equal; its note is the profile's one wording where the corpus writes a note per message |
| `cancel-8706` | [0] `unborn_deal` wlfi_l_1 · 8706 | `markers` | the corpus keeps level_unresolved_chart on the unborn record, carried from the cancel record before O32 re-derived it; the profile's cancel fact carries none (O30) and the unborn record carries no level for it to be true of (NOSIG-8) |
| `cancel-fill-plan-8752` | [0] `entry_cancel` chz_l_4 · 8752 | `markers` | the cancel half records the withdrawal it causes at that instant (O22, FACT-17: the engine applies a message's facts in the text's order and never looks ahead); the corpus omits it when the same message reports the fill |
| `cancel-fill-plan-8752` | [1] `entry_filled` chz_l_4 · 8752 | `markers` | «вошел по текущим» is a hand entry at market: the engine marks manual_activation (FACT-3, RES-4), which the corpus's record of the fill omits |
| `cancel-fill-plan-8752` | [2] `take_plan_change` chz_l_4 · 8752 | `levels` | the plan set anew replaces the announce's take 0.06195, and the record lists it cancelled with its original share (READY-1: cancel + place, as the split records do); the corpus's record names the note and omits the cancelled level |
| `delete-multi-8833` | [0] `exit` btc_s_6 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `delete-multi-8833` | [1] `exit` eth_s_5 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `delete-multi-8833` | [2] `exit` xrp_s_2 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `exit-shorts-8937-8939` | [0] `exit` xrp_s_2 · 8937 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `exit-shorts-8937-8939` | [1] `exit` bnb_s_6 · 8938 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `exit-shorts-8937-8939` | [1] `exit` bnb_s_6 · 8938 | `timeframe` | the announce's text states no timeframe; the engine never invents one — the corpus derives 1D |
| `exit-shorts-8937-8939` | [2] `exit` eth_s_5 · 8939 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `fill-manual-8755` | [0] `entry_cancel` jto_l_3 · 8755 | `markers` | the cancel half records the withdrawal it causes at that instant (O22, FACT-17: the engine applies a message's facts in the text's order and never looks ahead); the corpus omits it when the same message reports the fill |
| `fill-manual-8755` | [1] `entry_filled` jto_l_3 · 8755 | `markers` | the profile compares the text's 0.4515 with the chart's purple 0.4510 and marks price_from_text_overrides_chart (FACT-10, O8) — a marker the corpus's record does not carry |
| `late-report-9056` | [0] `entry_filled` xcu_l_1 · 9056 | `markers` | timeframe_changed rests on a 24H announce the export does not hold: 8893 is on 4H and the message's chart is on 4H — nothing changes (O34) |
| `late-report-9056` | [0] `entry_filled` xcu_l_1 · 9056 | `symbol` | the export's announce of xcu_l_1 is 8893 «Медь (XCUUSD) - 4H»; the corpus's context is a synthetic announce with symbol XCU on 24H |
| `late-report-9056` | [1] `take` xcu_l_1 · 9056 | `markers` | as the fill: no timeframe changes |
| `late-report-9056` | [1] `take` xcu_l_1 · 9056 | `symbol` | as the fill: XCUUSD is the announce's own token (8893) |
| `short-8835` | [0] `entry_market` bnb_s_6 · 8835 | `markers` | timeframe_unresolved follows the unstated timeframe (UNC-2) |
| `short-8835` | [0] `entry_market` bnb_s_6 · 8835 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `short-8835` | [0] `entry_market` bnb_s_6 · 8835 | `stop` | the stop's timeframe is the deal's, which the text did not state (FACT-15, UNC-2: carried unresolved, not assumed) |
| `short-8835` | [0] `entry_market` bnb_s_6 · 8835 | `timeframe` | the announce's text states no timeframe; the engine never invents one — the corpus derives 1D |
| `shorts-8833` | [0] `entry_market` btc_s_6 · 8833 | `markers` | the image phase mapped the three panels to the three deals in the text's order and marks it (panel_mapping_by_order, UNC-7) beside the standing panel_mapping_unsettled; the corpus's records carry neither marker |
| `shorts-8833` | [0] `entry_market` btc_s_6 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `shorts-8833` | [1] `entry_market` eth_s_5 · 8833 | `markers` | as the first: panel_mapping_by_order |
| `shorts-8833` | [1] `entry_market` eth_s_5 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `shorts-8833` | [2] `entry_market` xrp_s_2 · 8833 | `markers` | as the first: panel_mapping_by_order |
| `shorts-8833` | [2] `entry_market` xrp_s_2 · 8833 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `stop-out-and-announce-8723` | [1] `entry_deferred` xmr_l_3 · 8723 | `quote` | the announce's text names no quote (a hedge short listed by ticker, or an inline announce); FACT-13 leaves it unknown and the engine never invents one — the corpus derives USDT |
| `take-8915` | [0] `take` neo_l_3 · 8915 | `stop` | the export's announce 8850 (photo 5863) carries a chart of another instrument (prices 2.4–3.25, no header); the corpus rests on a synthetic announce with NEO prices — the engine carries the stop the announce drew (RES-6) |
| `take-8915` | [1] `stop_set` neo_l_3 · 8915 | `stop` | the БУ is the entry point (PIN-4), and the entry the announce's chart shows is 2.835, not the NEO entry the corpus's synthetic announce carries |

### Uncertain outcomes, by marker

Every record that carries an uncertainty entry or an unsettled marker, grouped by the marker that says what is unsettled. Nothing here was resolved by guessing.

| Marker | Records | Messages | What is unsettled |
|---|---|---|---|
| `level_unresolved_chart` | 8 | 8795, 8916, 8948, 9007, 9049, 9051, 9144, 9151 | UNC-1 — the price is on the chart and was not settled |
| `stop_price_unresolved` | 1 | 9199 | FACT-15 — a fixed stop's price is not yet known |
| `timeframe_unresolved` | 1 | 8835 | UNC-2 — a needed timeframe is absent |
| `candidates_not_picked` | 3 | 8916, 8948, 9007 | UNC-3 — several candidates, none picked |
| `level_count_never_pick` | 0 | — | UNC-4 — stated count and candidates disagree |
| `chart_doubt` | 1 | 9144 | UNC-5 — the extraction doubts a read line |
| `reading_contested` | 1 | 9274 | UNC-6 — the message supports more than one reading |
| `entry_kind_not_stated` | 6 | 8808, 8809, 8833, 8835 | FACT-14, UNC-6 — the announce states no entry word |
| `panel_mapping_unsettled` | 3 | 8833 | UNC-7 — several panels, none named to a deal |
| `panel_mapping_by_order` | 3 | 8833 | UNC-7 — the panels mapped in the text's order |

### Unsupported outcomes, by wire note

**384 results are `unsupported`** — at least one wire note names what today's `SignalEvent` cannot carry. A result that meets several limits stands under each of its notes, so the rows overlap; the result keeps the channel's meaning and is never narrowed to the wire.

| Wire note | Results | Messages | The limit it names |
|---|---|---|---|
| `candle_close_stop_not_carryable` | 280 | 8700, 8701, 8704, 8705, 8707, 8708, 8709, 8711, 8714, 8715, 8717, 8718, 8719, 8720, 8721, 8722, 8723, 8724, 8725, 8726, 8727, 8728, 8729, 8730, 8731, 8732, 8733, 8736, 8737, 8738, 8739, 8740, 8744, 8745, 8748, 8749, 8750, 8751, 8753, 8754 … (+238 more) | READY-6 — a price-crossing triggered order is not candle-close confirmation |
| `level_change_cancel_place` | 112 | 8701, 8714, 8715, 8727, 8728, 8729, 8730, 8733, 8737, 8738, 8739, 8744, 8751, 8752, 8754, 8756, 8757, 8761, 8762, 8763, 8765, 8768, 8770, 8771, 8772, 8773, 8775, 8780, 8781, 8784, 8791, 8792, 8798, 8799, 8858, 8861, 8862, 8869, 8872, 8873 … (+72 more) | READY-1 — in-place repricing is unavailable: a level change is cancel + place |
| `cancel_not_carryable` | 43 | 8716, 8752, 8755, 8782, 8783, 8786, 8788, 8803, 8908, 8918, 8926, 8943, 8950, 8971, 8999, 9000, 9001, 9046, 9143, 9200 | READY-2 — the wire has no cancel action |
| `auto_bu_suppression_not_carryable` | 41 | 8925, 8991, 8997, 9005, 9032, 9035, 9047, 9048, 9050, 9053, 9055, 9060, 9075, 9084, 9087, 9113, 9142, 9148, 9161, 9162, 9191, 9201, 9207, 9208, 9209, 9213, 9217, 9218, 9220, 9228, 9229, 9230, 9231, 9234, 9236, 9237, 9239, 9255, 9258, 9267 … (+1 more) | READY-5 — the wire cannot ask the broker not to move its stop |
| `source_relative_size_override_not_carryable` | 13 | 8742, 8768, 8769, 8777, 8778, 8795, 8798, 8804, 8821, 8822, 8833, 8835 | READY-4 — an N СП size is not carryable |
| `multi_level_single_price_slot` | 11 | 8742, 8752, 8756, 8757, 8763, 8768, 8791, 8792, 8793, 8804, 8981 | READY-8 — the wire has one price slot; the result keeps every level |
| `stop_required_by_wire_input` | 4 | 8742, 8768, 8795, 8804 | READY-7 — the channel gave no stop; the wire's input shape requires one |
| `stop_price_unresolved` | 1 | 9199 | READY-6 — the stop fields have no price to carry |

### Divergence markers — where the broker's law will differ from the channel

| Divergence marker | The prediction | Results | Messages |
|---|---|---|---|
| `broker_requires_stop` | The entry is emitted as the channel gave it, without a stop; the broker's current input requires one, so the position will not be accepted as it stands. | 4 | 8742, 8768, 8795, 8804 |
| `auto_bu_will_be_applied_by_broker` | The broker moves the stop to breakeven after the first take although the channel asked not to. | 41 | 8925, 8991, 8997, 9005, 9032, 9035, 9047, 9048, 9050, 9053, 9055, 9060, 9075, 9084, 9087, 9113, 9142, 9148, 9161, 9162, 9191, 9201, 9207, 9208, 9209, 9213, 9217, 9218, 9220, 9228, 9229, 9230, 9231, 9234, 9236, 9237, 9239, 9255, 9258, 9267 … (+1 more) |

### Anomaly markers, with their messages

The six markers the summary reports as anomalies (the contract's names for the brief's list).

| Anomaly marker | Records | Messages |
|---|---|---|
| `ledger_redundant_close` | 12 | 9171 |
| `share_above_free_remaining` | 0 | — |
| `never_announced_deal` | 0 | — |
| `context_before_window` | 17 | 8702, 8703, 8706, 8741, 8774, 8779, 8794, 8804, 8936, 8998, 9227 |
| `ledger_no_open_position` | 30 | 8713, 8743, 8764, 8789, 8796, 8807, 8870, 8925, 8936, 8958, 8967, 8978, 8981, 9054, 9055, 9063, 9084, 9130, 9142, 9161, 9162, 9164, 9199, 9204, 9255, 9274 |
| `no_stop_in_channel` | 4 | 8742, 8768, 8795, 8804 |

### Logged as important — the warning log (RES-8), and the messages not processed

| What | Records | Messages |
|---|---|---|
| `importance: important` — the warning log: a deal that began outside the visible messages (O44), a bulk instruction whose targets could not be made concrete (O33), an edit's revision (O39), an entry change without its chart (O41), a chart of an unknown grammar (O43) | 18 | 8702, 8703, 8706, 8712, 8741, 8774, 8779, 8794, 8795, 8940, 8998, 9025, 9227, 9277 |
| `unhandled` — outside the standard set, ignored with the note that the message was not processed (O4, O7) | 4 | 8824, 8996, 9165, 9166 |

### The lifecycles walked end to end

### `btc_l_22 / btc_l_23` — messages 8702 → 8941

13 records name the tag in the run; 0 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8702 | `unborn_deal` | btc_l_22 | — | — | — | — | — | — | context_before_window · unknown |
| 8702 | `unborn_deal` | btc_l_22 | — | — | — | — | — | — | context_before_window · unknown |
| 8702 | `unborn_deal` | btc_l_22 | — | — | — | — | — | — | context_before_window · unknown |
| 8703 | `unborn_deal` | btc_l_22 | — | — | — | — | — | — | context_before_window · unknown |
| 8741 | `unborn_deal` | btc_l_22 | — | — | — | — | — | — | reference_price_approximate, context_before_window · unknown |
| 8742 | `entry_deferred` | btc_l_23 | zone 84090.0 ×0.5; zone 71560.0 ×0.5 | — / — (original) | — | none | limit · 71560.0 | unsupported · multi_level_single_price_slot, source_relative_size_override_not_carryable, stop_required_by_wire_input | no_stop_in_channel · announced |
| 8768 | `entry_change` | btc_l_23 | zone 84090.0 ×0.5 (cancelled); zone 71560.0 ×0.5 (cancelled); zone 81770.0 ×0.5; zone 69240.0 ×0.5 | — / — (original) | — | none | limit · 69240.0 | unsupported · level_change_cancel_place, multi_level_single_price_slot, source_relative_size_override_not_carryable, stop_required_by_wire_input | no_stop_in_channel · announced |
| 8804 | `add` | btc_l_22 | zone 64330.0 ×0.5; zone 50890.0 ×0.5 | — / — (original) | 6.0 | none | limit · 50890.0 | unsupported · multi_level_single_price_slot, source_relative_size_override_not_carryable, stop_required_by_wire_input | ignored_extra_text, context_before_window, no_stop_in_channel · announced |
| 8806 | `commentary` | btc_l_22 | — | — | — | — | — | — | none · announced |
| 8936 | `exit` | btc_l_22 | — | 0.8 / 0.8 (original) | 1.2 | none | market · — | supported · no note | context_before_window, ledger_no_open_position · announced |
| 8936 | `take_plan_change` | btc_l_22 | take 77690.0 ×0.2 | — / — (original) | 1.2 | none | limit · 77690.0 | unsupported · level_change_cancel_place | context_before_window · open |
| 8936 | `stop_set` | btc_l_22 | — | — / — (original) | 1.2 | fixed breakeven 64330.0 | — · — | supported · no note | context_before_window · open |
| 8941 | `commentary` | btc_l_22 | — | — | — | — | — | — | none · open |

### `link_l_11` — messages 8778 → 9175

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8778 | `entry_deferred` | link_l_11 | entry 8.924 ×1.0; take 13.01 ×1.0; stop 4.715 | — / — (original) | — | candle_close 4.715 1D | limit · 8.924 | unsupported · candle_close_stop_not_carryable, source_relative_size_override_not_carryable | none · announced |
| 8798 | `entry_change` | link_l_11 | entry 8.924 ×1.0 (cancelled); entry 8.526 ×1.0; take 12.34 ×1.0; stop 4.677 | — / — (original) | — | candle_close 4.677 1D | limit · 8.526 | unsupported · level_change_cancel_place, candle_close_stop_not_carryable, source_relative_size_override_not_carryable | none · announced |
| 8803 | `entry_filled` | link_l_11 | entry 8.526 ×1.0 | — / — (original) | 2.0 | candle_close 4.677 1D | limit · 8.526 | informational · no note | ignored_extra_text · open |
| 9071 | `take` | link_l_11 | take 10.353 ×0.5 | 0.5 / 0.5 (original) | 1.0 | candle_close 4.677 1D | market · 10.353 | supported · no note | none · open |
| 9071 | `stop_set` | link_l_11 | — | — / — (original) | 1.0 | fixed breakeven 8.526 | — · — | supported · no note | none · open |
| 9175 | `take` | link_l_11 | take 11.748 ×0.5 | 0.5 / 1.0 (original) | 0.0 | fixed breakeven 8.526 | market · 11.748 | supported · no note | size_note, ignored_extra_text · open |

### `sol_l_24` — messages 8769 → 9255

6 records name the tag in the run; 0 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8769 | `entry_deferred` | sol_l_24 | entry 106.8 ×1.0; stop 72.8 | — / — (original) | — | candle_close 72.8 1D | limit · 106.8 | unsupported · candle_close_stop_not_carryable, source_relative_size_override_not_carryable | none · announced |
| 8793 | `take_plan_change` | sol_l_24 | take 121.49 ×0.5; take 140.3 ×0.5 | — / — (original) | — | candle_close 72.8 1D | limit · 121.49 | unsupported · multi_level_single_price_slot | none · announced |
| 9001 | `entry_cancel` | sol_l_24 | entry ∅ ×1.0 (cancelled) | — / — (original) | — | none | — · — | unsupported · cancel_not_carryable | ignored_extra_text, withdrawn · announced |
| 9176 | `commentary` | sol_l_24 | — | — | — | — | — | — | none · withdrawn |
| 9255 | `take` | sol_l_24 | take 121.21 ×0.5 | 0.5 / 0.5 (original) | 1.0 | candle_close 72.8 1D | market · 121.21 | supported · no note | size_note, ignored_extra_text, ledger_no_open_position · withdrawn |
| 9255 | `stop_suppress` | sol_l_24 | — | — / — (original) | 1.0 | candle_close 72.8 1D | — · — | unsupported · auto_bu_suppression_not_carryable | ignored_extra_text, auto_bu_suppressed · open |

### `dusk_l_7` — messages 9033 → 9090

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9033 | `entry_market` | dusk_l_7 | entry 0.1307 ×1.0; take 0.16378 ×1.0; stop 0.09771 | — / — (original) | 1.0 | candle_close 0.09771 4H | market · 0.1307 | unsupported · candle_close_stop_not_carryable | none · open |
| 9050 | `take` | dusk_l_7 | take 0.145 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 0.09771 4H | limit · 0.145 | supported · no note | none · open |
| 9050 | `stop_suppress` | dusk_l_7 | — | — / — (original) | 0.666667 | candle_close 0.09771 4H | — · — | unsupported · auto_bu_suppression_not_carryable | auto_bu_suppressed · open |
| 9077 | `take` | dusk_l_7 | take 0.15086 ×0.333333 | 0.333333 / 0.5 (original) | 0.333333 | candle_close 0.09771 4H | market · 0.15086 | supported · no note | reconciliation_note · open |
| 9077 | `stop_set` | dusk_l_7 | — | — / — (original) | 0.333333 | fixed breakeven 0.1307 | — · — | supported · no note | none · open |
| 9090 | `stop_out` | dusk_l_7 | — | 0.333333 / 1.0 (original) | 0.0 | fixed breakeven 0.1307 | market · — | informational · no note | none · open |

### `chz_l_4` — messages 8708 → 8760

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8708 | `entry_deferred` | chz_l_4 | entry 0.04955 ×1.0; take 0.06439 ×1.0; stop 0.03449 | — / — (original) | — | candle_close 0.03449 1D | limit · 0.04955 | unsupported · candle_close_stop_not_carryable | none · announced |
| 8714 | `entry_change` | chz_l_4 | entry 0.04955 ×1.0 (cancelled); entry 0.0471 ×1.0; take 0.06195 ×1.0; stop 0.03204 | — / — (original) | — | candle_close 0.03204 1D | limit · 0.0471 | unsupported · level_change_cancel_place, candle_close_stop_not_carryable | none · announced |
| 8752 | `entry_cancel` | chz_l_4 | entry ∅ ×1.0 (cancelled) | — / — (original) | — | none | — · — | unsupported · cancel_not_carryable | timeframe_changed, withdrawn · announced |
| 8752 | `entry_filled` | chz_l_4 | entry 0.0564 ×1.0 | — / — (original) | 1.0 | candle_close 0.0398 4H | market · 0.0564 | informational · no note | timeframe_changed, manual_activation · open |
| 8752 | `take_plan_change` | chz_l_4 | take 0.06195 ×1.0 (cancelled); take 0.0679 ×0.5; take 0.0728 ×0.5 | — / — (original) | 1.0 | candle_close 0.0398 4H | limit · 0.0679 | unsupported · level_change_cancel_place, multi_level_single_price_slot | timeframe_changed · open |
| 8760 | `exit` | chz_l_4 | — | 1.0 / 1.0 (original) | 0.0 | none | market · — | supported · no note | ignored_extra_text · open |

### `aave_l_17` — messages 8884 → 8963

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8884 | `entry_market` | aave_l_17 | entry 100.3 ×1.0; take 117.7 ×1.0; stop 82.6 | — / — (original) | 1.0 | candle_close 82.6 4H | market · 100.3 | unsupported · candle_close_stop_not_carryable | none · open |
| 8895 | `take` | aave_l_17 | take 108.35 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 82.6 4H | market · 108.35 | supported · no note | none · open |
| 8895 | `stop_set` | aave_l_17 | — | — / — (original) | 0.666667 | fixed breakeven 100.3 | — · — | supported · no note | none · open |
| 8916 | `take` | aave_l_17 | take 115.52 ×0.333333 | 0.333333 / 0.5 (remainder) | 0.333333 | fixed breakeven 100.3 | market · 115.52 | supported · no note | ignored_extra_text · open |
| 8916 | `take_plan_change` | aave_l_17 | take 117.7 ×1.0 (cancelled); take ∅ ×0.333333 | — / — (original) | 0.333333 | fixed breakeven 100.3 | limit · — | unsupported · level_change_cancel_place | ignored_extra_text, level_unresolved_chart, candidates_not_picked · open |
| 8963 | `exit` | aave_l_17 | — | 0.333333 / 1.0 (original) | 0.0 | none | market · — | supported · no note | none · open |

### `eth_l_20` — messages 8795 → 9226

5 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8795 | `entry_deferred` | eth_l_20 | entry ∅ ×1.0 | — / — (original) | — | none | limit · — | unsupported · source_relative_size_override_not_carryable, stop_required_by_wire_input | level_unresolved_chart, chart_gives_no_level, no_stop_in_channel · announced |
| 9001 | `entry_cancel` | eth_l_20 | entry ∅ ×1.0 (cancelled) | — / — (original) | — | none | — · — | unsupported · cancel_not_carryable | ignored_extra_text, withdrawn · announced |
| 9199 | `take` | eth_l_20 | take 2560.33 ×0.5 | 0.5 / 0.5 (original) | 1.5 | none | market · 2560.33 | supported · no note | ignored_extra_text, ledger_no_open_position · withdrawn |
| 9199 | `stop_set` | eth_l_20 | — | — / — (original) | 1.5 | fixed breakeven ∅ | — · — | unsupported · stop_price_unresolved | ignored_extra_text, stop_price_unresolved · open |
| 9226 | `take` | eth_l_20 | take 2756.07 ×0.5 | 0.5 / 1.0 (original) | 0.0 | fixed breakeven ∅ | market · 2756.07 | supported · no note | ignored_extra_text · open |

### `zec_l_15` — messages 9187 → 9195

4 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9187 | `entry_market` | zec_l_15 | entry 842.4 ×1.0; take 1117.27 ×1.0; stop 563.29 | — / — (original) | 1.0 | candle_close 563.29 1D | market · 842.4 | unsupported · candle_close_stop_not_carryable | none · open |
| 9189 | `take` | zec_l_15 | take 998.39 ×0.666667 | 0.666667 / 0.666667 (original) | 0.333333 | candle_close 563.29 1D | market · 998.39 | supported · no note | none · open |
| 9189 | `stop_set` | zec_l_15 | — | — / — (original) | 0.333333 | fixed breakeven 842.4 | — · — | supported · no note | none · open |
| 9195 | `take` | zec_l_15 | take 1185.66 ×0.333333 | 0.333333 / 1.0 (original) | 0.0 | fixed breakeven 842.4 | market · 1185.66 | supported · no note | none · open |

### `inj_l_8` — messages 9203 → 9232

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9203 | `entry_market` | inj_l_8 | entry 6.501 ×1.0; take 8.469 ×1.0; stop 4.48 | — / — (original) | 1.0 | candle_close 4.48 1D | market · 6.501 | unsupported · candle_close_stop_not_carryable | none · open |
| 9207 | `take` | inj_l_8 | take 7.393 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 4.48 1D | market · 7.393 | supported · no note | none · open |
| 9207 | `stop_suppress` | inj_l_8 | — | — / — (original) | 0.666667 | candle_close 4.48 1D | — · — | unsupported · auto_bu_suppression_not_carryable | auto_bu_suppressed · open |
| 9212 | `take` | inj_l_8 | take 7.828 ×0.333333 | 0.333333 / 0.5 (original) | 0.333333 | candle_close 4.48 1D | market · 7.828 | supported · no note | none · open |
| 9212 | `stop_set` | inj_l_8 | — | — / — (original) | 0.333333 | fixed breakeven 6.501 | — · — | supported · no note | none · open |
| 9232 | `exit` | inj_l_8 | — | 0.333333 / 1.0 (original) | 0.0 | none | market · — | supported · no note | none · open |

### `xrp_l_16` — messages 8719 → 8807

3 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8719 | `entry_deferred` | xrp_l_16 | entry 1.519 ×1.0; take 1.993 ×1.0; stop 0.998 | — / — (original) | — | candle_close 0.998 1D | limit · 1.519 | unsupported · candle_close_stop_not_carryable | none · announced |
| 8792 | `take_plan_change` | xrp_l_16 | take 1.993 ×1.0 (cancelled); take 1.788 ×0.5; take 1.993 ×0.5 | — / — (original) | — | candle_close 0.998 1D | limit · 1.788 | unsupported · level_change_cancel_place, multi_level_single_price_slot | none · announced |
| 8807 | `exit` | xrp_l_16 | — | 1.0 / 1.0 (original) | 0.0 | none | market · — | supported · no note | ignored_extra_text, ledger_no_open_position · announced |

### `bnb_l_19` — messages 8779 → 9227

4 records name the tag in the run; 0 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8779 | `unborn_deal` | bnb_l_19 | — | — | — | — | — | — | ignored_extra_text, context_before_window · unknown |
| 9190 | `commentary` | bnb_l_19 | — | — | — | — | — | — | none · — |
| 9227 | `unborn_deal` | bnb_l_19 | — | — | — | — | — | — | size_note, ignored_extra_text, context_before_window · unknown |
| 9227 | `unborn_deal` | bnb_l_19 | — | — | — | — | — | — | ignored_extra_text, context_before_window · unknown |

## The corpus's provenance

### Expected results read from the source, and derived

Of the corpus's **165 expected results**, **10 are `read`** — every value stated in the message's own text or read off its hand-verified chart — and **155 are `derived`** (`provenance.derived_from` names every source).

| `derived_from` kind | Results that name it | Distinct entries | Most named (results) |
|---|---|---|---|
| `rule:<id>` | 151 | 49 | `rule:RES-5` (48), `rule:LEDGER-12` (37), `rule:FACT-12` (34), `rule:RES-4` (34) |
| `ruling:<id>` | 121 | 35 | `ruling:O37` (18), `ruling:O32` (14), `ruling:O16` (14), `ruling:O12` (11) |
| `ledger_state` | 109 | 1 | `ledger_state` (109) |
| `default` | 23 | 1 | `default` (23) |
| `contested_reading` | 7 | 1 | `contested_reading` (7) |
| `bulk_trace` | 5 | 1 | `bulk_trace` (5) |
| `synthetic` | 8 | 1 | `synthetic` (8) |

### The contested readings — derived, not individually confirmed

Readings the source does not settle, carried as `uncertainty` entries and marked `derived` with `contested_reading`. The owner accepted them with the corpus on 2026-12-09 without an individual confirmation (N2).

| Case | Messages | `uncertainty` kind | Provenance |
|---|---|---|---|
| `announce-short-8808` | 8808 | `entry_kind_not_stated` | contested_reading |
| `announce-short-8809` | 8809 | `entry_kind_not_stated` | contested_reading |
| `stop-out-9274` | 9274 | `reading_contested` | contested_reading |
| `shorts-8833` | 8833 | `panel_mapping_unsettled`; `entry_kind_not_stated` | contested_reading |
| `short-8835` | 8835 | `entry_kind_not_stated` | contested_reading |

### The synthetic cases — the four tombstones derived from O29 and O40, the edit from O39

| Case | Starts after | Synthetic observation (kind, message, observed at) | Expected | Provenance of the expected results |
|---|---|---|---|---|
| `edit-take-8713` | `take-8713` | edit, 8713, 2026-01-19T10:54:18Z | `retraction` xmr_l_2 | ruling:O37, ruling:O39, synthetic |
| `delete-open-8704` | `announce-market-8704` | delete, 8704, 2026-01-14T19:55:03Z | `exit` zen_l_1 | ruling:O29, synthetic |
| `delete-no-open-8716` | `cancel-8716` | delete, 8716, 2026-01-19T10:58:21Z | `message_deleted` dusk_l_4 | ruling:O29, ruling:O32, ruling:O40, synthetic |
| `delete-multi-8833` | `shorts-8833` | delete, 8833, 2026-03-26T20:03:38Z | `exit` btc_s_6; `exit` eth_s_5; `exit` xrp_s_2 | ruling:O29, synthetic |
| `delete-pendings-8700` | `entry-change-8701` | delete, 8700, 2026-01-08T08:04:23Z | `entry_cancel` 1000pepe_l_25 | ruling:O29, ruling:O30, ruling:O40, synthetic |

### The expected results that name each ruling of 2026-12-09 and of 2026-12-10

Each listed result is `derived` and was not individually confirmed by the owner (N2).

| Ruling | Expected results naming it | The results (`case` · message · action · deal) | Cases that cite it in `rulings` |
|---|---|---|---|
| O30 | 2 | `fill-manual-8755` · 8755 · `entry_cancel` · jto_l_3; `delete-pendings-8700` · 8700 · `entry_cancel` · 1000pepe_l_25 | `delete-pendings-8700`, `fill-manual-8755` |
| O31 | 8 | `take-8713` · 8713 · `take` · xmr_l_2; `take-manual-8776` · 8776 · `take` · cc_l_1; `take-9068` · 9068 · `take` · fil_l_3; `take-9068` · 9068 · `take_plan_change` · fil_l_3; `fill-take-no-bu-9113` · 9113 · `take` · xag_l_3; `late-report-9056` · 9056 · `take` · xcu_l_1; `stop-out-9274` · 9274 · `stop_out` · ada_l_18; `retraction-8920` · 8920 · `take` · vet_l_5 | `fill-take-no-bu-9113`, `late-report-9056`, `retraction-8920`, `stop-out-9274`, `take-8713`, `take-9068`, `take-manual-8776` |
| O32 | 14 | `add-8804` · 8804 · `add` · btc_l_22; `entry-change-8774` · 8774 · `unborn_deal` · eth_l_19; `cancel-8706` · 8706 · `unborn_deal` · wlfi_l_1; `add-8779` · 8779 · `unborn_deal` · bnb_l_19; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8703 · `unborn_deal` · btc_l_22; `exit-remainder-8741` · 8741 · `unborn_deal` · btc_l_22; `exit-8936` · 8936 · `exit` · btc_l_22; `exit-8936` · 8936 · `take_plan_change` · btc_l_22; `exit-8936` · 8936 · `stop_set` · btc_l_22; `exit-8794` · 8794 · `unborn_deal` · eth_l_19; `delete-no-open-8716` · 8716 · `message_deleted` · dusk_l_4 | `add-8779`, `add-8804`, `cancel-8706`, `delete-no-open-8716`, `entry-change-8774`, `exit-8794`, `exit-8936`, `exit-remainder-8741`, `take-plan-stop-8702-8703` |
| O33 | 5 | `bulk-cancel-9001` · 9001 · `entry_cancel` · —; `bulk-cancel-9046` · 9046 · `entry_cancel` · —; `bulk-exit-8712` · 8712 · `exit` · —; `keep-only-8940` · 8940 · `exit` · —; `keep-only-9025` · 9025 · `exit` · — | `bulk-cancel-9001`, `bulk-cancel-9046`, `bulk-exit-8712`, `keep-only-8940`, `keep-only-9025` |
| O34 | 2 | `late-report-9056` · 9056 · `entry_filled` · xcu_l_1; `late-report-9056` · 9056 · `take` · xcu_l_1 | `late-report-9056` |
| O35 | 0 | — | — |
| O36 | 0 | — | — |
| O37 | 18 | `take-8713` · 8713 · `take` · xmr_l_2; `edit-take-8713` · 8713 · `take` · xmr_l_2; `take-manual-8776` · 8776 · `take` · cc_l_1; `take-no-bu-8925` · 8925 · `take` · ton_l_9; `take-no-bu-8991` · 8991 · `take` · rune_l_11; `take-no-bu-9032` · 9032 · `take` · chr_l_7; `take-9067` · 9067 · `take` · inj_l_5; `take-9068` · 9068 · `take` · fil_l_3; `fill-take-no-bu-9113` · 9113 · `take` · xag_l_3; `take-9175` · 9175 · `take` · link_l_11; `take-8915` · 8915 · `take` · neo_l_3; `take-9255` · 9255 · `take` · sol_l_24; `take-8947` · 8947 · `take` · chr_l_5; `take-8951` · 8951 · `take` · chr_l_5; `late-report-9056` · 9056 · `take` · xcu_l_1; `fill-take-8843` · 8843 · `take` · zec_l_11; `retraction-8920` · 8920 · `take` · vet_l_5; `take-9077` · 9077 · `take` · dusk_l_7 | `edit-take-8713`, `fill-take-8843`, `fill-take-no-bu-9113`, `late-report-9056`, `retraction-8920`, `take-8713`, `take-8915`, `take-8947`, `take-8951`, `take-9067`, `take-9068`, `take-9077`, `take-9175`, `take-9255`, `take-manual-8776`, `take-no-bu-8925`, `take-no-bu-8991`, `take-no-bu-9032` |
| O38 | 2 | `take-8947` · 8947 · `take` · chr_l_5; `take-8951` · 8951 · `take` · chr_l_5 | `take-8947`, `take-8951` |
| O39 | 2 | `edit-take-8713` · 8713 · `retraction` · xmr_l_2; `edit-take-8713` · 8713 · `take` · xmr_l_2 | `edit-take-8713` |
| O40 | 2 | `delete-no-open-8716` · 8716 · `message_deleted` · dusk_l_4; `delete-pendings-8700` · 8700 · `entry_cancel` · 1000pepe_l_25 | `delete-no-open-8716`, `delete-pendings-8700` |
| O41 | 0 | — | — |
| O42 | 0 | — | — |
| O43 | 1 | `announce-s-lines-8795` · 8795 · `entry_deferred` · eth_l_20 | `announce-s-lines-8795` |
| O44 | 9 | `entry-change-8774` · 8774 · `unborn_deal` · eth_l_19; `cancel-8706` · 8706 · `unborn_deal` · wlfi_l_1; `add-8779` · 8779 · `unborn_deal` · bnb_l_19; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8703 · `unborn_deal` · btc_l_22; `exit-remainder-8741` · 8741 · `unborn_deal` · btc_l_22; `exit-8794` · 8794 · `unborn_deal` · eth_l_19 | `add-8779`, `cancel-8706`, `entry-change-8774`, `exit-8794`, `exit-remainder-8741`, `take-plan-stop-8702-8703` |
| O46 | 0 | — | — |

O41, O42 and O46 name no expected result: no entry change of the export lacks its chart (O41 — «поменял отложку» without the picture that shows the new level is a warning), none sets a ГП (O42 — a fixed stop with a basis of its own, never a trigger stop), and O46 is the owner's answer to the owner gate — «пусть остаётся как есть или сам реши.» under each of its five questions — which leaves five of the team's readings standing as built and settles no expected result of its own. O41 and O42 are pinned by profile and engine tests (`tests/test_mozart_charts.py`, `tests/test_mozart_positions.py`, `tests/test_deal_engine_position.py`); each reading O46 leaves standing is pinned by a test that states it.
<!-- acceptance:end -->

## The lifecycles read

The tables above are the records as the CLI emits them. What they mean, deal by deal — and where each walk
starts:

- **`btc_l_22` / `btc_l_23` (8702 → 8941) starts where the engine can act.** `btc_l_22`'s announce lies before
  the export window (8702 replies to 8682), so the deal is never born in the engine: 8702, 8703 and 8741 under
  the tag are `unborn_deal` records, not position results (O32, LEDGER-8) — nothing is reconstructed, nothing
  is closed. The walk is led from **8742**, the announce of `btc_l_23`: a deferred entry over two blue zones at
  3 СП with no take and no stop (`no_stop_in_channel`, divergence `broker_requires_stop`), changed at 8768,
  extended at 8804 by the add of 3 СП posted under the old tag (O14: the position is 6 СП; the tag becomes a
  member). 8936 closes **80 % of the whole position** — 4.8 of 6 СП, 1.2 СП left — at market, sets the
  remainder's take at 77690 and the stop to breakeven at 64330 (O35: `supported`). No
  `share_above_free_remaining` arises: the add is counted. The ledger shows the position `open` at the end with
  1.2 СП and the take 77690, as the channel left it.
- **`link_l_11` (8778 → 9175)**: deferred at 8.924 with take 13.01 and a candle-close stop; changed to
  8.526 / 12.34 / 4.677 at 8798; the fill reported at 8803 (2 СП); 9071 closes half — «закрыл половину», at
  market, at its chart's current price 10.353 (O37) — and sets БУ; 9175 closes «второй тейк», at market at
  11.748 — 50 % of the original, **100 % of the free remainder**: closed.
- **`sol_l_24` (8769 → 9255)**: deferred with no take; 8793 sets two equal takes (O13); 9001's bulk cancel
  withdraws it; 9255 then closes the first take — «первый тейк», at market at 121.21 (O37) — under a deal the
  ledger shows withdrawn — emitted, never
  suppressed, `ledger_no_open_position` (LEDGER-13: the message proves a fill the channel never announced,
  PIN-6) — and asks «Без БУ пока»: `auto_bu_suppressed` with the divergence
  `auto_bu_will_be_applied_by_broker`. Open at the end with 1 СП, as the channel's last word leaves it.
- **`dusk_l_7` (9033 → 9090)**: market entry; a third at 9050 with no БУ; a third at 9077 with БУ at the
  entry 0.1307; 9090 «вылетела в БУ» is the stop closing the remainder — 100 % of the free remainder,
  `informational` (O15, O31): closed.
- **`chz_l_4` (8708 → 8760)**: deferred, changed, then 8752 in one message cancels the pending, enters by hand
  at the current price, sets two takes and changes the timeframe to 4H — three records, each `timeframe_changed`
  (O34); 8760 exits all: closed.
- **`aave_l_17` (8884 → 8963)**: market entry; a third at 8895 with БУ; at 8916 half of what remains, and the
  raised take stays **unresolved** — the chart shows two green lines, the cancelled one still drawn, and none is
  picked (UNC-3, O24); 8963 exits the remainder: closed.
- **`eth_l_20` (8795 → 9226)**: a deferred entry whose chart is of another grammar (orange S-lines and a
  channel, no purple line) — the entry is **unresolved**, the deal has **no stop**, and the record is a
  **warning**, logged as important (O43); 9001 cancels it
  (withdrawn); 9199 closes half under the withdrawn deal (`ledger_no_open_position`) and sets a БУ whose price
  is unresolved because the entry never was (`stop_price_unresolved`); 9226 closes the rest — 100 % of the
  free remainder, at market: closed.
- **`zec_l_15` (9187 → 9195)**: market entry; two thirds at 9189 with БУ at 842.4; the third at 9195: closed.
- **`inj_l_8` (9203 → 9232)**: market entry; a third with no БУ at 9207; a third with БУ at 9212; the
  remainder exited by hand at 9232: closed.
- **`xrp_l_16` (8719 → 8807)**: the owner's own example of a split (O13a): 8792 «разделил тейк пополам» turns
  the take 1.993 into 1.788 × ½ and 1.993 × ½ — each half of the split take's own share; 8807 exits all by
  hand under a deal the ledger still showed announced: closed.
- **`bnb_l_19` (8779 → 9227) is not led at all.** Its announce lies before the window: the first message under
  the tag, 8779 (an add, replying into a pre-window message), is an `unborn_deal` record, and so are 9227's
  take and «Без БУ». There is no message the engine can act on, so the walk begins nowhere: four records —
  three of them the log of actions that found no position (O32), each logged as important (O44) — and one
  commentary (9190).

## Known divergences between the channel's behavior and today's broker wire

The engine mirrors the channel and marks where today's `SignalEvent` cannot carry what the channel means;
nothing is narrowed to fit the wire, and the adapter to a trading engine is a later one, outside this product
(O19, O25, O27). Over this export:

| The channel's behavior | What the wire cannot do today | Records | Mark |
|---|---|---|---|
| A level is changed («поменял отложку», a take raised, split or set anew) | No in-place repricing: cancel + place (READY-1) | 112 | `level_change_cancel_place` |
| A pending is cancelled («снял отложку») | No cancel action (READY-2) | 43 | `cancel_not_carryable` |
| A size other than one standard position (N СП) | No source-relative size override (READY-4) | 13 | `source_relative_size_override_not_carryable` |
| «Без БУ» — a take without moving the stop to breakeven | The broker moves the stop to BU after a take and cannot be asked not to (READY-5) | 41 | `auto_bu_suppression_not_carryable`, divergence `auto_bu_will_be_applied_by_broker` |
| A stop that fires on a candle's close, in the deal's timeframe | A price-crossing triggered order is not candle-close confirmation (READY-6) | 280 (+1 whose price is unread) | `candle_close_stop_not_carryable`, `stop_price_unresolved` |
| A deal announced without any stop | The wire's input shape requires a stop (READY-7) | 4 | `stop_required_by_wire_input`, divergence `broker_requires_stop` |
| A pending over several zones with the size split | One price slot; every level stays on the result (READY-8) | 11 | `multi_level_single_price_slot` |
| A stop that arrives in a later message | The broker wants a stop at entry; the engine cannot look ahead and marks nothing (READY-9, O26) | — | none, by ruling |
| Equal shares of the original position at several takes | The wire takes a percentage of the free remaining; equal shares are not equal percentages (LEDGER-4) | every take | `share.of_free_remaining` beside `of_original`; never clamped, 0 above 1 |

Of 792 results, **305 are `supported`**, **384 `unsupported`** (at least one note above) and **26
`informational`** (21 fill reports, 4 stop-outs, 1 retraction — they place no order). A stated stop move is
`supported` (O35): the engine knows nothing of the broker's capabilities. `execution: unsettled` (RES-4) is
never needed over the export: every close the channel states is market or at a price.

## Anomaly markers — read

| Marker | Records | Reading |
|---|---|---|
| `ledger_redundant_close` | 12 | All at 9171: «Снова закрыл все эти лонги» closes twelve deals 9164 had closed a message before. Emitted and annotated, never suppressed (O16, LEDGER-6): the broker alone knows what is open. |
| `ledger_no_open_position` | 30 | A close under a deal the ledger showed announced or withdrawn because the channel does not announce fills (PIN-6, LEDGER-13). The message proves the fill; the deal is led as open from it. The channel's behavior, not a defect. |
| `context_before_window` | 17 | Thirteen records on nine messages under tags whose announce lies before the export (8702, 8703, 8741 `btc_l_22`; 8706; 8774, 8794 `eth_l_19`; 8779, 9227 `bnb_l_19`; 8998 `sber_l_10`) are `unborn_deal` records, each logged as important (O44); the other four — 8804's add and 8936's three results — act on the position of `btc_l_23` under the member tag `btc_l_22` (O14, O32). |
| `never_announced_deal` | 0 | Every tag met through an action evidences a life and takes `context_before_window` (LEDGER-8). `sol_l_23` is named only in 8712's exception list and no message of its own follows, so no record is emitted under it; `bnb_l_19` and `eth_l_19`, named there too, meet their first action later and are `context_before_window`. |
| `no_stop_in_channel` | 4 | 8742, 8768, 8795 and the add 8804: the channel drew no red line and wrote no stop. Emitted as they are (O19-B). |
| `share_above_free_remaining` | 0 | Nothing is clamped; the add of 8804 is counted (O14), so 8936's 80 % is 80 % of the free remaining. |

## Defects found during acceptance

**Fixed in this task, each with a regression test.**

1. `analyst observations --since 2026-06-01 --until 2026-05-01` exited 1 with a `ValueError` traceback from the
   window reader, where `analyst run` answers with one line and exit 2. Fixed in `adapters/cli/observations.py`;
   test `tests/test_cli.py::test_an_inverted_window_is_one_line_and_exit_2_on_observations_too`. (Raised at the
   Phase 6 review, left for a later CLI pass.)
2. `ANALYST_CHANNEL_ID` accepted a four-character `@username` (`@abcd`) against its own stated rule of 5–32
   characters (`config/settings.py`). Test: `tests/test_settings.py` — `@abcd` is rejected, `@abcde` accepted.
   (Raised at the Phase 7 review.) A trailing underscore is still accepted: no rule at hand says Telegram
   refuses one, and none was invented.

Docstring and documentation corrections made with them: the README showed the bot token as a command-line
assignment five lines above «never a command line»; the smoke's `live.jsonl` was not ignored by git; the
`PhotoLoader` docstring said a failed fetch is never an exception where the live fetch re-raises a transient
one on purpose; the restart note did not say that a network failure ends a live session with exit 2.

**Found here, recorded with a proposed follow-up — not fixed when found, because each is a reading the source or a
ruling leaves open, not a slip of code.** Each item says what closed it since, or that it stands: 3 by the owner's
answer O38 and 4 by O43 (2026-12-10); 7's live part by the smoke of the same day, and its third point by a fix in
code; 5 and 6 stand; 8 is a record, by decision. 3 and 4 stay listed with what was found and what settled them.

3. *Closed by the owner's answers to the closing card (MUSA-15, O38 with O37); it read:* **8947 and 8951
   `chr_l_5`: a manual close of part of the remainder cancelled the plan's last take, and the next message then
   closed nothing.** The owner ruled that a partial close by hand that says nothing of the remaining takes
   leaves them standing, and that an unpriced take is at market at the current price. So 8947 «Закрыл еще
   половину остатка по текущей цене» no longer cancels the plan's take 0.02455, and 8951 «закрыл последний тейк
   прямо у цели» takes it — at market, at 0.02452 — and closes the deal; the last sixth no longer waits for
   9277's bulk exit. Corpus: `take-8947`, `take-8951`; test
   `tests/test_deal_engine_position.py::test_a_manual_close_by_hand_that_names_no_take_leaves_the_plan_standing_o38`.
4. *Closed by the owner's answers to the closing card (MUSA-15, O43); it read:* **8795 `eth_l_20` is a chart of
   another grammar.** Asked what the S1–S4 lines mark, the owner answered «ворнингом такие случаи»: such cases go
   with a warning. The entry is still not guessed — it stays unresolved and the deal has no stop — and the record
   is now logged as important. Corpus: `announce-s-lines-8795`; test
   `tests/test_mozart_charts.py::test_o43_an_announce_over_a_chart_of_another_grammar_is_not_guessed_and_is_logged`.
   The lines themselves still have no reading: none was asked for, and the owner asked for a warning instead.
5. **A raised take beside its cancelled line stays unresolved (8916 `aave_l_17`, 8948 `aero_l_1`, 9007
   `chz_l_5`).** The chart of the message shows the cancelled take still drawn beside the new
   one; the count disagrees with the text and nothing is picked, though the ledger knows which line it
   cancelled. This is the contract's reading of O24 (never pick for takes), accepted as it stands.
   *Settled in part by the closing pass (MUSA-14, item 5):* the chart now arbitrates the count of the levels
   in force — a green the ledger holds as cancelled or filled, or one the same message's own take closed, is
   no candidate. That settles **8981 `ordi_l_4`**, whose «закрыл половину … на остаток сделал 2 тейка» over
   three greens is two takes (4.844 and 6.490, the closed 5.83 set aside); no record carries
   `level_count_never_pick` any more. The three above keep their never-pick: the level the ledger holds for
   each — the take the message itself closed — is not among the greens its chart draws (8916: 117.70 closed,
   108.40 and 121.39 drawn; 8948: 0.3997 closed, 0.4385 and 0.4834 drawn; 9007: 0.05259 closed, three drawn),
   so nothing is set aside and a raise over several live greens is a never-pick, as before. **It stands:** no
   later ruling touched the three (8916, 8948, 9007).
6. **9144 `atom_l_5`: the wording of one uncertainty entry.** The announce's green line 2.562 is read with a
   doubted confidence and the take is carried unresolved — right — but the entry's text says «no line of that
   color on the message's chart» beside a `chart_doubt` entry that names the line. Small; it sits in the same
   chart-resolution path as 3 and 5 and is left for that pass so the reading is changed once. *Proposed
   follow-up:* say «every line of that color on the chart is doubted» when the candidates were all doubted.
   **It stands:** no later ruling touched it; the wording is still the follow-up's.
7. **Structural, on the live path** (raised at the Phase 7 review, none blocks a smoke): a live `--summary`
   keeps every result of the session in memory — right for a smoke, not for an unattended run of days; a channel
   the bot cannot see is polled in silence, where a `getChat` at start would fail fast; a photo the network
   fails to deliver logs the message as not read and its signal is lost for the session. *Proposed follow-up:* a
   live-adapter task with these three and item 8 of «What remains unverified» below (the MTProto relay). **Its
   live part is closed by the smoke of 2026-12-10**
   ([docs/live-smoke.md](live-smoke.md), session D): the live path read what the real Bot API delivers and gave the
   export path's records, and no defect was found in the code. Of its three points the first two stand — with
   `--summary` the session's results are kept in memory, and the run still asks no `getChat` (the procedure's
   step 1 checks the rights by hand before a session) — and the third was fixed in code, not by a ruling, at
   `601099b` (2026-12-10): a photo the network fails to deliver now leaves its chart unread, the message is read
   from its text, the loop logs it and the summary names it under `charts_unread`
   (`tests/test_live_composition.py::test_a_photo_the_network_fails_to_deliver_is_read_from_its_text_and_the_chart_kept_unread`).
   The proposed follow-up stands for the first two.
8. **A fifth shape of a correction, which FACT-8's sentence does not reach by its letter** (recorded at the review
   of [MUSA-17](/MUSA/issues/MUSA-17), «Verified, for the record», 2026-12-10 13:29 UTC; the task setter's
   decision — no rule moves). FACT-8 places a revision's replacements at the corrected message's place or, where
   its facts are already gone, «withdrawn by an earlier revision of the same message», at the revised message's
   earlier revision's. The shape it does not name: the corrected message's facts are gone because **another
   message corrected them before the edit into the same correction**. As probed on the engine (the review's ids,
   the suite's fact builder): 8854 and 8840 announce `vet_l_5` and `neo_l_3`; 8915 takes half under the wrong tag
   `neo_l_3` and sets БУ; 8920's first text is a take under `neo_l_3`; 8921 — another message — corrects 8915
   into `vet_l_5`; then 8920 is edited into the same correction. The engine takes the second anchor all the same
   (the corrected message leaves no fact in the journal) and the end state is sane: both corrections'
   replacements apply — `8921#0.1` and `8921#0.2` at 8915's place, `8920#0.1` and `8920#0.2` at 8920's earlier
   revision's — `vet_l_5` is closed at 0 and `neo_l_3` stands whole; pinned as it stands by
   `tests/test_deal_engine_deletes.py::test_a_message_corrected_by_another_message_before_the_edit_into_the_same_correction_applies_both_fact8`.
   **No instance on the source:** the export holds no edit (its own 8921 is a commentary). Nothing is changed;
   the sentence's letter is what this item records.

**Open readings carried from earlier reviews, for the task setter** (none changes a pinned result): the
summary counting the retraction under `signals`; a `set` carrying READY-1's note where nothing was cancelled
(8936, as the corpus pins). Settled since they were listed: a commentary's record carrying the deal the text
names in prose (8921) and 8763's `split` (the closing pass, MUSA-14), and the manual take's empty price slot
(8776 — the close's own level is the current price, O37).

## Rulings that bind this acceptance (O30–O44, O46)

The owner answered the seven readings of the engine's phase at the level of principle and checks no cases (N2).
[MUSA-13](/MUSA/issues/MUSA-13) derived the rules and re-derived nineteen cases of the corpus. Below: his words
verbatim, the team's translation marked as the team's, the rule the team derived, and — in the generated table
above, «The expected results that name each ruling» — every expected result whose `provenance.derived_from`
names the ruling. **Each of those results is derived; none was individually confirmed by him.**

### The rulings of 2026-12-09 (O30–O36)

| Ruling | The owner's words, verbatim | The team's translation (not his words) | The rule the team derived |
|---|---|---|---|
| **O30** — the price of a cancelled pending | «ни какой? Блюпринт удаляется.<br><br>отложка - это лимитный ордер. У отмены лимитного ордера не может быть цены. Это отмена.» | "None at all? The blueprint is deleted." / "A pending is a limit order. A cancellation of a limit order cannot have a price. It is a cancellation." | RES-3, UNC-1: a cancelled pending carries no price on a cancel result, whatever the ledger holds; the chart is never asked for it. Whether O30 extends to the pendings an entry change replaces is an open point (8701, 8768 keep the ledger's price). |
| **O31** — the stop a take carries | «странный вопрос. Нет. Брокер построен так, что после тэйка автоматически переносит стоп в безубыток - бу. Но этот канал иногда вообще не выставляет стоп, иногда после тэйка его не двигает. Это право канала так работать и движок обязан это отражать. Как это потом подружится с брокером - проблемы адаптера. Тестовый тз этого не строит.<br><br>…как это будт обрабатывать - ответственность адаптера и мы его не строим. Начало этого сообщения верное - движок должен отражать что канал делает.» | "Strange question. No. The broker is built so that after a take it moves the stop to breakeven — BU — automatically. But this channel sometimes does not set a stop at all, sometimes does not move it after a take. That is the channel's right to work that way, and the engine is obliged to reflect it. How that is then reconciled with the broker is the adapter's problem. The test specification does not build it." / "… how this will be handled is the adapter's responsibility, and we do not build it. The beginning of this message is correct — the engine must reflect what the channel does." | LEDGER-11, RES-6, RES-7: the engine reflects the stop the channel states or draws and never presumes the broker's automatic БУ; a take carries the stop in force at its instant, a stop-out the stated or drawn БУ, else none. |
| **O32** — a position is born only from its first message | «ну у неё ж нет позиции. Несчем работать. Если юзер закроет руками позицию, а в канале начнут по ней апдэйты прилетать - ситуация почти такая же. Там конеш есть история и проще принять решение, но когда позиции нет - и делать нечего. Позиция может вестись только если она с первого сообщения существует. Родилась легально. Другого способа родиться - нет.» | "Well, it has no position. There is nothing to work with. If the user closes a position by hand and updates about it start arriving in the channel — the situation is almost the same. There, of course, there is a history and it is easier to make a decision, but when there is no position — there is nothing to do. A position can be led only if it exists from the first message. It was born legally. There is no other way to be born." | LEDGER-8, LEDGER-10, NOSIG-8: a deal first met through an action is not led; each such fact yields one `unborn_deal` record naming the tag, the message and the cause, and no position, size or share is reconstructed. An add that extends a born position (8804) is processed on it. A live start leads no deal whose announce it did not receive. |
| **O33** — bulk instructions | «если есть конкретные тэги, коотрые закрываются - всё обрабатывается, если не понятно - идёт в лог как важное.» | "If there are concrete tags that are being closed — everything is processed; if it is unclear — it goes to the log as important." | LEDGER-10, LEDGER-12, RES-8, RES-12: with concrete targets a bulk instruction is processed into one result per deal the ledger holds; what cannot be made concrete is logged as important (`importance: important`). |
| **O34** — the timeframe change is the channel's | «как возможность движка канала - видимо да, раз он так делает. С точки зрения брокера - опять же нет такой возможности. Но я понимаю для чего тг канал это использует - это делается для триггерных стопов, когда стоп срабатывает на закрытие свечи ниже уровня стопа. Многие торговые движки это поддерживают.» | "As a capability of the channel's engine — apparently yes, since it does so. From the broker's point of view — again, there is no such capability. But I understand what the TG channel uses it for — it is done for trigger stops, when the stop fires on the close of a candle below the stop level. Many trading engines support this." | RES-8: `timeframe_changed` stands on every result of a message whose fact or chart states another timeframe (8751, 8752). Its purpose — trigger stops on a candle's close — is a note beside FACT-15 and O36, no rule. |
| **O35** — no knowledge of the broker | «да ненужно движку канала ничего знать о возможностях брокера, канал сказал - подвинул стоп, это отразилось.» | "Yes — the channel engine needs to know nothing about the broker's capabilities; the channel said it moved the stop — that is reflected." | RES-7: a stated stop move is acted on and `supported`, never `informational` for matching the broker's automatic БУ. It changed no record: the corpus already carried `supported` on every `STOP_SET` after a first take. |
| **O36** — an update is shown when parsed | «если он меняется?<br><br>свечной стоп - это триггерный? если есть апдэйт, движок канала должен его показать если получилось распарсить.» | "If it changes?" / "A candle stop is a trigger one? If there is an update, the channel engine must show it if it managed to parse it." | RES-7, READY-6: the candle-close wire note attaches to the results that enter a position or place or change a stop; an add carries the stop its message draws and takes the note only when it moves the stop. It changed no record: no add with a stop remains in the corpus after O32. |

### The rulings of 2026-12-10 — the answers to the closing card (O37–O44)

The owner answered the eight readings the closing card left, on the card of [MUSA-1](/MUSA/issues/MUSA-1); [MUSA-15](/MUSA/issues/MUSA-15) wrote them into the rulings file, realigned the contract and re-derived or added 27 cases. His words verbatim, the team's translation marked as the team's, the rule the team derived. **«Ворнинг» and «в лог как важное» are read as one log** — `importance: important` (RES-8), the setter's reading. What his words left the team to derive is marked so.

| Ruling | The owner's words, verbatim | The team's translation (not his words) | The rule the team derived |
|---|---|---|---|
| **O37** — an unpriced close is at market | «такая формулировка - это по маркету, по текущей цене. Маркет тэйк на указанный размер» | "Such wording is at market, at the current price. A market take of the stated size." | RES-4: a take the text does not price is `market`, of the stated size; its level is the current price the message's own chart shows — the current-price marker — else unresolved with its marker. A close named with a price stays `limit` at it. *Team's reading:* the current price is the screenshot's current-price marker, taken after the close; the market price never matches a plan take — only the text's price or the index does. |
| **O38** — a manual close leaves the plan standing | «если ничего про оставшиеся тэйки не говорится - да» | "If nothing is said about the remaining takes — yes." | O9 narrowed, LEDGER-11: a close by hand cancels only the take it names — by its index or as the remaining one; one that names none leaves every take standing. *Team's reading:* the close lands on the plan's one active take and comes off its unfilled share, as any close smaller than a take's share does (9175); the take is not cancelled. *Put to the owner on the owner gate and left standing (O46):* «последний тейк закрыл вручную» with two takes still active closes at market and cancels no take level — a record logged as important since the close-out, the task setter's decision (RES-8); with one take left, it names that one. |
| **O39** — an edit acts on the corrected text, with a warning | «по исправленной. и ворнинг лог» | "By the corrected one. And a warning log." | OBS-2, RES-1, FACT-8: a revision of an edited message is a retraction of its own message — id `source:message#0`, the corrected results numbered under it — logged as important; the results the first revision emitted stand in the stream (RES-10). *Team's reading, designed here:* the end state equals acting once on the corrected text — what the first revision did is withdrawn and the corrected facts are replayed in their place; where the corrected text is itself a correction, the correction is the revision. *Put to the owner on the owner gate and left standing (O46):* a revision met first is the message itself, nothing withdrawn and nothing logged. |
| **O40** — a delete withdraws the blueprint | «отложка, которая ещё не исполнилась - это блюпринт позиции. Про это писал.» | "A pending that has not yet executed is the blueprint of a position. I wrote about this." | LEDGER-14: a deleted message whose deal holds no open position but unfilled pendings has them withdrawn, on one `entry_cancel` carrying `withdrawn` and `source_message_deleted`, the pending at no price (O30). Nothing is restored: a deleted cancel does not revive its pending. *The reach — put to the owner on the owner gate and left standing (O46):* the rule reaches every deal the deleted message fed, whatever the message said — a cancel, or a stop set before the fill, included (LEDGER-14). |
| **O41** — «поменял отложку» comes with a chart | «поменял отложку обычно идёт с картинкой где уровень куда поменялось. если такого нет - ворнинг.» | "«поменял отложку» usually comes with a picture showing which level changed to what. If there is no such picture — a warning." | FACT-10 and the chart rules: an entry change's level is read off its chart; without one the record carries `chart_gives_no_level` and is logged as important. *Not asked, the team's rule stands:* the replaced level keeps the ledger's price on an entry-change result; O30 stays scoped to a cancel result. |
| **O42** — ГП and БУ are never trigger stops | «гп (гарантированный профит) отличается от бу (безубыток) тем что стоп может стоять выше точки входа. гп и бу - никогда не триггерные.» | "ГП (guaranteed profit) differs from БУ (breakeven) in that the stop can stand above the entry point. ГП and БУ are never trigger stops." | FACT-15: «ГП» is a `fixed` stop with the basis `guaranteed_profit`, its price the text's or the chart's — never resolved at the entry, as a БУ is; PIN-4's «СТ и ГП — триггерные» does not hold for ГП. |
| **O43** — a chart of an unknown grammar is a warning | «ворнингом такие случаи.» | "Such cases [go] with a warning." | The chart rules: a chart the engine does not know how to read (8795) is not guessed — its levels stay unresolved, the record carries `chart_gives_no_level` and is logged as important. *The reach — put to the owner on the owner gate and left standing (O46):* the warning reaches every entry change and every announce whose chart was read and gives it no level — a panel that cannot be attributed to one of several announces (UNC-7) included; an add, a fill or a plan change over such a chart is left unresolved and unlogged. |
| **O44** — a deal begun outside the visible messages: a warning, and ignore | «это тоже уже разбирали - если начало за пределами видимой области сообщений - это ворнинг и игнор.» | "This has been discussed too — if the beginning is outside the visible area of messages, it is a warning and ignore." | LEDGER-8, NOSIG-8, RES-8: the `unborn_deal` record of O32 is logged as important; nothing is done under the tag. |

### The owner gate of 2026-12-10 — the five readings left standing (O46)

Five readings the team had taken of the answers above were still its own — each written in the contract and marked
so, none his words. The task setter put them to the owner on the question card of
[MUSA-18](/MUSA/issues/MUSA-18), the owner gate; he answered in the card on 2026-12-10 (12:29 UTC), one text under
each of the five questions. [MUSA-19](/MUSA/issues/MUSA-19) wrote the answer down.

| Ruling | The owner's words, verbatim | The team's translation (not his words) | What the team derived |
|---|---|---|---|
| **O46** — the five open readings stand as built | «пусть остаётся как есть или сам реши.» — the same text under each of the five questions | "Let it stay as it is, or decide yourself." | Nothing changes: no rule, no expected result, no line of the engine or of the live path. He offered two branches — leave as is, or the team decides — and the team takes the first: each reading stands as the card's «Today» described it. **All five applications are the team's reading under O46 (`derived`, `ruling:O46`); none is his ruling.** O46 names no expected result — the generated table above lists it with none to its name. One mark was added since, by the task setter's decision on the review of MUSA-19 (the close-out, MUSA-20): the fifth reading's record is logged as important (RES-8) — row 5 below. No expected result changed. |

The five readings as they stand — each the team's, `derived`, `ruling:O46` — with the contract rule each lives in
and the test that pins it:

| The card's question | The reading that stands | Contract | Pinned by |
|---|---|---|---|
| 1 · An edit the engine meets first | A revision the live loop meets first is the message itself: the corrected text is applied as a message's, nothing is withdrawn and nothing is logged. | OBS-2, RES-8 | `tests/test_app_live.py::test_a_revision_the_loop_meets_first_is_read_as_the_message_itself_o39`; `tests/test_deal_engine_deletes.py::test_a_revision_of_a_message_the_engine_never_met_is_read_as_the_message_itself_o39` |
| 2 · Which pendings a deleted message withdraws | Every pending of every deal the deleted message fed is withdrawn, whatever the deleted message said. | LEDGER-14 | `tests/test_deal_engine_deletes.py::test_a_delete_reaches_every_deal_the_message_fed_whatever_the_message_said_o40` |
| 3 · A delete that closes an open position | The deal's unfilled pendings stay, as any final close leaves them. | LEDGER-14 | `tests/test_deal_engine_deletes.py::test_a_delete_that_closes_an_open_position_leaves_the_unfilled_pending_standing_o46` (added under O46) |
| 4 · A chart that gives no level | The warning for every entry change and every announce whose read chart gives it no level, a panel shared by several announces included; none for an add, a fill or a take-plan change over such a chart — that record stays unresolved and unlogged. | FACT-10, UNC-7, RES-8 | `tests/test_mozart_charts.py::test_o41_an_entry_change_without_its_chart_is_marked_and_logged_as_important`; `::test_o43_an_announce_over_a_chart_of_another_grammar_is_not_guessed_and_is_logged`; the panel tests beside them; `::test_an_add_a_fill_or_a_plan_change_over_a_chart_that_gives_no_level_is_unresolved_and_unlogged_o46` (added under O46) |
| 5 · «последний тейк» with two takes still active | The close is at market and cancels no take level — no take of the plan is named, so the share stays unresolved and nothing is closed (FACT-12) — and the record is logged as important: the task setter's decision on the review of MUSA-19, a close the engine cannot size not passing silently (RES-8, `derived`, `ruling:O46`). With one take left, «последний тейк» names that one — sized, and not logged. | FACT-5, RES-4, RES-8 | `tests/test_mozart_charts.py::test_a_manual_last_take_by_hand_with_two_takes_active_closes_at_market_and_cancels_no_take_level_o46` (added under O46; it pins the importance since the close-out, MUSA-20) |

The three open points of the contract these readings were listed under are gone: each reading now stands in its
rule, marked. The readings his words left the team to derive that the gate did not put stay the team's, in the
contract's rules and open points — item 7 of «What remains unverified».

The live smoke's token is the board's answer, not a ruling (N5): the board bound the bot token and the channel to the agents' environment and said so on MUSA-1 on 2026-12-10 (05:05 UTC), and the team ran the smoke the same day — session D, [docs/live-smoke.md](live-smoke.md).

## The live boundary

- **The fake-client suite is green.** `tests/test_telegram_live_source.py`, `tests/test_app_live.py`,
  `tests/test_cli_live.py`, `tests/test_live_composition.py` and `tests/test_telegram_client.py` — 110 tests —
  drive the live source, the live composition, the loop and the command over a scripted client and the real
  library over a scripted transport; no network. The whole export read through a live source gives the same
  results as the export reader, line for line, the source name aside. Since the rulings update an edited action
  message leaves the state the corrected text alone produces, and the session logs its message (O39); a
  revision the loop meets without the original is the message itself, neither withdrawn from anything nor
  logged, and an edit into a correction of a wrong tag is that correction, on one record.
- **The live smoke through the test bot in «Mozart Analyst Test» was performed on 2026-12-10** (Phase 7, N4), in
  session D of [docs/live-smoke.md](live-smoke.md), at `784ffa9` on a clean tree: the run listened while the
  board posted the eight probes from the owner's account, and then edited the plain copy of 9053. Nine
  observation lines and eleven result lines — the eight probes read, five photos fetched through the Bot API
  and read, the deal `inj_l_5` led from its announce to its final take, the two warnings for a deal the session
  never heard announced (`xmr_l_2`, O44) and the edit's warning (O39). The seven forwarded, unedited probes give
  the export path's records line for line, the source name and `reply_to` aside; the whole session gives the
  scripted path's eleven lines, line for line, and the ledger after the edit is the one the corrected text alone
  produces. No defect was found in the code, and nothing was changed for the smoke. What the smoke could not
  show: a deletion — not observable on the Bot API path — and everything only a real channel in production
  delivers (item 2 of the last section). The rehearsal on the export's own bytes stays in the same file.
- **Deletions are unobservable on that path.** The Bot API reports none; the adapter asks for none and simulates
  none. O29 and O40 are therefore accepted here **on the corpus's four delete cases** alone (`delete-open-8704`,
  `delete-no-open-8716`, `delete-multi-8833`, `delete-pendings-8700`), which feed synthetic tombstones through the
  export path: an open position is closed at the tombstone's time with no price and `execution: unsettled`, a
  withdrawn deal is logged and nothing closed, three open positions are closed each as its own result, and a
  deal that holds only an unfilled pending has it withdrawn — the blueprint deleted with the message (O40).
  The rule reaches every deal the deleted message fed, whatever the message said (LEDGER-14); that reach is
  pinned by a unit test, not by a corpus case.
- **Edits.** The export holds no edited message (`edits: 0`). An edit as a revision is exercised on the live
  path over the scripted transport and, since the rulings update, on the corpus's synthetic edit case
  (`edit-take-8713`): the engine acts on the corrected text alone — what the first revision did is withdrawn
  and the corrected facts replay in its place, so the ledger's end state equals acting once on the corrected
  text — and the revision goes to the warning log (O39). Since the review round the loop also pins a revision
  met without the original — the message itself, nothing logged (OBS-2) — and an edit into a correction of a
  wrong tag: the correction is the revision, one record, and the ledger ends as the correction posted alone
  would have it (FACT-8).

## What remains unverified

1. **The owner's verdict on the built product** — never given (N3: «это наверное после мтпрото сделаем»). This
   acceptance is the team's, against a corpus he accepted without an individual check.
2. **The live smoke** through the test bot was performed on 2026-12-10 ([docs/live-smoke.md](live-smoke.md),
   session D): the Bot API's delivery of a real post to `getUpdates` and the photo fetch are shown. What the
   smoke could not show stays: a deletion is not observable on the Bot API path, and everything only a real
   channel in production delivers — its own posts as they are posted (seven probes were forwards of saved
   messages; the eighth was a plain copy of 9053, posted by the board), a run unattended for longer than the
   smoke's session of 22.6 minutes, and a reconnect in mid-run (no update came twice: `duplicate_updates` 0 —
   a repeated delivery is exercised on the scripted transport alone,
   `tests/test_telegram_live_source.py::test_a_reconnect_that_delivers_the_same_update_again_yields_no_duplicate`).
3. **Deletions** on any live path. The pending case is ruled and pinned since the rulings update (O40,
   `delete-pendings-8700`), and the rule's reach — a deal's pendings are withdrawn through any message of it
   that is deleted, a cancel or a stop set before the fill included (LEDGER-14) — is the team's reading of the
   card's question, pinned by a unit test. What was open is closed: a delete that closes an open position and
   leaves pendings was put to the owner on the owner gate and left standing (O46) — they stay, as any final close
   leaves them (LEDGER-14), pinned by a unit test and by no corpus case.
4. **The contested readings** — 9274 (`reading_contested`), 8833 (`panel_mapping_unsettled`,
   `entry_kind_not_stated`), 8835, 8808, 8809 (`entry_kind_not_stated`): carried as uncertainty, marked
   derived, corrected only if the owner corrects one.
5. **The chart readings** are accepted on the corpus's 73 hand-verified photos and the 38 photos of
   `charts.json`; over the export 8 records carry an unresolved level and are listed above — among them the
   three unpriced takes whose chart gives no current price (9049, 9051, 9151: at market, the level unresolved,
   O37). The non-standard chart of 8795 has no reading of its lines; by ruling it is a warning (O43).
6. **Readings 5 and 6 of the defect list** — a raised take beside its cancelled line (8916, 8948, 9007; 8981
   is settled) and the wording of a doubted candidate (9144) — wait for the setter or the owner; readings 3
   and 4 were settled by the owner's answers (O38, O43).
7. **The team's readings under the rulings of 2026-12-10** — each derived and marked so. **Put to the owner on
   the owner gate of 2026-12-10 and left standing, as the team's reading under O46 (`derived`, `ruling:O46`):**
   that a revision the engine meets first is the message itself and is not logged (OBS-2); that a deleted message
   withdraws every pending of every deal it fed, whatever the message said (LEDGER-14); that a delete that closes
   an open position leaves the pendings that remain (LEDGER-14); that the warning of O43 reaches every entry
   change and every announce whose chart was read and gives it no level, an unattributable panel included, and no
   add, fill or plan change (FACT-10, UNC-7, RES-8); that «последний тейк закрыл вручную» with two takes still
   active closes at market and cancels no take level (FACT-5, RES-4) — a record logged as important since the
   close-out, the task setter's decision (RES-8). **Chosen by the team without asking** — his
   words of 2026-12-10 left these to derive and the gate did not put them: that «ворнинг» and «в лог как важное»
   are one log (`importance: important`); that the current price of O37 is the screenshot's current-price marker,
   taken after the close; that a manual close naming no take comes off the plan take's unfilled share (O38); the
   mechanism of O39 (withdraw the first revision's effect and replay the corrected facts); that an edit into a
   correction makes the correction the revision (FACT-8). The first group stands in the contract's rules, marked;
   the second stays in its rules and open points, to be corrected if the owner says otherwise.
8. **The MTProto relay** (O28) — the architecturally right production path, with deletions visible — is not
   built; no credentials are supplied in this build.
