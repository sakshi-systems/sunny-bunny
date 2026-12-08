`run` now replaces `run_export`, and the other plan tasks are done. `uv run pyright` reports 0 errors and `uv run ruff check .` passes. `uv run pytest` gives 832 passed, 11 skipped and 66 deselected, and a search of `src` and `tests` finds no `run_export`.

- **Settings:** `RelaySettings` is new in `src/analyst/config/relay.py` and exported from `analyst.config`.
- **Composition:** `src/analyst/app/composition.py` has `SourceModeMismatchError`, `MissingRelaySettingsError`, a private `_relay_settings` and `run`. In telegram mode `run` imports `analyst.adapters.telegram.relay` inside the branch, so the module has no module-level `telethon` or relay import.
- **App exports:** `analyst.app` exports `run`, both errors and `SourceFailedError`.
- **Command:** the `export` argument is now `nargs="?"`. `UnknownSourceIdentityError`, `SourceModeMismatchError` and `MissingRelaySettingsError` print to standard error and return 2. A `SourceFailedError` during printing prints to standard error and returns 1. Other exceptions propagate.
- **README:** "Repository setup" names the four `ANALYST_TELEGRAM_*` variables and what each holds. It also says that in telegram mode `ANALYST_CHANNEL_ID` is the marked `-100…` form.
- **Tests:** I added `tests/test_relay_settings.py` and `tests/test_import_boundary.py`. I updated `tests/test_composition.py` and `tests/test_cli.py`.

No point where the files disagreed with the plan.