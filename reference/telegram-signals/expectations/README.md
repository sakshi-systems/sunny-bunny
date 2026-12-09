# Acceptance corpus — the first channel's pinned expectations

This folder pins a bounded, linked set of channel messages to the results the engine must produce for them, or to an explicit statement of what the source leaves unsettled. It is the reference input of roadmap Phase 1: the contract the expectations are derived from is [docs/workloads/telegram-signals-contract.md](../../../docs/workloads/telegram-signals-contract.md); the rulings are [owner-answers.md](../owner-answers.md); the export is [ChatExport_2026-11-02_sample/](../ChatExport_2026-11-02_sample/). `reference/` is test input and never an engine dependency.

| File | What it is |
|---|---|
| `schema.json` | JSON Schema (2020-12) of the corpus: the action classes, the marker, wire-note and divergence vocabularies, and the shape of a case and its expected results. |
| `cases.json` | The corpus: 87 cases covering 94 export messages, 145 expected results (2 more nested as a retraction's replacements). |
| `README.md` | How to read a case, the hand-verified chart photos, the cases left with explicit uncertainty, and how to validate. |

Every case carries `status: "proposed"`: the owner's acceptance is pending (N2) and Sauron raises it with him. Until he accepts, a case is a proposal derived from the rulings and the pinned rules, not an accepted truth.

## How to read a case

```
id            the case's name: <kind>-<message id>
message_ids   the export message ids, in the order the engine observes them
deals         the channel tags the case is about
scenario      one line
expected      one record per result the engine must produce, in order
uncertainty   explicit entries where the source leaves something unsettled
chart_evidence the photos a person read for the case, with the lines read
rulings       the owner's rulings (O1–O28, O13a, PIN-n) the expectation rests on
rules         the contract rules (FACT-n, LEDGER-n, …) it rests on
notes         the derivation, in prose
status        "proposed"
```

An expected result carries the fields of the contract's result record: `action`, `message_id`, `deal` (or `null` with a `scope` for a bulk rule), `side`, `symbol`, `quote`, `timeframe`, `size_sp`, `flags`, `commodity`, `take_deferred`, `levels` (role, price, share, origin, color, status), `representative_price`, `execution`, `share` (basis, of_original, of_free_remaining), `closes_deal`, `stop` (kind, basis, price, timeframe, origin), `support`, `wire_notes`, `markers`, `divergences`, `ledger_state`, `notes`.

Conventions:

- Prices are numbers exactly as the chart's axis shows them (`0.006244`, `84,090` → `84090`); `null` means unresolved, never zero.
- Shares are decimal fractions rounded to six places (`0.666667` is 2/3); `of_free_remaining` is `null` when the ledger holds no position or no free volume.
- `representative_price` follows RES-3: the first active level ascending for a long, descending for a short; `null` for a market result with no resolved level.
- `support` is derived, not chosen: `entry_filled`, `stop_out` and `retraction` are `informational`; any other result is `unsupported` when it has a wire note and `supported` when it has none.
- `ledger_state` is the ledger's state of the deal the result acts on when it is emitted: `announced`, `open`, `withdrawn`, `closed`, or `unknown` for a bulk rule.
- `chart_evidence[].hand_verified` is `true` for every photo listed: a person read the colored lines off the photo (table below). No level in the corpus comes from OCR.

## Validation

```sh
uv run pytest tests/test_expectations.py
```

The test validates `cases.json` against `schema.json` with the reference `jsonschema` validator, loads it through a Pydantic model of the same shape, and fails on an unknown message id, an unknown photo id, an unknown action class, a rule or ruling the contract does not define, a marker or uncertainty kind the contract does not document, or a result whose shape contradicts its action. `uv run pytest` runs it with the settings tests.

## Hand-verified chart photos

62 photos were read by hand. The price labels are the chart's own; "current-price marker" is the boxed label with a countdown that the trading terminal draws at the current price — it is not a level.

| Photo | Message | Lines read | Cases |
|---|---|---|---|
| 5759 | 8700 | purple 0.006244 (entry); green 0.008815 (take); red 0.003720 (stop); the red 0.006747 box is the current-price marker | announce-deferred-8700, entry-change-8701 |
| 5760 | 8701 | purple 0.005999 (new entry); green 0.008570; red 0.003475; the red 0.006415 box is the current-price marker | entry-change-8701 |
| 5761 | 8704 | purple 12.160 (entry); green 16.380 (take); red 7.930 (stop); the green 12.186 box is the current-price marker | announce-market-8704 |
| 5762 | 8705 | purple 84.40 (entry); green 117.30 (take); red 51.29 (stop) | bulk-exit-8734 |
| 5767 | 8713 | green 712.30 (take); purple 566.77 (entry); the 646.46 box is the current-price marker | take-8713, stop-out-and-announce-8723 |
| 5772 | 8719 | green 1.9930 (the plan's single take); purple 1.5190; red 0.9980 | split-take-8792 |
| 5773 | 8720 | purple 0.20220 (entry); green 0.27730 (take); red 0.12699 (stop) | bulk-exit-8734 |
| 5775 | 8722 | purple 0.17370 (entry); green 0.22490 (take); red 0.12234 (stop) | bulk-exit-8734 |
| 5776 | 8723 | green 663.90 (take); purple 511.40 (entry); red 354.77 (stop); the 567.07 box is the current-price marker | stop-out-and-announce-8723 |
| 5785 | 8732 | purple 0.14889; green 0.20980; red 0.07888; the 0.19654 box is the current-price marker | reactivation-8732 |
| 5793 | 8742 | blue 84,090.0 and 71,560.0 (two zones); no green and no red line on the chart; the red 87,812.2 box is the current-price marker | announce-deferred-8742, entry-change-8768 |
| 5798 | 8749 | green 39.590 (the plan's single take); purple 32.730; red 25.620 | split-take-8757 |
| 5799 | 8750 | green 0.5054 (the plan's single take); purple 0.4112; red 0.3120 | split-take-8756 |
| 5801 | 8752 | purple 0.05640 (entry = the current price, 0.05640 box); green 0.07780 and 0.06790 (two equal takes); red 0.03980 | cancel-fill-plan-8752 |
| 5802 | 8753 | green 0.21390 and 0.19780 (two takes); purple 0.16770 (entry); red 0.12040 (stop) | take-manual-8776 |
| 5803 | 8754 | purple 0.4510 (the pending after the change); green 0.5451; red 0.3517 | fill-manual-8755, split-take-8756 |
| 5804 | 8755 | purple 0.4510; the 0.4515 box is the current price — the manual activation price named in the text | fill-manual-8755 |
| 5805 | 8756 | green 0.5451 and 0.5151 (the two new takes); purple 0.4510; the 0.4733 box is the current-price marker | split-take-8756 |
| 5806 | 8757 | green 39.590 and 36.685 (the two new takes); purple 32.730; the 32.564 box is the current-price marker | split-take-8757 |
| 5814 | 8768 | blue 81,770.0 and 69,240.0 (the new zones); no green and no red line; the red 84,847.3 box is the current-price marker | entry-change-8768 |
| 5815 | 8769 | purple 106.80 (entry); red 72.80 (stop); no green line — take deferred | two-takes-8793, take-9255 |
| 5820 | 8774 | blue 2,385.00 and 1,771.00 (two zones) on the visible crop | entry-change-8774 |
| 5822 | 8776 | green 0.21390 and 0.19780; purple 0.16770; the 0.19304 box is the current-price marker | take-manual-8776 |
| 5823 | 8777 | green 0.4088 (the plan's single take); purple 0.2715; red 0.1387 | split-take-8791 |
| 5825 | 8779 | purple 950.80 (the deal's entry); red 715.10 (stop); blue 706.70 and 510.80 (two add zones); the 793.85 box is the current-price marker | add-8779 |
| 5830 | 8791 | green 0.4088 and 0.3455 (the two new takes); purple 0.2715; the 0.2924 box is the current-price marker | split-take-8791 |
| 5831 | 8792 | green 1.9930 and 1.7880 (the two new takes); purple 1.5190; the 1.6509 box is the current-price marker | split-take-8792 |
| 5832 | 8793 | green 140.30 and 121.49 (two takes); purple 106.80; the 105.18 box is the current-price marker | two-takes-8793 |
| 5836 | 8798 | purple 8.526 (the pending after the change); green 12.340; red 4.677; the 9.354 box is the current-price marker | fill-and-cancels-8803 |
| 5841 | 8804 | yellow 64,330.0 and 50,890.0 (two add zones); blue 81,770.0 and 69,240.0 (the btc_l_23 zones); no green and no red line; the red 67,398.1 box is the current-price marker | add-8804 |
| 5843 | 8808 | purple 26.420 (entry); green 21.170 and 16.611 (two takes); red 36.210 (stop); the 26.411 box is the current-price marker | announce-short-8808 |
| 5844 | 8809 | purple 1.3300 (entry); green 1.1210 and 0.9630 (two takes); red 1.7111 (stop); the 1.3294 box is the current-price marker | announce-short-8809 |
| 5845 | 8821 | purple 4,258.0 (entry); green 4,782.0 (take); red 3,752.0 (stop); the 4,260.5 box is the current-price marker | commodity-8821 |
| 5850 | 8833 | panel 1 (numeral 1): red 82,100.0; purple 68,450.0; green 55,100.0; current 68,435.2 — panel 2 (numeral 2): red 2,690.00; purple 2,045.00; green 1,410.00; current 2,045.06 — panel 3 (numeral 3): red 1.7455; purple 1.3486; green 0.9575; current 1.3467 | shorts-8833 |
| 5852 | 8835 | purple 588.0 (entry); green 457.0 (take); red 721.0 (stop); the 587.7 box is the current-price marker | short-8835 |
| 5854 | 8841 | green 386.70 (the plan's single take); purple 310.19 (entry); red 234.50 (stop); the 329.28 box is the current-price marker | fill-take-8843 |
| 5856 | 8843 | green 386.70 (the take, reached); purple 310.19; the 365.38 box is the current-price marker — the announce chart's own scale | fill-take-8843 |
| 5877 | 8865 | purple 1.329 (entry); green 1.522 (take); red 1.135 (stop) | duplicate-8865-8866 |
| 5881 | 8869 | green 1.573; purple 1.381; red 1.187; the 1.470 box is the current-price marker — ton_l_9's earlier change, superseded by 8880; no level is pinned from it | take-no-bu-8925 (superseded plan) |
| 5890 | 8880 | red 1.163 (the plan's stop after the last change); green 1.550; purple 1.357; the 1.422 box is the current-price marker | take-no-bu-8925 |
| 5905 | 8896 | purple 0.1116 (entry); green 0.1332 (take); red 0.0899 (stop) | duplicate-8896-8897 |
| 5918 | 8909 | purple 20.77 (entry); green 24.49 (take); red 16.99 (stop) | duplicate-8909-8910 |
| 5924 | 8915 | green 0.007848; purple 0.006809; the 0.007439 box is the current-price marker | take-8915, retraction-8920 |
| 5932 | 8925 | green 1.550 (take); purple 1.357; the 1.429 box is the current-price marker; no red line on the visible crop | take-no-bu-8925 |
| 5942 | 8936 | green 77,690.0 and 75,640.0; blue 69,240.0; yellow 64,330.0; the 75,629.9 box is the current-price marker | exit-8936 |
| 5951 | 8946 | purple 81.840 (entry); green 96.079 (take); red 67.649 (stop); the 89.253 box is the current-price marker | deferred-24h-8946 |
| 5986 | 8986 | red 0.3513 (the announce's stop, the stop reference); green 0.5525 (the plan's take); purple 0.4525 (entry); the 0.4549 box is the current-price marker | take-no-bu-8991 |
| 5991 | 8991 | green 0.5525 (take); purple 0.4525; the 0.4943 box is the current-price marker | take-no-bu-8991 |
| 6006 | 9008 | purple 0.0636 (entry); green 0.0748 (take); red 0.05227 (stop) | duplicate-9008-9009 |
| 6018 | 9027 | red 0.01899 (the announce's stop, the stop reference); green 0.03029 (the plan's take); purple 0.02469 (entry, at the current price: the 0.02469 box) | take-no-bu-9032 |
| 6020 | 9032 | green 0.03029 (take); purple 0.02469; the 0.02729 box is the current-price marker | take-no-bu-9032 |
| 6022 | 9034 | green 4.329 (the plan's single take); purple 3.604 (entry); red 2.858 | stop-set-9066, take-9067 |
| 6035 | 9056 | green 6.08380 (the plan's single take); purple 5.79710 (entry); red 5.51060 (stop); the 6.09938 box is the current-price marker | late-report-9056 |
| 6037 | 9058 | green 1.289 (the plan's single take); purple 1.067 (entry); red 0.844; the 1.067 box is the current price at the announce | take-9068 |
| 6046 | 9068 | green 1.341 (the raised take); purple 1.067; the 1.246 box is the current-price marker | take-9068 |
| 6067 | 9090 | green 0.15090 and 0.14500 (two takes on the plan); purple 0.13307 (entry); the 0.13348 box is the current-price marker | stop-out-9090 |
| 6072 | 9095 | green 93.61 (take); purple 83.37 (entry); red 72.96 (the plan's stop, the stop reference); the 85.33 box is the current-price marker | fill-take-no-bu-9113 |
| 6088 | 9113 | green 93.61; purple 83.37; the 86.97 box is the current-price marker — the announce chart's own levels | fill-take-no-bu-9113 |
| 6133 | 9175 | green 12.340 and 10.360 (two takes); purple 8.526; red 4.677; the 11.748 box is the current-price marker | take-9175 |
| 6202 | 9255 | green 140.30 and 121.49; purple 106.80; the 121.21 box is the current-price marker | take-9255 |
| 6219 | 9274 | green 0.4088 and 0.3455 (both takes); purple 0.2715 (entry); red 0.1387 (the announce's stop); the 0.2747 box is the current-price marker | stop-out-9274 |
| 6220 | 9287 | purple 0.13540 (entry); green 0.17690 (take); red 0.09370 (stop); the 0.13385 box is the current-price marker | risk-9287 |

## Cases left with explicit uncertainty

Readings the source does not settle, carried as `uncertainty` entries:

- `announce-short-8808` — `entry_kind_not_stated`: The text says only «Хэдж-шорт»; the market kind rests on the purple entry sitting at the chart's current price (26.42 against the current-price marker). The owner confirms the reading at acceptance.
- `announce-short-8809` — `entry_kind_not_stated`: The text says only «Хэдж-шорт»; the market kind rests on the purple entry sitting at the chart's current price (1.33 against the current-price marker). The owner confirms the reading at acceptance.
- `stop-out-9274` — `reading_contested`: «вышла в ноль» is read as the BU stop firing (O15: the position is the subject). The same message says both previously set takes remain actual, which a closed position contradicts, and no stop-to-BU message for ada_l_18 exists in the export. The owner confirms the reading at acceptance.
- `shorts-8833` — `panel_mapping_unsettled` (UNC-7): The three panels are mapped to BTC, ETH and XRP by the handwritten numerals 1–3 (matching the text's list) and by the magnitude of each price scale; the chart itself names no symbol. The owner confirms the mapping at acceptance.
- `shorts-8833` — `entry_kind_not_stated`: The text says «Открыл» (opened) and each purple entry sits at its panel's current price (68,450 vs 68,435.2; 2,045.00 vs 2,045.06; 1.3486 vs 1.3467); the market kind rests on that, not on the standard «С текущих» wording.
- `short-8835` — `entry_kind_not_stated`: The text says «Открыл» (opened) and the purple entry sits at the chart's current price (588.0 vs 587.7); the market kind rests on that. The owner confirms the reading at acceptance.

Levels left `null` with the marker `level_unresolved_chart` — the cancelled pendings of the cancel-only cases (their price is irrelevant to a cancel):

`cancel-fill-plan-8752`, `cancel-8706`, `cancel-8716`, `cancel-8782`, `cancel-8786`, `cancel-8788`, `cancel-9200`, `fill-and-cancels-8803`

## Where the corpus departs from the task brief

- `take-no-bu-9032`: the brief grouped 9032 under «take 1/3»; the message says «закрыл половину», so the case pins 1/2.
- Ledger-state markers the brief does not list are derived from the contract's ledger rules and named in each case's notes: `ledger_no_open_position` on the first close of a deferred deal the channel never reported filled (8713, 8807, 8925, 9255, 9274, the three deferred deals of 9164, the 8936 exit, the 8920 replacement), `tag_of_closed_deal` on the 8936 results, `withdrawn` on every cancel that empties a deal's pendings, `no_stop_in_channel` + `broker_requires_stop` on 8742, 8768 and the 8804 add.
- `late-report-9056`: the brief lists only the take, but the message also reports the fill («Откупилось 4 мая»), so the case emits an `entry_filled` before it (FACT-3), as 8803, 8843 and 9113 do. Because that report teaches the ledger the fill before the take is emitted (LEDGER-2), both results record `open` and the take raises no `ledger_no_open_position`; the ledger's withdrawal of the pending at 9046 is kept in the notes.
- `take-9255` and `stop-out-9274` record `withdrawn`: both pendings were cancelled at 9001 (its trace lists `sol_l_24` and `ada_l_18`) before either close arrives, as `late-report-9056` did while its take was the only result.
- The bulk cases 8712, 9001 and 9046 are rule expectations; their notes carry a hand trace of what the ledger holds at that moment, marked informational.
- Corrected since the first proposal: `fill-take-8843` and `fill-take-no-bu-9113` pinned their levels from the chart of another message (photo 5855, the HYPE announce 8842; photo 6173, the chart of 9217). The announces' own charts — 5854 (8841) and 6072 (9095) — agree with each message's own chart, so both `chart_doubt` entries are withdrawn, zec_l_11's levels are 310.19 / 386.70 / 234.50, and the stop reference of 9113 is resolved at 72.96. `take-no-bu-8925`'s stop reference comes from the last change before it (8880, photo 5890), not from the superseded 8869 (photo 5881).
