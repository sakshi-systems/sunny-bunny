I fixed the one critical finding. An add-on with `FactStop("none")` no longer erases the deal's stored stop. All three gates pass: pytest (122 passed), pyright and ruff.

- **Engine** (`src/analyst/domain/channel/engine.py`): `_add_on` now decides from the resolved stop. It calls `deal.restate(None, stop)` only when `stop.kind != "none"`. A stop-less add-on, whether `stop=None` or `FactStop("none", None)`, leaves the ledger stop and the automatic breakeven move as they were. A stated triggered or breakeven stop still replaces the ledger stop.
- **Test** (`tests/test_deal_engine_reused_tags.py`): the stop-less add-on test is now parametrized over `None` and `FactStop("none", None)`. It also asserts that the later `stop-out` carries no `stop` uncertainty, so the old failure (a confident "no stop") would fail it.

The deferred observation about `_change` is not touched. It predates this task and belongs to the owner of the pending-change behavior.

No DEVIATION: the files matched the review.