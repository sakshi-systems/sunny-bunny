# Acceptance — the composed product against the corpus and the action classes

Roadmap Phase 8. This report accepts the composed product — the saved-export reader, the first channel's
profile over the chart extractor, the temporal deal engine and the JSON output adapter, assembled by
`analyst.app.compose` — against the agreed action classes and the accepted corpus, on the local input
boundary and on the live boundary. Every table between the two `acceptance` markers is rendered from an
actual run by `tests/acceptance_report.py`, and `tests/test_acceptance.py` renders it again from the composed
run and fails if the committed text differs; the summary below the command is likewise held to the run by a
test. The prose around the tables is read by hand against the same records.

**Verdict of this acceptance, in one paragraph.** The composed product passes: all 95 cases of the accepted
corpus pass the harness (83 field for field, 12 over declared differences, each named with its cause and the
rule or ruling the engine follows where one decides it — none is an expectation corrected to match the
engine), the run is reproducible, the fake-client live suite
is green, and the three gates pass. What is *not* verified is stated in the last section and is not small: the
owner's verdict on the built product was never given (N3), the live smoke through the test bot was not
performed (no bot token is available to the run), deletions cannot be observed on the Bot API path, and
acceptance found four places where the product answers «uncertain» or «nothing closed» where a reader of the
channel would act, or words one thing beside another — each is written down with the message ids and a
proposed follow-up, none was guessed away.

## 1. The run

```sh
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary --out results.jsonl
```

| | |
|---|---|
| Input | the saved export, 576 observations (470 photo references, 466 files; 415 charts read) |
| Output | 793 lines, one JSON object per result, in the observations' original order |
| Wall time | **4 min 31 s** (`/usr/bin/time -v`: 4:31.17; 270.7 s in-process) |
| Chart reads | 415 images, 269.3 s, **0.65 s per image** — the run is the OCR's cost |
| Peak memory | 476,516 kB (465 MiB) |
| Run at | 2026-12-10, 05:06:50 → 05:11:21 UTC, alone on a 4-core machine |
| Tree | `8994f01`'s tree, measured before its commit (the closing pass's edits); re-measured after the review round on `e01c0af` and on `675baf7` — the same SHA-256 each time (below). The committed tree is bound to this report by `tests/test_acceptance.py` |
| `results.jsonl` | SHA-256 `2267e6d9dc10ef7a994f0c2f7eb58975e9dcd1657968ae4cf674ceacc5bd96d0` |

**Reproducible — the same input gives an identical output.** Three independent checks:

1. The command was run twice, back to back, each in its own process. The second run (05:11:21 → 05:15:54,
   272.4 s in-process, 0.65 s per image) wrote a file with the same SHA-256
   (`2267e6d9…96d0`): byte for byte identical, 793 lines each. The two summaries are equal except the measured
   `seconds` and the chart timing.
2. The acceptance harness replays the recorded OCR readings instead of the models. Its fold of the whole export
   equals the real-OCR run **record for record: 793 of 793 lines identical** — so everything the suite asserts
   is asserted on the run's own output.
3. Asserted in tests: `tests/test_acceptance.py::test_the_same_input_gives_an_identical_output_on_a_bounded_slice`
   reads the first 13 observations by two fresh composed pipelines, charts on, and holds the lines equal — and
   equal to the first lines of the whole export's run (the engine never looks ahead, O26);
   `tests/test_cli.py::test_the_same_command_run_twice_gives_an_identical_output` runs the command twice in two
   processes and holds the result files byte-identical and the summaries equal.

After the review round the command was run twice more, each time alone on the machine and on a clean tree — on
`e01c0af` (06:24:05 → 06:28:35 UTC, 4:29.78 wall, 269.3 s in-process) and on `675baf7` (06:33:41 → 06:38:07 UTC,
4:26.14 wall, 265.6 s in-process). Both wrote the same SHA-256, 793 lines, and **0 of 793 records differ** from the
first measure's file. The round's two changes to the profile — the «Оставил только …» family narrowed to the two
export messages it was drafted from, and one panel-mapping entry per announce where several share a chart that
gives none — the first matches no export text but 8940 and 9025, the second takes no export path at all; the
generated region renders identically from the new file, so it was not rewritten.

The summary of the measured run, as the command printed it:

<!-- acceptance:summary -->
```json
{"observations":576,"context_observations":0,"results":793,"signals":{"total":716,"by_action":{"entry_market":106,"entry_deferred":79,"entry_change":98,"entry_cancel":43,"entry_filled":21,"add":1,"take":123,"take_plan_change":15,"stop_set":50,"stop_suppress":41,"exit":134,"stop_out":4,"retraction":1}},"no_signals":{"total":77,"by_reason":{"commentary":54,"unhandled":4,"voice_not_signal":2,"duplicate_announcement":4,"unborn_deal":13}},"important":4,"unhandled_messages":4,"support":{"supported":306,"unsupported":384,"informational":26},"uncertainty":{"level_unresolved_chart":5,"candidates_not_picked":5,"chart_doubt":1,"reading_contested":1,"panel_mapping_unsettled":3,"entry_kind_not_stated":6},"anomaly_markers":{"ledger_redundant_close":12,"share_above_free_remaining":0,"never_announced_deal":0,"context_before_window":17,"ledger_no_open_position":30,"no_stop_in_channel":4},"markers":{"context_before_window":17,"ledger_no_open_position":30,"ledger_redundant_close":12,"late_report":2,"auto_bu_suppressed":41,"no_stop_in_channel":4,"withdrawn":41,"reactivated":1,"timeframe_changed":4,"stop_price_unresolved":1,"level_unresolved_chart":10,"timeframe_unresolved":1,"candidates_not_picked":5,"chart_doubt":1,"message_not_processed":4,"ignored_extra_text":209,"size_note":3,"reconciliation_note":3,"reference_price_approximate":1,"bulk_targets_outside_ledger":2,"manual_activation":10,"reading_contested":1,"panel_mapping_by_order":3,"price_from_text_overrides_chart":1},"divergences":{"broker_requires_stop":4,"auto_bu_will_be_applied_by_broker":41},"deals":{"announced":5,"open":11,"closed":147,"withdrawn":21,"members":1},"deletes":0,"charts":{"images":415,"seconds":269.276,"per_image_seconds":0.6489},"seconds":270.68}
```

`signals.total` counts the one `retraction` record beside the 715 signals; `results` (793) is the whole stream.
The ledger at the end holds 147 closed, 21 withdrawn, 11 open and 5 announced deals, and one tag joined to a
position by an add (`btc_l_22`, a member of `btc_l_23`, O14). With charts off the run takes about a second and
yields 794 results — one more than with charts on, and it falls at **9277**, the only message whose record
count differs (22 → 23). 9175's «второй тейк» yields one record either way: with its chart's greens it is the
second take — 50 % of the original, 100 % of the free remainder — and it closes `link_l_11`; with the levels
unresolved it is a take with no price and no share that closes nothing, so the deal is still open when 9277's
bulk exit reaches it and is closed there, as `exit link_l_11`. The text alone says less than the chart, as O8
says.

<!-- acceptance:begin — generated by `uv run python tests/acceptance_report.py`; edit the script, not these lines -->
## The run's tables

### Results by action class, beside the corpus

| Action class | Results over the export | Messages | Corpus cases | Corpus records: exact · declared | Representative export messages (deal) |
|---|---|---|---|---|---|
| `entry_market` | 106 | 104 | 9 | 9 · 4 | 8704 (zen_l_1), 8808 (hype_s_1), 8809 (xrp_s_1), 8821 (xaut_l_1), 8833 (btc_s_6), 8835 (bnb_s_6), 8896 (algo_l_8), 9008 (sei_l_12) … (+1 more) |
| `entry_deferred` | 79 | 79 | 7 | 9 · 1 | 8700 (1000pepe_l_25), 8723 (xmr_l_2), 8732 (dusk_l_4), 8742 (btc_l_23), 8865 (ton_l_9), 8909 (comp_l_3), 8946 (uko_l_1) |
| `entry_change` | 98 | 98 | 2 | 2 · 0 | 8701 (1000pepe_l_25), 8768 (btc_l_23) |
| `entry_cancel` | 43 | 20 | 10 | 8 · 7 | 8716 (dusk_l_4), 8752 (chz_l_4), 8755 (jto_l_3), 8782 (scrt_l_2), 8786 (dusk_l_5), 8788 (zro_l_1), 8803 (link_l_11), 9001 … (+2 more) |
| `entry_filled` | 21 | 20 | 6 | 8 · 7 | 8752 (chz_l_4), 8755 (jto_l_3), 8803 (link_l_11), 8843 (zec_l_11), 9056 (xcu_l_1), 9113 (xag_l_3) |
| `add` | 1 | 1 | 1 | 1 · 0 | 8804 (btc_l_22) |
| `take` | 123 | 123 | 16 | 29 · 4 | 8713 (xmr_l_2), 8776 (cc_l_1), 8843 (zec_l_11), 8915 (neo_l_3), 8920 (neo_l_3), 8925 (ton_l_9), 8991 (rune_l_11), 9032 (chr_l_7) … (+8 more) |
| `take_plan_change` | 15 | 15 | 9 | 12 · 3 | 8752 (chz_l_4), 8756 (jto_l_3), 8757 (hype_l_8), 8763 (rose_l_8), 8791 (ada_l_18), 8792 (xrp_l_16), 8793 (sol_l_24), 8936 (btc_l_22) … (+1 more) |
| `stop_set` | 50 | 50 | 8 | 16 · 2 | 8713 (xmr_l_2), 8776 (cc_l_1), 8915 (neo_l_3), 8920 (neo_l_3), 8936 (btc_l_22), 9066 (inj_l_5), 9068 (fil_l_3), 9077 (dusk_l_7) |
| `stop_suppress` | 41 | 41 | 6 | 13 · 0 | 8925 (ton_l_9), 8991 (rune_l_11), 9032 (chr_l_7), 9050 (dusk_l_7), 9113 (xag_l_3), 9255 (sol_l_24) |
| `exit` | 134 | 67 | 14 | 40 · 6 | 8704 (zen_l_1), 8712 (bnb_l_19), 8734 (zen_l_1), 8807 (xrp_l_16), 8811 (hype_s_1), 8833 (btc_s_6), 8936 (btc_l_22), 8937 (xrp_s_2) … (+8 more) |
| `stop_out` | 4 | 4 | 3 | 3 · 1 | 8723 (xmr_l_2), 9090 (dusk_l_7), 9274 (ada_l_18) |
| `retraction` | 1 | 1 | 1 | 3 · 0 | 8920 (neo_l_3) |
| `commentary` | 54 | 54 | 15 | 15 · 0 | 8710, 8800, 8806 (btc_l_22), 8810 (xrp_s_1), 8813, 8921 (neo_l_3), 8941 (btc_l_22), 8955 … (+7 more) |
| `unhandled` | 4 | 4 | 3 | 3 · 0 | 8996 (xag_l_2), 9165 (icp_l_4), 9166 (icp_l_4) |
| `voice_not_signal` | 2 | 2 | 2 | 2 · 0 | 8787, 9284 |
| `duplicate_announcement` | 4 | 4 | 4 | 8 · 0 | 8866 (ton_l_9), 8897 (algo_l_8), 8910 (comp_l_3), 9009 (sei_l_12) |
| `message_deleted` | 0 | 0 | 1 | 1 · 0 | 8716 (dusk_l_4) |
| `unborn_deal` | 13 | 9 | 6 | 8 · 1 | 8702 (btc_l_22), 8703 (btc_l_22), 8706 (wlfi_l_1), 8741 (btc_l_22), 8774 (eth_l_19), 8779 (bnb_l_19), 8794 (eth_l_19) |

Over the export the run holds **793 results**. The corpus pins **159 expected results in 95 cases** (83 cases field for field, 12 over a declaration): **136 records exact, 23 declared**. Every case passes the harness (`uv run pytest tests/test_acceptance.py`); the declared differences are below.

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
| `level_unresolved_chart` | 10 | 8795, 8916, 8948, 8951, 9007, 9049, 9051, 9144, 9156, 9199 | UNC-1 — the price is on the chart and was not settled |
| `stop_price_unresolved` | 1 | 9199 | FACT-15 — a fixed stop's price is not yet known |
| `timeframe_unresolved` | 1 | 8835 | UNC-2 — a needed timeframe is absent |
| `candidates_not_picked` | 5 | 8916, 8948, 8951, 9007, 9156 | UNC-3 — several candidates, none picked |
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

### Logged as important (O33), and the messages not processed

| What | Records | Messages |
|---|---|---|
| `importance: important` — a bulk instruction whose targets could not be made concrete | 4 | 8712, 8940, 9025, 9277 |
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
| 9071 | `take` | link_l_11 | take 12.34 ×0.5 | 0.5 / 0.5 (original) | 1.0 | candle_close 4.677 1D | limit · 12.34 | supported · no note | none · open |
| 9071 | `stop_set` | link_l_11 | — | — / — (original) | 1.0 | fixed breakeven 8.526 | — · — | supported · no note | none · open |
| 9175 | `take` | link_l_11 | take 12.34 ×0.5 | 0.5 / 1.0 (original) | 0.0 | fixed breakeven 8.526 | limit · 12.34 | supported · no note | size_note, ignored_extra_text · open |

### `sol_l_24` — messages 8769 → 9255

6 records name the tag in the run; 0 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8769 | `entry_deferred` | sol_l_24 | entry 106.8 ×1.0; stop 72.8 | — / — (original) | — | candle_close 72.8 1D | limit · 106.8 | unsupported · candle_close_stop_not_carryable, source_relative_size_override_not_carryable | none · announced |
| 8793 | `take_plan_change` | sol_l_24 | take 121.49 ×0.5; take 140.3 ×0.5 | — / — (original) | — | candle_close 72.8 1D | limit · 121.49 | unsupported · multi_level_single_price_slot | none · announced |
| 9001 | `entry_cancel` | sol_l_24 | entry ∅ ×1.0 (cancelled) | — / — (original) | — | none | — · — | unsupported · cancel_not_carryable | ignored_extra_text, withdrawn · announced |
| 9176 | `commentary` | sol_l_24 | — | — | — | — | — | — | none · withdrawn |
| 9255 | `take` | sol_l_24 | take 121.49 ×0.5 | 0.5 / 0.5 (original) | 1.0 | candle_close 72.8 1D | limit · 121.49 | supported · no note | size_note, ignored_extra_text, ledger_no_open_position · withdrawn |
| 9255 | `stop_suppress` | sol_l_24 | — | — / — (original) | 1.0 | candle_close 72.8 1D | — · — | unsupported · auto_bu_suppression_not_carryable | ignored_extra_text, auto_bu_suppressed · open |

### `dusk_l_7` — messages 9033 → 9090

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9033 | `entry_market` | dusk_l_7 | entry 0.1307 ×1.0; take 0.16378 ×1.0; stop 0.09771 | — / — (original) | 1.0 | candle_close 0.09771 4H | market · 0.1307 | unsupported · candle_close_stop_not_carryable | none · open |
| 9050 | `take` | dusk_l_7 | take 0.145 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 0.09771 4H | limit · 0.145 | supported · no note | none · open |
| 9050 | `stop_suppress` | dusk_l_7 | — | — / — (original) | 0.666667 | candle_close 0.09771 4H | — · — | unsupported · auto_bu_suppression_not_carryable | auto_bu_suppressed · open |
| 9077 | `take` | dusk_l_7 | take 0.16378 ×0.333333 | 0.333333 / 0.5 (original) | 0.333333 | candle_close 0.09771 4H | limit · 0.16378 | supported · no note | reconciliation_note · open |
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
| 8895 | `take` | aave_l_17 | take 117.7 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 82.6 4H | limit · 117.7 | supported · no note | none · open |
| 8895 | `stop_set` | aave_l_17 | — | — / — (original) | 0.666667 | fixed breakeven 100.3 | — · — | supported · no note | none · open |
| 8916 | `take` | aave_l_17 | take 117.7 ×0.333333 | 0.333333 / 0.5 (remainder) | 0.333333 | fixed breakeven 100.3 | limit · 117.7 | supported · no note | ignored_extra_text · open |
| 8916 | `take_plan_change` | aave_l_17 | take 117.7 ×1.0 (cancelled); take ∅ ×0.333333 | — / — (original) | 0.333333 | fixed breakeven 100.3 | limit · — | unsupported · level_change_cancel_place | ignored_extra_text, level_unresolved_chart, candidates_not_picked · open |
| 8963 | `exit` | aave_l_17 | — | 0.333333 / 1.0 (original) | 0.0 | none | market · — | supported · no note | none · open |

### `eth_l_20` — messages 8795 → 9226

5 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 8795 | `entry_deferred` | eth_l_20 | entry ∅ ×1.0 | — / — (original) | — | none | limit · — | unsupported · source_relative_size_override_not_carryable, stop_required_by_wire_input | level_unresolved_chart, no_stop_in_channel · announced |
| 9001 | `entry_cancel` | eth_l_20 | entry ∅ ×1.0 (cancelled) | — / — (original) | — | none | — · — | unsupported · cancel_not_carryable | ignored_extra_text, withdrawn · announced |
| 9199 | `take` | eth_l_20 | take ∅ ×0.5 | 0.5 / 0.5 (original) | 1.5 | none | limit · — | supported · no note | ignored_extra_text, level_unresolved_chart, ledger_no_open_position · withdrawn |
| 9199 | `stop_set` | eth_l_20 | — | — / — (original) | 1.5 | fixed breakeven ∅ | — · — | unsupported · stop_price_unresolved | ignored_extra_text, stop_price_unresolved · open |
| 9226 | `take` | eth_l_20 | take ∅ ×0.5 (cancelled) | 0.5 / 1.0 (original) | 0.0 | fixed breakeven ∅ | market · — | supported · no note | ignored_extra_text · open |

### `zec_l_15` — messages 9187 → 9195

4 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9187 | `entry_market` | zec_l_15 | entry 842.4 ×1.0; take 1117.27 ×1.0; stop 563.29 | — / — (original) | 1.0 | candle_close 563.29 1D | market · 842.4 | unsupported · candle_close_stop_not_carryable | none · open |
| 9189 | `take` | zec_l_15 | take 1117.27 ×0.666667 | 0.666667 / 0.666667 (original) | 0.333333 | candle_close 563.29 1D | limit · 1117.27 | supported · no note | none · open |
| 9189 | `stop_set` | zec_l_15 | — | — / — (original) | 0.333333 | fixed breakeven 842.4 | — · — | supported · no note | none · open |
| 9195 | `take` | zec_l_15 | take 1117.27 ×0.333333 | 0.333333 / 1.0 (original) | 0.0 | fixed breakeven 842.4 | limit · 1117.27 | supported · no note | none · open |

### `inj_l_8` — messages 9203 → 9232

6 records name the tag in the run; 1 close the deal (`closes_deal`). A level reads `role price ×share` (`∅` unresolved, `(cancelled)` removed by the result); the share reads `of original / of free remaining`.

| Message | Action | Deal | Levels · scope | Share | Position after (СП) | Stop | Execution · representative price | Support · wire notes | Markers · ledger state |
|---|---|---|---|---|---|---|---|---|---|
| 9203 | `entry_market` | inj_l_8 | entry 6.501 ×1.0; take 8.469 ×1.0; stop 4.48 | — / — (original) | 1.0 | candle_close 4.48 1D | market · 6.501 | unsupported · candle_close_stop_not_carryable | none · open |
| 9207 | `take` | inj_l_8 | take 8.469 ×0.333333 | 0.333333 / 0.333333 (original) | 0.666667 | candle_close 4.48 1D | limit · 8.469 | supported · no note | none · open |
| 9207 | `stop_suppress` | inj_l_8 | — | — / — (original) | 0.666667 | candle_close 4.48 1D | — · — | unsupported · auto_bu_suppression_not_carryable | auto_bu_suppressed · open |
| 9212 | `take` | inj_l_8 | take 8.469 ×0.333333 | 0.333333 / 0.5 (original) | 0.333333 | candle_close 4.48 1D | limit · 8.469 | supported · no note | none · open |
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

Of the corpus's **159 expected results**, **10 are `read`** — every value stated in the message's own text or read off its hand-verified chart — and **149 are `derived`** (`provenance.derived_from` names every source).

| `derived_from` kind | Results that name it | Distinct entries | Most named (results) |
|---|---|---|---|
| `rule:<id>` | 145 | 44 | `rule:RES-5` (45), `rule:LEDGER-12` (37), `rule:FACT-12` (34), `rule:RES-11` (32) |
| `ruling:<id>` | 110 | 29 | `ruling:O32` (14), `ruling:O16` (14), `ruling:O12` (11), `ruling:O17` (11) |
| `ledger_state` | 104 | 1 | `ledger_state` (104) |
| `default` | 23 | 1 | `default` (23) |
| `contested_reading` | 7 | 1 | `contested_reading` (7) |
| `bulk_trace` | 5 | 1 | `bulk_trace` (5) |
| `synthetic` | 5 | 1 | `synthetic` (5) |

### The contested readings — derived, not individually confirmed

Readings the source does not settle, carried as `uncertainty` entries and marked `derived` with `contested_reading`. The owner accepted them with the corpus on 2026-12-09 without an individual confirmation (N2).

| Case | Messages | `uncertainty` kind | Provenance |
|---|---|---|---|
| `announce-short-8808` | 8808 | `entry_kind_not_stated` | contested_reading |
| `announce-short-8809` | 8809 | `entry_kind_not_stated` | contested_reading |
| `stop-out-9274` | 9274 | `reading_contested` | contested_reading |
| `shorts-8833` | 8833 | `panel_mapping_unsettled`; `entry_kind_not_stated` | contested_reading |
| `short-8835` | 8835 | `entry_kind_not_stated` | contested_reading |

### The three delete cases — derived from O29

| Case | Starts after | Tombstone (message, observed at) | Expected | Provenance of the expected results |
|---|---|---|---|---|
| `delete-open-8704` | `announce-market-8704` | 8704, 2026-01-14T19:55:03Z | `exit` zen_l_1 | ruling:O29, synthetic |
| `delete-no-open-8716` | `cancel-8716` | 8716, 2026-01-19T10:58:21Z | `message_deleted` dusk_l_4 | ruling:O29, ruling:O32, synthetic |
| `delete-multi-8833` | `shorts-8833` | 8833, 2026-03-26T20:03:38Z | `exit` btc_s_6; `exit` eth_s_5; `exit` xrp_s_2 | ruling:O29, synthetic |

### The expected results that name each ruling of 2026-12-09

Each listed result is `derived` and was not individually confirmed by the owner (N2).

| Ruling | Expected results naming it | The results (`case` · message · action · deal) | Cases that cite it in `rulings` |
|---|---|---|---|
| O30 | 1 | `fill-manual-8755` · 8755 · `entry_cancel` · jto_l_3 | `fill-manual-8755` |
| O31 | 8 | `take-8713` · 8713 · `take` · xmr_l_2; `take-manual-8776` · 8776 · `take` · cc_l_1; `take-9068` · 9068 · `take` · fil_l_3; `take-9068` · 9068 · `take_plan_change` · fil_l_3; `fill-take-no-bu-9113` · 9113 · `take` · xag_l_3; `late-report-9056` · 9056 · `take` · xcu_l_1; `stop-out-9274` · 9274 · `stop_out` · ada_l_18; `retraction-8920` · 8920 · `take` · vet_l_5 | `fill-take-no-bu-9113`, `late-report-9056`, `retraction-8920`, `stop-out-9274`, `take-8713`, `take-9068`, `take-manual-8776` |
| O32 | 14 | `add-8804` · 8804 · `add` · btc_l_22; `entry-change-8774` · 8774 · `unborn_deal` · eth_l_19; `cancel-8706` · 8706 · `unborn_deal` · wlfi_l_1; `add-8779` · 8779 · `unborn_deal` · bnb_l_19; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8702 · `unborn_deal` · btc_l_22; `take-plan-stop-8702-8703` · 8703 · `unborn_deal` · btc_l_22; `exit-remainder-8741` · 8741 · `unborn_deal` · btc_l_22; `exit-8936` · 8936 · `exit` · btc_l_22; `exit-8936` · 8936 · `take_plan_change` · btc_l_22; `exit-8936` · 8936 · `stop_set` · btc_l_22; `exit-8794` · 8794 · `unborn_deal` · eth_l_19; `delete-no-open-8716` · 8716 · `message_deleted` · dusk_l_4 | `add-8779`, `add-8804`, `cancel-8706`, `delete-no-open-8716`, `entry-change-8774`, `exit-8794`, `exit-8936`, `exit-remainder-8741`, `take-plan-stop-8702-8703` |
| O33 | 5 | `bulk-cancel-9001` · 9001 · `entry_cancel` · —; `bulk-cancel-9046` · 9046 · `entry_cancel` · —; `bulk-exit-8712` · 8712 · `exit` · —; `keep-only-8940` · 8940 · `exit` · —; `keep-only-9025` · 9025 · `exit` · — | `bulk-cancel-9001`, `bulk-cancel-9046`, `bulk-exit-8712`, `keep-only-8940`, `keep-only-9025` |
| O34 | 2 | `late-report-9056` · 9056 · `entry_filled` · xcu_l_1; `late-report-9056` · 9056 · `take` · xcu_l_1 | `late-report-9056` |
| O35 | 0 | — | — |
| O36 | 0 | — | — |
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
  8.526 / 12.34 / 4.677 at 8798; the fill reported at 8803 (2 СП); 9071 closes half at 12.34 and sets БУ;
  9175 closes «второй тейк» — 50 % of the original, **100 % of the free remainder**: closed.
- **`sol_l_24` (8769 → 9255)**: deferred with no take; 8793 sets two equal takes (O13); 9001's bulk cancel
  withdraws it; 9255 then closes the first take under a deal the ledger shows withdrawn — emitted, never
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
  channel, no purple line) — the entry is **unresolved** and the deal has **no stop**; 9001 cancels it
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
  three of them the log of actions that found no position (O32): 8779 and two at 9227 — and one commentary
  (9190).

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

Of 793 results, **304 are `supported`**, **384 `unsupported`** (at least one note above) and **26
`informational`** (21 fill reports, 4 stop-outs, 1 retraction — they place no order). A stated stop move is
`supported` (O35): the engine knows nothing of the broker's capabilities. `execution: unsettled` (RES-4) is
never needed over the export: every close the channel states is market or at a price.

## Anomaly markers — read

| Marker | Records | Reading |
|---|---|---|
| `ledger_redundant_close` | 12 | All at 9171: «Снова закрыл все эти лонги» closes twelve deals 9164 had closed a message before. Emitted and annotated, never suppressed (O16, LEDGER-6): the broker alone knows what is open. |
| `ledger_no_open_position` | 30 | A close under a deal the ledger showed announced or withdrawn because the channel does not announce fills (PIN-6, LEDGER-13). The message proves the fill; the deal is led as open from it. The channel's behavior, not a defect. |
| `context_before_window` | 17 | Thirteen records on nine messages under tags whose announce lies before the export (8702, 8703, 8741 `btc_l_22`; 8706; 8774, 8794 `eth_l_19`; 8779, 9227 `bnb_l_19`; 8998 `sber_l_10`) are `unborn_deal` records; the other four — 8804's add and 8936's three results — act on the position of `btc_l_23` under the member tag `btc_l_22` (O14, O32). |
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

**Found here, recorded with a proposed follow-up — not fixed, because each is a reading the source or a ruling
leaves open, not a slip of code.**

3. **8947 and 8951 `chr_l_5`: a manual close of part of the remainder cancels the plan's last take, and the
   next message then closes nothing.** 8947 «каплю не достало до верхнего ТП … Закрыл еще половину остатка по
   текущей цене» is read as a manual take without an index — O9: a close the text makes by hand is at market —
   and the engine cancels the plan's remaining take 0.02455 with it, by the letter of O9 («цена следующего
   тейка была отменена и вместо неё был выполнен тейк по маркету»), which was said of «первый тейк закрыл
   вручную». The channel's next message shows the target stood: 8951 «закрыл последний тейк прямо у цели /
   Готово ✔️». The plan now holds no active take, the message's chart shows three greens (the cancelled ones
   stay drawn), none is picked (UNC-3, O24), and the `take` carries no share and closes nothing: the last
   sixth of the position stays open in the ledger until 9277's bulk exit. *Proposed follow-up:* a reading —
   the owner's or the setter's — of whether a partial close by hand leaves the plan's take standing, so that
   only an indexed manual take (8776) cancels its level; the engine change is one condition, with a test on
   8947 → 8951's shape. Recorded in the contract's open points.
4. **8795 `eth_l_20` is a chart of another grammar.** The photo shows orange support lines S1–S4 and a shaded
   channel, no purple, green or red line. The engine carries the entry unresolved and the deal without a stop —
   the honest outcome — but a reader of the channel would take the deferred entry for one of the marked levels.
   No ruling says what the S-lines mark, so nothing was read into them. *Proposed follow-up:* a question to the
   owner on what S1–S4 and the boxed cyan levels mean, then a rule in the chart grammar.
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
   so nothing is set aside and a raise over several live greens is a never-pick, as before.
6. **9144 `atom_l_5`: the wording of one uncertainty entry.** The announce's green line 2.562 is read with a
   doubted confidence and the take is carried unresolved — right — but the entry's text says «no line of that
   color on the message's chart» beside a `chart_doubt` entry that names the line. Small; it sits in the same
   chart-resolution path as 3 and 5 and is left for that pass so the reading is changed once. *Proposed
   follow-up:* say «every line of that color on the chart is doubted» when the candidates were all doubted.
7. **Structural, on the live path** (raised at the Phase 7 review, none blocks a smoke): a live `--summary`
   keeps every result of the session in memory — right for a smoke, not for an unattended run of days; a channel
   the bot cannot see is polled in silence, where a `getChat` at start would fail fast; a photo the network
   fails to deliver logs the message as not read and its signal is lost for the session. *Proposed follow-up:* a
   live-adapter task with these three and 8 below.

**Open readings carried from earlier reviews, for the task setter** (none changes a pinned result): a
commentary's record carrying a deal the text names in prose (8921 — the profile names none, the corpus does);
8763 read as an `equal` change rather than a `split` (the shares coincide); the summary counting the
retraction under `signals`; a `set` carrying READY-1's note where nothing was cancelled (8936, as the corpus
pins); the manual take's price slot left null (8776, RES-3).

## Rulings of 2026-12-09 that bind this acceptance (O30–O36)

The owner answered the seven readings of the engine's phase at the level of principle and checks no cases (N2).
[MUSA-13](/MUSA/issues/MUSA-13) derived the rules and re-derived nineteen cases of the corpus. Below: his words
verbatim, the team's translation marked as the team's, the rule the team derived, and — in the generated table
above, «The expected results that name each ruling» — every expected result whose `provenance.derived_from`
names the ruling. **Each of those results is derived; none was individually confirmed by him.**

| Ruling | The owner's words, verbatim | The team's translation (not his words) | The rule the team derived |
|---|---|---|---|
| **O30** — the price of a cancelled pending | «ни какой? Блюпринт удаляется.<br><br>отложка - это лимитный ордер. У отмены лимитного ордера не может быть цены. Это отмена.» | "None at all? The blueprint is deleted." / "A pending is a limit order. A cancellation of a limit order cannot have a price. It is a cancellation." | RES-3, UNC-1: a cancelled pending carries no price on a cancel result, whatever the ledger holds; the chart is never asked for it. Whether O30 extends to the pendings an entry change replaces is an open point (8701, 8768 keep the ledger's price). |
| **O31** — the stop a take carries | «странный вопрос. Нет. Брокер построен так, что после тэйка автоматически переносит стоп в безубыток - бу. Но этот канал иногда вообще не выставляет стоп, иногда после тэйка его не двигает. Это право канала так работать и движок обязан это отражать. Как это потом подружится с брокером - проблемы адаптера. Тестовый тз этого не строит.<br><br>…как это будт обрабатывать - ответственность адаптера и мы его не строим. Начало этого сообщения верное - движок должен отражать что канал делает.» | "Strange question. No. The broker is built so that after a take it moves the stop to breakeven — BU — automatically. But this channel sometimes does not set a stop at all, sometimes does not move it after a take. That is the channel's right to work that way, and the engine is obliged to reflect it. How that is then reconciled with the broker is the adapter's problem. The test specification does not build it." / "… how this will be handled is the adapter's responsibility, and we do not build it. The beginning of this message is correct — the engine must reflect what the channel does." | LEDGER-11, RES-6, RES-7: the engine reflects the stop the channel states or draws and never presumes the broker's automatic БУ; a take carries the stop in force at its instant, a stop-out the stated or drawn БУ, else none. |
| **O32** — a position is born only from its first message | «ну у неё ж нет позиции. Несчем работать. Если юзер закроет руками позицию, а в канале начнут по ней апдэйты прилетать - ситуация почти такая же. Там конеш есть история и проще принять решение, но когда позиции нет - и делать нечего. Позиция может вестись только если она с первого сообщения существует. Родилась легально. Другого способа родиться - нет.» | "Well, it has no position. There is nothing to work with. If the user closes a position by hand and updates about it start arriving in the channel — the situation is almost the same. There, of course, there is a history and it is easier to make a decision, but when there is no position — there is nothing to do. A position can be led only if it exists from the first message. It was born legally. There is no other way to be born." | LEDGER-8, LEDGER-10, NOSIG-8: a deal first met through an action is not led; each such fact yields one `unborn_deal` record naming the tag, the message and the cause, and no position, size or share is reconstructed. An add that extends a born position (8804) is processed on it. A live start leads no deal whose announce it did not receive. |
| **O33** — bulk instructions | «если есть конкретные тэги, коотрые закрываются - всё обрабатывается, если не понятно - идёт в лог как важное.» | "If there are concrete tags that are being closed — everything is processed; if it is unclear — it goes to the log as important." | LEDGER-10, LEDGER-12, RES-8, RES-12: with concrete targets a bulk instruction is processed into one result per deal the ledger holds; what cannot be made concrete is logged as important (`importance: important`). |
| **O34** — the timeframe change is the channel's | «как возможность движка канала - видимо да, раз он так делает. С точки зрения брокера - опять же нет такой возможности. Но я понимаю для чего тг канал это использует - это делается для триггерных стопов, когда стоп срабатывает на закрытие свечи ниже уровня стопа. Многие торговые движки это поддерживают.» | "As a capability of the channel's engine — apparently yes, since it does so. From the broker's point of view — again, there is no such capability. But I understand what the TG channel uses it for — it is done for trigger stops, when the stop fires on the close of a candle below the stop level. Many trading engines support this." | RES-8: `timeframe_changed` stands on every result of a message whose fact or chart states another timeframe (8751, 8752). Its purpose — trigger stops on a candle's close — is a note beside FACT-15 and O36, no rule. |
| **O35** — no knowledge of the broker | «да ненужно движку канала ничего знать о возможностях брокера, канал сказал - подвинул стоп, это отразилось.» | "Yes — the channel engine needs to know nothing about the broker's capabilities; the channel said it moved the stop — that is reflected." | RES-7: a stated stop move is acted on and `supported`, never `informational` for matching the broker's automatic БУ. It changed no record: the corpus already carried `supported` on every `STOP_SET` after a first take. |
| **O36** — an update is shown when parsed | «если он меняется?<br><br>свечной стоп - это триггерный? если есть апдэйт, движок канала должен его показать если получилось распарсить.» | "If it changes?" / "A candle stop is a trigger one? If there is an update, the channel engine must show it if it managed to parse it." | RES-7, READY-6: the candle-close wire note attaches to the results that enter a position or place or change a stop; an add carries the stop its message draws and takes the note only when it moves the stop. It changed no record: no add with a stop remains in the corpus after O32. |

## The live boundary

- **The fake-client suite is green.** `tests/test_telegram_live_source.py`, `tests/test_app_live.py`,
  `tests/test_cli_live.py`, `tests/test_live_composition.py` and `tests/test_telegram_client.py` — 104 tests —
  drive the live source, the live composition, the loop and the command over a scripted client and the real
  library over a scripted transport; no network. The whole export read through a live source gives the same
  results as the export reader, line for line, the source name aside.
- **The live smoke through the test bot in «Mozart Analyst Test» was not performed** (Phase 7, N4). Checked
  again for this acceptance on 2026-12-10: the run's environment carries no `ANALYST_TELEGRAM_BOT_TOKEN`; the
  secrets route refuses the run's credential (it wants a run-bound agent token); the company's secret catalog
  holds six secrets and none is the bot token; none of the agent's environment bindings is
  `ANALYST_TELEGRAM_BOT_TOKEN`. So the bot's rights in the test channel could not be read either. What the
  smoke will show is rehearsed on the export's own bytes in [docs/live-smoke.md](live-smoke.md); the one human
  action that unblocks it — the token entered as a company secret and bound to the agent's environment — stands
  there.
- **Deletions are unobservable on that path.** The Bot API reports none; the adapter asks for none and simulates
  none. O29 is therefore accepted here **on the corpus's three delete cases** alone (`delete-open-8704`,
  `delete-no-open-8716`, `delete-multi-8833`), which feed synthetic tombstones through the export path: an open
  position is closed at the tombstone's time with no price and `execution: unsettled`, a withdrawn deal is
  logged and nothing closed, three open positions are closed each as its own result. No case pins a deleted
  message whose deal holds only pendings: the contract's open point, followed by the letter of the ruling.
- **Edits.** The export holds no edited message (`edits: 0`); an edit as a revision is exercised on the live
  path over the scripted transport only. An edit of an action message acts twice in a live session (OBS-2 keeps
  the earlier revision); the owner has not ruled on edits.

## What remains unverified

1. **The owner's verdict on the built product** — never given (N3: «это наверное после мтпрото сделаем»). This
   acceptance is the team's, against a corpus he accepted without an individual check.
2. **The live smoke** through the test bot (above), and everything only a real channel post can show: the
   Bot API's delivery of a real post to `getUpdates`, the photo fetch, a reconnect.
3. **Deletions** on any live path, and the pending case of O29 (a deleted message whose deal holds pendings and
   no position) — no ruling, no case.
4. **The contested readings** — 9274 (`reading_contested`), 8833 (`panel_mapping_unsettled`,
   `entry_kind_not_stated`), 8835, 8808, 8809 (`entry_kind_not_stated`): carried as uncertainty, marked
   derived, corrected only if the owner corrects one.
5. **The chart readings** are accepted on the corpus's 67 hand-verified photos and the 38 photos of
   `charts.json`; over the export 10 records carry an unresolved level and are listed above. The non-standard
   chart of 8795 (defect 4) has no reading.
6. **The readings 3, 4 and 6 of the defect list** — a partial close by hand that cancels the plan's take, a chart of
   another grammar, the wording of a doubted candidate — wait for the
   setter or the owner; reading 5 is settled for 8981 and stands, by a re-read, for 8916, 8948 and 9007.
7. **The MTProto relay** (O28) — the architecturally right production path, with deletions visible — is not
   built; no credentials are supplied in this build.
