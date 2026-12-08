# Plan: 7.6 — Run the source the mode names

## Context
This replaces `run_export` with composition's `run(export_root: Path | None, settings, relay_settings)`. The source mode picks the source: export mode reads the saved export, and telegram mode builds the new `RelaySettings` and composes a lazily imported `TelegramRelay`. The `analyst-signals` command makes its path optional, exits 2 on a refusal and 1 when the relay fails. The governing text is the task spec `.ai-factory/specs/trickster77777/0062-run-the-source-the-mode-names.md`. Its "After" section is the contract and the plan follows it; ARCHITECTURE "Composition root" agrees with it.

Ground truth checked:
- `src/analyst/app/composition.py`: `run_export` raises a plain `ValueError` in telegram mode.
- `src/analyst/adapters/cli/main.py`: the `export` positional is required, and the command calls `run_export`.
- `src/analyst/app/__init__.py`: exports `run_export`.
- `src/analyst/adapters/telegram/relay.py`: `TelegramRelay(api_id, api_hash, session, media_root, channel_id, *, clock=...)` imports `telethon` at module level, while `analyst.adapters.telegram.__init__` exports only the saved-export reader.
- `src/analyst/ports/__init__.py`: already exports `SourceFailedError`.
- Callers of `run_export`: the command, `tests/test_composition.py` and `tests/test_cli.py`.

Strict Pyright reports `reportCallIssue` on a bare `RelaySettings()`, so each call that reads only the environment carries `# pyright: ignore[reportCallIssue]`.

The serializer prints a result's deal in the `"deal"` field, and its `"deals"` field is empty. An outcome names its deals in `"deals"`.

## Settings
- Testing: yes (the spec names four test files)
- Logging: minimal
- Docs: yes (README "Repository setup" only)

## Tasks

### Settings

- [ ] **Add `RelaySettings`**
  Files: `src/analyst/config/relay.py`, `src/analyst/config/__init__.py`
  - Create `RelaySettings(BaseSettings)` with `model_config = SettingsConfigDict(env_prefix="ANALYST_TELEGRAM_")`, following the style of `AnalystSettings` in `settings.py`.
  - It has four required fields and none has a default: `api_id: int`, `api_hash: str`, `session: Path` and `media_root: Path`.
  - Add a short docstring:
    - `session` is the stored session's path without the `.session` suffix.
    - `media_root` is the one directory live photos land in.
  - Set no `env_file`.
  - In `config/__init__.py`, add `from .relay import RelaySettings as RelaySettings` beside `AnalystSettings`.

### Composition

- [ ] **Replace `run_export` with `run`** (depends on "Add `RelaySettings`")
  Files: `src/analyst/app/composition.py`

  New error classes:
  - **`SourceModeMismatchError(ValueError)`:** the constructor is `__init__(self, mode: str, path_given: bool)`.
    - It stores `self.mode` and `self.path_given`.
    - Its message is `f"ANALYST_SOURCE_MODE is {mode} but {'a' if path_given else 'no'} saved-export path was given"`.
  - **`MissingRelaySettingsError(ValueError)`:** the constructor is `__init__(self, variables: tuple[str, ...])`.
    - It stores `self.variables`.
    - Its message is `"missing or invalid relay settings: " + ", ".join(variables)`.

  Private relay-settings builder:
  - Add `_relay_settings(given: RelaySettings | None) -> RelaySettings`. It returns `given or RelaySettings()  # pyright: ignore[reportCallIssue]`.
  - It catches `pydantic.ValidationError` and raises `MissingRelaySettingsError` from it.
  - The variable names come from `error.errors()`: for each error, take `"ANALYST_TELEGRAM_" + str(loc[0]).upper()`, deduplicated, in the order the errors arrive.

  `run(export_root: Path | None, settings: AnalystSettings | None = None, relay_settings: RelaySettings | None = None) -> Iterator[str]`:
  - It is a plain function, not a generator.
  - It begins with `settings = settings or AnalystSettings()`.
  - **Mismatch:**
    - telegram mode with a path raises `SourceModeMismatchError("telegram", True)`;
    - export mode with `None` raises `SourceModeMismatchError("export", False)`.
  - **Export branch:** keep the body of `run_export` unchanged (`SavedExportReader`, `RapidOcrChartReader(export_root)`, `reader.identity`, `default_registry(settings.channel_id)`).
  - **Telegram branch:**
    - Build `relay_settings = _relay_settings(relay_settings)`.
    - Use `channel_id = settings.channel_id`, which `AnalystSettings` already requires in telegram mode. Narrow it for Pyright with `assert channel_id is not None`.
    - Import the relay module inside the branch: `from analyst.adapters.telegram import relay as live`.
    - Build `live.TelegramRelay(api_id, api_hash, session, media_root, channel_id)` from the relay settings. Looking it up on the module at call time lets tests patch it.
    - Build `charts = RapidOcrChartReader(media_root)`, using composition's module-level name so tests can patch it.
    - Return `compose(relay, str(channel_id), charts, default_registry(channel_id))`.
  - Delete `run_export`.
  - No module-level import of the relay or of `telethon` may appear.

- [ ] **Update the `app` exports** (depends on "Replace `run_export` with `run`")
  Files: `src/analyst/app/__init__.py`
  - Remove the `run_export` export.
  - Export `run`, `SourceModeMismatchError` and `MissingRelaySettingsError` from `.composition`.
  - Re-export `SourceFailedError` from `analyst.ports`, in the same `X as X` style.

### Command

- [ ] **Make the path optional and map errors to exit codes** (depends on "Update the `app` exports")
  Files: `src/analyst/adapters/cli/main.py`
  - The `export` argument becomes `nargs="?"`, with help text saying a path is given in export mode and omitted in telegram mode. Update the parser description so it covers both sources.
  - Read `export: str | None = args.export`. Do not use `str(args.export)`, because it would turn an absent path into the string `"None"`.
  - Call `run(Path(export) if export is not None else None)`.
  - **Exit 2:** `except (UnknownSourceIdentityError, SourceModeMismatchError, MissingRelaySettingsError)` prints the error to standard error and returns 2.
  - **Exit 1:** wrap the printing loop in `try` / `except SourceFailedError`. The handler prints the message to standard error and returns 1. Lines already printed (`flush=True`) stay printed.
  - All other exceptions, `KeyboardInterrupt` included, propagate.
  - Imports stay limited to `analyst.app` and the standard library.

### Docs

- [ ] **Name the relay variables in README** (depends on "Add `RelaySettings`")
  Files: `README.md`
  - In "Repository setup", in the sentence that describes the second settings class, name the four variables: `ANALYST_TELEGRAM_API_ID`, `ANALYST_TELEGRAM_API_HASH`, `ANALYST_TELEGRAM_SESSION` and `ANALYST_TELEGRAM_MEDIA_ROOT`.
  - Say what each one holds. The session variable is the stored session's path without the `.session` suffix.
  - Add that in telegram mode `ANALYST_CHANNEL_ID` is the channel's marked `-100…` form: the form Telegram clients show, which the library takes as given.
  - Write in present tense and do not narrate the change. Leave the rest of the paragraph as it is.

### Tests

- [ ] **Settings tests** (depends on "Add `RelaySettings`")
  Files: `tests/test_relay_settings.py`
  - Add an autouse fixture that deletes every `ANALYST_TELEGRAM_*` variable, plus `ANALYST_SOURCE_MODE` and `ANALYST_CHANNEL_ID`, like the fixture in `tests/test_settings.py`.
  - **All four set:** `api_id` is an `int`, and `session` and `media_root` are `Path`s.
  - **Each field missing**, parametrized: the `ValidationError` has an error with `loc == (field,)`.
  - **Invalid id:** `ANALYST_TELEGRAM_API_ID=abc` gives an `int_parsing` error on `("api_id",)`.
  - **No cross-talk:** with all four set plus `ANALYST_SOURCE_MODE=telegram` and `ANALYST_CHANNEL_ID=-100123`, `AnalystSettings()` constructs.
  - Every `RelaySettings()` call carries `# pyright: ignore[reportCallIssue]`.

- [ ] **Composition tests** (depends on "Replace `run_export` with `run`")
  Files: `tests/test_composition.py`

  Existing tests:
  - Import `run`, `SourceModeMismatchError` and `MissingRelaySettingsError` instead of `run_export`.
  - Extend the env fixture so it also clears `ANALYST_TELEGRAM_*`.
  - Change `test_run_export_finds_…` and the slow `test_run_export_prints_the_first_observation_first` to call `run`. Rename them to `test_run_…`.
  - Replace `test_run_export_rejects_telegram_mode` with two tests:
    - `run(SAMPLE, AnalystSettings(source_mode="telegram", channel_id=12345))` raises `SourceModeMismatchError` matching `ANALYST_SOURCE_MODE`;
    - `run(None, AnalystSettings())` raises `SourceModeMismatchError` matching `ANALYST_SOURCE_MODE`.

  Telegram path test:
  - Monkeypatch `analyst.adapters.telegram.relay.TelegramRelay` with a fake class. Its constructor records its positional arguments. Its `observations()` yields three items, each with source `"-100123"` and the timezone-aware `TIME`:
    - `MessageObservation(message_id=30, content=Content(text="📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5", media=None), reply_to=None)`;
    - `EditObservation(message_id=30, content=Content(text=<the same text>, media=None))`;
    - `DeleteObservation(message_id=30)`.
  - Monkeypatch `analyst.app.composition.RapidOcrChartReader` with a stub class. It takes a root, and its `read` raises `AssertionError`.
  - Call `run(None, AnalystSettings(source_mode="telegram", channel_id=-100123), RelaySettings(api_id=1, api_hash="h", session=tmp_path / "s", media_root=tmp_path / "m"))`.
  - Assert the recorded constructor values are `(1, "h", tmp_path / "s", tmp_path / "m", -100123)`.
  - Parse the lines and assert:
    ```python
    result, edit, delete = parsed  # exactly three lines
    assert result["type"] == "result" and result["deal"] == "vet_l_5"
    assert edit["type"] == "outcome" and edit["reason_category"] == "edit"
    assert edit["deals"] == [result["deal"]]
    assert delete["type"] == "outcome" and delete["reason_category"] == "delete"
    assert delete["deals"] == [result["deal"]]
    ```

  Settings errors:
  - **Missing variable:** set `ANALYST_TELEGRAM_API_ID`, `ANALYST_TELEGRAM_SESSION` and `ANALYST_TELEGRAM_MEDIA_ROOT`, leave `ANALYST_TELEGRAM_API_HASH` unset, and call `run(None, AnalystSettings(source_mode="telegram", channel_id=-100123))`. It raises `MissingRelaySettingsError`, and both the message and `.variables` name `ANALYST_TELEGRAM_API_HASH`.
  - **Invalid id:** set all four with `ANALYST_TELEGRAM_API_ID=abc`. The error names `ANALYST_TELEGRAM_API_ID`.

- [ ] **CLI tests** (depends on "Make the path optional and map errors to exit codes")
  Files: `tests/test_cli.py`
  - Stub `run` on the CLI module instead of `run_export`. The stub's signature is `(export_root: Path | None) -> Iterator[str]`.
  - **Ordered output:** the existing test keeps checking order and that standard output holds nothing else.
  - **Absent path:** `main([])` passes `None` to `run`.
  - **Refusals**, parametrized over `UnknownSourceIdentityError("Some other channel")`, `SourceModeMismatchError("telegram", True)` and `MissingRelaySettingsError(("ANALYST_TELEGRAM_API_ID",))`: each returns 2 with an empty standard output and `str(error)` on standard error.
  - **Relay failure:** a stub generator yields two lines, then raises `SourceFailedError("lost")`. The result is exit code 1, standard output holds exactly the two lines, and "lost" is on standard error.
  - Import the errors from `analyst.app`.
  - Keep the `ast` import scan.

- [ ] **Import boundary tests** (depends on "Update the `app` exports")
  Files: `tests/test_import_boundary.py`
  - **Imports alone:** run `subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)`. The code imports `analyst.app`, `analyst.adapters.telegram` and `analyst.adapters.cli`, then exits non-zero if any key in `sys.modules` is `telethon` or starts with `telethon.`.
  - **Export run**, marked `@pytest.mark.slow`: the subprocess runs `next(run(Path(sys.argv[1]), AnalystSettings(source_mode="export", channel_id=None)))` and makes the same check. The sample export path is passed as an argument.
  - Both tests run in a subprocess because other tests load `telethon` into the pytest process.
  - Assert the return code is 0, and show stderr in the assertion message.

### Verification

- [ ] **Run the gates** (depends on all of the above)
  Files: none
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All must be clean.
  - A plain `pytest` already includes the `slow` tests, because `addopts` deselects only `export`.
  - Search `src` and `tests` for `run_export`; the search must find nothing.