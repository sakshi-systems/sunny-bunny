I've finished checking the plan against the engine, the ledger, the test helpers and the governing spec. It holds up.

## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/deals.py`, `tests/test_deal_engine_binding.py`, `tests/test_deal_engine_lifecycle.py`, `tests/test_profile_exits.py`, the task spec `0044-reach-only-the-deals-whose-entry-the-engine-knows.md`, and the "Bulk selectors" section of `docs/workloads/telegram-signals.md`.
**Risk level:** 🟢 Low

### Context gates
- **Roadmap:** OK. Task 6.2 in `.ai-factory/roadmaps/trickster77777.md` is the first open line after 6.1 `[x]`, and the plan matches its contract line and task spec (the After section, Tests and Contact).
- **Governing spec:** OK. The "Bulk selectors" section of `telegram-signals.md#deal-meaning` already says `tickers by exception` reaches only deals an entry fact opened, and that an empty bulk exit carries `redundant close`. So "Docs: no" is correct.
- **Architecture:** OK. The change stays inside the selector in the domain engine. No module boundary moves.
- **Rules:** OK. `RULES.md` sets no project-specific rules.

### Checked against the code
- **Selector change:** The `tickers by exception` branch of `DealEngine._select` filters `side`, which comes from `ledger.open_deals()`. Adding `not deal.prior_unknown` there keeps the ledger order. The `all remaining pendings` branch returns before `side` is built, so it can't be affected. The `named tickers` branch is separate code.
- **Empty selection:** `_route_bulk` already sets `redundant_close=not selected` for `bulk exit` and `False` for `pending cancel`. The plan rightly leaves it alone.
- **Case 1:** `_route` checks `ledger.get(TAG_B)` first. For an unseen tag that is `None`, so a `stop move to breakeven` goes to `create_unknown`. The latest-open join is never reached, so TAG_B doesn't attach to the open TAG_A deal. `_move_to_breakeven` accepts a fact with no levels and no stop (it calls `move_to_breakeven(None)`), and `step_one` gets a `Result` back. The asserts are reachable.
- **Case 2:** The selection is empty, so the result is `deals=()`, `redundant_close=True` and `execution_kind` comes from the fact (`"market"`). The deal stays open because nothing closes it.
- **Case 3:** `_change` accepts an `entry` role level. On an unseen tag it runs on a `prior_unknown` deal and puts one placed entry in `pendings`. `all remaining pendings` then selects it, the "no known pending" uncertainty doesn't fire, and `cancel_pendings(None)` leaves `pendings == []`. `close_if_spent` doesn't close a prior-unknown deal, and the plan doesn't assert the deal's state there, so there's no conflict.
- **Blast radius:** The only other engine tests with bulk exits are in `test_deal_engine_lifecycle.py`, and they use `named tickers`. `test_profile_exits.py` only builds `BulkReference` facts and never runs the engine. No existing test runs a `tickers by exception` exit over a prior-unknown deal. The existing `test_bulk_pending_cancel_of_a_deal_first_seen_mid_deal_marks_levels_uncertain` uses `named tickers` and stays green, as the plan says.

### Critical issues
None.

### Positive notes
- The plan uses only the helpers that exist in the test file (`open_deal`, `tag_fact`, `bulk_fact`, `step_one`, `held`, `entry_level`, and the `TAG_*` constants), with correct signatures and defaults.
- It pins both sides of the rule: the selector drops prior-unknown deals, and `all remaining pendings` still reaches a prior-unknown deal that has a live pending.
- It says what to do if a fact raises: change the fact, not the engine. That keeps the work inside the task's files.

PLAN_REVIEW_PASS