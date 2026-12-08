`default_registry` now registers the first profile under the configured channel id as well as the export title, and `run_export` passes `settings.channel_id` to it. `uv run pyright` (0 errors), `uv run ruff check .` and `uv run pytest` (772 passed, 11 skipped, 66 deselected) all pass.

**Registry** (`src/analyst/app/composition.py`)
- `default_registry(channel_id: int | None = None)` builds one `TradersTeamProfile` and maps `TRADERS_TEAM_IDENTITY` to it.
- When `channel_id` is set, `str(channel_id)` is mapped to the same object, not an equal copy.

**Tests** (`tests/test_composition.py`)
- `test_run_export_fails_for_an_unregistered_configured_channel` is replaced by `test_run_export_finds_the_first_profile_under_a_configured_channel`. It only checks that `run_export` returns an iterator and does not consume it.
- Added three tests:
  - `default_registry()` has only the export-title key.
  - `default_registry(12345)` has both keys, and the two entries are the same object.
  - A `compose` run over observations stamped `source="12345"` prints the same lines as running `ObservationFlow` directly.
- To build those observations, `observe` and `three_messages` take an optional `source` argument that defaults to `TRADERS_TEAM_IDENTITY`, so existing callers are unchanged.
- `test_unregistered_identity_fails_before_the_first_line` and `test_run_export_rejects_telegram_mode` are untouched.

No deviations: the files matched the plan.