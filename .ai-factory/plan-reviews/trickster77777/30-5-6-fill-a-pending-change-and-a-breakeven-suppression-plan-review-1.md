## Plan Review Summary

**Plan:** 5.6 — Fill a pending change and a breakeven suppression
**Risk Level:** 🟡 Medium (the production logic is sound, but one test case as written cannot pass)

### Context Gates
- **Roadmap:** OK. The plan matches the 5.6 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0037-fill-a-pending-change-and-a-breakeven-suppression.md`.
- **Governing spec:** OK. The plan agrees with `docs/workloads/telegram-signals.md` in **The stop** and **Levels from the chart** (both in "First channel chart grammar"):
  - a breakeven suppression takes the one confirmed red tag with no side test;
  - a pending change's stop waits for its levels to settle;
  - a failed red tag states no stop and lists no gap.
- **Rulings:** OK. `### O8 — Prices` and `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)` both exist in `reference/telegram-signals/owner-answers.md`.
- **Architecture:** OK. The change stays inside `profiles/traders_team/chart.py`, and the engine already handles both classes (`PENDING_CLASSES` and `STOP_CLASSES` in `domain/channel/engine.py`).
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.

### Verified assumptions
- `read` calls `fill(elements, reference.direction, evidence)` for every `TagReference` fact. Confirmed.
- `_by_colour` (and `_size`) already accept `pending change`, so `entry_colour` reaches it. `entry_only` is set only on entry classes (`_without_take`), so a pending change always reads the green group. Confirmed.
- `_pending_change` lists only `Uncertainty("levels", CHART_NOT_SETTLED)`, and `_breakeven_suppression` lists no gaps. Confirmed.
- On the sample:
  - 8701, 8768 and 8774 each parse to one `pending change` with a levels gap;
  - 9227 parses to a `partial take` and a `breakeven suppression`, both on `bnb_l_19` long.
- Hand-built `pinned("поменял отложку по голубым линиям")` and `pinned("поменял отложку", tag="#vet_s_5")` both parse to a pending change with a levels gap, so the hand-built cases can be built.
- The existing evidence tests (`test_profile_chart_entries.py`, `test_profile_chart_colours.py`) never interpret a pending change or a suppression with evidence, so their results don't change. The evidence-free calls in `test_profile_pendings.py` and `test_profile_stops.py` return early, as the plan says.

### Critical Issues

1. **The cyan pending-change case has no green tags, so its assertion fails** (Tests → Cases → "Cyan pending change").
   The plan builds the chart from "cyan tags plus a purple tag of an earlier deal" and expects the cyan prices as `entry` levels. But a pending change is never `entry_only`, so `fill` also reads the green group. With no green tag, `settled_prices(tags, "green")` returns `None`. `fill` then returns the elements unchanged: `levels == ()` and the levels gap kept. A test written as the plan states it would fail.
   **Fix:** add at least one confirmed green tag on the take side to this case and assert the full level tuple. For a long that is `(entry cyan descending…, take green ascending…)`. You can optionally add a confirmed red tag below the cyan entries to show the stop also reads the cyan entry levels.

2. **The short pending-change case doesn't state its full tag set** (Tests → Cases → "Short pending change").
   The case names only the red tag's position. Both outcomes depend on the levels settling first, which needs a confirmed purple group and a confirmed green group:
   - "a red tag above the entry levels gives the triggered stop";
   - "the levels still filled" when the red tag is below.
   **Fix:** list the purple entry and green take tags explicitly (for a short: entries ascending, takes descending). Assert the full `levels` tuple in both sub-cases, so a missing group can't be mistaken for a side-test failure.

3. **The module docstring in `reading.py` will be wrong** (`src/analyst/profiles/traders_team/reading.py`, module docstring).
   It says `read` "fills the chart elements of an announcement fact from the chart evidence". After this task, `fill` also fills a pending change and a breakeven suppression. The docstring was already imprecise, since it also fills an add-on. The plan's statement that "the reader stays as it is" leaves this present-tense description false.
   **Fix:** add `reading.py` to the Fill task's files, limited to a docstring edit. For example: "…then fills the chart elements of a tag-referenced fact from the chart evidence."

### Positive Notes
- Handling the breakeven suppression before the levels-gap check is correct: the fact lists no gap and would otherwise return early.
- Keeping the single-axis and empty-evidence guards for the suppression matches the doc's rule that a chart on more than one price axis settles nothing.
- The stop-step condition (pending change, or an entry class with a `stop` gap; never an add-on) keeps entry-class behaviour exactly as it is. It also gives a pending change its stop only after its levels settle.
- Asserting that 9227's `partial take` is not filled is a good guard against the suppression branch leaking into other classes on the same tag.
- The 8768/8774 cyan-only case correctly pins that a text naming no colour reads purple.