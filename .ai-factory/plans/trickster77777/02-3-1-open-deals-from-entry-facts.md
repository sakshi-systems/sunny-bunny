# Plan: 3.1 — Open deals from entry facts

## Context
This task adds the first fact, result and engine types. `DealEngine.step` turns `entry`, `market entry` and `deferred entry` facts under unseen tags into open deals and broker-shaped results.

The governing spec is task spec `.ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md`. Its "Shared pins" bind all Phase 3 tasks, and its rules come from `docs/workloads/telegram-signals.md` § "Interpreted facts", § "Deal meaning" and § "Result contract". The change only adds code; the one existing file it touches is the re-export list in `domain/channel/__init__.py`.

Assumptions taken from the task spec:
- **Entry shares:** entry levels always get `Fraction(1, n)` on base `size`. The rule "a stated share stays as stated" applies to take levels only.
- **Breakeven stop:** a `breakeven` stop gets no timeframe.
- **Unhandled cases:** any action class, reference kind or level role not handled here raises `NotImplementedError`. This includes an entry under a tag the ledger already holds, which tasks 3.5 and 3.6 handle.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_entries.py`)
- Logging: none
- Docs: no

## Tasks

### Result types (`domain/signals`)

- [ ] **Closed values and result dataclasses**
  Files: `src/analyst/domain/signals/__init__.py`, `src/analyst/domain/signals/results.py`

  Create the new `signals` package. It imports only the standard library and nothing from `analyst.domain.channel`, because that would close an import cycle.

  In `results.py`, add `Literal` aliases that copy the closed sets of § "Result contract" (Closed values / Marks) word for word:
  - `ActionClass` — `"market entry"`, `"deferred entry"`, `"entry"`, `"pending change"`, `"pending cancel"`, `"add-on"`, `"stop set"`, `"stop move to breakeven"`, `"breakeven suppression"`, `"stop-out"`, `"partial take"`, `"take-level change"`, `"final exit"`, `"bulk exit"`.
  - `LevelRole` — `"entry"`, `"take"`, `"exit"`, `"cancelled entry"`, `"placed entry"`, `"cancelled take"`.
  - `StopKind` — `"triggered"`, `"breakeven"`, `"none"`.
  - `ShareBase` — `"size"`, `"position"`, `"remainder"`, `"divided take"`.
  - `ExecutionKind` — `"market"`, `"limit"`, `"not stated"`.
  - `ReasonCategory` — `"voice message"`, `"commentary"`, `"companion label"`, `"hedging remark"`, `"outside the vocabulary"`, `"edit"`, `"delete"`, `"unresolved deal"`.
  - `UncertaintyElement` — `"deal"`, `"action class"`, `"levels"`, `"execution kind"`, `"stop"`, `"size"`.
  - `Direction` — `"long"`, `"short"`.

  Add these as `@dataclass(frozen=True, slots=True)` classes:
  - `Level(role: LevelRole, price: Decimal | None, share: Fraction | None, share_base: ShareBase | None)`
  - `Stop(kind: StopKind, timeframe: str | None, level: Decimal | None)`
  - `Uncertainty(element: UncertaintyElement, reason: str)`
  - `Result(deal: str | None, deals: tuple[str, ...], action_class: ActionClass, source: str, message_id: int, time: datetime, levels: tuple[Level, ...], execution_kind: ExecutionKind | None, stop: Stop | None, size: Decimal | None, uncertainty: tuple[Uncertainty, ...], redundant_close: bool)`
  - `Outcome(kind: Literal["no signal", "not processed"], reason: ReasonCategory, source: str, message_id: int, time: datetime)`

  Give `Result` and `Outcome` a `__post_init__` that raises `ValueError` when `time` is naive. Copy the check from `MessageObservation.__post_init__` in `src/analyst/domain/channel/observations.py`. Neither class gets a wire-support field.

  `__init__.py` re-exports every public name in the `from .results import X as X` style of `domain/channel/__init__.py`.

### Facts, ledger and engine (`domain/channel`)

- [ ] **Fact and its references** (depends on Closed values and result dataclasses)
  Files: `src/analyst/domain/channel/facts.py`

  Add frozen, slotted dataclasses. They import `Level`, `Uncertainty`, `ActionClass`, `ExecutionKind`, `StopKind` and `Direction` from `analyst.domain.signals`.
  - `TagReference(tag: str, ticker: str, direction: Direction)`
  - `ReplyReference(message_id: int)`
  - `BulkReference(selector: Literal["named tickers", "tickers by exception", "all remaining pendings"], tickers: tuple[str, ...], direction: Direction | None)`
  - `FactStop(kind: StopKind, level: Decimal | None)`
  - `Fact(reference: TagReference | ReplyReference | BulkReference, action_class: ActionClass, source: str, message_id: int, time: datetime, levels: tuple[Level, ...], size: Decimal | None, execution_kind: ExecutionKind | None, stop: FactStop | None, timeframe: str | None, gaps: tuple[Uncertainty, ...])`

  `Fact.__post_init__` raises `ValueError` when `time` is naive, as in `observations.py`. The domain imports no `Observation`.

- [ ] **Deal and DealLedger** (depends on Fact and its references)
  Files: `src/analyst/domain/channel/deals.py`

  Add a mutable `@dataclass(slots=True)` `Deal`. Field order matters: every field without a default must come before the defaulted list fields, or the class raises `TypeError` when it is defined. The order is:
  1. `tag: str`
  2. `ticker: str`
  3. `direction: Direction`
  4. `timeframe: str | None`
  5. `state: Literal["open", "closed"]`
  6. `position: Decimal | None`
  7. `prior_unknown: bool`
  8. `stop: Stop | None`
  9. `pendings: list[Level] = field(default_factory=list)`
  10. `entries: list[Level] = field(default_factory=list)`
  11. `takes: list[Level] = field(default_factory=list)`

  Add `DealLedger`:
  - It holds a private `dict[str, Deal]` keyed by tag.
  - `get(tag: str) -> Deal | None` returns the deal for a tag, or `None`.
  - `open(...) -> Deal` is the opening transition. It takes the tag, ticker, direction, timeframe, position and stop, plus the pending, entry and take levels. It registers a deal with `state="open"` and `prior_unknown=False`, and returns it.

  The ledger owns this transition. Later tasks add close, cancel, take and breakeven transitions here, so keep `open` narrow.

- [ ] **DealEngine.step for entry facts** (depends on Deal and DealLedger)
  Files: `src/analyst/domain/channel/engine.py`

  `DealEngine()` takes no arguments and exposes `self.ledger = DealLedger()`.

  `step(facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]` (with `Sequence` from `collections.abc`) returns one entry per fact, in the order given, with no sorting.

  **Dispatch:**
  - A fact opens a deal when its reference is a `TagReference`, its `action_class` is `"entry"`, `"market entry"` or `"deferred entry"`, and `ledger.get` does not find its tag.
  - Every other case raises `NotImplementedError`: any other action class, a `ReplyReference`, a `BulkReference`, or an entry under a tag the ledger already holds.

  **Opening** builds the result as follows:
  - **Level roles:** if any level in `fact.levels` has a role other than `"entry"` or `"take"`, raise `NotImplementedError`. Such levels are never dropped silently.
  - **Size:** use `fact.size`, else `Decimal(1)` (O12, O18). The deal's `position` is that size.
  - **Entry levels:** these are the levels with role `"entry"`.
    - With n > 0 such levels, each becomes `replace(level, share=Fraction(1, n), share_base="size")`. A multi-level pending is carried whole (O25).
    - With n = 0, for example a market entry with no stated price, the result and the ledger hold no entry levels. Compute the share only when n > 0, so a valid fact never raises `ZeroDivisionError`.
  - **Take levels:** these are the levels with role `"take"`.
    - A take level with a stated share keeps it as stated.
    - Take levels without a share each get `Fraction(1, m)` on base `"position"`, where m is the number of take levels.
    - With no take levels («без тейка», O3) the result has none and `takes` stays empty.
  - **Level order:** entry levels first, then take levels.
  - **Execution kind:** `"limit"` for a `deferred entry` (O17); otherwise `fact.execution_kind`.
  - **Stop:**
    - If `fact.stop` is `None`, or states kind `"none"`, the stop is `Stop("none", None, None)`. The engine adds an uncertainty on `"stop"` saying the channel gave no stop (O19, O26).
    - A `triggered` stop becomes `Stop("triggered", fact.timeframe, fact.stop.level)`. If `fact.timeframe` is `None`, the engine adds an uncertainty on `"stop"` saying no timeframe was announced. At opening no deal exists yet, so the spec's fallback to the deal's timeframe only matters for later tasks that set a stop on an existing deal.
    - A `breakeven` stop becomes `Stop("breakeven", None, fact.stop.level)` and keeps its stated level.
  - **Uncertainty** (O20): list `fact.gaps` first, then the engine's own. Keep one entry per element, with the first reason.
  - **Other result fields:** `deal` is the tag, `deals` is `()` and `redundant_close` is `False`. `source`, `message_id` and `time` are copied from the fact.

  **Then call `ledger.open`:**
  - A `deferred entry`'s entry levels go to `pendings`; the entry levels of a `market entry` or `entry` go to `entries`. Take levels go to `takes`. All stored levels are the result's levels, with their shares set.
  - The deal stores the result's stop and the fact's `timeframe`.
  - The engine learns no fills (O22).

  The engine only resolves the reference, dispatches and builds the result; registering the deal stays in the ledger.

- [ ] **Re-export channel names** (depends on DealEngine.step for entry facts)
  Files: `src/analyst/domain/channel/__init__.py`

  Add `X as X` re-exports for `Deal` and `DealLedger` (from `.deals`), `DealEngine` (from `.engine`) and `BulkReference`, `Fact`, `FactStop`, `ReplyReference` and `TagReference` (from `.facts`). Keep the existing `.observations` re-exports.

  Order the import lines the way Ruff's `I` rule sorts them: `.deals`, `.engine`, `.facts`, `.observations`, with names sorted within each module. Run `uv run ruff check .` to confirm.

### Tests

- [ ] **Entry tests** (depends on Re-export channel names)
  Files: `tests/test_deal_engine_entries.py`

  The tests must pass strict pyright.
  - Build each `Fact` by hand with a small typed helper. Use an aware `datetime`, `Decimal("…")`, and `Fraction` from ints or text, never from floats.
  - Run each fact through `DealEngine().step(...)`, and narrow the entry to `Result` with `isinstance`.
  - Each test cites the `### O…` heading of the owner answers that it pins, by name, in a docstring or comment.

  The cases:
  1. **Size** (O12, O18): a stated 3 СП gives `Decimal("3")`. A fact with no size gives `Decimal(1)`; use a `market entry` with no entry level, which also covers the n = 0 path.
  2. **Entry split** (O18): two and three entry levels give shares `1/2` and `1/3` on base `size`, and `sum(shares) == 1` exactly.
  3. **Default take shares** (O13 and § "Deal meaning", Takes): one take level with no share gives `1` on base `position`; two give `1/2` each.
  4. **Execution kind** (O17): a `deferred entry` gives `"limit"`; a `market entry` and an `entry` keep the fact's kind.
  5. **Source fields:** the result's `source`, `message_id` and `time` equal the fact's.
  6. **No stop** (O19, O26): a stop-less entry gives `result.stop == Stop("none", None, None)` and exactly one uncertainty on `"stop"`. A fact stop with kind `"none"` gives the same.
  7. **Triggered stop without timeframe:** gives an uncertainty on `"stop"`.
  8. **Uncertainty listing** (O20):
     - a fact gap on `"execution kind"` plus the engine's stop uncertainty gives both, each listed once, with the fact's gap first;
     - a fact gap on `"stop"` plus the engine's missing-stop uncertainty gives one `"stop"` entry that carries the fact's reason.
  9. **Short deal:** the ledger keeps the `short` direction.
  10. **«без тейка»** (O3): an entry with no take levels yields none, and the deal's `takes` is empty.
  11. **Ledger after a `deferred entry`** (O22): `ledger.get(tag)` holds the tag, ticker, direction and `timeframe`, the shared `pendings`, an empty `entries`, and the `position`.
  12. **Exact prices:** a level priced `Decimal("706.70")` equals `Decimal("706.7")`.

  Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. All three must pass.