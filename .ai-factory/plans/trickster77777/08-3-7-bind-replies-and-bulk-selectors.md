# Plan: Bind replies and bulk selectors

## Context
`DealEngine.step` handles tag references only. A `ReplyReference`, a `BulkReference` or a `bulk exit` fact raises `NotImplementedError`, and the engine does not record which deals each message concerned. This task adds that record to the ledger:
- A reply resolves to the one deal of the message it replies to. Otherwise it gives `not processed` / `unresolved deal`.
- A bulk selector yields one `bulk exit` or one `pending cancel` result, listing the deals it selected.
- Replay equality and no look-ahead hold across step boundaries.

The task spec is `.ai-factory/specs/trickster77777/0015-bind-replies-and-bulk-selectors.md`. It is governed by `docs/workloads/telegram-signals.md`: Interpreted facts, Deal meaning (Untagged messages, Tags with no open deal, Bulk selectors, Exits, Time) and Result contract (bulk results, `redundant close`).

Ground truth read: `src/analyst/domain/channel/engine.py`, `deals.py`, `facts.py`, `src/analyst/domain/signals/results.py`, `tests/test_deal_engine_reused_tags.py`, `tests/test_deal_engine_stops.py`, and the 0012 and 0014 task specs. Facts that shape the design:
- **Order opened.** `DealLedger._deals` is keyed by tag. When a reused tag opens a new deal, the new deal overwrites the closed one but keeps the dict's original position. So "order opened" means ordering by `Deal.serial`, never by dict order. 0014's Deal identity section says the message record keys on the serial.
- **The automatic move.** `DealEngine.step` currently makes the automatic move to breakeven only at the end of each `step` call (0012, Automatic move). That makes the ledger depend on where the facts are split into steps. Example: a take in one step, then a `stop set` in a later step, gives a different ledger than the same facts fed in one step. Fed in one step, the move overwrites the later message's stop, which breaks Deal meaning → Time and 0015's replay equality.
  - This plan also makes the move at each message boundary inside `step`, and still at its end.
  - 0012's within-message rule is kept: a take and a suppression in the same message do not move the stop.
  - Every existing deal-engine test builds its facts with one fixed `message_id` (8700, or 8936 in the reused-tags tests), so its pinned outcomes do not change.

Assumptions (the spec does not fix these):
- **`BulkReference.direction is None`** means no side filter. All remaining pendings ignores direction anyway.
- **Reply to a deal that has since closed.** A `partial take`, `final exit` or `stop-out` is dispatched on it with `redundant_close=True` (Deal meaning, Exits). Any other action gives `not processed` / `unresolved deal`, because the engine never guesses a deal. A reply does not join a reused tag's open deal; only a tag resolves by ticker and direction.
- **Combinations the spec does not cover still raise `NotImplementedError`:**
  - a `BulkReference` with any class other than `bulk exit` or `pending cancel`;
  - a `bulk exit` under a tag or reply reference;
  - a bulk fact that carries levels.

## Settings
- Testing: yes (the contract line names the test files)
- Logging: minimal
- Docs: no

## Tasks

### Ledger deal context

- [ ] **Add the message record and the open-deal listing to `DealLedger`**
  Files: `src/analyst/domain/channel/deals.py`
  - Add a private `_record: dict[int, list[Deal]]` to `DealLedger.__init__`.
  - Add `record(message_id: int, deals: Sequence[Deal]) -> None`. It appends each deal to the message id's entry and skips a deal whose `serial` is already there, so several facts of one message add up. An empty sequence does nothing.
  - Add `concerned(message_id: int) -> tuple[Deal, ...]`. It returns the recorded deals, or `()` for an unrecorded id.
  - Add `message_record() -> dict[int, tuple[int, ...]]`, a snapshot from message id to deal serials. The replay test compares it.
  - Add `open_deals() -> tuple[Deal, ...]`: the deals with `state == "open"`, sorted by `serial`.
  
  The record holds `Deal` objects, not tags. A reply to a fact that joined a reused tag therefore points at the open deal it joined. Keep the existing methods unchanged, and use one-line docstrings that describe behavior.

### Engine binding

- [ ] **Make the automatic move at message boundaries** (independent)
  Files: `src/analyst/domain/channel/engine.py`
  Refactor `DealEngine.step` into a loop over `facts`. Before a fact whose `message_id` differs from the previous fact's, close the previous message:
  1. Call `deal.move_after_first_take()` on every deal where `_first_take_this_step(deal)` is true.
  2. Refresh `_taken_before` to the serials of the deals with `first_take_made`.
  
  Close the last message the same way after the final fact. This replaces the current move at the end of the step.
  
  `_first_take_this_step` then means "first take made in the current message". `_stop_out` keeps working unchanged. Add a one-line comment that the move closes each message, so replay at any message boundary yields the same ledger. Do not cite plan files.

- [ ] **Make tag routing report the deals it concerned, and record per fact** (depends on Add the message record…, Make the automatic move…)
  Files: `src/analyst/domain/channel/engine.py`
  - Change `_route(fact, reference)` to return `tuple[Result | Outcome, tuple[Deal, ...]]`. The second element is:
    - the opened deal, for `_open` (have `_open` return it, or read it with `ledger.get(reference.tag)` after opening);
    - the dispatched deal, for `_dispatch`; this is the joined deal when a reused tag joins;
    - the closed deal, on the `redundant_close` branch;
    - `()`, for the `unresolved deal` outcome.
  - Move the inline `unresolved deal` `Outcome` construction into a helper, `_unresolved(fact)`.
  - Rewrite `_step_one`:
    1. Branch on the reference type: `TagReference` → `_route` (keep the existing `deal=reference.tag` rewrite); `ReplyReference` → `_route_reply`; `BulkReference` → `_route_bulk`.
    2. Keep the `HANDLED_CLASSES` guard for the tag and reply paths.
    3. Call `self.ledger.record(fact.message_id, concerned)` after each fact, before the next one is processed.
  
  Do not sort `facts`.

- [ ] **Resolve reply references** (depends on Make tag routing report…)
  Files: `src/analyst/domain/channel/engine.py`
  Add `_route_reply(fact, reference: ReplyReference)` with the same return shape as `_route`. It reads `self.ledger.concerned(reference.message_id)`:
  - **Exactly one deal, open:** return `_dispatch(fact, deal)` and concern that deal. The result's `deal` is `deal.tag`.
  - **Exactly one deal, closed:** for a class in `REDUNDANT_CLOSE_CLASSES`, return `replace(self._dispatch(fact, deal), redundant_close=True)` and concern the deal. For any other class, return `_unresolved(fact)` and concern `()`.
  - **Zero or several deals,** which includes an unrecorded id: return `_unresolved(fact)` and concern `()`.

- [ ] **Resolve bulk selectors and emit bulk exit / bulk pending cancel** (depends on Make tag routing report…)
  Files: `src/analyst/domain/channel/engine.py`
  Add `_select(reference: BulkReference) -> tuple[Deal, ...]`. It reads `self.ledger.open_deals()` and keeps a deal on the selector's side when `reference.direction is None or deal.direction == reference.direction`:
  - `named tickers`: for each ticker in `reference.tickers`, the side-matching open deal of that ticker with the highest serial. Skip tickers with none, and drop duplicates.
  - `tickers by exception`: every side-matching open deal whose ticker is not in `reference.tickers`.
  - `all remaining pendings`: every open deal with non-empty `pendings`, whatever its direction.
  
  Return the selection in serial order.
  
  Add `_route_bulk(fact, reference)`. In both handled branches, call `self._reject_levels(fact)` first.
  - **`bulk exit`:** close each selected deal with `deal.close()`. Return a `Result` with:
    - `deal=None`, `deals=tuple(d.tag for d in selected)`, `action_class="bulk exit"`;
    - source, `message_id` and time taken from the fact;
    - `levels=()`, `execution_kind=fact.execution_kind`, `stop=None`, `size=None`;
    - `uncertainty=_merge_uncertainty(fact.gaps, ())`, `redundant_close=not selected`.
  - **`pending cancel`:**
    1. Before cancelling anything, build `own`. If any selected deal has `prior_unknown and not deal.pendings`, set `own = [Uncertainty("levels", "a selected deal holds no known pending to cancel")]`; otherwise `own = []`. This is the same unknown `_cancel` marks on the tag path (Deal meaning, Tags with no open deal).
    2. For each selected deal, run `removed = deal.cancel_pendings(None)`, then `if removed: deal.close_if_spent()`. This is the same guard `_cancel` uses (0010, Closing by cancel).
    3. Return one `Result` with:
       - `deal=None`, the selected tags in `deals`, `action_class="pending cancel"`;
       - source, `message_id` and time taken from the fact;
       - `levels=()`, `execution_kind="limit"`, `stop=None`, `size=None`;
       - `uncertainty=_merge_uncertainty(fact.gaps, own)`, `redundant_close=False`.
  - **Any other class:** raise `NotImplementedError`, in the existing message style.
  
  In both handled branches, the concerned deals are the selected ones, possibly none. Keep `"bulk exit"` out of `HANDLED_CLASSES`.

### Tests

- [ ] **Binding tests** (depends on Resolve reply references, Resolve bulk selectors…)
  Files: `tests/test_deal_engine_binding.py`
  Use hand-built facts with helpers modelled on `tests/test_deal_engine_reused_tags.py` (`make_fact`, `step_one`, `open_deal`), plus reply and bulk variants that take a `message_id`. Each test's docstring cites the ruling it pins (O7, O16, O23, or Deal meaning: Untagged messages, Tags with no open deal, Bulk selectors). The cases:
  - a reply to a message that concerned one deal binds to it, and `deal` is that deal's tag;
  - a reply to a message that concerned three deals (three tag facts with one `message_id`) gives `not processed` / `unresolved deal`;
  - a reply to an unrecorded message id gives `unresolved deal`;
  - a reply to a message whose fact joined a reused tag binds to the open joined deal, not to the closed tag's deal;
  - a bulk exit by named tickers, where one ticker has two open deals:
    - closes the latest opened deal of each ticker;
    - leaves the older deal open;
    - lists the closed deals in the order they were opened;
  - a bulk exit by exception leaves the excepted tickers' deals open;
  - a bulk exit of one direction leaves the open deals of the other direction open;
  - a bulk pending cancel of all remaining pendings:
    - selects only the deals with live pendings;
    - clears their pendings;
    - closes the deal with no `entries`;
    - leaves open the deal that has entries;
  - a named-ticker bulk pending cancel that selects a deal first seen mid-deal (an unseen tag's non-entry fact, then the cancel) marks `levels` uncertain;
  - a bulk exit that selects nothing is emitted with `deals == ()` and `redundant_close` true;
  - a bulk pending cancel that selects nothing is emitted with `deals == ()` and `redundant_close` false;
  - a bulk exit lists exactly the open deals of its selector and no closed deal (close one deal first).
  
  On the bulk results, also assert `deal is None` and the execution kind.

- [ ] **Lifecycle tests** (depends on Binding tests)
  Files: `tests/test_deal_engine_lifecycle.py`
  Use hand-built facts, each with a distinct `message_id` and time. The cases:
  - **Whole-deal sequence A:** a deferred entry, a pending change, a market partial take closed by hand, a stop move to breakeven, and a final exit. Assert each result and the final state of the deal.
  - **Whole-deal sequence B:** an add-on under a reused tag joins an open deal, then a bulk exit by named tickers closes it.
  - **Replay equality:** for every split point between messages, run `engine_a.step(earlier)` and then `engine_a.step(later)`, and run `engine_b.step(earlier + later)`. The concatenated results, `ledger.deals()` and `ledger.message_record()` must all be equal. Run this over sequences A and B.
  - **Replay across the automatic move:** `earlier` holds a market entry with a triggered stop and a take, followed by a `partial take`; `later` holds a `stop set` at 95. Both ledgers must hold `Stop("triggered", "1D", Decimal("95"))`, and the results must be equal.
  - **No look-ahead:** for every n, `DealEngine().step(facts[:n])` equals the first n results of `DealEngine().step(facts)` (O26). Include a reply to an earlier message.
  - **Order:** facts handed out of time order are processed in the order handed. A reply placed before its target message gives `unresolved deal`, and the results keep the handed order.

- [ ] **Run the gates** (depends on Lifecycle tests)
  Files: none
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root, and fix anything they report in the files above. The existing deal-engine tests, including `tests/test_deal_engine_stops.py`, must pass unchanged.