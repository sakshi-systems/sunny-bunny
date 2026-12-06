The three stop classes (`stop set`, `stop move to breakeven`, `breakeven suppression`) and the automatic move after a first take are in. `uv run pyright` and `uv run ruff check .` are clean. `uv run pytest` passes all 87 tests, including the existing entries, pendings and takes files.

- **`deals.py`**:
  - `Deal` gets `breakeven_suppressed`.
  - It gets the transitions `set_stop`, `move_to_breakeven`, `suppress_breakeven` and `move_after_first_take`. The last one holds the full check: first take made, not suppressed, `triggered` stop.
  - `DealLedger.deals()` is new.
- **`engine.py`**:
  - `STOP_CLASSES` is new. Stop-class facts on an unseen tag create an unknown deal, then go to `_set_stop`, `_move_to_breakeven` or `_suppress_breakeven`.
  - Each handler rejects any level with `NotImplementedError`.
  - `step` snapshots the tags whose first take was already made. After the facts it calls `move_after_first_take()` on each deal whose first take happened in this step. The move adds no result.
- **`tests/test_deal_engine_stops.py`**: ten tests, one for each of the ten cases in the plan, with the owner-answer or spec heading each one pins in its docstring.

I added one shared helper, `_stop_result`, which builds the result for all three stop handlers, and `_reject_levels`, which does the level check for them.

No deviations: the files matched the plan.