# Take the share of the consumed take

## Now

*Bind replies and bulk selectors* has landed ([0015](0015-bind-replies-and-bulk-selectors.md)) on top of *Resolve takes and take levels* ([0011](0011-resolve-takes-and-take-levels.md)). A `partial take` fact with take levels gives each level that states no share an equal share of the fact's take levels on base `position`, whatever the deal's `takes` hold, and the take consumes the ledger's first take afterwards. With three held takes and one price-only take level the result carries share 1 on `position`. A take closed by hand already reports the share and base of the consumed take.

A `NotImplementedError` of the engine whose message ends "is not handled yet" promises a handler that no later task adds.

[Takes](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states the share a partial take with no stated share takes; [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the fact contract the messages name.

## After

**Partial take with levels.** The take consumes the ledger's first take, and a level of the fact that states no share takes the share and base of the consumed take. With no ledger take, the levels that state no share split equally on base `position`, as before. A level that states a share keeps it with its stated base.

**Take closed by hand.** Unchanged: the result lists the consumed take as `cancelled take` and a `take` with its share and base and no price.

**Messages.** A `NotImplementedError` message that ends "is not handled yet" ends "is not part of the fact contract". The other messages keep their text.

**Tests.** `tests/test_deal_engine_takes.py`, on hand-built facts, each citing the ruling it pins. The cases:

- three held takes and a fact with one price-only take level give share 1/3 on `position`;
- a stated share is kept with its base;
- a deal with no ledger takes keeps the equal split of the fact's levels;
- a take closed by hand is unchanged.

**Rulings.**

- `### O2 — Shares`
- `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A share of 1 on the first of three takes reports the whole position closed, and the later takes then report shares that sum past it; the consumed take's share keeps the ledger's split.
- The base travels with the share: a consumed take held on the remainder keeps base `remainder` on the result, and the engine does not rewrite it.
- The consumed take is the one `make_take` returns, so the share read from the fact's own levels, or from the ledger after the consumption, gives the earlier split or the next take's share.
- A take closed by hand already reads the consumed take, and a change that rewrites that read breaks the cancelled take's price.
