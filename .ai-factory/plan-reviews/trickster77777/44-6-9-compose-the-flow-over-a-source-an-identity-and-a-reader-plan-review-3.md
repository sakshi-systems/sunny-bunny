## Code Review Summary

**Files Reviewed:** 5 planned files: `src/analyst/adapters/telegram/saved_export.py`, `src/analyst/app/composition.py` (new), `src/analyst/app/__init__.py`, `tests/test_saved_export_reader.py` and `tests/test_composition.py` (new). I also read the code around them: `app/flow.py`, `config/settings.py`, `ports/*`, the `__init__.py` files of the `telegram`, `ocr`, `output` and `traders_team` packages, `adapters/ocr/reader.py` and `tags.py` (`new_engine`), `adapters/output/serializer.py`, `tests/test_observation_flow.py`, `tests/test_settings.py`, `tests/test_profile_outcomes.py`, `tests/test_profile_entries.py` and the `pyproject.toml` pytest settings.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** ARCHITECTURE "Dependency Rules" says `app` holds two modules under two rules: the flow uses only the domain and `ports`, and only composition uses adapters, profiles and `config`. The plan leaves `flow.py` alone and limits `composition.py` to exactly those layers. Nothing under `adapters/` or `profiles/` imports `analyst.app`, so the new re-exports in `app/__init__.py` cannot create an import cycle.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches contract line 6.9 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag (`0052-…`) is covered item by item: reader identity, `compose`, `run_export`, `default_registry`, `UnknownSourceIdentityError` and both test files. It also matches "Contracts the phase rests on" in the Phase 6 note (two layers, identity read once from the reader's own attribute and not from the port, one profile under several identities) and "Source identity" in `docs/workloads/telegram-signals.md`. Task 6.10's CLI imports only `analyst.app`, so it needs `UnknownSourceIdentityError` and `run_export` re-exported from `app/__init__.py`. The plan adds both and stores `identity` on the error.

What I checked against the code:
- **Order and lines scenario:** I ran it with the real `TradersTeamProfile`, `DealEngine` and `serialize`. The three messages give `result` (deferred entry, `1000pepe_l_25`), then `outcome` / `not processed` / `outside the vocabulary`, then `result` (deferred entry, `vet_l_5`). `FailingReader` is never called. The planned assertions hold.
- **Slow scenario:** I ran it the same way. The first observation of the sample is 8700, source `"Traders team by Mozart"`, and the first line `run_export` produces is a `result` with `message_id` 8700. Building `RapidOcrChartReader` calls `new_engine()`, which took about 0.4 s. So the non-slow `run_export` tests that build it before the identity error are acceptable.
- **Identity:** `observations()` returns a fully parsed tuple and checks the title of every page when `channel_id` is unset. The plan keeps that loop and gives `_source` the first page's document, which is already parsed. The untitled-`messages.html` case therefore raises the same type with the same message from `identity` and from `observations()`.
- **Settings:**
  - `AnalystSettings` rejects `telegram` mode without a `channel_id`, so the telegram test has to pass one. The plan does.
  - Environment variables fill any field not passed as a keyword. Without the autouse fixture, a stray `ANALYST_SOURCE_MODE=telegram` would turn the `channel_id=12345` test into the wrong `ValueError`. The fixture copied from `tests/test_settings.py` closes that gap.
- **Pyright strict:**
  - `map(serialize, …)` matches `Iterator[str]`.
  - A `dict[str, TradersTeamProfile]` literal matches `Mapping[str, ChannelProfileProtocol]`, because `Mapping` is covariant in its value type.
  - `default_registry`'s declared return type makes the dict literal infer correctly.
- **Earlier plan reviews:** both points from plan-review 2 are fixed. The middle message is now out-of-vocabulary (`"not processed"`), and the two entries use different tags.

### Critical Issues
None.

### Positive Notes
- One `_source` helper feeds both `identity` and `observations()`, so the two values cannot drift apart. The first page is not parsed twice inside `observations()`.
- `compose` is a plain function, and the "unregistered identity" test calls it with a `FailingSource` and without `next()`. Together they prove the error comes before any line or any read.
- The telegram test checks both that a `ValueError` is raised and that it is not an `UnknownSourceIdentityError`. This catches the subclass that `pytest.raises(ValueError)` alone would let through.
- The plan states its assumptions about the code up front: the per-page title check, the settings validator and environment reading. Each one matches the code.

PLAN_REVIEW_PASS