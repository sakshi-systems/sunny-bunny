## Code Review Summary

**Files Reviewed:** 4 (`chart.py`, `rows/announcements.py`, `table.py`, `tests/test_profile_chart_colours.py`)
**Risk Level:** 🟢 Low

The fill logic, the row effects and the new `Elements` fields match the task spec (`0036-read-the-colour-a-text-names.md`) and the plan. In a separate worktree at `42fb5db`: `uv run pytest` passed 522 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` was clean.

I traced these paths and found them correct:
- `reading.read` applies the qualifier effects before `fill`. So `entry_colour` and `entry_only` are set before the chart is read, whatever order the qualifiers appear in on the line.
- The add-on builder `_add_on` in `rows/pendings.py` lists only a `levels` gap. Returning early for `add_on` therefore keeps `gaps == ()` and never reads the red tag. This is a second guard on top of the missing stop gap.
- The 8742 test truly pins entry-only. The chart has no green tags, so if the green group were read it would be unsettled and the levels would stay unfilled.
- The changes stay inside the boundary that `ARCHITECTURE.md` sets for profile imports.

### Context Gates
- **Architecture:** OK. `table.py` holds `EntryColour`, which keeps the existing `chart → table` import direction. The profile imports only the domain and the standard library.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. Task 5.5 is the open seam in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag resolves to `0036`. The spec's contact with 5.6/`0037` is respected: a pending change carries `entry_colour` but is not filled.

### Critical Issues
None.

### Issues

1. **The module docstring in `chart.py` says the wrong thing about the stop of an entry-only fact.** The second and third sentences say: "An entry-class fact that is not entry-only also takes the take levels of the green tags and, when it lists a stop gap, the triggered stop of the one red tag." That makes the stop depend on the fact *not* being entry-only. A reader would conclude that a «без тейка» entry takes no stop. The code does the opposite: `fill` runs the stop rule for every entry-class fact that lists a stop gap, and the 8769 test asserts `FactStop("triggered", 72.80)` on an entry-only fact. The task spec also says that with `entry_only` "the stop rule is unchanged". Suggested wording:
   > An entry-class fact takes, when it lists a stop gap, the triggered stop of the one red tag; one that is not entry-only also takes the take levels of the green tags.

2. **One test comment cites a ruling heading that does not exist.** At `tests/test_profile_chart_colours.py`, in `test_a_yellow_add_on_reads_the_yellow_tags`, the comment reads `# O18 — the yellow zone of message 8804`. The heading of O18 in `reference/telegram-signals/owner-answers.md` is "O18 — the blue zone of message 8779". The plan asked each test to cite the ruling by that heading. A citation that addresses a ruling by a made-up name cannot be searched for and points nowhere. Fix: `# O18 — the blue zone of message 8779: «по желтым линиям» reads the yellow tags the same way; O17 — entry resends and execution_type`.

### Positive Notes
- `_by_colour(colour)` as a factory is clean. Both colour rows share one effect, and the class tuple matches `_size`.
- Defaulting the new `Elements` fields keeps every earlier constructor, `with_gap`, `without_gap` and `replace` unchanged. The existing tests for 8742, 8769, 8779 and 8804 without evidence pass unmodified.
- `fill` is restructured with little change: only the colour lookup, the take branch and the stop condition differ from the base.
- Splitting the 8779 case so that an unconfirmed purple tag (and an unconfirmed red tag) is shown to block nothing is a useful extra pin.