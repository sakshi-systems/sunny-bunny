## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/deals.py`, `tests/test_deal_engine_reused_tags.py`)
**Risk Level:** 🟢 Low

I checked commit `911ebb6` in a scratch worktree, which I removed afterwards. All three gates pass there: `uv run pytest` (122 passed), `uv run pyright` (0 errors, 0 warnings) and `uv run ruff check .`. Between the two iterations only `_add_on` in `engine.py` and the stop-less add-on test changed; the rest of the `.ai-factory/` changes are orchestrator artifacts.

### Previous Findings

**1. An add-on with a stop of kind `none` erased the deal's stored stop — Fixed.**

Current `_add_on` in `src/analyst/domain/channel/engine.py`:

```python
        stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
        if stop.kind != "none":
            deal.restate(None, stop)
```

- **Both forms of "no stop" are covered.** `_resolve_stop` turns both `None` and `FactStop("none", None)` into `Stop("none")`, so neither form reaches `restate` now. The ledger stop stays as it was, and so does the automatic breakeven move.
- **A stated stop still replaces the ledger stop.** A triggered or breakeven stop is unchanged by the fix, so `test_add_on_with_a_stop_replaces_the_ledger_stop` still holds.

Current test in `tests/test_deal_engine_reused_tags.py`:

```python
@pytest.mark.parametrize("silence", [None, FactStop("none", None)])
def test_stopless_add_on_leaves_the_ledger_stop_for_a_later_stop_out(
    silence: FactStop | None,
) -> None:
    """O15: the add-on's own none stop, stated or silent, is not the deal's stop."""
    ...
    step_one(engine, add_on(TAG_A, "3", stop=silence))
    ...
    assert result.stop == Stop("triggered", "1D", Decimal("90"))
    assert all(item.element != "stop" for item in result.uncertainty)
```

The `FactStop("none", None)` case would fail against the old code: the stored stop became `Stop("none")`, so the assertion on the triggered stop fails. The test is therefore a real guard against this bug. `import pytest` follows the pattern of `tests/test_saved_export_reader.py` and `tests/test_settings.py`.

### Context Gates
- **Architecture:** PASS. The fix stays inside the engine's add-on handler, and the ledger keeps owning its transitions (`Deal.restate`).
- **Rules:** PASS. `RULES.md` sets no project-specific rules.
- **Roadmap:** PASS. Task 3.6 in `.ai-factory/roadmaps/trickster77777.md` names spec 0014 and `tests/test_deal_engine_reused_tags.py`, and both are delivered. The fix matches the spec's Add-on rule that a no-stop fact's `Stop(kind="none")` is the add-on's own stop, not the deal's stored stop.

### Critical Issues
None.

### Positive Notes
- **Root of the fix.** The check uses the resolved stop instead of the raw fact field, so the add-on's stored-stop rule and `_resolve_stop` share one definition of "no stop".
- **Test strength.** The new assertion that the later `stop-out` carries no `stop` uncertainty also rules out the confident-but-wrong "no stop" result.
- **Earlier notes still hold.** The serial-based deal identity, the serial-keyed first-take tracking, `_route` following the spec's resolution list, the single result-tag rewrite and `_split_entries` are unchanged.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md` (the task that owns `_change`) — `_change` still uses `if fact.stop is not None: … deal.restate(takes if takes else None, stop)`, so a `pending change` with `FactStop("none")` replaces the stored stop with `Stop("none")`. That code predates this task and sits outside task 3.6. The owner of the pending-change behavior should decide whether a `none` stop on a pending change counts as silence, as it now does for an add-on.

REVIEW_PASS