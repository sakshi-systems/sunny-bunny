# Plan: 6.1 — Let a stop-out state its stop

## Context
A stop-out currently reports only the ledger's stop. This task makes it report the stop its own fact states, when the fact states one. With that change, cases 9090 and 9274 («оставшаяся треть вылетела в БУ» and «…наконец-то вышла в ноль») print a `breakeven` stop instead of the ledger's `triggered` one. The behavior follows [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning) and the task spec `.ai-factory/specs/trickster77777/0043-let-a-stop-out-state-its-stop.md`. Out of scope: the hole mark on a ledger-read stop, which is task 6.6.

## Settings
- Testing: yes (the task names its tests)
- Logging: minimal
- Docs: no

## Tasks

### Engine

- [ ] **Report the fact's stop on a stop-out**
  Files: `src/analyst/domain/channel/engine.py`
  In `DealEngine._stop_out`, keep the opening lines unchanged and in this order: `self._exit_levels(fact)`, then `if self._first_take_this_step(deal): deal.move_after_first_take()`. Both branches below run after them. Then branch on `fact.stop`:
  - When `fact.stop is not None`: `stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)`, which is the same call `_set_stop` makes. Then `return self._exit_result(fact, deal, stop, own)`. Do not call `deal.set_stop` or anything else that writes the ledger's stop; the deal's held stop stays unchanged.
  - When `fact.stop is None`: keep the current body as it is. It reads `deal.stop`, reports `Stop("none", None, None)` with «the deal holds no known stop» when no stop is held, and adds «no stop timeframe was announced» for a held triggered stop with no timeframe.
  - Add no hole marking and no new uncertainty reasons.
  - Result for a fact stating `FactStop("breakeven", None)`: `_resolve_stop` returns `Stop("breakeven", None, None)` and an empty `own`.

### Profile

- [ ] **State a breakeven stop on both stop-out rows**
  Files: `src/analyst/profiles/traders_team/rows/stops.py`
  In `_stop_out_of_remainder`, change `stop=None` to `stop=FactStop(kind="breakeven", level=None)`. This matches the style of `_stop_move_to_breakeven` in the same file. `FactStop` is already imported from `analyst.domain.channel`. Both rows, «оставшаяся треть вылетела в БУ» and «эта также спустя долгое время наконец-то вышла в ноль», already share this builder. Keep the levels (one `exit` level, `price=None`, share `Fraction(1)`, base `remainder`) and keep `gaps=()`.

### Tests

- [ ] **Invert the engine's stop-out test** (depends on Report the fact's stop on a stop-out)
  Files: `tests/test_deal_engine_exits.py`
  Replace `test_stop_out_ignores_a_stop_of_its_own` with a test whose name and docstring say that a stop-out reports the stop it states. It covers three cases, each on a fresh `DealEngine` opened with `open_deal(engine)`, which holds `Stop("triggered", "1D", Decimal("90"))`. All use the existing `exit_fact("stop-out", stop=...)` helper.
  - **Breakeven:** a stop-out stating `FactStop("breakeven", None)` reports `Stop("breakeven", None, None)` and has no uncertainty on `stop` (`all(item.element != "stop" for item in result.uncertainty)`).
    - It must also assert that the ledger's stop is unchanged. Narrow the `Deal | None` the way `state_of` does, so strict Pyright passes:
      ```python
      deal = engine.ledger.get(TAG)
      assert deal is not None
      assert deal.stop == Stop("triggered", "1D", Decimal("90"))
      ```
    - This assertion is required, not optional. It pins the contract's guard that the ledger's stop stays. Without it, nothing would catch a silent rewrite through `deal.set_stop`, because the deal closes straight away.
  - **Triggered:** a stop-out stating `FactStop("triggered", Decimal("50"))` reports `Stop("triggered", "1D", Decimal("50"))`. The `"1D"` comes from `make_fact`'s default `timeframe`.
  - **None:** a stop-out stating no stop still reports the ledger's stop. The existing tests already pin this: `test_stop_out_before_any_take_reports_the_opening_stop`, `test_stop_out_on_a_triggered_stop_without_timeframe_names_the_stop` and `test_stop_out_under_an_unseen_tag_has_an_unknown_stop`. Leave them unchanged.

- [ ] **Pin both rows' fact stop** (depends on State a breakeven stop on both stop-out rows)
  Files: `tests/test_profile_stops.py`
  In `test_stop_out_exits_the_remainder`, which is parametrized over 9090 and 9274, replace `assert fact.stop is None` with `assert fact.stop == FactStop("breakeven", None)`. Keep the level assertions and `assert_matches(obs, facts, cases[message_id])`. The oracle's `_stop_mismatches` in `tests/profile_oracle.py` now compares the `breakeven` kind with no level against the cases. The task spec says both cases expect `breakeven`, so this should pass without changing the oracle.

- [ ] **Run the gates** (depends on all above)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root. Per the spec's measurement at ca3741e, only the results of 9090 and 9274 should change; no other case result moves. If any other profile or chart-case test fails, that contradicts the spec's measurement: report it rather than adjusting expectations.