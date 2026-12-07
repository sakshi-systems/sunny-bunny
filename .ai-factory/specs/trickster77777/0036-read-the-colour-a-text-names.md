# Read the colour a text names

## Now

*Fill an announcement's levels and stop from the chart* has landed ([0035](0035-fill-an-announcements-levels-and-stop-from-the-chart.md)). `fill` in `chart.py` reads the purple tags as the entry group of a fact of an entry class, asks the green tags for its takes and fills no add-on. `Elements` in `table.py` holds `action_class`, `execution_kind`, `levels`, `size`, `stop`, `gaps` and `timeframe`, and the qualifier rows record nothing on it for the chart: «по голубым линиям» and «по желтым линиям» give an add-on the execution kind `limit` and change nothing else, and «без тейка» changes nothing.

[Class and role](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) in the chart grammar states that cyan and yellow tags are entry levels only where the text names the colour, that the colour named replaces purple for the message's entry levels and that its purple tags are not read; the rows of the table in [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) state «по голубым линиям», «по желтым линиям» and «без тейка».

## After

**Elements.** `Elements` gains `entry_colour: Literal["purple", "cyan", "yellow"] = "purple"` and `entry_only: bool = False`, after its defaulted fields, so every row built earlier keeps its elements and `with_gap`, `without_gap` and `replace` keep working.

**Rows.**

- «по голубым линиям» sets `entry_colour` to `cyan` and «по желтым линиям» to `yellow`, on a fact of the row's line whose class carries entry levels: an entry class, an add-on and a pending change. On an add-on they keep giving the execution kind `limit`.
- «без тейка» sets `entry_only` on a fact of an entry class.

**Fill.** `fill` reads the entry group from the tags of the fact's `entry_colour`, and the purple tags are not read when the colour is another. A group of the named colour that holds a tag that is not confirmed is unsettled, and a purple tag that is not confirmed beside it blocks nothing.

- With `entry_only`, the take group is not asked: the green tags are not read, the gap on `levels` is removed when the entry group is settled, and the fact states entry levels only. The stop rule is unchanged: it waits on the levels and needs the one confirmed red tag on their loss side.
- An add-on that lists a gap on `levels` fills the same way as an entry class with `entry_only`: its entry levels come from the entry group and its gap is removed when the group is settled. It states no stop and lists no gap on `stop`, and its fill never reads a red tag.

**Tests.** `tests/test_profile_chart_colours.py`, each citing the ruling it pins, on the text of the cited message and hand-built `ChartEvidence` carrying the case's prices. The cases:

- 8742 («по голубым линиям», «без тейка»), with the cyan tags 84090.0 and 71560.0 and no red tag: two `entry` levels in that order, no `take` level, the gap on `levels` removed and the gap on `stop` kept;
- 8779, an add-on, with the cyan tags 706.70 and 510.80 beside a stale purple tag 950.80 and a stale red tag 715.10: the entry levels 706.70 and 510.80 only, no stop and no gap on `stop`;
- 8804, a yellow add-on, with the yellow tags 64330.0 and 50890.0 beside stale cyan tags: the yellow entry levels only;
- 8769 («без тейка»), with one purple tag 106.80, a confirmed red tag 72.80 below it and an unconfirmed green tag: the entry level 106.80 and the stop `triggered` 72.80, the green tag not read;
- a deferred entry whose text names no colour, over a chart that holds only cyan tags, keeps its gap on `levels`;
- a deferred entry that names cyan and a chart whose cyan group holds an unconfirmed tag keeps its gap.

**Rulings.**

- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A pending change takes the `entry_colour` the colour rows set, and [0037](0037-fill-a-pending-change-and-a-breakeven-suppression.md) reads it there.
- A chart can hold the colour a text names and the purple tags of an earlier deal at once: the named colour replaces purple, so the stale purple tags change neither the entry levels nor whether the group is settled.
- 8779's red tag belongs to the deal's own stop, which a later message sets, so an add-on never reads a red tag.
- The count of the colour's lines is the chart's, not the text's: the owner's ruling puts the screenshot above the text for the number of lines, so the fill takes every confirmed tag of the named colour.
