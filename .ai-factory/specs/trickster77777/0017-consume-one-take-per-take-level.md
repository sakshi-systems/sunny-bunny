# Consume one take per take level

## Now

*Take the share of the consumed take* has landed ([0016](0016-take-the-share-of-the-consumed-take.md)) on top of *Resolve takes and take levels* ([0011](0011-resolve-takes-and-take-levels.md)). A `partial take` fact with take levels calls `make_take` once, whatever its level count. Every level that states no share takes the share and base of that one consumed take, and one take leaves `takes`. Two price-only levels against three held takes report the first take's share on both levels and leave two takes held. With no held take, the levels that state no share split equally on base `position`. A take closed by hand calls `make_take` once for its one `take` level.

[Takes](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states that a partial take consumes one ledger take per take level.

## After

**Partial take with levels.** The take calls `make_take` once per take level, in the order of the fact's levels, and pairs each level with the take it consumes.

- A level that states no share takes the share and base of its paired take.
- A level that states a share keeps it with its stated base, and its paired take is still consumed.
- A level beyond the held takes consumes nothing, and the levels beyond split equally among themselves, each with share 1 over their count on base `position`.

**Take closed by hand.** Unchanged: the result lists the consumed take as `cancelled take` and a `take` with its share and base and no price.

**Tests.** `tests/test_deal_engine_takes.py`, on hand-built facts, each citing the ruling it pins. The cases:

- two price-only levels against three held takes give 1/3 each and leave one held take;
- two levels against one held take give the first level that take's share, and the second level the equal split of the levels beyond;
- a take closed by hand, a `cancelled take` plus one `take` level, is unchanged;
- a stated share is kept and still consumes its take.

**Rulings.**

- `### O2 — Shares`
- `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A level with a stated share still consumes its paired take, and a pairing that skips it leaves a take held that the fact made, so a later take closed by hand cancels the wrong price.
- The levels beyond the held takes split among themselves, and a split over all the fact's levels reports shares that sum past the position.
- `first_take_made` turns true on the fact's first consumption, so a fact with several levels counts one first take, not one per level.
- A take closed by hand reads one take, and a change that makes it consume per level breaks the cancelled take's price.
