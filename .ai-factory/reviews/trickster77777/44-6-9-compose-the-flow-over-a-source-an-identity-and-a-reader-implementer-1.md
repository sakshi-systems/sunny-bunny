The reader now has an `identity` property, and `app/composition.py` has `compose` and `run_export`. Pyright and ruff pass, and the full suite passed (689 tests) before ruff's import-order fix to `tests/test_composition.py`. After that fix I re-ran only the composition and saved-export reader tests, and they pass.

- **Reader:** `SavedExportReader.identity` and a private `_source` helper now produce the source string. `observations()` uses `_source` for the stamped source, so the two can't diverge. With no `channel_id`, it still raises on any untitled page.
- **Composition:** `compose` is a plain function that checks the registry before it touches the source, then returns lazy lines. `run_export` rejects `source_mode="telegram"` with a `ValueError` naming `ANALYST_SOURCE_MODE`. `app/__init__.py` re-exports the new names alongside `ObservationFlow`.
- **Tests:** `tests/test_composition.py` is new, with the single `@pytest.mark.slow` test included. Three identity tests went into `tests/test_saved_export_reader.py`.

No deviations: the plan matched the files.