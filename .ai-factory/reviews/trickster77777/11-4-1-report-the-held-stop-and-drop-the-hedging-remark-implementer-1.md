A stop-less pending change now reports the stop the deal holds. `"hedging remark"` is gone from `ReasonCategory`. `uv run pytest` (150 passed), `uv run pyright` and `uv run ruff check .` are all clean.

- **`engine.py`:** in `DealEngine._change`, a fact that states a stop is handled as before. When the fact states none, the result's `stop` is `deal.stop`, read after `deal.restate`. The uncertainty follows the plan:
  - No stop is held, which is the unseen-tag case: `stop=None` and no `stop` uncertainty.
  - A held `none` stop: `Uncertainty("stop", "the channel gave no stop")`.
  - A held `triggered` stop with no timeframe: `Uncertainty("stop", "no stop timeframe was announced")`.
  - Any other held stop is carried with no added uncertainty.
  - `_merge_uncertainty` and `_stop_out` are unchanged.
- **`results.py`:** removed `"hedging remark"`. Pyright stays clean and nothing else constructed the literal.
- **`tests/test_deal_engine_pendings.py`:**
  - `test_change_without_stop_or_takes_keeps_ledger` now asserts the result carries `Stop("triggered", "1D", Decimal("690"))` equal to `deal.stop`, and no `stop` uncertainty.
  - `test_change_on_unseen_tag` also asserts `result.stop is None` and no `stop` uncertainty.
  - New `test_change_restating_a_stop_reports_it`: a stated `triggered` stop at 680 replaces the held 690 and appears in the result.
  - New `test_change_reports_a_held_stop_of_kind_none`: kind `none`, with `stop` in the uncertainty exactly once.
  - New `test_change_reports_a_held_stop_without_timeframe`: the held stop has timeframe `None`, and the only `stop` reason is "no stop timeframe was announced".

`git diff --stat` also lists three `.ai-factory/architects/sakshi-lab/*/buffer.md` files. I didn't edit them, so they were already modified before my changes.

No deviations: the files matched the plan.