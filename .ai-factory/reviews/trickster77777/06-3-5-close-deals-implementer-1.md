`final exit` and `stop-out` are now handled by `DealEngine.step`, and a second close under a closed tag is emitted with `redundant_close=True`. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass, with 101 tests including the existing entries, pendings, takes and stops files.

- **Ledger:** `Deal.close()` sets `state` to `closed` and clears `pendings`. `close_if_spent` now closes through it, so every close path goes through one transition.
- **First-take check:** the engine keeps `self._taken_before` and a helper `_first_take_this_step`. `step` assigns the snapshot each time, and the end-of-step loop uses the helper.
- **Handlers:** `final exit` and `stop-out` are routed in `_step_one`, which creates the unknown deal for an unseen tag.
  - Both reject levels whose role is not `exit` with `NotImplementedError`.
  - Both copy the levels unchanged and then close the deal if it is still open.
  - `stop-out` follows the plan's stop rules: the same-step move, the ledger's stop, `Stop("none", None, None)` with an uncertainty when no stop is held, and the timeframe uncertainty on a `triggered` stop without one.
- **Redundant closes:** `_step_one` reads `deal.state == "closed"` before dispatch. For `partial take`, `final exit` and `stop-out`, it then rebuilds the result with `replace(result, redundant_close=True)`.
- **Tests:** `tests/test_deal_engine_exits.py` has 14 tests for the 13 listed cases; case 1 is split into two tests, one for each share base.

I moved the existing class dispatch into a private `_dispatch` method so the mark applies to every handler result in one place. I also added a `REDUNDANT_CLOSE_CLASSES` tuple beside the other class tuples.

I found no points where the files disagreed with the plan.