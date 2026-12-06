# Plan: 3.8 — Take the share of the consumed take

## Context
A `partial take` that does not state its share currently splits evenly over the fact's own take levels. With three held takes and one price-only level, it reports share 1 on `position`. This task changes that rule. An unstated level takes the share and base of the ledger take that `make_take` consumes. The even split over the fact's levels applies only when the ledger holds no take. The two "is not handled yet" `NotImplementedError` messages change to "is not part of the fact contract". This follows [Takes](../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning and owner rulings O2 and O13 in `reference/telegram-signals/owner-answers.md`.

What I checked in the code:
- Every ledger take has a share. Takes enter the ledger only through `_split_takes`, from `_open`, the pending change and `_move_takes`, and `_split_takes` always fills the share and base.
- Only two messages end "is not handled yet", both in `engine.py`: the `HANDLED_CLASSES` guard in `_step_one` and the final `raise` of the per-tag dispatch. The other `NotImplementedError` messages, such as "is not handled on a partial take" and "is not handled on a bulk reference", keep their text. No test asserts either message text.

Out of scope: a partial take consumes exactly one held take, however many levels it has. Whether a fact with several levels should consume one held take per level is a question for the governing spec, not this task.

## Settings
- Testing: yes (the contract line names the tests, in `tests/test_deal_engine_takes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Engine

- [ ] **Take the consumed take's share in `_take`**
  Files: `src/analyst/domain/channel/engine.py`
  Change the levels branch of `DealEngine._take`, the `else` after the take closed by hand, which today runs `levels = _split_takes(fact.levels)` and then `deal.make_take()`:
  - Call `consumed = deal.make_take()` first. Read the share from this return value, not from `deal.takes` after the call, which would give the next take's share.
  - If `consumed` is not `None`, rebuild the levels in order. A level whose `share` is `None` becomes `replace(level, share=consumed.share, share_base=consumed.share_base)`, keeping its own price and role. A level that states a share stays as it is, base included. Do not rewrite the consumed base, so a ledger take on base `remainder` reports `remainder`.
  - If `consumed` is `None`, keep `_split_takes(fact.levels)`: an even split on base `position`, with stated shares kept.
  - Leave the take closed by hand (market with no levels) exactly as it is, including its "cancelled take" level and price and its uncertainty when no take is held.
  - Leave `_split_takes` unchanged. `_open`, the pending change and `_move_takes` still use it.

- [ ] **Rename the "is not handled yet" messages**
  Files: `src/analyst/domain/channel/engine.py`
  Change the two f-strings `f"action class {fact.action_class!r} is not handled yet"` to end in `is not part of the fact contract`. One is the `HANDLED_CLASSES` guard in `_step_one`. The other is the final `raise` of the per-tag dispatch after the `breakeven suppression` branch. Do not change any other `NotImplementedError` message.

### Tests

- [ ] **Pin the consumed-take share and base in the take tests** (depends on Take the consumed take's share in `_take`)
  Files: `tests/test_deal_engine_takes.py`
  Use the module's helpers: `market_entry`, `make_fact`, `take_level`, `step_one`, `held_takes`. Each docstring names the ruling it pins, in the file's style ("O2", "O13", "Deal meaning (Takes)").
  - **Add a test for three held takes and one price-only level.** Run `market_entry(engine, "110", "120", "130")`, then a `partial take` with `(take_level("110"),)`. The result's `[(lv.share, lv.share_base) for lv in result.levels]` equals `[(Fraction(1, 3), "position")]`, and `held_takes(engine)` has two takes at prices 120 and 130. Cite O13 and Deal meaning (Takes).
  - **Add a test that the consumed base carries over** (required). Run `market_entry(engine)`. Then run a `take-level change` with `(take_level("110", Fraction(1, 2), "remainder"),)`, after which the ledger holds one take of 1/2 on `remainder`. Then run a `partial take` with `(take_level("110"),)`. The result's levels equal `[(Fraction(1, 2), "remainder")]`, and `held_takes(engine)` is empty. Cite Deal meaning (Takes) and O2. This is the only case that fails if the implementation writes `"position"` or reuses `_split_takes`' base instead of the consumed take's base.
  - **Rewrite `test_partial_take_splits_shares_equally` as the no-ledger-take case.** Its first step currently expects 1/2 per level against three held takes, which the new rule would give as 1/3. Open with `market_entry(engine)`, which holds no takes. A two-level fact then gives `[(Fraction(1, 2), "position")] * 2`, and a later three-level fact gives `Fraction(1, 3)` each, summing to exactly 1. Cite O13 and Deal meaning (Takes).
  - **Keep `test_partial_take_keeps_stated_shares`** (O2) for the stated-share case. Its assertions do not change.
  - **Keep `test_take_closed_by_hand_cancels_first_take` and `test_take_closed_by_hand_after_pending_change`** for the take closed by hand. Their assertions do not change.
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. Confirm the other engine test files (`test_deal_engine_reused_tags.py`, `_exits.py`, `_stops.py`, `_lifecycle.py`, `_binding.py`) still pass. Their partial takes either state a share or are closed by hand, so they should be unaffected.