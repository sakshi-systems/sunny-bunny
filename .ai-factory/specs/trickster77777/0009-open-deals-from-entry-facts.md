# Open deals from entry facts

## Now

`src/analyst/domain/channel/` holds the observation types of the saved-export reader, re-exported from its `__init__.py` as `X as X`; `src/analyst/domain/__init__.py` is empty. No `domain/signals/` package, fact, result, outcome, deal ledger or engine exists. `tests/` holds `test_settings.py` and `test_saved_export_reader.py`. Pyright is strict over `src/analyst` and `tests`, ruff selects `E4 E7 E9 F I`, the Python is 3.12, and the runtime dependencies are `pydantic` and `pydantic-settings`.

[Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the fact, [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) the result with its closed values and marks, and [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) the behavior behind them. [The phase note](03-resolve-the-common-temporal-deal-engine.md) states the shape the phase needs.

## After

**Shared pins.** The specs of the Phase 3 tasks link here for what binds all of them.

- **Modules.** `src/analyst/domain/channel/facts.py` holds `Fact` and its three references; `deals.py` holds `Deal` and `DealLedger`; `engine.py` holds `DealEngine`. `src/analyst/domain/signals/__init__.py` and `results.py` hold `Level`, `Stop`, `Uncertainty`, `Result`, `Outcome` and the closed-value types. Each package's `__init__.py` re-exports its public names as `X as X`.
- **Imports.** `channel` imports `signals`, and `signals` imports nothing of `channel`. The domain imports the standard library only, and no `Observation`.
- **Dataclasses.** `Fact`, its references, `FactStop`, `Level`, `Stop`, `Uncertainty`, `Result` and `Outcome` are frozen and slotted; `Deal` is slotted and mutable. `Fact`, `Result` and `Outcome` carry `source`, `message_id` and an aware `time`, and a naive `time` raises `ValueError`, as `MessageObservation` does.
- **Closed values.** The closed sets of [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Closed values) are `Literal` types in `results.py`: `ActionClass`, `LevelRole`, `StopKind`, `ShareBase` and `ExecutionKind`. The reason categories of Marks (Outcomes without a signal) are `ReasonCategory`, the elements of Marks (Uncertainty) are `UncertaintyElement`, and `Direction` is `"long"` or `"short"`.
- **Numbers.** Prices, stop levels and sizes are `Decimal` built from the text a fact states; shares are `Fraction`. Values compare by number, so `Decimal("706.70") == Decimal("706.7")`.
- **Fact.** A fact states `reference`, `action_class`, `source`, `message_id`, `time`, `levels` (`Level` items), `size` (`Decimal | None`), `execution_kind` (`ExecutionKind | None`), `stop` (`FactStop | None`, kind and level), `timeframe` (`str | None`, the announced timeframe) and `gaps` (`Uncertainty` items). `reference` is a `TagReference` (tag, ticker and `Direction`), a `ReplyReference` (the replied message id) or a `BulkReference` (the selector kind, its tickers and its `Direction | None`); the selector kinds are named tickers, tickers by exception and all remaining pendings.
- **Result.** A result has `deal` (`str | None`), `deals` (tuple of tags), `action_class`, `source`, `message_id`, `time`, `levels`, `execution_kind` (`ExecutionKind | None`), `stop` (`Stop | None`, kind, timeframe and level), `size` (`Decimal | None`), `uncertainty` (`Uncertainty` items, each an element and a free-text reason) and `redundant_close` (`bool`). It has no wire-support field, because the output adapter marks the wire ([Contract readiness](../../../docs/workloads/telegram-signals.md#contract-readiness)). A single-deal result names its `deal` and leaves `deals` empty; a bulk result leaves `deal` `None` and lists its `deals`. A `Level` has `role`, `price` (`Decimal | None`), `share` (`Fraction | None`) and `share_base` (`ShareBase | None`).
- **Outcome.** An `Outcome` has `kind` (`"no signal"` or `"not processed"`), `reason` (a `ReasonCategory`), `source`, `message_id` and `time`. The engine yields it for the reason `unresolved deal`; the Phase 4 profile yields the others.
- **Engine step.** `DealEngine()` takes no arguments. `step(facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]` returns one entry per fact, in the order given, and does not sort. `DealEngine.ledger` is the `DealLedger`, and `DealLedger.get(tag)` returns the `Deal` of a tag or `None`.
- **Deal.** A `Deal` holds `tag`, `ticker`, `direction`, `timeframe` (`str | None`), `state` (`"open"` or `"closed"`), `position` (`Decimal | None`), `prior_unknown` (`bool`), `pendings`, `entries` and `takes` (lists of `Level`) and `stop` (`Stop | None`). Each later task names the fields it adds.
- **Transitions.** The deal, or the ledger, owns its transitions: close, cancel pendings, count a take and the move to breakeven. The engine resolves the reference, picks the transition and builds the result.
- **Resolution.** A tag reference resolves to the ledger's deal for the tag. A non-entry fact under a tag the ledger has not seen creates a deal from the fact with `prior_unknown` true, and the fact is carried as it states itself ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal). An entry-class fact under the tag of an open deal, and a fact under the tag of a closed deal, are read by *Close deals* and *Join a reused tag to its open deal*. Each task extends the step's dispatch with its own action classes; a class or a reference kind no task has yet handled raises `NotImplementedError`.
- **Uncertainty.** A result lists each element once and keeps the first reason: the fact's gaps come first, then the engine's own (O20).
- **Stop resolution.** A result's stop takes the fact's stop kind and level. A `triggered` stop takes the fact's `timeframe`, else the deal's `timeframe`; where neither exists the stop is marked uncertain.

**Opening.** An `entry`, `market entry` or `deferred entry` fact under an unseen tag opens a deal: the ledger registers its tag, ticker and direction, state `open`, the fact's `timeframe` and `prior_unknown` false.

- **Size.** The result's `size` is the fact's size, else `Decimal(1)`, one СП (O12, O18); the deal's `position` is that size.
- **Levels.** With n entry levels, each carries share `Fraction(1, n)` on base `size` (O18); a multi-level pending is carried whole (O25). Take levels that state no share each take an equal share of the position on base `position`, one level 1 and two levels 1/2 each; a stated share stays as stated. A fact with no take levels («без тейка», O3) yields none, and the deal's `takes` stay empty. The result lists entry levels first, then take levels.
- **Ledger.** `deferred entry` levels go to `pendings`, `market entry` and `entry` levels go to `entries`, and take levels go to `takes`. A pending is a blueprint and the engine learns no fills (O22; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Entries and pendings).
- **Execution kind.** A `deferred entry` result carries `limit` (O17); `market entry` and `entry` results carry the fact's execution kind.
- **Stop.** An entry fact with no stop yields `Stop(kind="none")` and an uncertainty on `stop`, so the engine invents no stop (O19, O26). A `triggered` stop with no timeframe, from the fact or the deal, carries an uncertainty on `stop`. The ledger stores the result's stop.
- **Gaps.** The profile states the gaps of a fact, such as an execution kind or an action class the message leaves open; the engine adds only the two it derives, the missing stop and the missing stop timeframe.

**Tests.** `tests/test_deal_engine_entries.py`, typed for strict pyright, on hand-built facts through `DealEngine.step`, each citing the ruling it pins. The cases:

- the size default of 1 СП against a stated 3 СП;
- the equal split of 2 and of 3 entry levels, whose shares sum to exactly 1;
- the default take shares for one level and for two levels;
- the execution kind of a `deferred entry`, a `market entry` and a plain `entry`;
- the result's `source`, `message_id` and `time` equal the fact's;
- a stop-less entry, giving kind `none` and an uncertainty on `stop`;
- a `triggered` stop with no timeframe;
- a fact gap on `execution kind` and an engine uncertainty on `stop`, each listed once, and a fact gap and an engine uncertainty on `stop` listed once with the fact's reason;
- a `short` deal;
- a deal announced «без тейка»;
- the ledger after a `deferred entry`: tag, ticker, direction, `timeframe`, `pendings` and `position`;
- a price written `706.70` equal to `706.7`.

**Rulings.**

- `### O3 — БУ and negation scope`
- `### O12 — «на всю малину» (2026-11-29, Q12)`
- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`
- `### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`
- `### O25 — a multi-zone pending and the wire's one price slot (2026-11-30, Q18)`
- `### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md). The team decisions are in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): Entries and pendings (the engine learns no fills), Tags with no open deal, and Stops (the stop kinds).

## Contact

- A `Decimal` or a `Fraction` built from a float carries the float's error and compares unequal to the number the message states; the text constructors are the form that keeps `1/3` and `706.70` exact.
- The equal split of the size is wrong in floats for 3 levels (`0.333…`); the shares sum to 1 only as `Fraction`.
- A stop uncertainty derived by the engine and a stop gap stated by the fact are one element; listing both doubles the mark and breaks the per-element rule.
- An entry's `Stop(kind="none")` is the engine's statement that the channel gave no stop; a missing stop left as `None` reads as a class that carries no stop.
- `signals` importing `channel` closes an import cycle, because `Fact` already imports `Level` and `Stop` from `signals`.
- A fact whose class or reference kind is not yet handled raises `NotImplementedError`, and a result for it is not invented in its place.
