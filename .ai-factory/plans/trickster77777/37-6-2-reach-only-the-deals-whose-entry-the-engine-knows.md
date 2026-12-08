# Plan: Reach only the deals whose entry the engine knows

## Context
In a bulk exit by exception, `DealEngine._select` currently picks every open deal on the stated side. That includes deals the engine met only through a later fact (`Deal.prior_unknown`, set by `DealLedger.create_unknown`). Because of this, 9227 and 9204 reach deals from before the export. The governing spec, [Bulk selectors](docs/workloads/telegram-signals.md#deal-meaning), says the `tickers by exception` selector reaches only deals that an entry fact opened. This task applies that rule inside the selector and leaves `named tickers`, `all remaining pendings` and `_route_bulk` as they are.

Assumption, per the task spec's Contact: a deal that starts as prior-unknown stays prior-unknown even if it later gets an entry fact. The selector therefore reads that one flag and nothing else. `DealLedger`, `create_unknown` and `Deal` do not change.

## Settings
- Testing: yes (the task names the tests)
- Logging: none
- Docs: no (the governing spec already states the rule)

## Tasks

### Selector

- [ ] **Drop prior-unknown deals from the `tickers by exception` selector**
  Files: `src/analyst/domain/channel/engine.py`
  - In `DealEngine._select`, change the `tickers by exception` branch so it returns only deals of the side that are not excepted and have `not deal.prior_unknown`. Keep the order from `ledger.open_deals()`.
  - Do not touch the `all remaining pendings` branch (`deal.pendings` only, any side) or the `named tickers` branch.
  - Do not touch `_route_bulk`. An empty selection already returns a `Result` with `deals=()`. That result has `redundant_close=True` for `bulk exit` and `False` for `pending cancel`.
  - Do not add a comment that cites the roadmap or a task number.

### Tests

- [ ] **Pin the selector on the three kinds of deal** (depends on the selector change)
  Files: `tests/test_deal_engine_binding.py`
  Put these next to `test_bulk_exit_by_exception_leaves_the_excepted_deals_open`. Use the existing helpers: `open_deal`, `tag_fact`, `bulk_fact`, `step_one`, `held`, `entry_level`, and the tag constants.
  1. **Entry-opened deal is selected.** Open `TAG_A` with `open_deal`. Create a prior-unknown deal under an unseen tag `TAG_B` with `step_one(engine, tag_fact("stop move to breakeven", tag=TAG_B))`. Then run `bulk_fact("bulk exit", "tickers by exception", (), execution_kind="market")`.
     - `result.deals == (TAG_A,)`.
     - `TAG_A` is closed and `TAG_B` is still open.
     - `held(engine, TAG_B).prior_unknown` is true.
  2. **A deal made by a stop move is not selected.** Create only a prior-unknown deal under an unseen tag with a `stop move to breakeven` tag fact, then run the same bulk exit by exception.
     - `result.deals == ()`.
     - `result.redundant_close` is true.
     - `result.execution_kind == "market"`.
     - The deal is still `"open"`.
  3. **A deal made by a pending change is still selected by `all remaining pendings`.** Step `tag_fact("pending change", tag=TAG_A, levels=(entry_level("95"),), execution_kind="limit")` under an unseen tag.
     - Before the cancel: `held(engine, TAG_A).prior_unknown` is true and its `pendings` is non-empty.
     - Step `bulk_fact("pending cancel", "all remaining pendings")`.
     - After: `result.deals == (TAG_A,)`, `result.redundant_close` is false, and `held(engine, TAG_A).pendings == []`.
  - Write each docstring the way neighbouring tests do. Name the doc section it relies on ("Bulk selectors: …") and cite O7 / O16 / O23 where they apply.
  - If a fact that cases 1–3 build raises, for example because `_change` or `_move_to_breakeven` needs an extra field, adjust the fact (stop, levels or execution kind), not the engine.
  - Run `uv run pytest tests/test_deal_engine_binding.py`, then the full `uv run pytest`, `uv run pyright` and `uv run ruff check .`. Existing tests such as `test_bulk_pending_cancel_of_a_deal_first_seen_mid_deal_marks_levels_uncertain` use `named tickers` and must still pass.