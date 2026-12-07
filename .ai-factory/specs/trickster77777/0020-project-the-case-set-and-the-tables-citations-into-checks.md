# Project the case set and the table's citations into checks

## Now

*Declare the profile port and yield the outcomes* has landed ([0019](0019-declare-the-profile-port-and-yield-the-outcomes.md), **Shared pins**). `TradersTeamProfile.interpret` yields outcomes only, and `compile_wording` compiles a docs wording. `reference/telegram-signals/cases/` holds the case files and `tests/test_saved_export_reader.py` reads the export through `SavedExportReader`. No test reads a case file or the `Messages` column of the docs table, and a case holds no fact.

[What a case records](../../../docs/workloads/telegram-signals-case-set.md) states the compared fields and the closed values of a case, and [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) states the table whose `Messages` column cites case messages first and, after the word `export`, export messages.

## After

**Case reader.** `tests/profile_oracle.py` reads every case file under `reference/telegram-signals/cases/` into messages: the id, the outcome, and for a signal its results, each with `action_class`, `deal`, `levels` (`role`, `price`, `share`, `share_base`), `execution_kind`, `stop` (`kind`, `timeframe`, `level`), `size` and the elements of its uncertainty. Prices and sizes are `Decimal` and shares `Fraction`, built from the file's text, so `"706.70"` equals `706.7`.

**Pairing.** The facts a profile yields for a message pair with the case's results by action class: the k-th fact of a class pairs with the k-th result of that class. A fact with no partner fails.

**Comparison.** A paired fact is compared with its result element by element under the gap-aware rule of [0019](0019-declare-the-profile-port-and-yield-the-outcomes.md) (*Checks of the profile*).

- The action class is equal.
- A tag reference's `tag` equals the result's `deal`; a reply reference's `message_id` equals the observation's `reply_to`; a bulk reference is not compared, because a bulk result names no deal.
- The execution kind is equal, an absent value being `None`, unless the fact lists a gap on `execution kind`, which skips it.
- The size is equal where the fact states one.
- The fact's levels are compared in order with the result's levels of the same role; the roles `cancelled entry` and `cancelled take` of a result are never compared. A price is compared where the fact's level states one, and a share and its base where it states a share. A result with no level to pair with a stated level fails.
- A stop is compared where the fact states one and lists no gap on `stop`: its kind equals the result's, and its level where the fact states one.

**Outcomes.** A case outcome of `no signal` or `not processed` compares the `Outcome`'s kind, reason, `source`, `message_id` and `time`.

**Docs table reader.** The reader returns, for each row of the table sections Announcements, Add-ons and pendings, Takes, Stops, Exits and Outcomes without a fact whose wording is quoted, the wording with its slots, the case ids before the word `export` and the export ids after it.

**Expectation registry.** `tests/profile_expectations.py` holds `EXPECTED`, a mapping from a docs wording to an `Expectation`: the `ExpectedFact` the row's wording states (action class, execution kind, size, levels with role, price, share and base, stop kind and level, the elements of its gaps) and the export ids at which the row gives no fact. The expected values are literals written from the docs table, never read from the code's rows. Each family task adds the rows it lands that cite export messages.

**Tests.** `tests/test_profile_oracle.py`, each citing the rule it pins. The cases:

- every id the table cites exists in the export, and the cited message carries the row's wording by `compile_wording`;
- every case message id exists in the export, and each signal result reads into the closed values of the Result contract;
- a stated price that disagrees with the result fails, and the same fact with a gap on `levels` and no price passes;
- a fact whose execution kind `not stated` carries a gap on `execution kind` passes against a case result `market`, and without the gap fails;
- a size the fact does not state is not compared, and a stated size that disagrees fails;
- a fact with no partner result fails;
- a stop of kind `breakeven` stated with a level that disagrees fails, and a fact with no stop passes against any result stop.

**Rulings.**

- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A case result's `levels` mix what the text states with what the engine derives: the split shares of entry levels, the `cancelled` roles and the ledger's take of a take closed by hand. The comparison reads a level only where the fact states it, so a fact that omits a stated level passes; the literals of the registry and the whole-message assertions of the family tasks hold the omission.
- The `deal` of a reply-bound result is the engine's resolution of the reply, and a bulk result names no deal; both are asserted by hand where the fact is built.
- The table's `Messages` cell lists case ids first and export ids after `export`, and a cell with a semicolon between the two lists reads the same.
- A text value compares by number: `"1/2"` and `Fraction(1, 2)` are one share, and `"3"` and `Decimal(3)` one size.
- The registry's literals are the independent half of the export check; values copied from a row of the code make the check agree with the code whatever the code does.
