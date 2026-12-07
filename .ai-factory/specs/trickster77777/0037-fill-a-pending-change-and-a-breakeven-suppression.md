# Fill a pending change and a breakeven suppression

## Now

*Read the colour a text names* has landed ([0036](0036-read-the-colour-a-text-names.md)). `fill` in `chart.py` fills the levels of an entry class and of an add-on and the stop of an entry class, from the entry colour the fact carries. A `pending change` fact built by `rows/pendings.py` has execution kind `limit`, no levels, no stop, and a gap on `levels` with the reason `CHART_NOT_SETTLED`; a `breakeven suppression` fact built by `rows/stops.py` states no stop and lists no gap. Neither is filled. The engine reads a pending change's `entry` and `placed entry` levels alike, replaces the deal's pendings with them, takes the fact's `take` levels, and replaces the held stop when the fact states one; for a suppression it sets the deal's stop from a stated fact stop.

[The chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) states the stop of a pending change and of a breakeven suppression (The stop) and how levels are read (Levels from the chart); [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (Changes and cancels, Stops) states what the engine does with a change that states no stop, and the rows «поменял отложку» and «Без БУ» are in [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar).

## After

**Pending change.** For a `pending change` fact that lists a gap on `levels`, `fill` applies the rules of [0035](0035-fill-an-announcements-levels-and-stop-from-the-chart.md) and [0036](0036-read-the-colour-a-text-names.md) to its levels: the entry group is the tags of the fact's `entry_colour`, the take group the green tags, and the gap on `levels` is removed only when both groups are settled. The fact's entry levels carry the role `entry` and its take levels the role `take`.

- Once its levels are settled, the stop follows the loss-side rule of the shared pins: the one confirmed red tag on the loss side of the fact's entry levels gives `FactStop("triggered", price)`.
- The fact lists no gap on `stop`, so a red tag that fails the stop rule leaves `stop` as `None` and adds no gap.

**Breakeven suppression.** The one confirmed red tag the chart holds gives the fact `FactStop("triggered", price)`, with no entry levels to test its side against. Two red tags, a red tag that is not confirmed and no red tag leave `stop` as `None`, and the fact lists no gap on `stop` in any case. The fill reads no other class for a suppression.

**Tests.** `tests/test_profile_chart_changes.py`, each citing the ruling it pins, on the text of the cited message and hand-built `ChartEvidence`. The cases:

- 8701, a pending change: a purple tag 0.005999, a green tag 0.008570 and a red tag 0.003475 give an `entry` level 0.005999, a `take` level 0.008570 and the stop `triggered` 0.003475, with the gap on `levels` removed;
- a pending change whose green group holds an unconfirmed tag keeps its gap on `levels` and states no stop;
- a pending change that names cyan, with cyan tags and a purple tag of an earlier deal, takes the cyan tags as its entry levels;
- a pending change on a short takes its stop above the entry levels, and one whose red tag lies on the wrong side states no stop;
- 9227, a breakeven suppression: one confirmed red tag 715.10 gives the stop `triggered` 715.10, two red tags and no red tag give `None`, and none of the three lists a gap on `stop`;
- 8768 and 8774 are pending changes that name no colour: over a chart that holds only cyan tags they keep their gap on `levels`.

**Rulings.**

- `### O8 — Prices`
- `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The suppression's stop reaches the engine: it replaces the deal's held stop when the fact states one. On the saved export, 34 of the 35 suppression messages that carry a photo hold no red tag and one holds one, so 9227 is the only message that exercises the rule; it is measured with the spike's colour pass.
- Over the saved export, the spike's colour pass finds 97 pending changes that carry a photo: 92 hold a confirmed purple, green and red tag each, 2 hold an unconfirmed green, 2 hold no purple and 1 is unconfirmed throughout. The fills beyond the cases are unmeasured against the channel's truth.
- A pending change that fills no level states none, and the engine then replaces the deal's pendings with nothing: the fill's all-or-nothing rule is what keeps a partial restatement out.
- The role of a filled pending change level is `entry`, not `placed entry`; the engine reads both, and the oracle pairs them in [0041](0041-check-the-chart-fill-on-the-case-images.md).
