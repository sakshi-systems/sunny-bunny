## Plan Review Summary

**Plan:** 5.5 — Read the colour a text names
**Risk Level:** 🟢 Low

I checked the plan against the code at 48add3d (`chart.py`, `table.py`, `rows/announcements.py`, `reading.py`), task spec 0036, the governing spec's "Class and role" section and its «без тейка» / «по голубым линиям» / «по желтым линиям» rows, and rulings O17 and O18.

### Context Gates
- **Architecture:** OK. Placing `EntryColour` in `table.py` keeps imports flowing from `chart.py` to `table.py`. No new module or boundary is added.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches contract line 5.5 in `.ai-factory/roadmaps/trickster77777.md` and task spec 0036. Leaving the pending-change fill to 5.6 (task spec 0037) matches that spec's Contact section.

### Plan vs. codebase
- **Order in `read`:** qualifier effects run on `Elements` before `fill` is called. So `entry_colour` and `entry_only` set by the rows are visible to `fill`, and both stay off `Fact`.
- **Add-on gaps:** the add-on rows give the fact only a `levels` gap, never a `stop` gap. Returning early for an add-on matches its current shape, and the 8779 and 8804 expectations of `gaps == ()` are reachable.
- **8779 with «Без тейка»:** the phrase sits on its own line and reaches the add-on through the "a line of qualifiers alone" path. Because `_without_take` leaves an add-on unchanged and the fill treats every add-on as entry-only, the result is the same either way. This fits the task spec, which sets `entry_only` only on an entry class.
- **Types:** `settled_prices(..., elements.entry_colour)` passes `Literal["purple","cyan","yellow"]` where `ColourClass` is expected. It is a subset of that literal, so strict Pyright accepts it.
- **Defaulted fields:** new defaulted fields after `timeframe` on a frozen dataclass with `slots=True` are legal. `with_gap`, `without_gap` and `replace` work unchanged.
- **Test 6 input:** `pinned("Отложка по голубым линиям, без тейка")` currently reads as one deferred entry with gaps on `levels` and `stop`, and every clause is accounted for. It is valid input.
- **Test 8769 traced:** entry-only, so `takes = ()`. The entry level is 106.80, and the red tag 72.80 is below it on a long, so the stop is `triggered` and `gaps == ()`.
- **Constants and citations:** `CYAN (3, 187, 211)` and `YELLOW (253, 235, 62)` exist in `tests/test_profile_palette.py`. The O17 and O18 headings exist in `owner-answers.md` with the titles the plan cites.
- **Existing tests:** they interpret 8742, 8769, 8779 and 8804 without evidence, where `fill` returns early, so they are unaffected. The existing chart tests (8700, 8720, 8808 and hand-built `Отложка`) name no colour, so they still read purple with takes.

### Critical Issues
None.

### Positive Notes
- The plan states its assumptions where the task spec is silent: an add-on is always entry-only, and pending changes get `entry_colour` but are not filled here. Each matches the spec's After and Contact sections.
- Reusing `settled_prices` with the named colour gives two rules at no extra cost: stale purple tags never unsettle a cyan or yellow group, and an unconfirmed tag of the named colour still does.
- Defaulted fields leave every existing `Elements(...)` constructor alone.

PLAN_REVIEW_PASS