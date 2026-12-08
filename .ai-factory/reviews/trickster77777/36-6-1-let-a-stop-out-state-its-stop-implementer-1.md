A stop-out now reports the stop its own fact states, and all three gates pass: `uv run pyright` (0 errors), `uv run ruff check .`, and `uv run pytest` (605 passed). I didn't compare results against the spec's ca3741e measurement, so I haven't confirmed that only the 9090 and 9274 results moved. No other profile or chart-case test failed.

- **Engine** (`src/analyst/domain/channel/engine.py`): `DealEngine._stop_out` keeps its opening lines. When `fact.stop` is stated, it resolves it with `_resolve_stop(fact.stop, fact.timeframe or deal.timeframe)` and returns `_exit_result` with that stop. It never calls `deal.set_stop`, so the held stop stays unchanged. When `fact.stop is None`, the old body runs as before.
- **Profile** (`rows/stops.py`): `_stop_out_of_remainder` now sets `stop=FactStop(kind="breakeven", level=None)`. Both rows, «оставшаяся треть вылетела в БУ» and «эта также спустя долгое время наконец-то вышла в ноль», use it. Levels and `gaps=()` are unchanged.
- **Engine test** (`tests/test_deal_engine_exits.py`): `test_stop_out_ignores_a_stop_of_its_own` is replaced by `test_stop_out_reports_the_stop_it_states_and_leaves_the_ledger_stop`.
  - A stated `breakeven` gives `Stop("breakeven", None, None)` with no `stop` uncertainty, and the deal's held stop is still `Stop("triggered", "1D", Decimal("90"))`.
  - A stated `triggered` at 50 gives `Stop("triggered", "1D", Decimal("50"))`.
  - The no-stop cases stay covered by the three existing tests, which I left unchanged.
- **Profile test** (`tests/test_profile_stops.py`): in `test_stop_out_exits_the_remainder`, `assert fact.stop is None` became `assert fact.stop == FactStop("breakeven", None)`. The oracle needed no change.

No file disagreed with the plan, so there are no `DEVIATION` lines.

`.ai-factory/architects/sakshi-lab/01/buffer.md` also shows as modified in `git diff`. I didn't touch it.