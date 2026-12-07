# Interpret final exits

## Now

*Interpret stops and stop-outs* has landed ([0027](0027-interpret-stops-and-stop-outs.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**). `rows/exits.py` does not exist, and a trader's exit wording yields no fact, whether it closes the position or its remainder. The qualifier «по ⟨price⟩» of `rows/takes.py` acts on a `partial take` and the qualifier «по текущим» on a `partial take`. The engine's `final exit` keeps the exit level the fact states with its share and base, and the execution kind of the fact ([0013](0013-close-deals.md)).

[Exits](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows, and [Exits and Stops](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning state what closes a deal, the trader who closes by hand and that the engine closes a deal only on what the channel states.

## After

**Rows.** `rows/exits.py` holds action rows with reference `"tag"` that build `final exit` with no size and no stop, and qualifier rows. An exit level is `Level(role="exit", price, share, share_base)`; the base of its share, `position` or `remainder`, is the row's.

The rows on base `position` build one exit level with no price and share 1 on base `position`:

- «вышел в ноль», «вышел около ноля», «откупился, но вышел около ноля», «здесь вышел в ноль на отскоке» and «закрыл около ноля» build execution kind `market`, with no gap.
- «здесь вышел», «аналогично, закрылся в микро-профит» and «закрыл в микро-профит» build execution kind `not stated` with a gap on `execution kind` (`EXECUTION_KIND_NOT_STATED`).

The rows on base `remainder` build one exit level with no price and share 1 on base `remainder`:

- «остаток закрыл в небольшой минус», «закрыл остаток», «закрыл остаток в текущий профит», «закрыл в оставшийся профит», «закрыл все в остаточный профит», «закрыл финальный тейк», «закрыл последний тейк» and «прошил финальный тейк» build execution kind `not stated` with a gap on `execution kind` (`EXECUTION_KIND_NOT_STATED`).
- «закрыл оставшуюся ⟨N⟩/⟨M⟩ лонга от ⟨price⟩» builds the same; its ⟨N⟩/⟨M⟩ and ⟨price⟩ state nothing of the exit.
- «закрыл остаток по текущим», «вторую половину закрыл в ноль» and «закрыл его руками» build execution kind `market` with no gap.

The qualifiers:

- «около ноля», «считаю что в ноль» and «Учитывая профит сверху в общем закрыл около ноля» give a `final exit` in their line execution kind `market` and remove its gap on `execution kind`.
- «по текущей цене (~⟨price⟩)» gives a `final exit` in its line execution kind `market` and the exit level the price `Decimal(price)`.
- «по ⟨price⟩» also gives the exit level of a `final exit` in its line the price `Decimal(price)`.
- «этого лонга» changes no element of a `partial take` or a `final exit`.

**Tests.** `tests/test_profile_exits.py`, each citing the ruling it pins. The cases:

- 9014 and 9020 yield through `interpret` a `final exit` of kind `market` with one exit level of share 1 on `position`, and 8967, 8766, 8807 and 8863 the same;
- 8794 yields a `final exit` with exit price 2375, kind `market` and the gap removed, and 9104 one of kind `market` through «считаю что в ноль»;
- a hand-built «здесь вышел» alone keeps kind `not stated` and the gap;
- 8741 yields a `final exit` with exit price 87900, share 1 on `remainder` and kind `market` through its qualifier;
- 9045 yields one of kind `market`, and 9103 one with share 1 on `remainder` and kind `market` through the qualifier of its line;
- a hand-built «закрыл остаток» alone keeps kind `not stated` and the gap, and «закрыл остаток по текущим» reads as the longer wording.

`tests/profile_expectations.py` gains the literals of the rows «закрыл в микро-профит», «этого лонга», «закрыл остаток», «закрыл остаток по текущим», «закрыл остаток в текущий профит», «закрыл в оставшийся профит», «закрыл все в остаточный профит», «закрыл финальный тейк», «закрыл последний тейк», «прошил финальный тейк» and «закрыл его руками», and `tests/test_profile_cited.py` checks them at the export messages the table cites.

**Rulings.**

- `### O9 — «первый тейк закрыл вручную»`
- `### O15 — «вышла в ноль» (2026-11-30, point 2)`
- `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A trader's «вышел» and «закрыл» close by hand at the market (O21); a row that reads «вышла в ноль» as this exit reads a stop that fired as a close by hand, and the stop-out rows of the stop task own that wording.
- «закрыл около ноля» and «закрыл в микро-профит» share the word «закрыл» with the take rows, and the longer wording applies; a bare «закрыл» matches no row.
- «закрыл остаток» is a prefix of «закрыл остаток по текущим» and «закрыл остаток в текущий профит», and the longer wording applies; else the tail is a clause no row accounts for.
- The share 1 of the exit level is on base `position` in the position rows and on `remainder` in the remainder rows, a deal with no earlier take included; the base follows the wording and the engine does not derive or rewrite it.
- «по ⟨price⟩» acts on a take in one line and on an exit in another; a qualifier that sets both levels of a line sets the wrong one.
- «закрыл его руками» is a close at the market (O9), and its cited messages carry «у финального тейка», a wording outside the vocabulary; `read` keeps their fact and `accounted` fails.
- «закрыл финальный тейк» ends a deal, and the «Сделка закрыта» lines beside it are listed remarks; a row for them would let a confirmation close a deal.
