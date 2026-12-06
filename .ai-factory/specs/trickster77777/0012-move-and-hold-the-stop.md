# Move and hold the stop

## Now

*Resolve takes and take levels* has landed ([0011](0011-resolve-takes-and-take-levels.md)) on top of the entry and pending tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `step` handles `market entry`, `deferred entry`, `entry`, `pending change`, `pending cancel`, `partial take` and `take-level change`. A `Deal` holds `stop` (`Stop | None`), `timeframe` and `first_take_made`; the stop of an opening or changing fact is stored as the stop resolution of the shared pins gives it. `stop set`, `stop move to breakeven` and `breakeven suppression` facts raise `NotImplementedError`.

[Stops](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states the stop kinds and the automatic move; the result's shape is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

## After

**Deal.** A `Deal` gains `breakeven_suppressed` (`bool`, starting false).

**Stop set.** `step` handles `stop set` on a tag reference. The ledger's `stop` becomes the fact's stop resolved by the stop resolution of the shared pins, and the result carries that stop, with no levels, no execution kind and no size. A `breakeven` stop keeps the explicit level the fact states. The engine invents no stop and fills none from a setting (O19).

**Stop move to breakeven.** `step` handles `stop move to breakeven` on a tag reference. The deal makes the move to breakeven: its `stop` becomes `Stop(kind="breakeven")` with the level the fact states, or none, and the result carries that stop. The engine computes no average entry.

**Breakeven suppression.** `step` handles `breakeven suppression` on a tag reference. The deal's `breakeven_suppressed` becomes true. The result carries the stop the fact states, resolved by the shared pins, or none, and the ledger's `stop` becomes it when the fact states one. The take of the same message is made and the stop does not move (O3, O15).

**Automatic move.** At the end of each `step`, a deal whose `first_take_made` became true in that step, whose `breakeven_suppressed` is false and whose ledger `stop` has kind `triggered` makes the move to breakeven: its `stop` becomes `Stop(kind="breakeven")` with no level. The move yields no result: the broker does it, and the engine emits a stop move only for a `stop move to breakeven` fact (O15, O3). The mid-term label exempts no deal; the move follows the deal's stop and takes (O10).

**Stop kinds.** A `breakeven` stop is fixed at the entry or the average entry; a `triggered` stop acts when a candle closes on the deal's announced timeframe, and with no announced timeframe it is unresolved and marked uncertain (the **Stop resolution** of the shared pins; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Stops).

**Tests.** `tests/test_deal_engine_stops.py`, on hand-built facts, each citing the ruling it pins. The cases:

- the ledger stop after the first take, `breakeven` without suppression and `triggered` with a `breakeven suppression` fact in the same step, the take fact first;
- the automatic move yielding no result, so a step of one `partial take` fact returns one entry;
- a `breakeven` stop set with an explicit level keeps the level;
- a `triggered` stop set with no timeframe in the fact takes the deal's announced timeframe;
- a `triggered` stop set on a deal with no announced timeframe marks `stop`;
- a `stop move to breakeven` result and the ledger stop;
- a second take leaves the `breakeven` stop as it is;
- a deal whose ledger stop is `none` keeps it after its first take;
- a `breakeven suppression` fact stating a stop level, in the result and the ledger.

**Rulings.**

- `### O3 — БУ and negation scope`
- `### O10 — «среднесрочные лонги»`
- `### O15 — «вышла в ноль» (2026-11-30, point 2)`
- `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md). The team decisions are in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): Stops (the stop kinds) and Mid-term trades and БУ.

## Contact

- The take fact precedes the suppression fact within a message. A move applied while the take is processed has already fired when the suppression is read, so the move waits for the end of the step.
- The move reads the ledger stop. A deal with stop kind `none` has no stop to move, and giving it `breakeven` invents one (O19).
- A `breakeven` stop that a fact states with a level keeps the level; a result that rebuilds `breakeven` from the entry drops the price the channel stated.
- A `triggered` stop's timeframe is the announced timeframe stored at opening; a stop fact that restates the stop without a timeframe takes it from the ledger.
