## Code Review Summary

**Files Reviewed:** 5 code files (`src/analyst/ports/chart.py`, `src/analyst/ports/__init__.py`, `src/analyst/app/__init__.py`, `src/analyst/app/flow.py`, `tests/test_observation_flow.py`) and 4 orchestrator artifacts
**Risk Level:** 🟡 Medium. The production code is correct. One test does not check what it claims to check.

I reran the gates on the iteration commit in a temporary worktree outside the run's tree, then removed it:
- `pytest tests/test_observation_flow.py`: 12 passed.
- `pyright` on the new code and tests: 0 errors.
- `ruff check .`: clean.

### Context Gates
- **Architecture: OK.** Under "Dependency Rules", the observation flow may depend on the domain and `ports` only. `app/flow.py` imports `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports`, `collections.abc` and `typing`, which fits. It serializes nothing, does not touch `ledger`, and holds no identity or settings.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The change matches contract line 6.7 in `.ai-factory/roadmaps/trickster77777.md` and its spec 0050:
  - the port signature;
  - the `match` ending in `assert_never`;
  - the eager single read of a photo;
  - the three-way branch on the profile's return;
  - the `run` loop over the source.

  Both DEVIATION lines are correct:
  - The probe files named in the spec do not exist.
  - `ChartEvidence` has the single field `tags`, so `ChartEvidence(())` is a valid way to build test evidence.

### Critical Issues

1. **`test_run_yields_entries_in_source_order` does not check source order.** (`tests/test_observation_flow.py`, `test_run_yields_entries_in_source_order`)
   - **Why it passes anyway:** The `Sequenced` stub returns `returns.pop(0)` whichever observation it gets. The assertion `[entry_.message_id for entry_ in got] == [5, 6, 7]` therefore follows the order of the stub's return list, not the order of the source (observations 1, 2, 3). If `run` reorders the source, the profile still returns 5, 6, 7 in that order, and the test still passes.
   - **Confirmed by mutation:** I changed `run` to `for observation in reversed(tuple(source.observations())):`, and all 12 tests still passed.
   - **Why it matters:** The spec calls this guarantee a silent-failure surface ("`run` yields entries in source order across observations"). A flow that reordered or reversed its source would produce wrong results with no signal, and this test is the only one that guards against it.
   - **Fix:** Tie the check to the source's observations, using either option below:
     - **Assert on the recorded calls:**
       ```python
       assert [call[1].message_id for call in calls] == [1, 2, 3]  # profile saw source order
       ```
       Narrow `call[1]` with an `isinstance(..., MessageObservation)` check so strict Pyright accepts it.
     - **Key the stub's return on the observation:** for example, a `dict[int, Returned]` keyed by `observation.message_id`, so each yielded entry depends on which observation produced it.

### Positive Notes
- `ObservationFlow.step` follows the spec exactly:
  - the photo is read before the profile is called;
  - the reader is never called for `None`, `AbsentMedia` or `Poll`;
  - the branches test `Outcome` first and `MissedMessage` second, so `got` narrows cleanly to `tuple[Fact, ...]` for `DealEngine.step`.
- The `assert_never` tail makes a later new kind of `Observation` show up as an error at this line, as the phase intends.
- The port copies the style of `ports/profile.py`, has nothing provider-specific in it, and the re-export keeps Ruff's import order.
- The tests use the real `DealEngine`. The missed-message case checks the engine's actual work: the outcome names the deal and the deal's `hole` is set. The ledger is read only in the assertion.
- The evidence test checks object identity (`is chart`), which catches a flow that copies or rebuilds the evidence.