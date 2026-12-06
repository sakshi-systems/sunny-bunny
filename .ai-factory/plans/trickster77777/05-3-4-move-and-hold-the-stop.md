# Plan: 3.4 — Move and hold the stop

## Context
This task extends `DealEngine.step` to handle `stop set`, `stop move to breakeven` and `breakeven suppression` on a tag reference. It also adds the automatic move: at the end of a step, a deal whose first take was made in that step has its `triggered` stop moved to breakeven, unless a fact suppressed the move. The move yields no result.

Sources:
- The spec `.ai-factory/specs/trickster77777/0012-move-and-hold-the-stop.md`.
- The **Shared pins** in `0009-open-deals-from-entry-facts.md`, mainly **Stop resolution** and **Transitions**. Under **Transitions**, the deal owns its transitions, including the move to breakeven. The engine resolves the reference, picks the transition and builds the result.
- Deal meaning (Stops; Mid-term trades and БУ) and Result contract in `docs/workloads/telegram-signals.md`.
- Rulings O3, O10, O15 and O19 in `reference/telegram-signals/owner-answers.md`.

Assumptions, for points the spec does not settle:
- **Level roles.** A fact of any of the three stop classes carries no levels. Any level raises `NotImplementedError`, as the existing handlers do for roles they do not accept. All three stop results carry:
  - `levels=()`, `execution_kind=None`, `size=None`;
  - `redundant_close=False`.
- **Stop set with no stop.** If a `stop set` fact has `stop=None` or kind `none`, the existing `_resolve_stop` applies:
  - The result and the ledger get `Stop("none", None, None)`.
  - The result carries the `stop` uncertainty "the channel gave no stop".
  - No stop is invented and none is filled from a setting (O19).
- **Timeframe.** A `triggered` stop on any of the three classes resolves with `fact.timeframe or deal.timeframe`, as `_change` already does. If both are `None`, `_resolve_stop` adds the `stop` uncertainty.
- **Stop move to breakeven.** The level is `fact.stop.level` when `fact.stop` is not `None`, and `None` otherwise. The fact's own stop kind is ignored, because the class itself means breakeven. No uncertainty is added and no average entry is computed.
- **Unseen tag.** A stop-class fact on a tag the ledger has not seen creates the deal with `DealLedger.create_unknown`, as the pending and take classes do.
  - The new deal starts with ledger `stop` `None`. A first take on it moves nothing until some fact sets a stop.
  - Once a stop is set, the general rule applies. For example, a `stop set` with a `triggered` stop on an unseen tag, followed by a first `partial take` in a later step, does make the automatic move.
- **Closed deal.** A stop-class fact acts on the ledger's deal for its tag whatever the deal's `state`. `redundant close` belongs to 3.5.
- **Other references.** A reference that is not a `TagReference` still raises `NotImplementedError`; 3.7 owns those.
- **Detecting "first take made in this step".**
  - Before processing the facts, `step` records the tags whose deal already has `first_take_made` true.
  - After the facts, a deal not in that set whose `first_take_made` is now true has had its first take in this step. This also covers deals created during the step.
  - A second take in a later step never fires the move again.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_stops.py`)
- Logging: minimal
- Docs: no

## Tasks

### Ledger

- [ ] **Give the deal its stop transitions**
  Files: `src/analyst/domain/channel/deals.py`
  The **Transitions** pin requires these. Each method gets a one-line docstring in the style of `make_take`, `restate` and `close_if_spent`, and the engine never assigns these fields itself.
  - Add `breakeven_suppressed: bool = False` to the slotted mutable `Deal`, after `first_take_made`.
  - `set_stop(self, stop: Stop) -> None` assigns the stop unconditionally, so a `stop set` can store `Stop("none", …)`. `restate` cannot do this, because it skips `None`.
  - `move_to_breakeven(self, level: Decimal | None) -> None` sets `self.stop = Stop("breakeven", None, level)`. The `stop move to breakeven` handler and the automatic move both call it.
  - `suppress_breakeven(self) -> None` sets `breakeven_suppressed = True`.
  - `move_after_first_take(self) -> None` holds the full check for the automatic move:
    - It acts only when `first_take_made` is true, `breakeven_suppressed` is false, and `self.stop is not None and self.stop.kind == "triggered"`.
    - When the check passes, it calls `self.move_to_breakeven(None)`.
    - A `none` stop, a missing stop or an existing `breakeven` stop is left alone (O19).
    - There is no mid-term exemption (O10).
  - Add `DealLedger.deals(self) -> tuple[Deal, ...]`, which returns the held deals.
  - Keep the domain stdlib-only.

### Engine

- [ ] **Handle the three stop classes** (depends on Give the deal its stop transitions)
  Files: `src/analyst/domain/channel/engine.py`
  - Add `STOP_CLASSES = ("stop set", "stop move to breakeven", "breakeven suppression")` beside `PENDING_CLASSES` and `TAKE_CLASSES`.
  - In `_step_one`, include the stop classes in the non-entry branch that creates an unknown deal, then send each class to its own method.
  - All three methods build their `Result` with:
    - `deal=deal.tag` and `deals=()`;
    - the fact's `source`, `message_id` and `time`;
    - `uncertainty=_merge_uncertainty(fact.gaps, own)`.
  - Every method first rejects any fact level with `NotImplementedError`, using the same message shape as the existing handlers.
  - `_set_stop(fact, deal)`:
    - Compute `stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)`.
    - Call `deal.set_stop(stop)`.
    - The result carries `stop`. A `breakeven` stop keeps the fact's level, because `_resolve_stop` already returns `Stop("breakeven", None, fact_stop.level)`.
  - `_move_to_breakeven(fact, deal)`:
    - Call `deal.move_to_breakeven(fact.stop.level if fact.stop is not None else None)`.
    - The result carries `deal.stop`, with no own uncertainty.
  - `_suppress_breakeven(fact, deal)`:
    - Call `deal.suppress_breakeven()`.
    - If `fact.stop is not None`, resolve it as `_set_stop` does, call `deal.set_stop(stop)`, carry it in the result and add `own`.
    - Otherwise the result's `stop` is `None` and the ledger stop is unchanged.
    - The take of the same message is made by its own `partial take` fact, so this handler does not touch `takes` or `first_take_made` (O3, O15).

- [ ] **Automatic move at the end of the step** (depends on Handle the three stop classes)
  Files: `src/analyst/domain/channel/engine.py`
  Rewrite `step`:
  1. Snapshot `taken_before = {deal.tag for deal in self.ledger.deals() if deal.first_take_made}`.
  2. Build `results = tuple(self._step_one(fact) for fact in facts)`, keeping the order of the facts.
  3. For each `deal` in `self.ledger.deals()` with `deal.first_take_made` true and `deal.tag not in taken_before`, call `deal.move_after_first_take()`. The engine only picks which deals had their first take in this step; the deal decides whether to move.
  4. Return `results` unchanged. The move appends no result (O15, O3).

  No comment cites the plan layer.

### Tests

- [ ] **Write `tests/test_deal_engine_stops.py`** (depends on Automatic move at the end of the step)
  Files: `tests/test_deal_engine_stops.py`
  Follow the helper style of `tests/test_deal_engine_takes.py`:
  - Use `TIME`, `TAG` and `step_one`.
  - Use a `make_fact(...)` builder that also takes `stop: FactStop | None` and `timeframe: str | None`.
  - Import from `analyst.domain.channel` (`DealEngine`, `Fact`, `FactStop`, `TagReference`) and from `analyst.domain.signals`.
  - Each test's docstring or name cites the `### O…` heading it pins.
  - Read the ledger through `engine.ledger.get(TAG)`.

  The cases:
  1. **Move after the first take** (O15). Open a market entry with a `triggered` stop and timeframe "1D", then step a `partial take`. The ledger stop is `Stop("breakeven", None, None)`.
  2. **Suppression in the same step** (O3, O15). Open the same deal, then step `[partial take, breakeven suppression]` in one call, take first. The ledger stop stays `triggered` and `breakeven_suppressed` is true.
  3. **The move yields no result** (O15). A step of one `partial take` returns exactly one entry, the take's result.
  4. **Breakeven stop keeps its level** (O19; Deal meaning, Stops). A `stop set` with `FactStop("breakeven", Decimal("715.1"))`: the result's stop and the ledger stop are both `Stop("breakeven", None, Decimal("715.1"))`.
  5. **Triggered stop takes the deal's timeframe.** A `stop set` with a `triggered` stop and `timeframe=None`, on a deal opened with "1D", gives `Stop("triggered", "1D", level)` with no `stop` uncertainty.
  6. **No announced timeframe.** A `triggered` `stop set` on a deal opened with `timeframe=None` gives a `Stop` with timeframe `None`, and the result carries an `Uncertainty` with element `stop`.
  7. **Stop move to breakeven** (O15). The result has `action_class` "stop move to breakeven" and its stop is `Stop("breakeven", None, level-or-None)`. The ledger stop equals it.
  8. **A second take leaves the breakeven stop.** After the first take moved the stop, a second `partial take` in a later step leaves the ledger stop as `Stop("breakeven", None, None)`.
  9. **A `none` stop stays `none`** (O19). On a deal opened with no stop, whose ledger stop is `Stop("none", None, None)`, a first take leaves the ledger stop `none`.
  10. **Suppression stating a stop** (O3). A `breakeven suppression` fact with `FactStop("triggered", Decimal(...))`: the result's stop and the ledger stop are that resolved stop, and `breakeven_suppressed` is true.

  Gates: `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass, including the existing entries, pendings and takes test files.