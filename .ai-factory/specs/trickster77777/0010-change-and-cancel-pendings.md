# Change and cancel pendings

## Now

*Open deals from entry facts* has landed: `Fact`, `Result`, `Outcome`, `Deal`, `DealLedger` and `DealEngine` exist as its **Shared pins** state them ([0009](0009-open-deals-from-entry-facts.md)). `step` handles the action classes `market entry`, `deferred entry` and `entry`; a deal opened by a `deferred entry` holds its levels in `pendings`, and a `pending change` or `pending cancel` fact raises `NotImplementedError`.

[Changes and cancels](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states the behavior; the result's shape is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

## After

**Pending change.** `step` handles `pending change` on a tag reference as a cancel plus a placement as a limit order (O17).

- The result's levels are the cancelled levels, then the placed levels, then the fact's take levels. The cancelled levels are the deal's live `pendings`, each with role `cancelled entry` and its price from the ledger, in ledger order. The placed levels carry role `placed entry`, share `Fraction(1, n)` on base `size` for n placed levels (O18), and the fact's prices. Take levels follow the take rule of [0009](0009-open-deals-from-entry-facts.md) (Opening, Levels).
- The result's execution kind is `limit`. Its stop is the fact's stop resolved by the stop resolution of [0009](0009-open-deals-from-entry-facts.md) (Shared pins), and a fact with no stop leaves the result's stop `None`. Its size is the fact's size, else the deal's `position`; where the deal holds none, the result carries no size and an uncertainty on `size`.
- The change restates the deal's `pendings` as the placed levels. The ledger's `takes` and `stop` become the fact's only where the fact states them, and otherwise stay as the ledger holds them. The result shows only what the message says, so a fact that states no stop or takes yields a result without them. The deal's `position` is unchanged.
- A deal whose `prior_unknown` is true and whose `pendings` are empty has no price to cancel: the result lists one `cancelled entry` level with no price and an uncertainty on `levels` ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal).

**Pending cancel.** `step` handles `pending cancel` on a tag reference as a cancel only, with execution kind `limit` (O17). The levels the fact names, by price, are cancelled (O24); a fact that names none cancels all the deal's pendings (O22, O23). The result carries no levels, no stop and no size; a deal whose `prior_unknown` is true and whose `pendings` are empty has no pending to cancel, and the result marks `levels` ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal).

**Closing by cancel.** A deal that has `pendings` only, no `entries` step, and whose `pendings` are all cancelled holds no position, and the cancel closes the deal (O22). A deal with an `entries` step stays open when its `pendings` are cancelled.

**One result per deal.** A message that names several deals by tag arrives as one fact per deal, and `step` returns one result per fact (the shape of a message that cancels two deals).

**Tests.** `tests/test_deal_engine_pendings.py`, on hand-built facts, each citing the ruling it pins. The cases:

- a `pending change` after a `deferred entry` lists the original pendings as `cancelled entry` with their prices, then the placed levels with equal shares;
- a `pending change` replaces `pendings` in the ledger, and replaces `takes` and `stop` where the fact states them;
- a `pending change` that states no stop or takes leaves the ledger's `takes` and `stop` as they were;
- a `pending cancel` naming one of two prices, then a `pending change`, lists only the remaining price as cancelled;
- a `pending cancel` naming no level, then the deal's `state`, which is `"closed"` for a deal opened by a `deferred entry` and `"open"` for one that also holds a `market entry`;
- a `pending change` on a deal created from a non-entry fact lists one `cancelled entry` without a price and marks `levels`;
- a `pending cancel` on a deal created from a non-entry fact marks `levels`;
- two facts of one message for two deals give two results;
- a `pending change` whose fact states no size takes the deal's `position`.

**Rulings.**

- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`
- `### O23 — bulk pending cancels (2026-11-30, Q16)`
- `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A price names a pending by value, so `706.7` and `706.70` name the same pending.
- The cancelled levels come before the placed levels in the result; a result that lists them in the other order differs from the shape the case set records.
- The placement replaces the live pendings and does not append to them, so a second change would otherwise list the first change's cancelled levels again.
- A change restates the placement only. A fact that states no take levels or no stop leaves the ledger's `takes` and `stop`, and a change that wipes them hides the earlier values from a later take closed by hand and a later stop-out.
- A deal closed by cancel is closed for the later tasks that select open deals, so the cancel closes the deal itself.
