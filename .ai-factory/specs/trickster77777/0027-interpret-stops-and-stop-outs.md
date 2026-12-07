# Interpret stops and stop-outs

## Now

*Interpret take-level changes* has landed ([0026](0026-interpret-take-level-changes.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**). `rows/stops.py` does not exist, and a stop wording yields no fact. `compile_wording` reads a wording's words as written. The engine handles `stop set`, `stop move to breakeven`, `breakeven suppression` and `stop-out` ([0012](0012-move-and-hold-the-stop.md), [0013](0013-close-deals.md)), and a `ReplyReference` resolves through the message record.

In 8702, 8776, 8936, 9087, 9111 and 9227 the stop wording stands on a line that opens with no tag, and it takes the carried tag of [0021](0021-interpret-deferred-entries.md) (**Shared pins**, Tag), which [0031](0031-carry-a-lines-tag-to-the-tagless-lines-below-it.md) lands in the reader.

[Stops](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows and the aliases, and [Stops](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning the stop kinds and the stop that a stop-out reports.

## After

**Aliases.** `compile_wording` reads the word «стоп» of a wording as «стоп» or «СЛ», and the word «БУ» as «БУ» or «ГП». A row's `aliases` carries «Стоп в БУ пока что НЕ» for the row «Без БУ» (O3, O4).

**Rows.** `rows/stops.py` holds action rows that build no execution kind and no size.

- «Стоп в БУ» (reference `"tag"`): `stop move to breakeven` with `FactStop(kind="breakeven", level=None)`; «Стоп в БУ, на ⟨price⟩»: the same with `level=Decimal(price)`.
- «БУ на ⟨price⟩ имеется ввиду» (reference `"reply"`): `stop set` with `FactStop(kind="breakeven", level=Decimal(price))`, on `ReplyReference(message_id=observation.reply_to)`.
- «Без БУ», «Без БУ пока что», «Без БУ пока» and «Пока что без БУ» (reference `"tag"`): `breakeven suppression` with no stop.
- «оставшаяся треть вылетела в БУ» and «эта также спустя долгое время наконец-то вышла в ноль» (reference `"tag"`): `stop-out` with no stop and one level, `Level(role="exit", price=None, share=1, share_base="remainder")`.

The profile emits no `FactStop` of kind `none` in any fact.

**Tests.** `tests/test_profile_stops.py`, each citing the ruling it pins. The cases:

- 8702, 8776, 9087, 9111 and 9227 yield through `interpret` their stop facts beside their take facts, in the message's order: `stop move to breakeven` with no level for 8702, 8776 and 9111, `breakeven suppression` for 9087 and 9227;
- 8936 yields a `stop move to breakeven` with level 64330, and 8703 a `stop set` on the reply reference with level 86230;
- 9090 and 9274 yield one `stop-out` each;
- hand-built «СЛ в БУ» and «Стоп в ГП» read as «Стоп в БУ», and «Стоп в БУ пока что НЕ» as «Без БУ»;
- no fact of these messages carries a `FactStop` of kind `none`.

`tests/profile_expectations.py` gains the literals of the rows «Без БУ пока что», «Без БУ пока» and «Пока что без БУ», and `tests/test_profile_cited.py` checks them at the export messages the table cites.

**Rulings.**

- `### O3 — БУ and negation scope`
- `### O4 — Vocabulary absent from the sample`
- `### O15 — «вышла в ноль» (2026-11-30, point 2)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- «Без БУ» is a prefix of «Без БУ пока что», and the longer wording applies; else «пока что» is a clause no row accounts for and the message is `outside the vocabulary`.
- The engine reads a stop-out's stop from the ledger, so a stop-out fact that states a stop is read for a stop the broker no longer holds after the automatic move.
- A `stop move to breakeven` fact with a level keeps the level; a fact that writes the entry price for a silent level states what the message does not.
- The word «стоп» inside another wording is read through the alias too, and a row whose wording holds it matches «СЛ» in its place.
- A reply reference resolves only where the replied message concerned one deal; a fact built from a `reply_to` that is `None` has no reference, and the row takes no part.
