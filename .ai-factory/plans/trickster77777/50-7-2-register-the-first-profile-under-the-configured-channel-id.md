# Plan: Register the first profile under the configured channel id

## Context
`default_registry()` in `src/analyst/app/composition.py` registers `TradersTeamProfile` only under `TRADERS_TEAM_IDENTITY` (`"Traders team by Mozart"`). `run_export` builds `SavedExportReader(export_root, settings.channel_id)`, and that reader's `identity` is `str(channel_id)` whenever an id is set. So a configured channel id finds no profile, and the run stops with `UnknownSourceIdentityError`. The governing spec ([Source identity](docs/workloads/telegram-signals.md#observations)) says the first profile is registered both under the export title and under the configured channel id. This task makes the code do that. While only one profile exists, any configured id finds it; the docs already state this tautology.

## Settings
- Testing: yes (the task spec names the tests to change in `tests/test_composition.py`)
- Logging: minimal
- Docs: no (the governing spec already states this behaviour)

## Tasks

### Registry

- [ ] **Accept an optional channel id in `default_registry` and pass it from `run_export`**
  Files: `src/analyst/app/composition.py`
  - Change the signature to `default_registry(channel_id: int | None = None) -> dict[str, ChannelProfileProtocol]`.
  - Build one `TradersTeamProfile()` instance. Always map `TRADERS_TEAM_IDENTITY` to it. When `channel_id is not None`, also map `str(channel_id)` to that same object. Both keys must point to one object, not two equal instances.
  - In `run_export`, change the last line to `compose(reader, identity, charts, default_registry(settings.channel_id))`.
  - Leave these unchanged: `compose`, `UnknownSourceIdentityError`, the telegram-mode `ValueError` in `run_export`, `ObservationFlow`, and the `analyst.app` re-export in `src/analyst/app/__init__.py` (the name stays the same).
  - Existing callers of `default_registry()` with no argument keep working without edits: `tests/test_case_acceptance.py` and the other tests in `tests/test_composition.py`.

### Tests

- [ ] **Update `tests/test_composition.py`** (depends on the registry task)
  Files: `tests/test_composition.py`
  - Replace `test_run_export_fails_for_an_unregistered_configured_channel` with a test such as `test_run_export_finds_the_first_profile_under_a_configured_channel`. It calls `run_export(SAMPLE, AnalystSettings(channel_id=12345))` and asserts that it returns without raising (for example, the result is an iterator). The test does not consume any line, so it stays fast and unmarked, like the test it replaces. Keep `test_unregistered_identity_fails_before_the_first_line` unchanged: it still pins the stop for an identity with no registered profile.
  - Add a test that `default_registry()` has the keys `{TRADERS_TEAM_IDENTITY}` only.
  - Add a test that `default_registry(12345)` has the keys `{TRADERS_TEAM_IDENTITY, "12345"}`, and that `registry["12345"] is registry[TRADERS_TEAM_IDENTITY]`.
  - Add a test of `compose` over a `StubSource` whose observations carry `source="12345"`. Build them like the existing `observe`/`three_messages` helpers, either by parametrizing the source or by using `dataclasses.replace` / a small variant helper. Call it with identity `"12345"`, `FailingReader()` and `default_registry(12345)`. It must print the same lines, in the same order, as running `ObservationFlow(TradersTeamProfile(), FailingReader(), DealEngine())` over the same source, following `test_lines_follow_the_flow_in_source_order`.
  - Keep `test_run_export_rejects_telegram_mode` as it is.
  - Run the gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest`.