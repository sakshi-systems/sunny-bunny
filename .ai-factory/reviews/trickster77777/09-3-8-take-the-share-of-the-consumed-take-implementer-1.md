Both engine changes and the test changes are in. `uv run pytest` passes with 144 tests, and `uv run pyright` and `uv run ruff check .` are clean.

**Engine (`src/analyst/domain/channel/engine.py`)**
- `DealEngine._take` now calls `deal.make_take()` before building the levels.
  - **A take is held:** a level with no stated share gets the consumed take's share and base. Its own price and role stay, and a level that states a share is left alone.
  - **No take is held:** it falls back to `_split_takes(fact.levels)`, the even split on `position`.
  - **Unchanged:** the take closed by hand and `_split_takes`.
- Both "is not handled yet" messages, in the `HANDLED_CLASSES` guard of `_step_one` and the final `raise` of the dispatch, now end in "is not part of the fact contract".

**Tests (`tests/test_deal_engine_takes.py`)**
- `test_partial_take_takes_consumed_take_share` is new. Three held takes and a price-only level give `(1/3, "position")`, and takes 120 and 130 stay held.
- `test_partial_take_carries_consumed_take_base` is new. A held take of 1/2 on `remainder` is consumed, giving `(1/2, "remainder")`, and no take stays held.
- `test_partial_take_splits_shares_equally` was rewritten as `test_partial_take_splits_shares_equally_without_held_take`. It opens with `market_entry(engine)`, so no take is held. Two levels give 1/2 each and three give 1/3 each, summing to exactly 1.
- The other take tests have the same assertions as before: `test_partial_take_keeps_stated_shares`, `test_take_closed_by_hand_cancels_first_take` and `test_take_closed_by_hand_after_pending_change`.

No deviations: the files matched the plan.