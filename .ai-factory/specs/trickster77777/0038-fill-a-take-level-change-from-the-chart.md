# Fill a take-level change from the chart

## Now

*Fill a pending change and a breakeven suppression* has landed ([0037](0037-fill-a-pending-change-and-a-breakeven-suppression.md)). `fill` in `chart.py` fills the levels of an entry class, an add-on and a pending change, and a stop. Five rows in `rows/takes.py` build a `take-level change` with price-less take levels and a gap on `levels` with the reason `CHART_NOT_SETTLED`:

- «На остаток поднял тейк повыше (см. скрин)» and «Последний ТП поднял повыше (см. скрин)», one level of share 1 on base `remainder`;
- «разделил тейк пополам», two levels of share 1/2 on base `divided take`;
- «это разделил на 2 тейка» and «выставил 2 равных тейка», two levels of share 1/2 on base `position`.

«На остаток тейк на ⟨price⟩» and «На остаток ставлю тейк - ⟨price⟩» state their price and list no gap. `Elements` has no flag that tells a row's «повыше» wording from the others.

[The chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) states the count rule (Levels from the chart), the order of take levels from the entry outward and the last take (The last take); [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (Takes) states what the engine does with a take-level change, which replaces the deal's live takes with the fact's.

## After

**Elements.** `Elements` gains `last_take: bool = False`, after its other defaulted fields, and the two rows with «повыше» set it.

**Fill.** For a `take-level change` fact that lists a gap on `levels`, `fill` reads the green group as the fact's takes, and the fact's levels keep their share and their base.

- A row of ⟨n⟩ levels fills only when the green group is settled and holds exactly ⟨n⟩ tags. The prices are set onto the fact's levels in order from the entry outward: a long's ascending and a short's descending, the first level taking the tag nearest the entry.
- A `last_take` row takes one tag whatever the number of green tags in a settled group: the farthest from the entry, the highest price for a long and the lowest for a short, and sets it as the price of its one level.
- A count that does not match, no green tag and a green group that holds an unconfirmed tag leave the gap on `levels` and the levels price-less.

**Tests.** `tests/test_profile_chart_takes.py`, each citing the ruling it pins, on the text of the cited message and hand-built `ChartEvidence`. The cases:

- 8757: two green tags 36.685 and 39.590 give its two levels those prices in that order, with shares 1/2 and 1/2 on `divided take` kept;
- 8792: the green tags 1.7880 and 1.9930, and 8793: the green tags 121.49 and 140.30, fill the same way;
- 8948: the green tags 0.4834 and 0.4385 on the one chart give the one level of its `take-level change` the price 0.4834, and the 0.4385 stays unread;
- 9111: one green tag 0.5644 gives its one level that price;
- a row of two levels over three green tags, and over one, keeps its gap and its levels price-less;
- a row over a green group with one unconfirmed tag keeps its gap, and a `last_take` row over the same group keeps it too;
- a short's two levels take the green tags in descending order, and a short's `last_take` row takes the lowest;
- a `last_take` row with no green tag keeps its gap.

**Rulings.**

- `### O8 — Prices`
- `### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A take-level change whose fact states its price (8702 and 8936) lists no gap and is untouched by the fill; the oracle skips an element on which a fact lists a gap.
- The count rule keeps a take-level change from stating part of a deal's live takes: the engine replaces the live takes with the fact's, and the profile holds no deal state, so a row's own number of levels is the only guard against a restatement that drops a take.
- 8948's chart draws a green tag at 0.4385 that is confirmed and lies below the current-price tag; the last take is the farthest, so the row ignores it, and a take the channel has moved can stay drawn.
- A `last_take` row still requires the whole green group to be confirmed, so a doubtful tag of the class could be the farthest take and the gap stays.
