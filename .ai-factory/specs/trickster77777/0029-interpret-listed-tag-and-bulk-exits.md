# Interpret listed-tag and bulk exits

## Now

*Interpret final exits* has landed ([0028](0028-interpret-final-exits.md)) on top of [0021](0021-interpret-deferred-entries.md) and [0022](0022-interpret-market-entries-and-hedge-shorts.md) (listed tags, **Shared pins**) and [0024](0024-interpret-pending-cancels.md) (the bulk reference). `rows/exits.py` holds the exits of one deal. The wordings that close several deals yield no fact. The engine's `bulk exit` takes a `BulkReference`, rejects levels, and selects the open deals of the direction the fact states.

[Exits](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows, [Bulk selectors](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning what the engine selects, and [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) the bulk reference and the side the message names.

## After

**Rows.** `rows/exits.py` gains action rows with no size and no stop.

- «Вот эти ⟨N⟩ позы закрыл около ноля и в микро-убыток в случае с ⟨TICKER⟩» (reference `"listed tags"`) builds one `final exit` per listed tag, with one exit level of no price and share 1 on base `position`, and execution kind `market`; its ⟨N⟩ and ⟨TICKER⟩ state nothing.
- «Закрыл все эти оставшиеся лонги в общий убыток» and «Закрыл эти лонги» (reference `"listed tags"`) build one `final exit` per listed tag, with one exit level of no price and share 1 on base `remainder`, and execution kind `not stated` with a gap on `execution kind` (`EXECUTION_KIND_NOT_STATED`).
- «Закрыл все оставшиеся лонги, КРОМЕ:» (reference `"bulk"`) builds `bulk exit` on `BulkReference(selector="tickers by exception", tickers, direction="long")` with no levels and execution kind `not stated` with the gap. The tickers are those that follow the wording, separated by commas and «и», in uppercase and in the order written; the row's pattern takes them as part of its match.
- «из последних лонгов оставил только ⟨TICKER⟩» (reference `"bulk"`) builds the same with the one ticker.

**Tests.** `tests/test_profile_exits.py`, each citing the ruling it pins. The cases:

- 8870 yields three `final exit` facts in the order of its listed tags, `zro_l_2`, `super_l_7` and `theta_l_4`, of kind `market`, and 9164 one `final exit` per listed tag of share 1 on `remainder`;
- 9277 yields one `bulk exit` with the selector `tickers by exception`, direction `long` and the tickers `BTC`, `ETH`, `BNB`, `XMR`, `SOL`, `ADA`, `TRX` and `AVAX` in that order, asserted by hand, and 9025 the same with the ticker `ICP`;
- a hand-built «Закрыл все оставшиеся лонги, КРОМЕ: btc и eth» reads the tickers `BTC` and `ETH`.

`tests/profile_expectations.py` gains the literal of the row «Закрыл эти лонги», and `tests/test_profile_cited.py` checks it at the export messages the table cites.

**Rulings.**

- `### O7 — Bulk exits`
- `### O16 — redundant closes (2026-11-30, point 4)`
- `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A bulk result names no deal, so the selector, the tickers and the direction are what the test asserts for the fact.
- The engine compares the excepted tickers with its deals' tickers by spelling, so a ticker kept in the message's case selects no deal.
- The side of a bulk selector is the one the message names, «лонгов» for `long`; a direction left `None` selects both sides.
- A listed-tags row yields a fact per tag, and a tag read from the message's tail clause yields a close for a deal the message does not name.
- The tickers the exception row takes are part of its match, and left outside it they are words no row accounts for.
