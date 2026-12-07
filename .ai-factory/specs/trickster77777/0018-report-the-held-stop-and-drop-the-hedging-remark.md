# Report the held stop and drop the hedging remark

## Now

*Consume one take per take level* has landed ([0017](0017-consume-one-take-per-take-level.md)) on top of the entry, pending, take, stop and close tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `DealEngine._change` in `src/analyst/domain/channel/engine.py` builds a `pending change` result's `stop` from the fact alone: a fact that states no stop yields `None`, whatever the deal holds, and the ledger keeps its stop. `ReasonCategory` in `src/analyst/domain/signals/results.py` holds `"voice message"`, `"commentary"`, `"companion label"`, `"hedging remark"`, `"outside the vocabulary"`, `"edit"`, `"delete"` and `"unresolved deal"`.

[Changes and cancels](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states the stop a change reports, and [Marks](../../../docs/workloads/telegram-signals.md#result-contract) in Result contract states the outcomes without a signal, where a hedging remark has no category of its own. [The phase note](04-interpret-the-first-channels-text.md) names both changes as Phase 4's first engine task.

## After

**Held stop on a change.** A `pending change` result carries the stop the deal holds once the change is applied.

- A fact that states a stop replaces the held stop, and the result carries the stop the fact resolves.
- A fact that states none leaves the ledger as held, and the result carries the held stop.
- A held `Stop(kind="none")` is carried with an uncertainty on `stop`, "the channel gave no stop".
- A held `triggered` stop with no timeframe is carried with the uncertainty on `stop` that `_stop_out` raises for it.
- A deal created from a fact under an unseen tag holds no stop: the result's `stop` is `None` and carries no uncertainty on `stop`.

**Reason categories.** `ReasonCategory` holds `"voice message"`, `"commentary"`, `"companion label"`, `"outside the vocabulary"`, `"edit"`, `"delete"` and `"unresolved deal"`.

**Tests.** `tests/test_deal_engine_pendings.py`, on hand-built facts, each citing the ruling it pins. The cases:

- a stop-less change on a deal opened with a `triggered` stop and its timeframe reports that stop with its level and timeframe, and the ledger's stop and takes stay as the opening left them (the existing stop-less change test reads the held stop where it read `None`);
- a stop-less change on a deal opened with no stop reports kind `none` and an uncertainty on `stop`;
- a stop-less change under an unseen tag reports `None` and no uncertainty on `stop`;
- a stop-less change on a deal whose `triggered` stop has no timeframe carries the timeframe uncertainty;
- a change that states a stop reports it, and the ledger holds it.

**Rulings.**

- `### O5 — Hedge semantics`
- `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`
- `### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)`
- `### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The existing stop-less change test asserts `result.stop is None` for a deal that held a `triggered` stop; with the held stop reported that assertion fails until it reads the held stop.
- The uncertainty the engine derives for a held `none` and a stop gap the fact states are one element, and `_merge_uncertainty` lists it once with the fact's reason first.
- The docs list what a deal from before the export leaves unknown as the `levels` of a cancel or a change, the `size` taken from an unknown position, and the `stop` of a stop-out or an add-on; a change under an unseen tag adds no `stop` mark to that list.
- `ReasonCategory` types `Outcome.reason`, so a constructor that still names the removed literal fails the type check.
