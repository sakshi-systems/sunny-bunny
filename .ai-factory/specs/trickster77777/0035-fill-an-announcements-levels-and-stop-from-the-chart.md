# Fill an announcement's levels and stop from the chart

## Now

*Declare the chart evidence and map its colours* has landed ([0034](0034-declare-the-chart-evidence-and-map-its-colours.md), **Shared pins**). `TradersTeamProfile.interpret` and `read` take an `evidence` parameter and ignore it, `colour_class` maps a tag's colour, and `chart.py` does not exist. The announcement rows build `deferred entry`, `market entry` and `entry` facts that list a gap on `levels` and a gap on `stop`, each with the reason `CHART_NOT_SETTLED` ([0033](0033-give-an-unsettled-chart-element-one-reason.md)), and a hedge-short fact lists a gap on `action class` and on `execution kind` besides. Their `levels` are empty and their `stop` is `None`. The qualifiers «без тейка», «по голубым линиям» and «по желтым линиям» change nothing on a fact of an entry class.

[First channel chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) states which class is which element (Class and role), how the fill reads the tags (Levels from the chart), the stop (The stop), several charts and the stale-line limit; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (Entries and pendings) states what the engine does with the levels, and [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the elements the chart supplies.

## After

**Module.** `src/analyst/profiles/traders_team/chart.py` holds `fill`, as the **Shared pins** of [0034](0034-declare-the-chart-evidence-and-map-its-colours.md) (Fill rules) state it, and `read` applies it to the elements of each fact after the qualifiers, with the evidence `read` was given. Where the pin says a fill acts only on a fact that lists the gap, the facts of this task are those of the classes in `ENTRY_CLASSES`.

**Levels.** For a fact of an entry class that lists a gap on `levels`, the entry group is the purple tags and the take group the green tags.

- When both groups are settled, the fact's levels are one `entry` level per purple tag, ordered from the current price outward, then one `take` level per green tag, ordered from the entry outward, and the gap on `levels` is removed.
- When either group is unsettled, whether it holds no tag or holds a tag that is not confirmed, the fact keeps its gap and states no level from the chart.

**Stop.** The stop is filled only together with the levels: when this fill removed the gap on `levels` and the red group holds exactly one tag, that tag is confirmed and its price lies on the loss side of the fact's entry levels, the fact's `stop` is `FactStop("triggered", price)` and the gap on `stop` is removed. A red group of two tags, an unconfirmed red tag, a red price on the wrong side and no red tag each leave the gap on `stop` as it is, with the levels filled.

**Colour qualifiers.** The fill reads the purple tags whatever the text names; the colour rows and «без тейка» take effect in [0036](0036-read-the-colour-a-text-names.md).

**Tests.** `tests/test_profile_chart_entries.py`, each citing the ruling it pins, on the text of the cited message and hand-built `ChartEvidence`. The cases:

- 8700, a long: a purple tag 0.006244, a green tag 0.008815 and a red tag 0.003720 below the entry give one `entry` and one `take` level and the stop `triggered` 0.003720, with both gaps removed and the execution kind untouched; the same message with a red tag 0.007 above the entry keeps the gap on `stop` and the levels filled;
- 8808, a hedge-short: a purple tag 26.420, green tags 21.170 and 16.611 and a red tag 36.210 give the entry level 26.420, the take levels 21.170 then 16.611, the stop 36.210 above the entry, and the gaps on `action class` and `execution kind` stay;
- 8720, a market entry, fills like 8700;
- two purple tags order a long's entry levels descending and a short's ascending, and two green tags a long's take levels ascending and a short's descending; no case holds a short with two entry levels, so a hand-built one asserts the ascending order;
- two red tags, and one red tag that is not confirmed, leave the gap on `stop`, and the same chart with the green group unsettled leaves both gaps;
- a green group that holds one unconfirmed tag beside confirmed ones leaves both gaps, and so does a purple group that holds a tag whose text does not parse;
- a tag of the salmon colour, of the muted green and of a colour that maps to no class changes nothing;
- evidence of two axes, `ChartEvidence(())` and `None` leave every gap, and `interpret(observation, evidence)` for a message with facts equals `interpret(observation)` when no group settles.

**Rulings.**

- `### O8 — Prices`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The engine opens a deal from these levels: an `entry` fact whose entry and take levels state no shares gets them from the engine's split, so the fill states none, and the profile never fills the execution kind.
- A message that names a colour fills from its purple tags until [0036](0036-read-the-colour-a-text-names.md) lands: the colour is read there and a stale purple level beside the named colour would be taken as an entry level here.
- A level the chart draws can belong to an earlier deal: a stale tag of a class that meets the rules fills like a live one, and only the deal's state tells them apart ([the grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar), Stale lines).
- Each fact is filled from the evidence on its own, and a message of several facts over one chart gives each fact the same tags.
- Later fill rules call this module, and a rule that reads the tags apart from `fill` forks the group rule.
