## Code Review Summary

**Files Reviewed:** 7 source and test files: `signals/__init__.py`, `signals/results.py`, `channel/__init__.py`, `channel/facts.py`, `channel/deals.py`, `channel/engine.py`, `tests/test_deal_engine_entries.py`.
**Risk Level:** 🟢 Low

Both earlier findings are fixed, and I found no new issues.

Between `3efe7bf` and `69469cf`, the only code-side change is three docstrings in `tests/test_deal_engine_entries.py`. The other changed files are orchestrator artifacts under `.ai-factory/`, and the source files under `src/` are byte-identical to the last pass. I checked out `69469cf` in a separate worktree and removed it afterwards; the run's HEAD was not moved. On that commit, `uv run pytest` reports 56 passed, `uv run pyright` reports 0 errors and `uv run ruff check .` is clean.

### Verdicts on the previous review

1. **`test_levels_list_entries_first` cited the wrong ruling: Fixed.**
   The docstring now reads:
   > `"""A result lists entry levels first, then take levels."""`

   The O25 citation is gone, so the test no longer credits the ordering to an unrelated ruling. The ordering comes from the task spec's Opening § Levels, which a test comment cannot cite. Leaving the docstring without a citation is the right choice.

2. **Stop tests cited no rule: Fixed.**
   The two tests now read:
   > `def test_triggered_stop_without_timeframe() -> None:`
   > `    """Deal meaning (Stops): a triggered stop with no timeframe is marked uncertain."""`

   > `def test_breakeven_stop_keeps_level() -> None:`
   > `    """Deal meaning (Stops): a breakeven stop keeps its stated level."""`

   Both now cite the team decision on stop kinds in the governing doc. This matches the form `test_default_take_shares` already uses ("Deal meaning (Takes)").

### Context Gates
- **Architecture (OK):** `domain/channel` holds the facts, the ledger and the engine, and `domain/signals` holds the results, as the module outline in `ARCHITECTURE.md` lays out. `signals` imports nothing from `channel`, and the domain uses only the standard library.
- **Rules (OK):** `RULES.md` sets no project-specific rules.
- **Roadmap (OK):** task 3.1 in `.ai-factory/roadmaps/trickster77777.md` links to `Spec: .ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md`. The code conforms to that spec's Shared pins and Opening rules, and to `docs/workloads/telegram-signals.md` § Deal meaning and § Result contract.

### Critical Issues
None.

### Positive Notes
- The fixes stay within the findings: they change only docstrings and add no unrelated edits.
- The new citations point at sections of `docs/`, never at the plan layer, as the global rule on comments requires.
- Everything the last review confirmed still holds in the unchanged engine: entry shares are exact `Fraction` values and are computed only when entry levels exist; each uncertainty element is listed once with the fact's gap first; and every unhandled class, reference kind or level role raises `NotImplementedError`.

## Deferred observations
- Affects: Phase 3 tasks that remove the `NotImplementedError` paths (3.5 / 3.6 and the non-entry classes) — `DealEngine.step` builds its results lazily inside `tuple(...)`. If a fact later in a batch raises `NotImplementedError`, the deals that earlier facts in the batch opened stay in the ledger, but their results are lost with the exception. The spec chooses to raise for unhandled cases, so this is fine for now. If any raising path stays permanent, those tasks should decide whether `step` must be atomic.

REVIEW_PASS