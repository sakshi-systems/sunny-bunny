# Close deals

## Now

*Move and hold the stop* has landed ([0012](0012-move-and-hold-the-stop.md)) on top of the entry, pending and take tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `step` handles `market entry`, `deferred entry`, `entry`, `pending change`, `pending cancel`, `partial take`, `take-level change`, `stop set`, `stop move to breakeven` and `breakeven suppression`. A `Deal` can be closed only by the cancel of all its pendings; the ledger stop is `breakeven` after the first take unless suppressed. `final exit` and `stop-out` facts raise `NotImplementedError`, and a fact under the tag of a closed deal is handled as under an open one.

[Exits](../../../docs/workloads/telegram-signals.md#deal-meaning) and Stops in Deal meaning state the closes; the `redundant close` mark is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks).

## After

**Open and closed.** A deal is open from its opening until the close transition closes it: a `final exit`, a `stop-out`, or the cancel of its pendings ([0010](0010-change-and-cancel-pendings.md), Closing by cancel). A closed deal holds no live `pendings`.

**Final exit.** `step` handles `final exit` on a tag reference. The result's levels are the fact's exit levels with role `exit`; each keeps its price, share and base as the fact states them, and the engine derives no remainder against the position. The result's execution kind is the fact's. The deal closes.

**Stop-out.** `step` handles `stop-out` on a tag reference. The class is the one the profile gave: «вышла» is the stop firing and «я вышел» is a close by hand (O21). The result's levels are the fact's exit levels as for a final exit. Its stop is the stop the ledger holds, `breakeven` after the first take unless suppressed and the `triggered` stop before it, whatever stop the fact states (O15); a deal created from a fact under an unseen tag, whose ledger holds no stop, yields `Stop(kind="none")` and an uncertainty on `stop`. The deal closes.

**Redundant close.** A `partial take`, a `final exit` or a `stop-out` fact under the tag of a deal the ledger saw close is emitted as its class states, with `redundant_close` true (O16), and the deal stays closed. The close is emitted and not dropped. A deal the engine did not see close, such as one created from a fact under an unseen tag, is not marked ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal).

**Tests.** `tests/test_deal_engine_exits.py`, on hand-built facts, each citing the ruling it pins. The cases:

- a `final exit` closes the deal and carries its exit level with the share and base the fact states, including base `remainder` on a deal with no earlier take and base `position`;
- a `stop-out` after a first take reports a `breakeven` stop, and before one reports the `triggered` stop with its timeframe and level;
- a `stop-out` whose fact states a stop of its own reports the ledger's stop;
- a `stop-out` on a deal created from a fact under an unseen tag reports kind `none` and marks `stop`;
- a `stop-out` after a `pending change` that stated no stop reports the stop the ledger held before the change;
- a second `final exit` on a closed deal is emitted with `redundant_close`, and the first is not;
- a `partial take` on a closed deal is emitted with `redundant_close`;
- a `final exit` under an unseen tag is emitted without `redundant_close`, and a second one under it is emitted with it;
- a closed deal holds no live pendings.

**Rulings.**

- `### O15 — «вышла в ноль» (2026-11-30, point 2)`
- `### O16 — redundant closes (2026-11-30, point 4)`
- `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The final-exit share base follows the wording of the message: a deal with no earlier take can still carry base `remainder`, and a result that derives the base from the ledger rewrites the case set's shape.
- The mark is set from the ledger's closed state, so a deal the ledger never held and a deal it held open both leave `redundant_close` false.
- A stop-out reports the ledger's stop: a stop read from the fact reports a stop the broker no longer holds after the automatic move.
- The later tasks select open deals by `state`, and a close that leaves a deal `"open"` leaves it selectable.
