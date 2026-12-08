## Code Review Summary

**Files Reviewed:** 7 (4 source files, 3 test files)
**Risk Level:** 🟢 Low

I read every changed file in full at `08e111a8` without moving the run's HEAD. The working tree matches that commit. I ran all three gates on it:
- `uv run pyright`: 0 errors, so `flow.py` has no `assert_never` error.
- `uv run ruff check .`: all checks passed.
- `uv run pytest`: 769 passed, 11 skipped, 66 deselected.

### Context Gates

- **Architecture (`.ai-factory/ARCHITECTURE.md`): OK.** The observation types and `step_revised` are in `domain/channel`, and the routing is in `app/flow.py`. The domain does not import from the app layer. The ports (`ChannelProfileProtocol.interpret` taking a `MessageObservation`, and `SourceObservationProtocol`) are unchanged, as the task spec requires.
- **Rules (`.ai-factory/RULES.md`): OK.** The file sets no project-specific rules.
- **Roadmap: OK.** Line 7.1 in `.ai-factory/roadmaps/trickster77777.md` matches this work. Its `Spec:` tag points to `specs/trickster77777/0057-…`, which I read. The change matches that spec's "After" section on every point:
  - Both observation classes are frozen, slotted, and refuse a naive time with an error naming their own class.
  - `Observation` is the three-member union.
  - `step_revised` gets its deals from `ledger.concerned`, never reads `kind` or `reason`, and has no state filter, so closed deals are holed too.
  - `step_missed` and `step_revised` share one private `_hole` ending.
  - The flow never calls the profile or the chart reader for an edit or a delete.
- **Governing spec (`docs/workloads/telegram-signals.md`): OK.** I checked § Edits and deletes and § Deal meaning, "A hole in a deal's chain". The code matches:
  - The outcome names the revised message at the observation's own time.
  - One engine entry serves both kinds, and it holes every deal the message concerned (several for a bulk message).
  - An edit's replacement content is never read.
  - An id the ledger never recorded gets no deals, and `DealLedger.record` returns early, so no entry is created.

**Deviations, both verified as correct:**
- **The `_revision` helper:** it builds the same `Outcome` the plan described inline. The only difference between the two cases is the `reason` literal, and pyright checks it.
- **Importing `from test_deal_engine_holes import …`:** `tests/` has no package, and `test_profile_entries.py` already imports a sibling module this way. Only helpers are imported, not `test_*` functions, so pytest does not collect any test twice.

### Critical Issues

None.

### Findings

1. **The diff adds a `pyright: ignore` that can be avoided** (`tests/test_observation_flow.py`, in `test_revision_yields_one_not_processed_outcome_and_reads_nothing`, on the `reason=reason` argument).
   - **What happens:** the test's `reason` parameter is typed `str`, so passing it to `Outcome(reason=...)` fails strict Pyright. The diff silences that with `# pyright: ignore[reportArgumentType]`.
   - **Why it matters:** this is the only `pyright: ignore` in `src/` and `tests/`. It turns off the check that the parametrized reasons are valid `ReasonCategory` values. A typo such as `"edits"` in the parametrize list would only show up as a test failure, not a type error.
   - **Fix:** type the parameter the way the new engine test file already does, and remove the ignore comment:
     ```python
     from typing import Literal
     ...
     def test_revision_yields_one_not_processed_outcome_and_reads_nothing(
         observation: EditObservation | DeleteObservation,
         reason: Literal["edit", "delete"],
     ) -> None:
         ...
                 reason=reason,
     ```

### Positive Notes

- Moving the shared ending into `_hole` leaves `step_missed` behaving exactly as before: it still collects distinct deals by serial, in reference order, before the ending runs. The binding, holes, composition and acceptance suites all stay green.
- `step_revised` is a one-line call that never reads `kind` or `reason`, so it cannot treat an edit and a delete differently. `test_delete_and_edit_give_the_same_holes` covers that.
- The engine tests check the effects that would otherwise go wrong silently:
  - Bulk messages hole their deals in the order the ledger recorded them.
  - A closed deal still takes the hole.
  - An unrecorded id leaves `message_record()` unchanged.
  - The deal's next partial take on a remainder base carries `Uncertainty("levels", HOLE_REASON)`.
- The flow tests check that an edit whose content holds a `Photo` still leaves the recording reader with no calls (`calls == []`).
- Re-recording an id in `_hole` is safe: `DealLedger.record` skips a deal whose serial is already recorded, so the ledger gets no duplicate entries.