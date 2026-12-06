`DealEngine.step` now binds reply references and bulk selectors, and records which deals each message concerned. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (142 tests). The existing deal-engine tests pass unchanged. The replay-across-the-move test fails when I turn the message-boundary move off, so it does catch the bug it targets.

**What changed**
- **Ledger** (`deals.py`): `DealLedger` has the message record, with `record`, `concerned` and `message_record`, and `open_deals()` sorted by serial. The record holds `Deal` objects, one per serial.
- **Automatic move** (`engine.py`): `step` loops over the facts and makes the move to breakeven at each message boundary and after the last fact. A take and a suppression in the same message still do not move the stop.
- **Tag routing** (`engine.py`): `_route` returns the result together with the deals it concerned. `_unresolved` builds the `unresolved deal` outcome. `_step_one` records the concerned deals for each fact. `_open_routed` is a helper I added to return the opened deal.
- **Replies** (`engine.py`): `_route_reply` resolves a reply to the one recorded deal when the message concerned exactly one.
  - An open deal is dispatched to normally.
  - A closed deal takes the `redundant_close` path for `partial take`, `final exit` and `stop-out`.
  - Any other case gives `unresolved deal`.
- **Bulk selectors** (`engine.py`): `_select` and `_route_bulk` select deals and emit one `bulk exit` or one `pending cancel` result. Other classes on a bulk reference, a bulk exit under a tag or reply reference, and bulk facts carrying levels still raise `NotImplementedError`. `bulk exit` stays out of `HANDLED_CLASSES`.
- **Tests:** `tests/test_deal_engine_binding.py` has 14 tests. They cover every case in the plan, plus two for a reply to a closed deal (one gives a redundant close, one gives `unresolved deal`). `tests/test_deal_engine_lifecycle.py` has 6 tests: the two whole-deal sequences, replay equality (A, B and B with a reply), replay across the automatic move, no look-ahead, and processing order.

DEVIATION: plan said `_open` could return the deal or be read back via `ledger.get`; I did it through a new `_open_routed` wrapper that reads the deal back, and `_open` itself is unchanged.