# Plan: 3.3 — Resolve takes and take levels

## Context
This task extends `DealEngine.step` to handle `partial take` and `take-level change` on a tag reference:
- A partial take carries its take levels. A level with no stated share gets an equal share of the position, and a stated share keeps its base.
- A partial take consumes the ledger's first take and counts it on the deal (`first_take_made`).
- A market `partial take` that has no take levels is the first take closed by hand (O9). Its result cancels the ledger's first take and adds a market take with the same share.
- A `take-level change` replaces the ledger's `takes` with the fact's take levels (O8, O3, O13a).

Sources: the spec `.ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md` and the **Shared pins** and **Opening** rules of `0009-open-deals-from-entry-facts.md`. Behavior comes from `docs/workloads/telegram-signals.md`: Deal meaning (Takes, and Tags with no open deal) and Result contract. The rulings are O2, O3, O8, O9, O13, O13a and O14 in `reference/telegram-signals/owner-answers.md`.

Assumptions, for points the spec does not settle:
- **Level roles.**
  - In a `partial take` or `take-level change` fact, only role `take` is allowed. Any other role raises `NotImplementedError`, as `_open`, `_change` and `_cancel` already do.
  - A take fact does not carry `cancelled take` levels, because the ledger supplies them.
- **Take closed by hand.** The engine reads a `partial take` as the first take closed by hand when both hold:
  - `fact.execution_kind == "market"`;
  - `fact.levels` is empty. Every allowed level has role `take`, so this means "no take level and no stated share".
  
  A market partial take that carries a take level is an ordinary partial take, whether the level states a share or only a price. An example is «закрываю 80% позы», stated as `Level("take", None, Fraction(4, 5), "position")`.
- **Equal split.** Every take path reuses the existing `_split_takes`. The count n is the number of take levels in the fact, and a level with a stated share keeps its share and base unchanged. This matches how `_open` and `_change` already treat takes.
- **Stop on take results.** `partial take` and `take-level change` results carry `stop=None` and leave the ledger's `stop` as it is. The interpreted-fact contract gives each action its own fact, and stop facts belong to 3.4.
- **Counting on an empty `takes`.** A partial take of either kind sets `first_take_made`, even when `takes` is empty, because a take was executed. Only the removal from `takes` depends on `takes` holding a level.
- **Unseen tag.** A take fact on a tag the ledger has not seen creates the deal with `DealLedger.create_unknown`, as the pending classes do (the 0009 **Resolution** pin).
- **Closed deal.** A take fact acts on the ledger's deal for the tag whatever its `state`. 0013's Now expects this. `redundant close` belongs to 3.5.
- **Other references.** A reference that is not a `TagReference` still raises `NotImplementedError`; 3.7 owns those.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_takes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Ledger transitions

- [ ] **Add `first_take_made` and the take transitions to `Deal`**
  Files: `src/analyst/domain/channel/deals.py`
  - **Field.** Add `first_take_made: bool = False` to the slotted `Deal` dataclass, after `entered`, so the existing positional fields stay as they are. `DealLedger.open` and `DealLedger.create_unknown` leave it at its default of false.
  - **Transition.** 0009's **Transitions** pin says the deal owns "count a take". Add `Deal.make_take() -> Level | None`:
    - It removes `takes[0]` from `takes` and returns it when `takes` is not empty, and returns `None` otherwise.
    - It always sets `first_take_made = True`.
    - It never changes `state`, `position` or `stop`.
  - **Take-level change.** Needs no new method. `Deal.restate(takes, None)` with a non-`None` sequence (even an empty one) replaces `takes`, and `stop=None` leaves the stop as it is.

### Engine dispatch

- [ ] **Extend `_step_one` dispatch with the take classes** (depends on Add `first_take_made` and the take transitions to `Deal`)
  Files: `src/analyst/domain/channel/engine.py`
  - Add `TAKE_CLASSES = ("partial take", "take-level change")` next to `PENDING_CLASSES`.
  - In `_step_one`, handle the two lists together as non-entry classes, so the resolution code is not duplicated:
    - if `deal is None`, call `self.ledger.create_unknown(tag, ticker, direction, fact.timeframe)`;
    - then send `pending change` to `_change`, `pending cancel` to `_cancel`, `partial take` to `_take` and `take-level change` to `_move_takes`.
    - Do not check `state`.
  - Every other action class still raises `NotImplementedError`, and the entry-class path is unchanged.

- [ ] **Implement `_take` (partial take and the take closed by hand)** (depends on Extend `_step_one` dispatch with the take classes)
  Files: `src/analyst/domain/channel/engine.py`
  1. **Roles.** Every fact level must have role `take`; any other role raises `NotImplementedError`.
  2. **Size.** `size = fact.size`, with no fallback to `position` and no mark.
  3. **Take closed by hand** (`fact.execution_kind == "market"` and `not fact.levels`, O9):
     - Call `consumed = deal.make_take()`.
     - If `consumed` is not `None`, the levels are:
       - `Level("cancelled take", consumed.price, consumed.share, consumed.share_base)`;
       - then `Level("take", None, consumed.share, consumed.share_base)`.
     - If `consumed` is `None`, the levels are one `Level("take", None, None, None)`, plus an own `Uncertainty("levels", "the deal holds no known take to cancel")` (Deal meaning, Tags with no open deal).
  4. **Ordinary partial take.**
     - `levels = _split_takes(fact.levels)`. Shares stay `Fraction`, and a stated share keeps its base: `position`, `remainder` or `divided take` (O2, O13, O14).
     - Call `deal.make_take()` and ignore its return value, so the ledger's first take leaves `takes` when there is one.
  5. **Result.** `Result(deal=deal.tag, deals=(), action_class="partial take", source/message_id/time from the fact, levels, execution_kind=fact.execution_kind, stop=None, size, uncertainty=_merge_uncertainty(fact.gaps, own), redundant_close=False)`.

- [ ] **Implement `_move_takes` (take-level change)** (depends on Implement `_take` (partial take and the take closed by hand))
  Files: `src/analyst/domain/channel/engine.py`
  1. **Roles.** Every fact level must have role `take`; any other role raises `NotImplementedError`.
  2. **Takes.** `takes = _split_takes(fact.levels)`. Prices come from the fact (O8). A divided take's halves arrive from the profile as `Fraction(1, 2)` on base `divided take` and are kept as stated (O13a). Levels with no share take equal shares of the position on base `position` (O13).
  3. **Ledger.** Call `deal.restate(takes, None)`. The new levels replace the earlier `takes` entirely and are never appended, which covers a moved take, a divided take and takes set after «без тейка» (O3). It does not set `first_take_made`.
  4. **Result.** `Result(deal=deal.tag, deals=(), action_class="take-level change", source/message_id/time from the fact, levels=takes, execution_kind=None, stop=None, size=None, uncertainty=_merge_uncertainty(fact.gaps, ()), redundant_close=False)`.

### Tests

- [ ] **Write `tests/test_deal_engine_takes.py`** (depends on Implement `_move_takes` (take-level change))
  Files: `tests/test_deal_engine_takes.py`
  - Follow `tests/test_deal_engine_pendings.py`: typed for strict Pyright, local `make_fact`, `take_level` and `step_one` helpers, an aware `TIME`.
  - Let `make_fact` take an `execution_kind` argument.
  - Build every state through `DealEngine.step` only, and never mutate the ledger directly.
  - Each test's docstring cites the ruling it pins.
  - Compare shares to `Fraction` values exactly; never compare to floats.
  
  The cases:
  1. **Equal shares.** A `partial take` with two take levels and no share gives `Fraction(1, 2)` each on base `position`. With three levels it gives `Fraction(1, 3)` each, and the shares sum to exactly 1 (O13).
  2. **Stated shares.**
     - A take level stating `Fraction(1, 3)` on base `position` is kept as stated (O2, O14).
     - A take level stating `Fraction(1, 2)` on base `remainder` is kept with base `remainder` (Deal meaning, Takes).
  3. **Divided take.** A market entry with one take, then a `take-level change` with two levels of `Fraction(1, 2)` on base `divided take`:
     - the result and the ledger's `takes` hold the two halves with that base;
     - the earlier take is gone (O13a).
  4. **Take closed by hand.** A market entry with two takes at different prices, then a `partial take` with `execution_kind="market"` and no levels:
     - the result's levels are `cancelled take` (first price, share `Fraction(1, 2)`, base `position`), then `take` (price `None`, the same share and base);
     - `execution_kind == "market"`;
     - the ledger's `takes` hold only the second take (O9).
  5. **Take closed by hand with no takes.** An entry announced «без тейка», then a take closed by hand:
     - one `take` level with no price and no share;
     - an uncertainty on `levels`;
     - `first_take_made` is true.
  6. **Takes set after «без тейка».** A `take-level change` after an entry with no takes fills the ledger's `takes`, with equal shares on base `position`. The result has no execution kind, no stop and no size (O3).
  7. **Moved take.** A market entry with take 100, then a `take-level change` to 105:
     - the ledger's `takes` hold only 105;
     - a later take closed by hand cancels 105, not 100 (O8).
  8. **Size.** A `partial take` with `size=Decimal("2")` carries size 2. Without a stated size, its `size` is `None`.
  9. **`first_take_made`.** False after the entry, true after the first `partial take`, still true after the second. Each ordinary partial take removes one level from the ledger's `takes`.
  10. **Take closed by hand after a pending change.** A `deferred entry` with a take, then a `pending change` that states no take levels, then a take closed by hand. The result cancels the take the ledger held before the change, with its price and share (O9, and 0010's Contact).
  
  Then run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. All must pass, and `tests/test_deal_engine_entries.py` and `tests/test_deal_engine_pendings.py` must still pass unchanged.