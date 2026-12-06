# Plan: 3.2 — Change and cancel pendings

## Context
Extend `DealEngine.step` to handle `pending change` and `pending cancel` by tag:
- A `pending change` cancels the deal's live pendings and places new ones as a limit order. The cancelled levels come from the ledger.
- A `pending cancel` cancels the levels the fact names, or all pendings when it names none.
- When a cancel leaves a known deal with no pendings and no entries, the deal closes.

Spec: `.ai-factory/specs/trickster77777/0010-change-and-cancel-pendings.md`. It inherits the Shared pins and Opening rules of `0009-open-deals-from-entry-facts.md`. Behavior comes from `docs/workloads/telegram-signals.md` (Deal meaning: Changes and cancels, Tags with no open deal; Result contract) and rulings O17, O18, O22, O23 and O24.

Assumptions, for points the spec does not settle:
- **Change fact levels.** In a `pending change` fact, levels with role `entry` or `placed entry` are the placement and `take` levels are takes. A change fact does not carry its cancelled levels, because the ledger supplies them. Any other role, including `cancelled entry`, raises `NotImplementedError`, as `_open` already does.
- **Cancel fact levels.** In a `pending cancel` fact, levels with role `entry` or `cancelled entry` name the prices to cancel. Any other role raises `NotImplementedError`.
- **What a cancel names.**
  - A cancel "names no level" only when `fact.levels` is empty, and then it cancels all pendings.
  - A named level whose `price` is `None` names nothing and adds an own `Uncertainty("levels", ...)`. So a fact whose named levels are all unpriced cancels nothing; it does not cancel all.
  - A named price that matches no live pending cancels nothing and adds no mark.
- **Close rule (O22).** A cancel closes the deal only when all of these hold:
  - it removed at least one pending;
  - the deal now has no `pendings` and no `entries`;
  - `prior_unknown` is false.
  
  A deal created from a non-entry fact never closes by cancel, even after a `pending change` gave it pendings. Its state before the export is unknown, and Deal meaning (Tags with no open deal) says the engine never guesses.
- **Closed deals.** A `pending change` or `pending cancel` acts on the ledger's deal for the tag, whatever its `state`. This matches the Now sections of 0013 and 0014: "a fact under the tag of a closed deal is handled as under an open one". A cancel on a deal already closed by cancel removes nothing and is a no-op on the ledger. A change on a closed record places pendings on it; 3.6's resolution later replaces that path. The tension with 0013's "a closed deal holds no live `pendings`" belongs to 0013 and 0014, and this plan does not decide it.
- **Other references.** A reference that is not a `TagReference` still raises `NotImplementedError`; 3.7 owns it.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_pendings.py`)
- Logging: minimal
- Docs: no

## Tasks

### Ledger transitions

- [ ] **Deal and ledger transitions for pendings**
  Files: `src/analyst/domain/channel/deals.py`
  0009's **Transitions** pin says the deal or the ledger owns its transitions. Add these, one method each with no alternatives:
  - **`DealLedger.create_unknown(tag, ticker, direction, timeframe) -> Deal`.** Registers a deal with `state="open"`, `prior_unknown=True`, `position=None`, `stop=None` and empty `pendings`, `entries` and `takes`. Follow the pattern of `DealLedger.open`.
  - **`Deal.cancel_pendings(prices: Sequence[Decimal] | None) -> list[Level]`.** Pure removal; it never changes `state`.
    - With `None`, it removes and returns all `pendings`.
    - Otherwise it removes and returns the pendings whose `price` equals one of `prices`, in ledger order. Matching uses `Decimal` value equality, so `706.7 == 706.70`. A pending with `price` `None` never matches.
  - **`Deal.close_if_spent() -> None`.** The O22 close. It sets `state = "closed"` when `not self.prior_unknown`, `self.pendings` is empty and `self.entries` is empty. Only the cancel path calls it, and only after a cancel removed at least one pending. 3.7's bulk cancel can reuse it.
  - **`Deal.replace_pendings(placed: Sequence[Level]) -> None`.** Sets `pendings` to `list(placed)`. It replaces and never appends.
  - **`Deal.restate(takes: Sequence[Level] | None, stop: Stop | None) -> None`.**
    - A non-`None` `takes` replaces `self.takes`, and a non-`None` `stop` replaces `self.stop`.
    - `None` leaves the field as the ledger holds it.
    - It never touches `position` or `state`.

### Engine dispatch

- [ ] **Factor out the shared stop, take and uncertainty helpers** (depends on Deal and ledger transitions for pendings)
  Files: `src/analyst/domain/channel/engine.py`
  Move the logic now inline in `_open` into private helpers. Entry behavior must not change:
  - `_split_takes(levels) -> tuple[Level, ...]`. Each take with no stated share gets `Fraction(1, n)` on base `position`. A stated share stays as stated.
  - `_resolve_stop(fact_stop: FactStop | None, timeframe: str | None) -> tuple[Stop, list[Uncertainty]]`, with this exact behavior:
    - `None` or kind `none`: `Stop("none", None, None)` plus `Uncertainty("stop", "the channel gave no stop")`.
    - `triggered`: `Stop("triggered", timeframe, level)`, plus `Uncertainty("stop", "no stop timeframe was announced")` when `timeframe` is `None`.
    - `breakeven`: `Stop("breakeven", None, level)`.
  - `_merge_uncertainty(gaps, own) -> tuple[Uncertainty, ...]`. One item per element, keeping the first reason, with fact gaps first (O20).
  
  `_open` calls these helpers, passing `fact.timeframe` to `_resolve_stop`. `tests/test_deal_engine_entries.py` must still pass unchanged.

- [ ] **Extend `_step_one` dispatch for pendings** (depends on Factor out the shared stop, take and uncertainty helpers)
  Files: `src/analyst/domain/channel/engine.py`
  Restructure `_step_one`:
  1. A reference that is not a `TagReference` raises `NotImplementedError` (unchanged).
  2. `deal = self.ledger.get(reference.tag)`.
  3. Entry classes behave as now: they open on an unseen tag and raise `NotImplementedError` when the tag is held.
  4. For `pending change` / `pending cancel`:
     - if `deal is None`, call `self.ledger.create_unknown(tag, ticker, direction, fact.timeframe)`;
     - then call `_change(fact, deal)` or `_cancel(fact, deal)`.
     - Do not check `state`; see the Closed deals assumption.
  5. Any other action class raises `NotImplementedError` (unchanged).
  
  `step` already returns one entry per fact in order, so a message naming two deals gives two facts and two results.

- [ ] **Implement `_change` (pending change)** (depends on Extend `_step_one` dispatch for pendings)
  Files: `src/analyst/domain/channel/engine.py`
  1. **Roles.** Validate the fact's level roles: `entry`, `placed entry` and `take` are allowed, and anything else raises `NotImplementedError`.
  2. **Cancel.**
     - Note `had_none = not deal.pendings` before cancelling.
     - Call `removed = deal.cancel_pendings(None)`. Do not call `close_if_spent`: a change never closes a deal.
     - Map each removed pending to `Level("cancelled entry", pending.price, None, None)`, in ledger order.
     - If `had_none` and `deal.prior_unknown`, the cancelled levels are one `Level("cancelled entry", None, None, None)` plus an own `Uncertainty("levels", ...)`.
     - If `had_none` and the deal is known, there are no cancelled levels and no mark.
  3. **Place.** n placed levels become `Level("placed entry", price, Fraction(1, n), "size")` (O18). Store them with `deal.replace_pendings(placed)`.
  4. **Takes.** `takes = _split_takes(fact take levels)`.
  5. **Stop.**
     - Fact stop `None`: the result's stop is `None`.
     - Otherwise: `stop, own_stop = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)`.
  6. **Restate.** Call `deal.restate(takes if takes else None, stop)`, where `stop` is `None` when the fact stated none.
  7. **Size.** `fact.size`, else `deal.position`. When both are `None`, the size is `None` and an own `Uncertainty("size", ...)` is added. `position` is unchanged.
  8. **Result.**
     - `Result(deal=tag, deals=(), action_class="pending change", source/message_id/time from the fact, levels=cancelled + placed + takes, execution_kind="limit" (O17), stop, size, uncertainty=_merge_uncertainty(fact.gaps, own), redundant_close=False)`.

- [ ] **Implement `_cancel` (pending cancel)** (depends on Implement `_change` (pending change))
  Files: `src/analyst/domain/channel/engine.py`
  1. **Roles.** Validate the fact's level roles: `entry` and `cancelled entry` are allowed, and anything else raises `NotImplementedError`.
  2. **Prices.**
     - If `fact.levels` is empty, `prices = None` (O22, O23).
     - Otherwise build `prices: list[Decimal]` from the levels whose `price is not None`. This keeps strict Pyright clean.
     - If any named level has `price is None`, add an own `Uncertainty("levels", "a named pending has no price")` (O24: the text names the levels).
  3. **Unknown deal.** If `deal.prior_unknown` and `deal.pendings` is empty, add an own `Uncertainty("levels", ...)`; there is no known pending to cancel.
  4. **Cancel and close.** Call `removed = deal.cancel_pendings(prices)`. If `removed` is not empty, call `deal.close_if_spent()`.
  5. **Result.**
     - `Result(deal=tag, deals=(), action_class="pending cancel", source/message_id/time from the fact, levels=(), execution_kind="limit", stop=None, size=None, uncertainty=_merge_uncertainty(fact.gaps, own), redundant_close=False)`.

### Tests

- [ ] **Write `tests/test_deal_engine_pendings.py`** (depends on Implement `_cancel` (pending cancel))
  Files: `tests/test_deal_engine_pendings.py`
  - Follow the style of `tests/test_deal_engine_entries.py`: typed for strict Pyright, local `make_fact` and level helpers, an aware `TIME`.
  - Build every state through `DealEngine.step` only. Never mutate the ledger directly.
  - A non-entry fact on an unseen tag builds a "deal created from a non-entry fact".
  - Each test's docstring cites the ruling it pins.
  
  The cases:
  1. A `deferred entry` at two prices, then a `pending change` at two new prices. The result lists:
     - both original prices as `cancelled entry`, in order;
     - then two `placed entry` levels of share 1/2 on base `size`;
     - `execution_kind == "limit"` (O17, O18).
     
     After the change the deal's `state` is still `"open"`.
  2. A `pending change` that states takes and a stop:
     - the ledger's `pendings` are the placed levels, and `takes` and `stop` are replaced;
     - a second change lists only the first change's placed prices as cancelled;
     - the deal stays `"open"`.
  3. A `pending change` with no stop and no takes:
     - the result's `stop is None` and it has no take levels;
     - the ledger's `takes`, `stop` and `position` are unchanged.
  4. A `deferred entry` at `706.70` and `710`, a `pending cancel` naming `706.7`, then a `pending change`. The change lists only `710` as cancelled (O24, `Decimal` equality). The deal stayed `"open"` after the partial cancel.
  5. Cancelling all pendings, with two deals (O22, O23):
     - A deal opened by a `deferred entry`, then a `pending cancel` naming no level: its `state` is `"closed"`. The result has no levels, stop or size, and `execution_kind == "limit"`.
     - A deal opened by a `market entry`, then a `pending change` (no `cancelled entry` levels and no `levels` mark, since the pendings were empty and the deal is known), then a `pending cancel` naming no level: its `state` stays `"open"`.
  6. A `pending change` on an unseen tag:
     - gives one `cancelled entry` with `price is None` and an uncertainty on `levels`;
     - gives `size is None` with an uncertainty on `size`;
     - the ledger's deal has `prior_unknown` true.
  7. A `pending cancel` on an unseen tag marks `levels` and the deal stays `"open"`. A `pending change` then a `pending cancel` naming no level on such a deal also leaves it `"open"` (the close rule assumption).
  8. One `step` call with two `pending cancel` facts for two tags returns two results, each naming its own deal.
  9. A `pending change` with no size after a `deferred entry` sized 3 has size 3. A stated size overrides it.
  
  Then run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. All must pass, and `tests/test_deal_engine_entries.py` must still pass.