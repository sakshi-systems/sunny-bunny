# Interpret partial takes

## Now

*Interpret pending cancels* has landed ([0024](0024-interpret-pending-cancels.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**) and the entry and pending rows. `rows/takes.py` does not exist, and a take wording yields no fact. The engine's `_take` consumes one ledger take per take level of a `partial take` fact, keeps a stated share with its base, and executes a take closed by hand when the fact has execution kind `market` and no levels ([0017](0017-consume-one-take-per-take-level.md)).

[Takes](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows, and [Takes](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning the share rules and the take closed by hand.

## After

**Rows.** `rows/takes.py` holds action rows with reference `"tag"` that build `partial take` with no size and no stop, and two qualifier rows. A take level is `Level(role="take", price, share, share_base)`, the share a `Fraction`.

- «закрыл ⟨N⟩/⟨M⟩ позы», «закрыл ⟨N⟩/⟨M⟩» and «закрыл еще ⟨N⟩/⟨M⟩»: one take level with share `Fraction(N, M)` on base `position` and no price.
- «закрыл ⟨P⟩% позы» and «по этой покупке на ⟨N⟩ СП закрываю ⟨P⟩% позы»: one take level with share `Fraction(P, 100)` on base `position`; the ⟨N⟩ СП of the second row names the purchase and gives the take no size.
- «закрыл треть», «закрыл еще треть» and «зафиксировал треть»: share 1/3 on base `position`; «закрыл половину»: share 1/2 on base `position`.
- «закрыл половину остатка» and «закрыл ещё половину остатка»: share 1/2 on base `remainder`.
- Each row above builds execution kind `not stated` and a gap on `execution kind` (`EXECUTION_KIND_NOT_STATED`).
- «первый тейк закрыл вручную» builds no levels and execution kind `market`, with no gap.
- The qualifier «по ⟨price⟩» gives the take level of a `partial take` in its line the price `Decimal(price)`. The qualifier «по текущим» gives a `partial take` in its line execution kind `market` and removes its gap on `execution kind`.

**Tests.** `tests/test_profile_takes.py`, at the reading layer, because every case message that holds a take also holds a clause of a later task; each case result of class `partial take` is compared through the oracle, and each test cites the ruling it pins. The cases:

- 8702 reads a `partial take` with share 2/3 on `position`, price 97000, and the gap on `execution kind`;
- 9111 and 8936 read shares 2/3 and 4/5 on `position`, 8936 with no size, asserted by hand;
- 9227 and 9087 read share 1/3, and 8948 reads share 1/2 on `remainder`;
- 8776 reads a `partial take` with kind `market` and no levels;
- hand-built «закрыл 25% позы» reads share 1/4, and «закрыл половину остатка» reads base `remainder` where «закрыл половину» alone reads base `position`.

`tests/profile_expectations.py` gains the literals of the rows «закрыл ⟨N⟩/⟨M⟩», «закрыл еще ⟨N⟩/⟨M⟩», «закрыл ⟨P⟩% позы», «закрыл еще треть», «закрыл половину», «закрыл половину остатка» and «по текущим», and `tests/test_profile_cited.py` checks them at the export messages the table cites.

**Rulings.**

- `### O2 — Shares`
- `### O9 — «первый тейк закрыл вручную»`
- `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A share keeps its stated base: «остатка» turns base `position` into `remainder`, and a fact that writes `position` reads half of the remainder as half of the position.
- The longer wording applies: «закрыл половину остатка» over «закрыл половину», and the row of 8936 over the qualifier «на ⟨N⟩ СП», else the purchase's size becomes the take's size.
- A `Fraction` built from `P / 100` as a float is not exact; `Fraction(P, 100)` keeps 25% as 1/4.
- A take level with a stated share and no price pairs with the ledger's take in the engine and keeps the stated share; a fact that adds a share the message does not state replaces the ledger's.
- «по ⟨price⟩» also reaches a `final exit` in its line; the exit reading is a later task.
