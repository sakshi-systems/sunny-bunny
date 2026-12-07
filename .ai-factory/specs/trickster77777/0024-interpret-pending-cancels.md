# Interpret pending cancels

## Now

*Interpret add-ons and pending changes* has landed ([0023](0023-interpret-add-ons-and-pending-changes.md)) on top of [0022](0022-interpret-market-entries-and-hedge-shorts.md) (listed tags) and [0021](0021-interpret-deferred-entries.md) (**Shared pins**). `rows/pendings.py` holds the add-on and pending-change rows. No row builds `pending cancel`, and no row has reference `"bulk"`.

[Add-ons and pendings](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows; [Bulk selectors and Changes and cancels](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning state what the engine selects and cancels, and [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the bulk reference.

## After

**Rows.** `rows/pendings.py` gains:

- «снял отложку» and «снял эту отложку», action rows with reference `"tag"`, build `pending cancel`, execution kind `limit` and no levels;
- «А вот эти ⟨N⟩ лимитки снял:», an action row with reference `"listed tags"`, builds one such `pending cancel` per listed tag; the ⟨N⟩ slot states nothing, and the line of a tag that opens with its own wording, as «#link_l_11 - этот откупился» does, is a remark and yields no fact;
- «ВСЕ оставшиеся отложки пока что снял» and «Снял все оставшимся отложки», action rows with reference `"bulk"`, build `pending cancel`, execution kind `limit`, no levels, on the `BulkReference` with selector `all remaining pendings`, no tickers and direction `None`;
- «Кроме товарки», a qualifier row that gives the fact it reaches a gap on `deal` (`DEAL_NOT_NAMED`).

**Tests.** `tests/test_profile_pendings.py`, each citing the ruling it pins. The cases:

- 8716 and 8706 yield one `pending cancel` each, with kind `limit` and no levels;
- 8803 yields two `pending cancel` facts in the order of its listed tags, `zec_l_10` and `trx_l_9`, and none for `link_l_11`;
- 9001 yields one bulk `pending cancel` with the selector, no tickers, direction `None` and the gap on `deal`, asserted by hand, and 9046 the same without the gap.

**Rulings.**

- `### O7 — Bulk exits`
- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`
- `### O23 — bulk pending cancels (2026-11-30, Q16)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A cancel under a bulk reference names no deal in the engine's result; the deals it acts on are the engine's reckoning, so the selector, the tickers and the direction of the fact are what the test asserts.
- A text-only deferred entry leaves a deal with no pending, so a cancel of it closes nothing in a text-only run.
- The qualifier «Кроме товарки» names no deal tag and no ticker; reading it as a ticker exception turns an all-pendings cancel into one by exception.
- The line of «#link_l_11 - этот откупился» opens with a tag and states no action; a fact for it cancels a deal the message does not name.
