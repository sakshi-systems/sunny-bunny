## Plan Review Summary

**Plan:** Give an unsettled chart element one reason (roadmap task 5.2, `.ai-factory/roadmaps/trickster77777.md`)
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays inside `profiles/traders_team` (`gaps.py` and `rows/`) and its tests. It adds no new module and crosses no boundary.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules. The plan keeps one constant per reason text, as spec 0019 requires under **Shared pins**.
- **Roadmap:** OK. The plan matches task 5.2 in the named roadmap `trickster77777.md`, and its task spec is `0033-give-an-unsettled-chart-element-one-reason.md`. I walked the chain from the contract line to spec 0033, then to `docs/workloads/telegram-signals.md#interpreted-facts` ("Every gap of levels or of a stop carries one reason, that the chart does not settle it"), then to `owner-answers.md`. The plan's steps, files, rulings and the 0036 forward reference all match these. The spec file for 0036 exists.

### Verification against the codebase
- **`gaps.py`:** It holds exactly the four constants the plan names, next to `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED` and `DEAL_NOT_NAMED`.
- **Uses of the old constants:** A search of `src/` finds them only in `rows/announcements.py`, `rows/pendings.py` and `rows/takes.py`.
  - `announcements.py` has three builders, `_without_take` and `_by_colour`.
  - `pendings.py` has two `LEVELS_ON_CHART` gaps.
  - `takes.py` has three, in `_remainder_take_on_chart`, `_divided_take_halves` and `_position_halves`.
  - `rows/exits.py` uses only `EXECUTION_KIND_NOT_STATED`, so the plan is right to leave it out.
- **Imports in `announcements.py`:** After the change, `with_gap` is no longer used there, so dropping it from the `..table` import is correct. `ENTRY_CLASSES` is still used by `_size`, and `replace` by `_by_colour` and `_size`, so neither import becomes unused. Ruff's rule set (`E4,E7,E9,F,I`) has no unused-argument rule, so leaving `slots` unused in `_without_take` is fine.
- **`pendings.py`:** `with_gap` is still used by `_deal_not_named`, as the plan says.
- **Engine and oracle:** The engine (`domain/channel/engine.py`) merges gaps through `_merge_uncertainty`, and its own reasons are separate literals. The oracle (`tests/profile_oracle.py`) builds the gap set from `gap.element` only. So the plan's claim that engine results and oracle verdicts do not move holds.
- **Tests:**
  - `test_profile_entries.py` has the tuples `DEFERRED_GAPS`, `MARKET_GAPS` and `HEDGE_GAPS`, and the tests the plan names: 8742 (`test_colour_reason_stays_where_without_take_meets_it`), 8769 (`test_without_take_gives_the_entry_levels_reason`) and the hand-built `test_qualifier_line_acts_on_the_row_before_it`.
  - `test_profile_takes.py` and `test_profile_pendings.py` each define `LEVELS_GAP` from `LEVELS_ON_CHART`.
  - No other test or doc refers to the old constants or their text.
- **Ruling citations:** The plan cites the rulings by their real headings: `### O8 — Prices` and `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`. The current comment on the 8742 test wrongly says "the blue zone of 8742". The plan's new citation fixes that.

### Critical Issues
None.

### Positive Notes
- The plan keeps `_without_take` and both colour rows rather than removing them, because 0036 will give them effects again. This matches the spec's **Qualifiers** paragraph.
- It forbids writing the reason as a string literal and checks after the edits that no old name is left in `src/`. These two steps guard against the two ways the constant could fork.
- It says outright that `tests/test_profile_oracle.py` stays unchanged, with the reason taken from spec 0033's **Contact** section.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0036-read-the-colour-a-text-names.md` — Once this task lands, «без тейка» changes nothing on a fact. `test_qualifier_line_acts_on_the_row_before_it` and `test_qualifier_line_before_any_row_acts_on_nothing` will then assert the same result, so the first test no longer checks that a qualifier acts on the row before it. Spec 0033 accepts this on purpose. The test can tell the two cases apart again only when 0036 gives «без тейка» its missing-take effect. 0036 should make the hand-built «Без тейка» test assert that effect.

PLAN_REVIEW_PASS