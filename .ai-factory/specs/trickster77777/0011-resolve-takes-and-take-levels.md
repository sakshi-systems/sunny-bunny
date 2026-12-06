# Resolve takes and take levels

## Now

*Change and cancel pendings* has landed on top of *Open deals from entry facts* ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `step` handles `market entry`, `deferred entry`, `entry`, `pending change` and `pending cancel`; a `Deal` holds its `takes` as a list of `Level`, set by an entry or a change; `partial take` and `take-level change` facts raise `NotImplementedError`.

[Takes](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states the share rules and the manual close; the result's shape is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

## After

**Deal.** A `Deal` gains `first_take_made` (`bool`, starting false), whether the ledger has seen a take for it.

**Partial take.** `step` handles `partial take` on a tag reference.

- The result's levels are the fact's take levels with role `take`. A level that states a share keeps it with its base (`position`, `remainder` or `divided take`); a level that states none takes an equal share of the position on base `position` (O13). Shares are `Fraction`: a stated «треть» is `Fraction(1, 3)` on its stated base (O2), and the share of a level against the remainder stays a share of the remainder ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Takes).
- The result's execution kind is the fact's. Its size is the fact's size where the fact states one, else it carries none.
- The take consumes the ledger's first take: it leaves `takes`, when `takes` holds one, and the deal counts the take.

**Take closed by hand.** A `partial take` fact with execution kind `market`, no take level and no stated share is the first take closed by hand (O9).

- The result lists the ledger's first take as role `cancelled take`, with its price, share and base from the ledger, and then a level with role `take` and the same share and base, with no price.
- The ledger's first take leaves `takes`, and the deal counts the take.
- A deal whose `takes` are empty has no take to cancel: the result lists one `take` level without share or price, and an uncertainty on `levels`.

**Take-level change.** `step` handles `take-level change` on a tag reference.

- The fact's take levels are the deal's takes after the change: the ledger's `takes` become those levels (O8), which covers a moved take, a divided take and takes set after an announcement «без тейка» (O3). The price comes from the fact.
- The result's levels are those take levels. A level that states a share keeps it with its base; for a divided take the profile states each half as `Fraction(1, 2)` on base `divided take` (O13a). Levels that state no share take equal shares of the position on base `position` (O13).
- The result carries no execution kind, no stop and no size.

**Tests.** `tests/test_deal_engine_takes.py`, on hand-built facts, each citing the ruling it pins. The cases:

- equal shares for two and for three take levels, as exact fractions;
- a stated share of 1/3 of the position, and a stated share of 1/2 of the remainder, kept with their bases;
- a divided take, whose two halves are `Fraction(1, 2)` each on base `divided take`;
- a take closed by hand, whose result lists the cancelled take with the ledger's price and share and a `take` without a price, with the next take left in `takes`;
- a take closed by hand on a deal with no takes, marking `levels`;
- a `take-level change` after a deal announced «без тейка», filling `takes`;
- a `take-level change` replacing the price of an earlier take in `takes`;
- the size of a `partial take` carried where the fact states it and absent where it does not;
- `first_take_made` false before a take and true after the first and after the second;
- a take closed by hand after a `pending change` that stated no take levels cancels the take the ledger held before the change.

**Rulings.**

- `### O2 — Shares`
- `### O3 — БУ and negation scope`
- `### O8 — Prices`
- `### O9 — «первый тейк закрыл вручную»`
- `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`
- `### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)`
- `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A share in floats (`0.333…`) fails the exact comparison of the case set; a `Fraction` built from text keeps it.
- A share against the remainder and a share against the position print alike and differ in base; the base travels with the share and is not rewritten by the engine.
- A moved take replaces the earlier level, and a result that appends the new level leaves the old one live in `takes`, so a later take closed by hand cancels the old price.
- The take closed by hand arrives as a fact with no levels; reading it as an empty take drops the cancel and the market take.
- `first_take_made` is the state the stop tasks read, so a take that is not counted leaves the automatic move to breakeven unfired.
