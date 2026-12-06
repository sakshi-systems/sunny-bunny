## Code Review Summary

**Files Reviewed:** 7 source and test files (`signals/__init__.py`, `signals/results.py`, `channel/__init__.py`, `channel/facts.py`, `channel/deals.py`, `channel/engine.py`, `tests/test_deal_engine_entries.py`). The other changed files are orchestrator artifacts under `.ai-factory/`.
**Risk Level:** 🟢 Low

I checked out the iteration commit `3efe7bf` in a separate worktree, then removed it. On that commit, `uv run pytest` (56 passed), `uv run pyright` (0 errors) and `uv run ruff check .` (clean) all pass. The run's HEAD was not moved.

### Context Gates
- **Architecture (OK):** `domain/channel` holds facts, the ledger and the engine, and `domain/signals` holds results. This matches the module outline in `ARCHITECTURE.md`. `signals` imports nothing from `channel`, the domain uses only the standard library, and nothing imports `Observation`.
- **Rules (OK):** `RULES.md` sets no project-specific rules.
- **Roadmap (OK):** `.ai-factory/roadmaps/trickster77777.md` task 3.1 links to `Spec: .ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md`. I checked the code against that spec's Shared pins and Opening rules, and against `docs/workloads/telegram-signals.md` § Interpreted facts, § Deal meaning and § Result contract.

### Critical Issues
None.

The code matches the task spec:
- The closed `Literal` sets copy § Result contract exactly.
- Every naive `time` raises `ValueError`.
- An entry with no size gets `Decimal(1)`.
- Entry levels get `Fraction(1, n)` on base `size` only when n > 0, so an entry with no levels does not hit `ZeroDivisionError`.
- Take levels with a stated share keep it as stated. Take levels without one get a share on base `position`.
- A `deferred entry` gets `limit` and its levels go to `pendings`. The other entry classes keep the fact's execution kind and their levels go to `entries`.
- The stop is resolved the way the task spec says: `Stop("none", None, None)` with an uncertainty when the fact gives no stop; a triggered stop without a timeframe is marked uncertain; a breakeven stop keeps its stated level.
- Uncertainty lists each element once, the fact's gaps first, keeping the first reason (O20).
- Unhandled cases raise `NotImplementedError`: other action classes, reply and bulk references, a tag the ledger already holds, and other level roles.

### Minor Issues
1. **`tests/test_deal_engine_entries.py`, `test_levels_list_entries_first`: wrong ruling cited.** The docstring credits the ordering to O25. O25 ("a multi-zone pending and the wire's one price slot") rules that every level of a multi-zone pending stays visible. It says nothing about listing entry levels before take levels; that order comes from the task spec's Opening § Levels. A reader following the citation would find nothing that supports what the test asserts. Cite the task spec's rule instead, or drop the O25 reference.
2. **Same file: some stop tests cite no rule.** The task spec says each test cites the ruling it pins. `test_triggered_stop_without_timeframe` (planned case 7) and `test_breakeven_stop_keeps_level` pin the team decision on stop kinds in [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning) (Stops) but cite nothing. `test_default_take_shares` shows the expected form: it cites "Deal meaning (Takes)". Add "Deal meaning (Stops)" to both.

### Positive Notes
- `ledger.open` stays narrow and owns the deal's registration. The engine only dispatches and builds the result, as the Transitions pin asks.
- The deal stores the same `Level` objects as the result, with shares set. That keeps the result and the ledger consistent, and the deferred-entry and market-entry tests check it.
- `Decimal` and `Fraction` are built from text or ints throughout the tests, so the `706.70 == 706.7` and the sums to exactly 1 hold.
- The extra tests (a stated take share kept, a timed triggered stop with no uncertainty, a breakeven level kept, market-entry levels landing in `entries`) cover behavior the planned cases miss.

## Deferred observations
- Affects: Phase 3 tasks that remove the `NotImplementedError` paths (3.5 / 3.6 and the non-entry classes) — `DealEngine.step` builds its results lazily inside `tuple(...)`. If a fact later in a batch raises `NotImplementedError`, the deals opened by earlier facts in that batch stay in the ledger, but their results are lost with the exception. A two-fact probe under one tag confirmed this. The spec chooses to raise for unhandled cases, so this is fine for now. It stops mattering once later tasks handle every class and reference kind, but if any raising path stays permanent, those tasks should decide whether `step` must be atomic.