## Code Review Summary

**Files Reviewed:** 5. The changed files are `src/analyst/adapters/telegram/saved_export.py`, `src/analyst/app/composition.py`, `src/analyst/app/__init__.py`, `tests/test_composition.py` and `tests/test_saved_export_reader.py`. I also checked them against the task spec `0052-…`, ARCHITECTURE's "Dependency Rules" section and the "Source identity" section of `docs/workloads/telegram-signals.md`.
**Risk Level:** 🟢 Low

I ran the gates on a separate worktree of the iteration commit, which I have since removed:
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: clean.
- `uv run pytest`: 689 passed, including the `slow` test.

### Context Gates

- **Architecture: OK.**
  - `composition.py` is the only new module that imports adapters, profiles and `config`.
  - `app/flow.py` is untouched, so it still uses only the domain and `ports`.
  - No module under `domain/`, `ports/`, `adapters/` or `profiles/` imports `analyst.app`, so the new re-exports in `app/__init__.py` cause no import cycle.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The contract line is task 6.9 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `0052-…`. The code does everything the spec's "After" section lists:
  - **Reader identity:** a read-only `identity` that parses only the first page, comes from the same helper `observations()` uses, and leaves `SourceObservationProtocol` unchanged.
  - **`compose`:** a plain function, not a generator, that checks the registry before it reads the source and returns `map(serialize, …)` lazily.
  - **`run_export`:** rejects `telegram` mode with a `ValueError` naming `ANALYST_SOURCE_MODE`, reads `identity` once, and passes the export root to `RapidOcrChartReader`.
  - **Tests:** every test the spec lists is present.
- **Governing spec: OK.** The code follows "Source identity" in `telegram-signals.md`: the configured identity wins over the title, the profile is chosen by registry lookup, and an unregistered identity stops the run with an error naming it.

### Critical Issues

None.

### Minor Issues

1. **The "no channel title" error is still built in two places** (`src/analyst/adapters/telegram/saved_export.py`, `_source` and the loop in `observations()`).
   - `_source` builds `f"{first.name}: the page has no channel title"`.
   - The per-page loop in `observations()` builds the same f-string separately.
   - The task's aim is that the source and its failure come from one place, but now the same condition has two error messages that can drift apart.
   - `test_identity_without_a_title_fails_like_the_observations` would not catch that drift. Page 1 always fails inside `_source` first, so the loop's copy is only reached for later pages, and no test compares messages for those.
   - The fix is to have the loop reuse the helper, which also drops the second literal:
     ```python
     source = self._source(documents[0][0], documents[0][1])
     if self._channel_id is None:
         for path, document in documents[1:]:
             self._source(path, document)
     ```
     This keeps today's behavior: with no `channel_id`, any untitled page raises an error naming that page, and `test_missing_title_names_the_page` still holds. It also stops page 1's title from being looked up twice.

### Positive Notes

- `compose` is a plain function that returns `map(...)`, so `UnknownSourceIdentityError` is raised when `compose` is called, before any line. `test_unregistered_identity_fails_before_the_first_line` proves this by never calling `next()` and using a `FailingSource`.
- `UnknownSourceIdentityError` stores `.identity`, which is what the CLI in 6.10 will need.
- The autouse fixture that clears `ANALYST_SOURCE_MODE` and `ANALYST_CHANNEL_ID` stops the developer's shell from leaking into `AnalystSettings()`.
- The order test chose its middle message well: a vocabulary miss gives a plain "not processed" outcome, and the second entry uses a different tag so it is not treated as a repeated announcement.
- `observations()` reuses the first page it has already parsed, so it does not parse that page a second time.