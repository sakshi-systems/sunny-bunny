I've read the task spec, the engine code and the current take tests; here is the plan.

# Plan: Consume one take per take level

## Context
When a `partial take` fact lists several take levels, `DealEngine._take` calls `Deal.make_take` only once. Every level without a stated share then gets that single take's share, and only one ledger take is removed. This task makes `_take` consume one ledger take per level, in order, and pair each level with the take it consumed. This matches "Takes" in Deal meaning in `docs/workloads/telegram-signals.md` and the spec `.ai-factory/specs/trickster77777/0017-consume-one-take-per-take-level.md` (rulings O2 and O13 in `reference/telegram-signals/owner-answers.md`).

Assumptions:
- A level beyond the held takes that states a share keeps that share. It still counts in the equal split, which is `_split_takes` applied to the beyond levels only. This matches how `_split_takes` counts levels today.
- A non-market `partial take` with no levels is not covered by the spec. It keeps today's behaviour: one `make_take` call and empty levels, so the first take is still counted.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_takes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Engine

- [ ] **Consume one take per level in `_take`**
  Files: `src/analyst/domain/channel/engine.py`
  Change only the non-market branch of `DealEngine._take`. Leave the take-closed-by-hand branch (`fact.execution_kind == "market" and not fact.levels`) exactly as it is: one `make_take`, then a `cancelled take` level plus a `take` level with no price.
  1. Walk `fact.levels` in order and call `deal.make_take()` once for each level, including levels that state a share. A level with a stated share still removes its paired take, so a later take closed by hand cancels the right price.
  2. Pair each level with the take its call returned:
     - Paired take returned and the level has no share: `replace(level, share=consumed.share, share_base=consumed.share_base)`.
     - Level states a share: keep it unchanged, with its stated base.
     - Call returned `None`: the level is "beyond" the held takes. Collect it.
  3. Give the beyond levels `_split_takes(beyond)` (share 1/len(beyond) on `position` where unstated). Then write them back into their original positions so the output order matches `fact.levels`. Do not split over all of the fact's levels; that would report shares summing past the position.
  4. If `fact.levels` is empty in this branch, keep the single `deal.make_take()` call (see Context).
  `Deal.make_take` sets `first_take_made` on every call. Because `_first_take_this_step` compares against `_taken_before`, which is refreshed per message, a fact with several levels still counts as one first take and the breakeven move happens once. No change to `deals.py` is needed. Keep the result construction (`Result(...)`) unchanged.

### Tests

- [ ] **Pin per-level consumption** (depends on Consume one take per level in `_take`)
  Files: `tests/test_deal_engine_takes.py`
  Use the existing helpers (`market_entry`, `make_fact`, `take_level`, `step_one`, `held_takes`). Each docstring cites its ruling (O2 / O13, Deal meaning (Takes)), in the style of the existing tests. Add:
  - Two price-only levels against three held takes (`market_entry(engine, "110", "120", "130")`): both levels get `(1/3, "position")`, and `held_takes` is just `[130]`.
  - Two price-only levels against one held take: set it up with `take-level change` to `take_level("110", Fraction(1, 2), "remainder")`, as `test_partial_take_carries_consumed_take_base` does. The first level gets `(1/2, "remainder")`, the second gets `(1, "position")` (the beyond split over one level), and no take is left held.
  - A stated share still consumes its take: with three held takes, a fact of `take_level("110", Fraction(1, 4), "position")` plus a price-only level gives `(1/4, "position")` and `(1/3, "position")`, and `held_takes` is `[130]`.
  - A take closed by hand is unchanged: two held takes, a `partial take` with no levels and `execution_kind="market"` gives `cancelled take` at 110 plus one `take` with no price, and one held take remains. Extend `test_take_closed_by_hand_cancels_first_take` with the held-takes check if it doesn't already cover it, rather than adding a duplicate.
  The existing single-level tests (`test_partial_take_takes_consumed_take_share`, `test_partial_take_splits_shares_equally_without_held_take`, `test_partial_take_keeps_stated_shares`, `test_first_take_made_and_takes_consumed`) should pass unchanged. Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`.