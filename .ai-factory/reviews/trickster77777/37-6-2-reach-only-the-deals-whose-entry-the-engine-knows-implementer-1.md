The `tickers by exception` selector now skips prior-unknown deals, so a bulk exit by exception reaches only deals an entry fact opened. The full `uv run pytest` run passes (608 tests), `uv run pyright` reports 0 errors, and `uv run ruff check .` passes.

- **Selector:** In `DealEngine._select` (`src/analyst/domain/channel/engine.py`), the `tickers by exception` branch now keeps a deal only if its ticker isn't excepted and `not deal.prior_unknown`. Order from `ledger.open_deals()` is unchanged. I didn't touch `named tickers`, `all remaining pendings` or `_route_bulk`.
- **Tests:** I added three tests to `tests/test_deal_engine_binding.py`, next to the existing exception test:
  - **Entry-opened deal:** `TAG_A` is selected and closed, while the prior-unknown `TAG_B` (made by a stop-move-to-breakeven fact) stays open and prior-unknown.
  - **Stop-move deal only:** the exit selects nothing, `redundant_close` is true, `execution_kind` is `"market"`, and the deal stays open.
  - **Pending-change deal:** `all remaining pendings` still selects a prior-unknown deal that holds a pending, `redundant_close` is false, and its pendings are cleared.

None of the facts the new tests build raised, so no fact needed adjusting.

No deviations: the files matched the plan.