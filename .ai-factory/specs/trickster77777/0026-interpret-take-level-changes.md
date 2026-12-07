# Interpret take-level changes

## Now

*Interpret partial takes* has landed ([0025](0025-interpret-partial-takes.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**). `rows/takes.py` holds the partial-take rows and the qualifiers «по ⟨price⟩» and «по текущим». A take-placement wording yields no fact. The engine's `_move_takes` replaces the deal's takes with the fact's take levels and gives a level that states no share the equal split.

In 8702, 8936, 8948 and 9111 the take-placement wording stands on a line that opens with no tag, and it takes the carried tag of [0021](0021-interpret-deferred-entries.md) (**Shared pins**, Tag), which [0031](0031-carry-a-lines-tag-to-the-tagless-lines-below-it.md) lands in the reader.

[Takes](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows, [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) that a take-level change states the live takes after the change, and [Takes](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning the take that the screenshot prices.

## After

**Rows.** `rows/takes.py` gains action rows with reference `"tag"` that build `take-level change` with no execution kind, no size and no stop.

- «На остаток тейк на ⟨price⟩» and «На остаток ставлю тейк - ⟨price⟩»: one take level at `Decimal(price)` with share 1 on base `remainder`, and no gap.
- «На остаток поднял тейк повыше (см. скрин)» and «Последний ТП поднял повыше (см. скрин)»: one take level with no price and share 1 on base `remainder`, and a gap on `levels` (`LEVELS_ON_CHART`).
- «разделил тейк пополам»: two take levels with no price, each share 1/2 on base `divided take`, and the gap on `levels`.
- «это разделил на 2 тейка» and «выставил 2 равных тейка»: two take levels with no price, each share 1/2 on base `position`, and the gap on `levels`.

**Tests.** `tests/test_profile_takes.py`, each citing the ruling it pins. The cases:

- 8757 and 8792 yield through `interpret` a `take-level change` of two levels of 1/2 on `divided take`, and 8763 and 8793 two levels of 1/2 on `position`, each with the gap on `levels`;
- 8948 yields a `partial take` of share 1/2 on `remainder` and then a `take-level change` of one level, in the message's order;
- 8702 and 8936 read a `take-level change` with price 103890 and 77690, and 9111 one with no price and the gap, share 1 on `remainder`;
- a hand-built «(см. скрин)» wording, on a line below a line that opens with a deal tag, is matched with its bracket and its point.

**Rulings.**

- `### O3 — БУ and negation scope`
- `### O8 — Prices`
- `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`
- `### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The engine replaces the held takes with the fact's levels, so a level with no price leaves a ledger take with no price, and a later take closed by hand cancels a take whose price is the image's.
- The base `divided take` and the base `position` differ for the same two halves; a fact that writes one base for both rewrites the share the broker's percentage-of-free-remaining convention takes.
- The point of «см.» ends no clause: the wording spans its bracket, and a split there leaves «скрин)» as an unaccounted word.
- A level that states its share is kept by the engine; an unstated share would take the equal split, which is the same number only when the levels are equal.
