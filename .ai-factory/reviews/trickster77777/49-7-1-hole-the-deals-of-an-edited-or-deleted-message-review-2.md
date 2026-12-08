## Code Review Summary

**Files Reviewed:** 7 (4 source files, 3 test files). The only change since the last review is in `tests/test_observation_flow.py`.
**Risk Level:** 🟢 Low

I reviewed `c9a0293e` without moving the run's HEAD, which is still at the base `3e4d8a32`. The working tree's `src/` and `tests/` match `c9a0293e`. Between `08e111a8` and `c9a0293e`, the only change outside `.ai-factory/` is in `tests/test_observation_flow.py`.

### The previous finding

**1. The diff added a `pyright: ignore` that could be avoided: Fixed.**

I read the whole file. `test_revision_yields_one_not_processed_outcome_and_reads_nothing` now types `reason` as `Literal["edit", "delete"]`:

```python
from typing import Literal
...
def test_revision_yields_one_not_processed_outcome_and_reads_nothing(
    observation: EditObservation | DeleteObservation,
    reason: Literal["edit", "delete"],
) -> None:
    ...
        Outcome(
            kind="not processed",
            reason=reason,
            source="channel",
            message_id=5,
            time=TIME,
        ),
```

A search of `src` and `tests` for `pyright: ignore` finds nothing. `uv run pyright` reports `0 errors, 0 warnings, 0 informations`, so the three parametrized reason strings now check against `Literal["edit", "delete"]`.

### Gates on `c9a0293e`

- `uv run pyright`: 0 errors.
- `uv run ruff check .`: all checks passed.
- `uv run pytest` on the three suites this task touches (`test_observation_flow.py`, `test_deal_engine_revisions.py`, `test_revision_observations.py`): 27 passed.

I did not re-run the full suite. The source files are byte-identical to `08e111a8`, where it passed (769 passed, 11 skipped, 66 deselected).

### Context Gates

- **Architecture (`.ai-factory/ARCHITECTURE.md`): OK.** The new types and `step_revised` are in `domain/channel`, and the routing is in `app/flow.py`. The ports are unchanged.
- **Rules (`.ai-factory/RULES.md`): OK.** The file sets no project-specific rules.
- **Roadmap: OK.** Line 7.1 of `.ai-factory/roadmaps/trickster77777.md` and its task spec `0057-…` still match the change.
- **Governing spec: OK.** The code matches § Edits and deletes and § Deal meaning, "A hole in a deal's chain" of `docs/workloads/telegram-signals.md`, unchanged from the last review.

### New issues

None. The new change only adds a type annotation and removes the ignore comment. It changes no runtime behaviour.

### Critical Issues

None.

### Positive Notes

- The fix takes the same approach as the `revision` helper in `tests/test_deal_engine_revisions.py`, which also types `reason` as `Literal["edit", "delete"]`. The suite again has no type-check suppressions.
- The implementer's deviation note says plainly that the first round's fix had not actually been applied. That made this re-check quick to confirm.

REVIEW_PASS