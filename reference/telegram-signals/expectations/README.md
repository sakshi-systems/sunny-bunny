# Acceptance corpus — the first channel's pinned expectations

This folder pins a bounded, linked set of channel messages to the results the engine must produce for them, or to an explicit statement of what the source leaves unsettled. It is the reference input of roadmap Phase 1: the contract the expectations are derived from is [docs/workloads/telegram-signals-contract.md](../../../docs/workloads/telegram-signals-contract.md); the rulings are [owner-answers.md](../owner-answers.md); the export is [ChatExport_2026-11-02_sample/](../ChatExport_2026-11-02_sample/). `reference/` is test input and never an engine dependency.

| File | What it is |
|---|---|
| `schema.json` | JSON Schema (2020-12) of the corpus: the action classes, the marker, wire-note and divergence vocabularies, and the shape of a case and its expected results. |
| `cases.json` | The corpus: 100 cases covering 102 export messages, 162 expected results (3 more nested as a retraction's replacements); 95 cases read off the export and 5 pin what the export does not hold — four tombstones (the delete semantics) and one edit. |
| `README.md` | How to read a case, the hand-verified chart photos, which expected results are derived, the cases that pin the delete semantics, the cases left with explicit uncertainty, and how to validate. |

Every case carries `status: "accepted"`: the owner accepted the corpus on 2026-12-09 as proposed, without an individual check against a reference of his own — he has none — and asked that the acceptance mark which expected results are derived (N2; the `provenance` of every result, below). Until then every case carried `status: "proposed"`; the schema still offers `proposed` for a case that has not been accepted — as the ten cases added on 2026-12-10 do ([the closing pass](#readings-re-derived-on-2026-12-10-the-closing-pass-musa-14) and [the rulings update](#readings-re-derived-under-the-rulings-of-2026-12-10-o37o44-musa-15)). No case was corrected at acceptance: a reading is changed only if the owner corrects one later. Later the same day his answers to the seven readings of the engine's phase (O30–O36) re-derived nineteen cases; [the section of that name](#readings-re-derived-under-the-rulings-of-2026-12-09) lists what changed, case by case, and that he did not check those cases either. His answers to the closing card (O37–O44) re-derived twenty-two cases and added five more the same day; [that section](#readings-re-derived-under-the-rulings-of-2026-12-10-o37o44-musa-15) lists them, and he did not check those either.

## How to read a case

```
id            the case's name: <kind>-<message id>
message_ids   the export message ids, in the order the engine observes them; a synthetic observation — a tombstone or an edit — repeats its message id at the end
after         the case whose end state the engine starts from (only a case that feeds synthetic observations)
synthetic_observations
              observations the export does not hold, fed after `after`: a tombstone — kind "delete", the message id, the observed time in UTC — or an edit (O39) — kind "edit", the message id, the edit's observed time and the corrected text
deals         the channel tags the case is about
scenario      one line
expected      one record per result the engine must produce, in order
uncertainty   explicit entries where the source leaves something unsettled
chart_evidence the photos a person read for the case, with the lines read
rulings       the owner's rulings (O1–O44 and O46, O13a, PIN-n; O45 is unused) the expectation rests on
rules         the contract rules (FACT-n, LEDGER-n, …) it rests on
notes         the derivation, in prose
provenance    the case's own provenance, when it rests on something beyond its messages (the delete cases: derived from ruling:O29 and synthetic)
status        "accepted"
```

An expected result carries the fields of the contract's result record: `action`, `message_id`, `deal` (or `null` with a `scope` for a bulk rule), `side`, `symbol`, `quote`, `timeframe`, `size_sp`, `flags`, `commodity`, `take_deferred`, `levels` (role, price, share, origin, color, status), `representative_price`, `execution`, `share` (basis, of_original, of_free_remaining), `closes_deal`, `stop` (kind, basis, price, timeframe, origin), `support`, `wire_notes`, `markers`, `divergences`, `ledger_state`, `importance` (set on a record the engine logs as important — the warning log, RES-8), `notes`, and `provenance` — `read`, or `derived` with `derived_from` naming every source ([below](#which-expected-results-are-derived)). An `unborn_deal` record (NOSIG-8, O32) carries none of the position fields: no level, no share, no size, no stop — it names the tag, the message and the cause.

Conventions:

- Prices are numbers exactly as the chart's axis shows them (`0.006244`, `84,090` → `84090`); `null` means unresolved, never zero.
- Shares are decimal fractions rounded to six places (`0.666667` is 2/3); `of_free_remaining` is `null` when the ledger holds no position or no free volume.
- `representative_price` follows RES-3: the first active level ascending for a long, descending for a short; `null` for a market result with no resolved level.
- `support` is derived, not chosen: `entry_filled`, `stop_out` and `retraction` are `informational`; any other result is `unsupported` when it has a wire note and `supported` when it has none.
- `ledger_state` is the ledger's state of the deal the result acts on when it is emitted: `announced`, `open`, `withdrawn`, `closed`, or `unknown` for a bulk rule and for an unborn-deal record.
- `chart_evidence[].hand_verified` is `true` for every photo listed: a person read the colored lines off the photo (table below). No level in the corpus comes from OCR.
- `ledger_state` on a result is the ledger's state of the deal when the result is emitted, before the result's own effect — a close that ends a deal is emitted while the deal is `open` (or `announced`, `withdrawn`) and the ledger shows it `closed` from that result on.
- A synthetic tombstone's `observed_at` is the case's own time, in UTC, chosen where the ledger state of the subject is unambiguous; the case's `notes` give the export time of the subject and why the state holds.

## Validation

```sh
uv run pytest tests/test_expectations.py
```

The test validates `cases.json` against `schema.json` with the reference `jsonschema` validator, loads it through a Pydantic model of the same shape, and fails on an unknown message id (a synthetic tombstone's id included), an unknown photo id, an unknown action class, a rule or ruling the contract does not define, a marker or uncertainty kind the contract does not document, a result whose shape contradicts its action, an unborn-deal record without a cause marker or carrying signal fields, a `provenance` that breaks the read-or-derived rule or names a source outside the closed vocabulary or a rule or ruling the contract does not define, a repeated message id that is not a synthetic tombstone, a delete case that does not cite O29 and the contract's delete rule or whose results do not match what O29 closes and what it only logs, and an `after` that does not name an earlier case. It also pins the re-derivations of 2026-12-09: every record that names `ruling:O30`–`O36` belongs to one of the nineteen cases listed below, and each of those cases cites its ruling; and those of 2026-12-10: every record that names `ruling:O37`–`O44` belongs to one of the cases of that section, each take without a text price is a market close whose price a photo the case cites shows, the unborn-deal records are logged as important and nothing else is beside the warning log's own cases, an edit case withdraws its own message, and an edit without its corrected text or a tombstone with one is refused. `uv run pytest` runs it with the settings tests.

## Which expected results are derived

The owner accepted the corpus without checking it — «проверять не буду, эталона нет», I will not check it, there is no reference standard — and asked that the acceptance mark which expected results are derived. Every expected result therefore carries a `provenance`:

- `read` — every value of the result is stated in the message's own text or read off its hand-verified chart; `derived_from` is empty.
- `derived` — at least one value is not, and `derived_from` names every source, from a closed vocabulary the schema enumerates: `ruling:<id>`, an owner's ruling that converts the words or settles a reading the text leaves open (O2 «треть» → 1/3, O13a a split take's halves, O14 the accumulated position, O21 the subject rule; O30–O36 the readings settled on 2026-12-09 — a cancel without a price, the stop a take carries, the unborn-deal record, a bulk instruction's log); `rule:<id>`, a contract rule that computes or fixes a value (FACT-12 the chart's take-count default and equal splits, FACT-15 a БУ stop at the entry and the chart's red line as a candle-close stop, RES-3 the representative price among several levels, RES-4 the execution of a standard take, LEDGER-13 a close that proves a fill, LEDGER-12 a bulk resolution); `ledger_state`, the ledger's record of the deal built from earlier messages — its state (`withdrawn`, `closed`, `announced` on a close), the markers that record it (`ledger_no_open_position`, `ledger_redundant_close`, `withdrawn`, `tag_of_closed_deal`, `context_before_window`), the accumulated position and the share of free remaining, or the deal's own symbol, timeframe and size carried from its announce; `default`, a value the message does not state and a default fills (1 СП when no size is written; one take closing all, two half each); `contested_reading`, a result that rests on a reading the source does not settle; `bulk_trace`, the hand trace of a bulk instruction against the ledger; `synthetic`, an observation the export does not hold.

The record's marks about today's wire — `support` and `wire_notes`, which RES-7 derives from the result's other values — and the action class itself are not counted: they describe the wire, not a reading of the message.

Counts over the 165 expected results (162 and the 3 nested replacements): **10 `read`, 155 `derived`.** Every `read` result is a bare `commentary` record — a message with no tag, no deal and no instruction, where there is nothing to derive (8806 and 8941 name their deal since 2026-12-10 and are derived with it). Every signal record is derived, at the least because it carries the deal's symbol, timeframe and size from its announce, a defaulted share or size, or a ledger mark. Per `derived_from` kind, the number of results that name it:

| Kind | Results | What it is in this corpus |
|---|---|---|
| `rule:<id>` | 151 | 49 distinct rules; most often RES-5, the share of free remaining (48 results), LEDGER-12, bulk resolution (37), FACT-12, take shares and equal splits, and RES-4, execution (34 each), RES-11, size and position (32), FACT-15, БУ at the entry and candle-close stops, and FACT-7, manual close against stop-out. |
| `ruling:<id>` | 121 | 35 distinct rulings; most often O37, an unpriced take is a market close (18 results), O32, the unborn-deal record, and O16, redundant closes emitted and praise as commentary (14 each), O12, 1 СП by default, and O17, cancel + place, cancel-only and limit (11 each), O15, the stop's law (10), O18 and O3, no БУ after a take, and O44, the unborn-deal record logged as important (9 each), O19, O22 and O31, the stop a take or a stop-out carries (8 each), O7, bulk exits by latest state (7). |
| `ledger_state` | 109 | The deal's context from earlier messages, and every ledger marker and non-trivial state: the withdrawn deals of 9255 and 9274, the closed deals of 9171, the never-filled deferred deals, the positions of 8936, 9067 and 9077; the four delete closes (8704, and the three of 8833) and the withdrawn pending of 8700's tombstone, whose symbol, timeframe, size and state reach the tombstone through the ledger's record of the deal. No unborn-deal record names it: the ledger holds nothing under a tag never born. |
| `default` | 23 | The 1 СП default on 17 entry results (the announces, the re-activation of 8732 and the first posts of the duplicate pairs), and the chart's take-count default on 6 takes (8776, 8843, 9056, 9175, and the two thirds of dusk_l_7, 9050 and 9077) where the text gives no take count. |
| `contested_reading` | 7 | The six unsettled readings the acceptance card listed: `announce-short-8808`, `announce-short-8809`, `short-8835` and the three results of `shorts-8833` (`entry_kind_not_stated`, and `panel_mapping_unsettled` for 8833), and `stop-out-9274` (`reading_contested`). |
| `bulk_trace` | 5 | The rule expectations 8712, 9001 and 9046, and the two «Оставил только …» exits, `keep-only-8940` and `keep-only-9025`. |
| `synthetic` | 8 | The four delete cases' results — five closes, one withdrawal and one no-signal — and the edit case's two: the revision and the corrected close it carries. |

The whole corpus is the team's derivation from the owner's rulings and the contract's pinned rules. He accepted it as it stands, without a check against a reference of his own, because he has none; the markings above say, result by result, where each value comes from, so that a later correction can find the results it touches.

## Cases that pin the delete semantics (O29)

The export is a snapshot and holds no deletions, so no export message pins a tombstone. Four cases pin the ruled semantics (O29, O40, [LEDGER-14](../../../docs/workloads/telegram-signals-contract.md#3-the-temporal-ledger-rules-channel-independent), NOSIG-7) on export messages the corpus already covers, each feeding a synthetic tombstone after the end state of an existing case:

| Case | Starts after | Tombstone | Ledger state found | Expected |
|---|---|---|---|---|
| `delete-open-8704` | `announce-market-8704` | 8704, one hour after its post (2026-01-14 19:55:03 UTC) | `zen_l_1` open, 1 СП | one `exit` closing all that remains, at the tombstone's time: marker `source_message_deleted`, price unresolved, execution `unsettled`, `ledger_state` `open` at emission, the deal `closed` from the result on |
| `delete-no-open-8716` | `cancel-8716` | 8716, one hour after its post (2026-01-19 10:58:21 UTC) | `dusk_l_4` withdrawn — no pending, no position | one `message_deleted` no-signal naming the deal and its state; nothing closed, nothing restored |
| `delete-multi-8833` | `shorts-8833` | 8833, one hour after its post (2026-03-26 20:03:38 UTC) | `btc_s_6`, `eth_s_5`, `xrp_s_2` open (3, 3 and 1 СП) | three `exit` results, one per deal, each marked and each closing its own deal |
| `delete-pendings-8700` | `entry-change-8701` | 8700, one hour after the change 8701 (2026-01-08 08:04:23 UTC) | `1000pepe_l_25` announced — one pending re-placed at 0.005999, never filled, no position | one `entry_cancel` withdrawing the pending, carried at no price (O30), with the markers `withdrawn` and `source_message_deleted`; no `message_deleted` no-signal (O40) |

The subject of the no-open case was re-pinned on 2026-12-09 under O32. It was first 8706 after `cancel-8706`, where the cancel withdraws `wlfi_l_1`; under O32 that deal is no longer led at all — its announce lies before the export window, so the cancel is an action under a tag never born and leaves no deal in the ledger for a tombstone to name. The subject is now 8716 after its own cancel: the engine saw `dusk_l_4`'s announce (8711), the cancel withdraws it, and nothing under the tag follows in the export before 8732 re-activates it three days later — an unambiguous no-open state at the tombstone. (An earlier first choice, 8700 after `cancel-8706`, does not hold either: that cancel is `wlfi_l_1`'s, not 8700's `1000pepe_l_25`, whose pending is still live after `entry-change-8701`.) A deleted message whose deal holds only pendings was the point O29 left open; O40 (2026-12-10) closes it — «отложка, которая ещё не исполнилась - это блюпринт позиции»: the pending is the position's blueprint and is withdrawn with the message. `delete-pendings-8700` pins the withdrawal on the subject the first choice of the no-open case had pointed to: a tombstone over the announce 8700, one hour after 8701 re-placed its pending, while nothing under the tag fills or cancels it. The 8716 case is re-read under O40 and stands as it was: its deleted message is the cancel itself, which already withdrew the pending, so nothing is left to withdraw (NOSIG-7).

## The case that pins the edit semantics (O39)

The export holds no edit of an action message, so one edit is synthetic: `edit-take-8713` feeds, after the end state of `take-8713`, a revision of 8713 under its own id — «#xmr_l_2 - закрыл половину» for «закрыл 75% позы / Стоп в БУ» — observed one hour after the post (2026-01-19 10:54:18 UTC). The engine acts on the corrected text alone: the result is a `retraction` of the message's own id, logged as important, carrying the corrected close — a take of half at market, at the current price of the message's chart (O37) — in place of the first revision's results, which stand in the stream as emitted (RES-10). That the end state equals acting once on the corrected text is the team's reading of the mechanism, stated in the contract's OBS-2; the owner's words settle the corrected revision and the warning log (FACT-8, RES-1, RES-8, RES-10).

## Hand-verified chart photos

73 photos were read by hand. The price labels are the chart's own; "current-price marker" is the boxed label with a countdown that the trading terminal draws at the current price — it is not a level.

| Photo | Message | Lines read | Cases |
|---|---|---|---|
| 5759 | 8700 | purple 0.006244 (entry); green 0.008815 (take); red 0.003720 (stop); the red 0.006747 box is the current-price marker | announce-deferred-8700, entry-change-8701, delete-pendings-8700 |
| 5760 | 8701 | purple 0.005999 (new entry); green 0.008570; red 0.003475; the red 0.006415 box is the current-price marker | entry-change-8701, delete-pendings-8700 |
| 5761 | 8704 | purple 12.160 (entry); green 16.380 (take); red 7.930 (stop); the green 12.186 box is the current-price marker | announce-market-8704 |
| 5762 | 8705 | purple 84.40 (entry); green 117.30 (take); red 51.29 (stop) | bulk-exit-8734 |
| 5763 | 8707 | green 712.30 (the plan's single take); purple 566.77 (entry); red 419.45 (stop); the 627.47 box is the current-price marker | take-8713 |
| 5767 | 8713 | green 712.30 (take); purple 566.77 (entry); the 646.46 box is the current-price marker | take-8713, stop-out-and-announce-8723, edit-take-8713 |
| 5772 | 8719 | green 1.9930 (the plan's single take); purple 1.5190; red 0.9980 | split-take-8792 |
| 5773 | 8720 | purple 0.20220 (entry); green 0.27730 (take); red 0.12699 (stop) | bulk-exit-8734 |
| 5775 | 8722 | purple 0.17370 (entry); green 0.22490 (take); red 0.12234 (stop) | bulk-exit-8734 |
| 5776 | 8723 | green 663.90 (take); purple 511.40 (entry); red 354.77 (stop); the 567.07 box is the current-price marker | stop-out-and-announce-8723 |
| 5785 | 8732 | purple 0.14489; green 0.20980; red 0.07888; the 0.19654 box is the current-price marker | reactivation-8732 |
| 5793 | 8742 | blue 84,090.0 and 71,560.0 (two zones); no green and no red line on the chart; the red 87,812.2 box is the current-price marker | announce-deferred-8742, entry-change-8768 |
| 5797 | 8748 | green 0.02449 (the plan's single take); purple 0.01871 (entry); red 0.01299 (stop); the red 0.02052 box is the current-price marker | split-take-8763 |
| 5798 | 8749 | green 39.590 (the plan's single take); purple 32.730; red 25.620 | split-take-8757 |
| 5799 | 8750 | green 0.5054 (the plan's single take); purple 0.4112; red 0.3120 | fill-manual-8755, split-take-8756 |
| 5801 | 8752 | purple 0.05640 (entry = the current price, 0.05640 box); green 0.07280 and 0.06790 (two equal takes); red 0.03980 | cancel-fill-plan-8752 |
| 5802 | 8753 | green 0.21390 and 0.19780 (two takes); purple 0.16770 (entry); red 0.12040 (stop) | take-manual-8776 |
| 5803 | 8754 | purple 0.4510 (the pending after the change); green 0.5451; red 0.3517 | fill-manual-8755, split-take-8756 |
| 5804 | 8755 | purple 0.4510; the 0.4515 box is the current price — the manual activation price named in the text | fill-manual-8755 |
| 5805 | 8756 | green 0.5451 and 0.5151 (the two new takes); purple 0.4510; the 0.4733 box is the current-price marker | split-take-8756 |
| 5806 | 8757 | green 39.590 and 36.685 (the two new takes); purple 32.730; the 32.564 box is the current-price marker | split-take-8757 |
| 5811 | 8763 | green 0.02449 and 0.02287 (the two new takes); purple 0.01871; red 0.01299; the 0.02046 box is the current-price marker | split-take-8763 |
| 5814 | 8768 | blue 81,770.0 and 69,240.0 (the new zones); no green and no red line; the red 84,847.3 box is the current-price marker | entry-change-8768 |
| 5815 | 8769 | purple 106.80 (entry); red 72.80 (stop); no green line — take deferred | two-takes-8793, take-9255 |
| 5820 | 8774 | blue 2,385.00 and 1,771.00 (two zones) on the visible crop | entry-change-8774 |
| 5822 | 8776 | green 0.21390 and 0.19780; purple 0.16770; the 0.19304 box is the current-price marker | take-manual-8776 |
| 5823 | 8777 | green 0.4088 (the plan's single take); purple 0.2715; red 0.1387 | split-take-8791 |
| 5825 | 8779 | purple 950.80 (the deal's entry); red 715.10 (stop); blue 706.70 and 510.80 (two add zones); the 793.85 box is the current-price marker | add-8779 |
| 5830 | 8791 | green 0.4088 and 0.3455 (the two new takes); purple 0.2715; the 0.3019 box is the current-price marker | split-take-8791 |
| 5831 | 8792 | green 1.9930 and 1.7880 (the two new takes); purple 1.5190; the 1.6509 box is the current-price marker | split-take-8792 |
| 5832 | 8793 | green 140.30 and 121.49 (two takes); purple 106.80; the 105.18 box is the current-price marker | two-takes-8793 |
| 5833 | 8795 | orange S1, S2, S3 and S4 (support labels, no prices); cyan boxes 2,123.00 and 1,508.99; a rising channel; no purple and no red line; the 2,364.79 box is the current-price marker | announce-s-lines-8795 |
| 5836 | 8798 | purple 8.526 (the pending after the change); green 12.340; red 4.677; the 9.354 box is the current-price marker | fill-and-cancels-8803 |
| 5841 | 8804 | yellow 64,330.0 and 50,890.0 (two add zones); blue 81,770.0 and 69,240.0 (the btc_l_23 zones); no green and no red line; the red 67,398.1 box is the current-price marker | add-8804 |
| 5843 | 8808 | purple 26.420 (entry); green 21.170 and 16.611 (two takes); red 36.210 (stop); the 26.411 box is the current-price marker | announce-short-8808 |
| 5844 | 8809 | purple 1.3300 (entry); green 1.1210 and 0.9630 (two takes); red 1.7111 (stop); the 1.3294 box is the current-price marker | announce-short-8809 |
| 5845 | 8821 | purple 4,258.0 (entry); green 4,782.0 (take); red 3,752.0 (stop); the 4,260.5 box is the current-price marker | commodity-8821 |
| 5850 | 8833 | panel 1 (numeral 1): red 82,100.0; purple 68,450.0; green 55,100.0; current 68,435.2 — panel 2 (numeral 2): red 2,690.00; purple 2,045.00; green 1,410.00; current 2,045.06 — panel 3 (numeral 3): red 1.7455; purple 1.3466; green 0.9575; current 1.3467 | shorts-8833 |
| 5852 | 8835 | purple 588.0 (entry); green 457.0 (take); red 721.0 (stop); the 587.7 box is the current-price marker | short-8835 |
| 5854 | 8841 | green 386.70 (the plan's single take); purple 310.19 (entry); red 234.50 (stop); the 329.28 box is the current-price marker | fill-take-8843 |
| 5856 | 8843 | green 386.70 (the take, reached); purple 310.19; the 365.38 box is the current-price marker — the announce chart's own scale | fill-take-8843 |
| 5877 | 8865 | purple 1.329 (entry); green 1.522 (take); red 1.135 (stop) | duplicate-8865-8866 |
| 5881 | 8869 | green 1.573; purple 1.381; red 1.187; the 1.470 box is the current-price marker — ton_l_9's earlier change, superseded by 8880; no level is pinned from it | take-no-bu-8925 (superseded plan) |
| 5889 | 8879 | purple 0.0182 (entry); green 0.0235 (take); red 0.0130 (stop); the 0.0182 box is the current-price marker | take-8947, take-8951 |
| 5890 | 8880 | red 1.163 (the plan's stop after the last change); green 1.550; purple 1.357; the 1.422 box is the current-price marker | take-no-bu-8925 |
| 5905 | 8896 | purple 0.1116 (entry); green 0.1332 (take); red 0.0899 (stop) | duplicate-8896-8897 |
| 5918 | 8909 | purple 20.77 (entry); green 24.49 (take); red 16.99 (stop) | duplicate-8909-8910 |
| 5924 | 8915 | green 0.007848; purple 0.006809; the 0.007439 box is the current-price marker | take-8915, retraction-8920 (the price of its nested replacement take) |
| 5932 | 8925 | green 1.550 (take); purple 1.357; the 1.429 box is the current-price marker; no red line on the visible crop | take-no-bu-8925 |
| 5938 | 8931 | green 0.02455 (the raised take); purple 0.01824; the red 0.02174 box is the current-price marker | take-8947, take-8951 |
| 5942 | 8936 | green 77,690.0 and 75,640.0; blue 69,240.0; yellow 64,330.0; the 75,629.9 box is the current-price marker | exit-8936 |
| 5951 | 8946 | purple 81.840 (entry); green 96.079 (take); red 67.649 (stop); the 89.253 box is the current-price marker | deferred-24h-8946 |
| 5952 | 8947 | green 0.02455, 0.02345 and 0.02175; no purple and no red line; the 0.02335 box is the current-price marker | take-8947, take-8951 |
| 5956 | 8951 | green 0.02455, 0.02345 and 0.02175; purple 0.01824; the 0.02452 box is the current-price marker | take-8951 |
| 5986 | 8986 | red 0.3513 (the announce's stop, the stop reference); green 0.5525 (the plan's take); purple 0.4525 (entry); the 0.4549 box is the current-price marker | take-no-bu-8991 |
| 5991 | 8991 | green 0.5525 (take); purple 0.4525; the 0.4943 box is the current-price marker | take-no-bu-8991 |
| 6006 | 9008 | purple 0.06360 (entry); green 0.07480 (take); red 0.05227 (stop) | duplicate-9008-9009 |
| 6018 | 9027 | red 0.01899 (the announce's stop, the stop reference); green 0.03029 (the plan's take); purple 0.02469 (entry, at the current price: the 0.02469 box) | take-no-bu-9032 |
| 6020 | 9032 | green 0.03029 (take); purple 0.02469; the 0.02729 box is the current-price marker | take-no-bu-9032 |
| 6021 | 9033 | green 0.16378 (the plan's single take); purple 0.13070 (entry); red 0.09771 (stop); the 0.13091 box is the current-price marker | take-9050, take-9077, stop-out-9090 |
| 6022 | 9034 | green 4.329 (the plan's single take); purple 3.604 (entry); red 2.858 | stop-set-9066, take-9067 |
| 6035 | 9056 | green 6.08380 (the plan's single take); purple 5.79710 (entry); red 5.51060 (stop); the 6.09938 box is the current-price marker | late-report-9056 |
| 6037 | 9058 | green 1.289 (the plan's single take); purple 1.067 (entry); red 0.844; the 1.067 box is the current price at the announce | take-9068 |
| 6045 | 9067 | green 4.329 and 3.890 (the plan's take and the first take's line); purple 3.604 (entry); no red line on the visible crop; the 4.042 box is the current-price marker | take-9067 |
| 6046 | 9068 | green 1.341 (the raised take); purple 1.067; the 1.246 box is the current-price marker | take-9068 |
| 6054 | 9077 | green 0.16378 and 0.14500 (two takes on the plan by then); purple 0.13070 (entry); the 0.15086 box is the current-price marker | stop-out-9090, take-9077 |
| 6067 | 9090 | green 0.15090 and 0.14500 (two takes on the plan); purple 0.13070 (entry); the 0.13348 box is the current-price marker | stop-out-9090 |
| 6072 | 9095 | green 93.61 (take); purple 83.37 (entry); red 72.96 (the plan's stop, the stop reference); the 85.33 box is the current-price marker | fill-take-no-bu-9113 |
| 6088 | 9113 | green 93.61; purple 83.37; the 86.97 box is the current-price marker — the announce chart's own levels | fill-take-no-bu-9113 |
| 6133 | 9175 | green 12.340 and 10.360 (two takes); purple 8.526; red 4.677; the 11.748 box is the current-price marker | take-9175 |
| 6202 | 9255 | green 140.30 and 121.49; purple 106.80; the 121.21 box is the current-price marker | take-9255 |
| 6219 | 9274 | green 0.4088 and 0.3455 (both takes); purple 0.2715 (entry); red 0.1387 (the announce's stop); the 0.2747 box is the current-price marker | stop-out-9274 |
| 6220 | 9287 | purple 0.13540 (entry); green 0.17690 (take); red 0.09370 (stop); the 0.13585 box is the current-price marker | risk-9287 |

## Cases left with explicit uncertainty

Readings the source does not settle, carried as `uncertainty` entries. Each was accepted with the corpus on 2026-12-09 without an individual confirmation and is marked derived (`contested_reading`); it is corrected only if the owner corrects it later:

- `announce-short-8808` — `entry_kind_not_stated`: The text says only «Хэдж-шорт»; the market kind rests on the purple entry sitting at the chart's current price (26.42 against the current-price marker). Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `announce-short-8809` — `entry_kind_not_stated`: The text says only «Хэдж-шорт»; the market kind rests on the purple entry sitting at the chart's current price (1.33 against the current-price marker). Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `stop-out-9274` — `reading_contested`: «вышла в ноль» is read as the BU stop firing (O15: the position is the subject). The same message says both previously set takes remain actual, which a closed position contradicts, and no stop-to-BU message for ada_l_18 exists in the export. Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `shorts-8833` — `panel_mapping_unsettled` (UNC-7): The three panels are mapped to BTC, ETH and XRP by the handwritten numerals 1–3 (matching the text's list) and by the magnitude of each price scale; the chart itself names no symbol. Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `shorts-8833` — `entry_kind_not_stated`: The text says «Открыл» (opened) and each purple entry sits at its panel's current price (68,450 vs 68,435.2; 2,045.00 vs 2,045.06; 1.3466 vs 1.3467); the market kind rests on that, not on the standard «С текущих» wording. Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `short-8835` — `entry_kind_not_stated`: The text says «Открыл» (opened) and the purple entry sits at the chart's current price (588.0 vs 587.7); the market kind rests on that. Accepted with the corpus on 2026-12-09 without an individual confirmation; derived.
- `announce-s-lines-8795` — `level_unresolved_chart`: «Новая отложка, на 3 СП, пока без тейка» comes with a chart of another grammar — orange S1–S4 lines, a channel, boxed cyan levels, no purple line — and the entry is not guessed: the level stays `null` and the record is logged as important, the owner's «ворнингом такие случаи» (O43). Added on 2026-12-10; not put to the owner individually; derived — of a ruling, not of a contested reading.

Levels left `null` with the marker `level_unresolved_chart` — the cancelled pendings of the cancel-only cases (their price is irrelevant to a cancel — O30: a cancelled pending carries no price on a cancel result, whatever the ledger holds, a cancellation of a limit order has none; the marker stays on these accepted records as accepted, and the chart is never asked for a cancel's price):

`cancel-fill-plan-8752`, `cancel-8706` (an unborn-deal record since 2026-12-09, the marker carried from the fact), `cancel-8716`, `cancel-8782`, `cancel-8786`, `cancel-8788`, `cancel-9200`, `fill-and-cancels-8803`, and the cancel half of `fill-manual-8755` (its level named and not priced under O30, without the marker)

## Readings re-derived under the rulings of 2026-12-09

The owner's answers to the seven readings of the engine's phase (O30–O36, [owner-answers.md](../owner-answers.md)) settled where the engine departed from this corpus and where a contract sentence disagreed with it. The corpus was re-derived under them on 2026-12-09. The owner rules at the level of principle and does not check cases (N2): **he did not check any of the cases below**, and every changed record names its ruling in `provenance.derived_from` and is marked `derived`. Where the ruling left the team to derive the rule, the contract says so in its open points.

| Case | Ruling | What changed |
|---|---|---|
| `take-plan-stop-8702-8703` | O32 | Four position results (a take of 2/3 of a relative 1.0, a plan change, a БУ unresolved then fixed at 86230) became four `unborn_deal` records: `btc_l_22`'s announce lies before the export window, so no position is born and nothing is reconstructed. |
| `exit-remainder-8741` | O32 | The close of a relative 1/3 at the reference price ~87900$ became one `unborn_deal` record; the approximate reference price travels on it as the fact states it. |
| `cancel-8706` | O32 | The withdrawal of a relatively tracked pending became one `unborn_deal` record: a cancel of a pending the engine never saw cancels nothing. |
| `entry-change-8774` | O32 | The replacement of a relative position's pendings (3 СП over two zones) became one `unborn_deal` record. |
| `add-8779` | O32 | The add of 2 СП over two blue zones carrying the stop 715.10 and no candle-close note became one `unborn_deal` record. No corpus case now shows an add with a stop; RES-7's rule for one (O36) is pinned by a unit test. |
| `exit-8794` | O32 | The close of a relatively tracked position at 2375 became one `unborn_deal` record. |
| `add-8804` | O32 | Re-marked, not re-derived: the add extends `btc_l_23`, the born position, and is processed; its record carries `context_before_window` instead of `tag_of_closed_deal`, since its own tag `btc_l_22` was never born in the engine rather than born and closed. |
| `exit-8936` | O32 | Re-marked: the three results act on the position the add 8804 extended and carry `context_before_window` instead of `tag_of_closed_deal`. |
| `delete-no-open-8716` | O32 | Re-pinned on a new subject: `delete-no-open-8706` named a deal that is no longer led; the tombstone is now 8716's after `cancel-8716`, where `dusk_l_4` is withdrawn (see [above](#cases-that-pin-the-delete-semantics-o29)). |
| `fill-manual-8755` | O30 | The cancel half of the cancel-and-enter carried the ledger's price 0.451 and a representative price; a cancelled pending stands for no price on a cancel result, so the level is named and not priced. The cancel-only cases were already right and are unchanged. The replaced pendings of `entry-change-8701` and `entry-change-8768` keep the ledger's price — whether O30 extends to them is the contract's open point. |
| `take-manual-8776` | O31 | The take carried no stop; it now carries the stop in force at its instant — the announce's red 0.12040 — and not the БУ the same message sets, which lives on its `stop_set` result. |
| `take-9068` | O31 | The take and the plan change carried no stop; both now carry the announce's red 0.844; the БУ the message sets lives on its `stop_set` result. |
| `retraction-8920` | O31 | The replacement take carried no stop; it now carries the announce's red 0.005763 (8854), not the БУ the replacement sets. |
| `fill-take-no-bu-9113` | O31 | The take of a «Без БУ» message carried no stop while 8925, 8991, 9032 and 9255 carried theirs; it now carries the stop the «Без БУ» refers to, the announce's red 72.96. |
| `stop-out-9274` | O31 | The stop-out carried a БУ at the entry 0.2715, presumed from the broker's law; no stop-to-BU message exists and the message draws none, so it carries none. |
| `late-report-9056` | O31, O34 | The take carried neither stop nor timeframe marker; it now carries the 4H red 5.51060 the fill of the same message reported, and both results carry `timeframe_changed` — the message's chart is drawn on 4H against the announce's 24H. |
| `bulk-cancel-9001` | O33 | Unchanged, with its quote USDT: with concrete targets the instruction is processed into one result per deal the ledger holds; its note says what O33 settles. |
| `bulk-cancel-9046` | O33 | Unchanged, with its quote USDT; as 9001. |
| `bulk-exit-8712` | O33 | The scoped record keeps its quote USDT and is now logged as important (`importance: important`): after its exceptions the ledger holds none of the open longs the scope leaves, so no per-deal result is produced and the record is the log — the owner's «если не понятно - идёт в лог как важное». |

O35 and O36 changed no record: the corpus already carried `supported` on every `STOP_SET` after a first take, and no add with a stop remains in it after O32. The engine, the output adapter and the tests were realigned to the same rulings; `tests/test_corpus_cases.py` no longer declares a known difference for any of the seven readings.

## Readings re-derived under the rulings of 2026-12-10 (O37–O44, MUSA-15)

The owner's answers to the closing card ([O37–O44](../owner-answers.md)) overturned one rule of the corpus outright — an unpriced take is a market close, never a limit fill at the plan's level — and settled the rest. Twenty-two cases were re-derived or re-marked and five were added; the five carry `status: "proposed"`. **He did not check any of the cases below** (N2): every changed record names its ruling in `provenance.derived_from` and is marked `derived`, and where his words left the team to derive the rule, the contract says so — in its open points, or, for the readings the owner gate of 2026-12-10 left standing (O46, which changed no record here), in the rule itself, marked `derived` with `ruling:O46`.

| Case | Ruling | What changed |
|---|---|---|
| `take-8713` | O37 | The take of 75% was a limit fill at the plan's take 712.30; it is a market close at the current price the message's own chart shows — the 646.46 box of photo 5767. |
| `take-manual-8776` | O37, O38 | The record carried the cancelled plan level alone, with no price; it now carries the close's own level too — the current price 0.19304 of photo 5822 — and a representative price. The second take stands, as before. |
| `take-no-bu-8925`, `take-no-bu-8991`, `take-no-bu-9032` | O37 | Each take was a limit fill at the plan's take (1.550, 0.5525, 0.03029); each is a market close at the current-price marker of its photo (1.429, 0.4943, 0.02729). |
| `take-9067` | O37 | A limit fill at 4.329 became a market close at 4.042, the current-price marker of photo 6045 — new to the table above. |
| `take-9068` | O37 | A limit fill at 1.289 became a market close at 1.246 (photo 6046). |
| `fill-take-no-bu-9113` | O37 | The take was a limit fill at 93.61; it is a market close at 86.97 (photo 6088). |
| `take-9175` | O37 | «второй тейк» was a limit fill at 12.34; it is a market close at 11.748 (photo 6133) that takes all that remains. |
| `take-8915` | O37 | A limit fill at 0.007848 became a market close at 0.007439 (photo 5924). |
| `take-9255` | O37 | «первый тейк» was a limit fill at 121.49; it is a market close at 121.21 (photo 6202). |
| `late-report-9056` | O37 | The take was a limit fill at 6.08380; it is a market close at 6.09938 (photo 6035). |
| `fill-take-8843` | O37 | The take was a limit fill at 386.70; it is a market close at 365.38 (photo 5856). |
| `take-9077` | O37 | The take was a limit fill at 0.16378; it is a market close at 0.15086 (photo 6054). |
| `retraction-8920` | O37 | The nested replacement take was a limit fill at 0.007848; it is a market close at 0.007439, the current-price marker of the chart attached to 8915 (photo 5924). |
| `take-plan-stop-8702-8703`, `exit-remainder-8741`, `cancel-8706`, `entry-change-8774`, `add-8779`, `exit-8794` | O44 | Re-marked: each `unborn_deal` record — nine over the six cases — is now logged as important (`importance: important`): a deal that began outside the visible messages is «ворнинг и игнор». Nothing else on them changed. |
| `delete-no-open-8716` | O40 | Re-read, and it stands: the deleted message is the cancel itself, which already withdrew the pending, so no pending is left for the delete to withdraw and the `message_deleted` no-signal is right (NOSIG-7). The record names O40. |
| `delete-pendings-8700` (new) | O40 | A tombstone over the deferred announce 8700, one hour after 8701 re-placed its pending: the blueprint is withdrawn — one `entry_cancel` with `withdrawn` and `source_message_deleted`, the pending at no price (O30). See [the delete cases](#cases-that-pin-the-delete-semantics-o29). |
| `take-8947` (new) | O37, O38 | «Закрыл еще половину остатка по текущей цене»: a close by hand naming no take — half of the remainder, at market, at the current price 0.02335 (photo 5952); the plan's take 8931 raised stands and nothing of it is cancelled. That the hand close comes off the take's unfilled share is the engine's rule for any close smaller than a take's share (LEDGER-11) — the team's reading, not asked. |
| `take-8951` (new) | O37, O38 | «закрыл последний тейк прямо у цели»: the plan's last take, named and unpriced, is taken at market at 0.02452 (photo 5956) and closes the deal. Before O38 this message closed nothing and carried `candidates_not_picked` (acceptance defect 3). |
| `edit-take-8713` (new) | O39, O37 | A synthetic edit of 8713 to «закрыл половину»: the engine acts on the corrected text alone — a retraction of the message's own id, logged as important, carrying the corrected close. See [the edit case](#the-case-that-pins-the-edit-semantics-o39). |
| `announce-s-lines-8795` (new) | O43 | A deferred announce over a chart of another grammar: the entry is not guessed, it stays unresolved, and the record is a warning — logged as important. Acceptance defect 4 closes on that reading. |

O41 and O42 changed no record. No entry change of the export lacks its chart (O41: «поменял отложку» without the picture that shows the new level is a warning — pinned by a profile test), and no message of the export sets a ГП (O42: a fixed stop with a basis of its own, never a trigger stop and never resolved at the entry — pinned by profile and engine tests; the pinned post 9280 is the only place the channel states it). The take's green color is gone with its limit price: the current-price marker is not a level and carries none.

Every current-price marker the re-derived records cite was checked two ways: the photo was viewed at full size (the six new ones on 2026-12-10), and the composed run reproduces each record field for field, so the extractor's reading of the marker equals the hand-read value. The builders in `tests/corpus_facts.py` were realigned to the same prices.

Counts after the update: 100 cases, 102 messages, 162 expected results (165 with the nested replacements) — 10 `read`, 155 `derived`.

## Readings re-derived on 2026-12-10 (the closing pass, MUSA-14)

The team's closing pass settled points the phase reviews left, none of them the owner's to rule. Five cases were added and carry `status: "proposed"` — they have not been put to him — and these records were corrected; every level was read off the photo it cites, and five photos join the table above — 5763, 6021 and 6054 for the contexts, 5797 and 5811 for `split-take-8763`:

- `take-8713` — the stop was null from an incomplete hand-read; the record carries the red 419.45 the announce 8707's chart (photo 5763) draws (RES-6, O31).
- `split-take-8756` and `fill-manual-8755` — the context was built on the wrong announce (8748, a ROSE announce, over levels mixed from three charts). It is now the export's own messages for `jto_l_3`: the announce 8750 (photo 5799) and the change 8754 (photo 5803). The split take is the plan's take in force, 0.5451 — not the announce's 0.5054, which 8754 replaced (FACT-4, O13a).
- `stop-out-9090`, with the new `take-9050` and `take-9077` — the context announced `dusk_l_7` with two takes at a 9030 that is commentary in the export. The announce is 9033 (photo 6021), with ONE take, 0.16378; the channel closed a third at 9050 at the text's 0.145 and a third at 9077 at the plan's 0.16378 (photo 6054 shows both lines by then). The stop-out record's values did not change; its note does.
- `commentary-8941` and `commentary-8806` — the records name the deal of their tag line, `btc_l_22`, as the profile does; `commentary-8921` names `neo_l_3` from its prose («по #neo_l_3 сделка открыта» — a tag in prose is still a reference: NOSIG-1, O10). 8806 is therefore `derived`, no longer `read`.
- `split-take-8763` (new) — «#rose_l_8 - это разделил на 2 тейка» is a `split` (O13a), not an `equal` change; the shares coincide and no output differs but the kind. Its levels are read off the announce's chart, photo 5797 (8748), and the message's own, photo 5811; the case cites both since the MUSA-14 review (finding 2).
- `keep-only-8940` and `keep-only-9025` (new) — «Оставил только …» are bulk exits, not remarks (O7: «массовый выход - да, по последним состояниям»). 8940 is a scope of the shorts' side minus `btc_s_6` (`all_open_shorts`, a scope kind added to the contract's RES-12); within the ledger it holds no other open short, so the scoped record is the important log (O33). 9025's «последних» narrows the longs to positions the text does not name — the channel's own later messages show `btc_l_23` and `link_l_11` still open after it (9173, 9277) — so its scope is `unclear`: no target is resolved and it is logged as important. The setter's reading for the task resolves every other open long; that reading is recorded in the case's note for the review, and it is a one-line change if it is confirmed.
- `split-take-8791` (photo 5830) and `risk-9287` (photo 6220) — the current-price box reads 0.3019 and 0.13585, not 0.2924 and 0.13385.
- `plan_change` is pinned on every plan change the text kinds (`split`: 8756, 8757, 8763, 8791, 8792; `equal`: 8793 and 8752, whose «на равных 2 тейка» the builder had built as a `set`; `set`: 8936; `raise`: 9068) — the engine treated the kinds alike, so a wrong kind compared equal until now.

Counts after the pass: 95 cases, 99 messages, 157 expected results (159 with the nested replacements) — 10 `read`, 149 `derived`.

## Where the corpus departs from the task brief

- `take-no-bu-9032`: the brief grouped 9032 under «take 1/3»; the message says «закрыл половину», so the case pins 1/2.
- Ledger-state markers the brief does not list are derived from the contract's ledger rules and named in each case's notes: `ledger_no_open_position` on the first close of a deferred deal the channel never reported filled (8713, 8807, 8925, 9255, 9274, the three deferred deals of 9164, the 8936 exit, the 8920 replacement), `tag_of_closed_deal` on the 8936 results, `withdrawn` on every cancel that empties a deal's pendings, `no_stop_in_channel` + `broker_requires_stop` on 8742, 8768 and the 8804 add.
- `late-report-9056`: the brief lists only the take, but the message also reports the fill («Откупилось 4 мая»), so the case emits an `entry_filled` before it (FACT-3), as 8803, 8843 and 9113 do. Because that report teaches the ledger the fill before the take is emitted (LEDGER-2), both results record `open` and the take raises no `ledger_no_open_position`; the ledger's withdrawal of the pending at 9046 is kept in the notes.
- `take-9255` and `stop-out-9274` record `withdrawn`: both pendings were cancelled at 9001 (its trace lists `sol_l_24` and `ada_l_18`) before either close arrives, as `late-report-9056` did while its take was the only result.
- The bulk cases 8712, 9001 and 9046 are rule expectations; their notes carry a hand trace of what the ledger holds at that moment, marked informational.
- Corrected since the first proposal: `fill-take-8843` and `fill-take-no-bu-9113` pinned their levels from the chart of another message (photo 5855, the HYPE announce 8842; photo 6173, the chart of 9217). The announces' own charts — 5854 (8841) and 6072 (9095) — agree with each message's own chart, so both `chart_doubt` entries are withdrawn, zec_l_11's levels are 310.19 / 386.70 / 234.50, and the stop reference of 9113 is resolved at 72.96. `take-no-bu-8925`'s stop reference comes from the last change before it (8880, photo 5890), not from the superseded 8869 (photo 5881).
- `delete-no-open-8716`: the task brief first named 8700 after `cancel-8706` as the intended subject of the no-open delete case, then 8706 itself; neither holds — that cancel is `wlfi_l_1`'s, not 8700's `1000pepe_l_25`, whose pending is still live after `entry-change-8701`, and under O32 `wlfi_l_1` is a tag never born in the engine, which leaves no deal for a tombstone to name — so the case pins 8716 after its own cancel instead (see [above](#cases-that-pin-the-delete-semantics-o29)); under O40 the first choice's subject has its own case — `delete-pendings-8700`, the tombstone over 8700 after its change, where the pending is live. The delete close's `ledger_state` is `open` — the state at emission, as for every final close — where the brief's wording said `closed`: the ledger shows the deal closed from the result on, and a later close under the tag is `ledger_redundant_close`.

## Chart expectations read by the extractor (Phase 5, MUSA-7)

`charts.json` pins what the chart extractor — RapidOCR on CPU inside the service, no network, no system binary (N1) — must read off 38 photos of this export: 132 levels as `(panel, color, the label as drawn)`, each panel's current-price box, and nine charts that carry no level (the light theme, a phone locale, screenshots that are not the channel's charts) with the markers that say why. Every level was verified by viewing the photo at full size on 2026-12-09; where the hand-read table and the extractor disagreed, the digit string was zoomed ×8–×10 and read glyph by glyph, and the table above was corrected to what the chart shows.

The corrections, record by record — each digit was re-read at ×8–×10 zoom after acceptance and is corrected everywhere the record lives: the record in `cases.json`, its `chart_evidence` lines and notes, the builders in `tests/corpus_facts.py`, the engine tests that mirror them (`tests/test_deal_engine_entries.py`, `tests/test_deal_engine_position.py`, `tests/test_deal_engine_deletes.py`, `tests/test_output_json.py`) and the hand-read table above.

| Record | Was pinned | The chart shows | Where |
|---|---|---|---|
| `reactivation-8732` | entry purple 0.14889 (5785) | purple 0.14489 | record level and representative price, `chart_evidence` lines, builder |
| `cancel-fill-plan-8752` | second take green 0.0778 (5801) | green 0.07280 | record level, `chart_evidence` lines, builder, engine test |
| `shorts-8833` | panel 3 entry purple 1.3486 (5850) | purple 1.3466 | record level and representative price, `chart_evidence` lines, builders, delete test |
| `stop-out-9090` | БУ at the entry 0.13307 (6067) | the entry is 0.13070 | the record's stop, its note, `chart_evidence` lines, the `dusk_l_7` announce in the builders, engine test |
| `retraction-8920` | the announce 8854's red 0.005 (5867) | red 0.005763 | the O31 re-pin row above, the nested replacement record and its note, builders, engine tests |
| `duplicate-9008-9009` | 0.0636 / 0.0748 (6006) | 0.06360 / 0.07480 — the axis shows five decimals | the hand-read table only; the record's prices were never pinned to the text |

A sweep on 2026-12-09 compared every chart-origin price of the 90 cases — each expected record's levels and stops (a БУ stop read as the entry's purple), each `chart_evidence` line — with the extractor's reading of the 62 photos the corpus cites: after the corrections above, no record and no line disagrees with the chart. A price the corpus takes from a photo it does not cite (the builders' synthetic announces) is outside that sweep; `retraction-8920`'s 0.005 was one and is corrected.

`tests/test_chart_extractor.py` runs the real extractor on these photos and asserts the levels with exact `Decimal` equality; no pinned chart is marked doubtful, the axis-consistency check holds on every one of them. Per-photo timing on this machine (CPU, 38 photos, measured by that test on 2026-12-09): 0.40 s (photo 5820) to 1.51 s (photo 5850, three panels), median 0.70 s; the first read of a process adds the model load (about half a second); the 38 photos together take 27 s. The whole suite runs in about a minute and a half.

The acceptance harness (Phase 6, `tests/test_acceptance.py`) composes the pipeline as `analyst run` does and folds the whole export once against every case above. Its image-text provider is a replay — `tests/fixtures/ocr/export_readings.json.gz` holds the RapidOCR engine's reading of each of the export's 466 photos, recorded by `uv run python tests/record_ocr_readings.py` (about five and a half minutes on the CPU; rerun it when the photos or the OCR engine change) — so the chart extractor's segmentation, axis checks and line confirmation, the profile's arbitration, the engine and the output adapter run for real on every photo without the models' cost in the suite. The harness's `KNOWN` table names, per case and record, the fields on which the composed run departs from this corpus and why; nothing in `cases.json` was edited to match the engine.

What the extractor does with the chart, and what it refuses to do: label boxes are segmented by hue class (a red stop touching a blue zone stays two boxes); the two-line current-price box — price plus a countdown, `HH:MM:SS`, `MM:SS`, cut at the edge, or `3d 14h` — is never a level whatever its color (5844 and 6069 carry a red one beside a purple entry); a label displaced from its line by the terminal (5942's 75,640.0 under the current box) is confirmed against the line, not the label's row; a channel band under a label is not a line. A level is doubted — carried, never asserted — when its confidence is below 0.9, its text is not a price, or its price is not monotonic with its position between the neighbouring ticks (UNC-1, UNC-5).
