## Plan Review Summary

**Plan:** 5.6 — Fill a pending change and a breakeven suppression
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap — OK.** Task 5.6 is the first open line under Phase 5 in `.ai-factory/roadmaps/trickster77777.md`, right after 5.5, which is done. The plan matches its contract line and its task spec `0037-fill-a-pending-change-and-a-breakeven-suppression.md`: the pending change, the breakeven suppression, no new `stop` gap, and the test file name.
- **Governing spec — OK.** The plan agrees with `docs/workloads/telegram-signals.md`, First channel chart grammar:
  - **The stop:** a pending change takes the one confirmed red tag on the loss side, and only after its levels settle. A suppression takes it with no side test. A red tag that fails sets no stop and adds no gap on either class.
  - **Levels from the chart:** a pending change takes every confirmed tag of its class, with no count rule.
  - **Several charts:** the plan keeps the single-axis guard for the suppression as well.
- **Rulings — OK.** `### O8 — Prices` and `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)` both exist in `reference/telegram-signals/owner-answers.md`.
- **Architecture — OK.** The logic change stays inside `profiles/traders_team/chart.py`, and `reading.py` only gets a docstring edit.
- **Rules — OK.** `.ai-factory/RULES.md` sets no project rules.
- **Earlier plan review — resolved.** The three issues from plan-review-1 are all fixed:
  - the cyan case now has green take tags and asserts the full `levels` tuple;
  - the short case lists its purple and green groups and asserts `levels` in both sub-cases;
  - `reading.py`'s module docstring is now in scope.

### Assumptions checked against the code
- **`fill` today:** it returns early unless the class is in `ENTRY_CLASSES` or is an add-on. `ENTRY_CLASSES` is `("entry", "market entry", "deferred entry")`, so neither class is filled today. The stop step runs only when a `stop` gap is listed.
- **`settled_prices`:** it returns `None` for an empty or doubtful group, so "exactly one price" covers no red tag, an unconfirmed red tag and a red tag whose text is not a price. A pending change's entry list is never empty when the stop step runs, so the `min`/`max` calls in `_triggered_stop` are safe.
- **`_by_colour` and `_without_take`:**
  - `_by_colour` accepts `pending change`. I ran `pinned("поменял отложку по голубым линиям")` through `read` and it reaches `fill` with `entry_colour='cyan'` and `entry_only=False`.
  - `_without_take` sets `entry_only` only for `ENTRY_CLASSES`, so a pending change always reads the green group.
- **Sample messages, interpreted with no evidence:**
  - 8701, 8768 and 8774 are each one `pending change` (long) with only the `levels` gap.
  - 9227 gives a `partial take` and a `breakeven suppression` with `gaps == ()`. The `partial take` class gets through no branch of `fill`, so the "partial take not filled" check holds.
- **Hand-built texts:** both parse to a `pending change` with the levels gap: `vet_l_5` as long, `vet_s_5` as short.
- **Expected values:** `parse_price` reads `0.005999`, `0.008570`, `0.003475` and `715.10` as the exact `Decimal`s the plan asserts. I checked the orderings by hand:
  - long entries descend and takes ascend (cyan 1.20, 1.10; green 1.80, 2.00);
  - short entries ascend and takes descend (purple 1.10, 1.20; green 0.90, 0.80);
  - the red tags fall on the sides the plan states: 1.00 below 1.10, 1.30 above 1.20, 1.00 not above 1.20.
- **Copied test helpers:** this matches the folder's habit. `hand_built`, `pinned` and `chart` are defined in each test file, and there is no `conftest.py`.
- **`read`'s own docstring:** it already says "a fact that carries a deal tag" and is accurate, so editing only the module docstring is correct.

### Critical Issues
None.

### Positive Notes
- The breakeven suppression is handled before the levels-gap early return, so the class (which lists no gap) is still reached.
- The new stop-step condition — a pending change, or an entry class with a `stop` gap, and never an add-on — leaves entry-class behaviour exactly as it is. A pending change only gets a stop after both of its groups settle, as the governing spec requires.
- The tests cover the edges where a mistake would go unnoticed:
  - a red tag on the wrong side still keeps the full `levels`;
  - a stale purple tag beside a named colour is ignored;
  - the suppression branch does not change the `partial take` fact of the same message;
  - a text that names no colour does not read cyan tags (8768/8774).
- The gates step correctly notes that the evidence-free tests in `test_profile_pendings.py` and `test_profile_stops.py` return early and are unaffected.

PLAN_REVIEW_PASS