# Run the source the mode names

## Now

`run_export(export_root: Path, settings: AnalystSettings | None = None)` in `src/analyst/app/composition.py` reads `AnalystSettings`, raises a `ValueError` naming `ANALYST_SOURCE_MODE` when the mode is `telegram`, and otherwise builds `SavedExportReader`, `RapidOcrChartReader(export_root)` and returns `compose(reader, reader.identity, charts, default_registry(settings.channel_id))`. `adapters/cli/main.py` takes one required positional `export`, calls `run_export(Path(export))`, prints each line with `flush=True`, returns 2 with the message on standard error for `UnknownSourceIdentityError` and lets every other exception propagate. `app/__init__.py` exports `run_export`. `AnalystSettings` in `src/analyst/config/settings.py` has `env_prefix="ANALYST_"`, `source_mode` and `channel_id`, reads the process environment at each construction and needs no credential. `TelegramRelay` and `SourceFailedError` exist ([0060](0060-relay-new-messages-from-a-live-channel.md), [0061](0061-convert-and-relay-edits-and-deletions.md)); the registry holds the first profile under a configured id ([0058](0058-register-the-first-profile-under-the-configured-channel-id.md)).

[Printed form](../../../docs/workloads/telegram-signals.md#result-contract) and [ARCHITECTURE](../../ARCHITECTURE.md) ("Composition root", "Dependency Rules"): composition's outer layer takes the optional saved-export path, reads the source mode and refuses a path and a mode that disagree with an error the command prints; in telegram mode with no path it assembles the relay and runs live, each result printing as its message arrives; the command reads no settings; when the relay fails for good the run ends with an error the command prints and never goes quiet. The relay's API credentials, session path and media root are a second settings class that composition builds in the telegram branch only. The live adapter alone imports the SDK, composition imports it by module path inside the telegram branch only, and a saved-export run never loads it. README "Repository setup" describes the second class by what it holds and names no variable.

## After

**Settings.** `src/analyst/config/relay.py` holds `RelaySettings(BaseSettings)` with `SettingsConfigDict(env_prefix="ANALYST_TELEGRAM_")` and four required fields, none with a default:

- `api_id: int`, from `ANALYST_TELEGRAM_API_ID`;
- `api_hash: str`, from `ANALYST_TELEGRAM_API_HASH`;
- `session: Path`, from `ANALYST_TELEGRAM_SESSION`, the path of the stored session without the `.session` suffix, which the library adds to a name that does not end in it;
- `media_root: Path`, from `ANALYST_TELEGRAM_MEDIA_ROOT`, the one directory live photos land in.

`config/__init__.py` exports it beside `AnalystSettings`. No `.env` file is read.

**README.** "Repository setup" names the four variables where it describes the second class, and says that `ANALYST_CHANNEL_ID` in telegram mode is the channel's marked `-100…` form, the form Telegram clients show and the library takes as given.

**Outer layer.** `run(export_root: Path | None, settings: AnalystSettings | None = None, relay_settings: RelaySettings | None = None) -> Iterator[str]` replaces `run_export`. It is a plain function, so its errors raise before any line:

- it takes `settings or AnalystSettings()`;
- a path in telegram mode, or none in export mode, raises `SourceModeMismatchError(ValueError)` whose message names `ANALYST_SOURCE_MODE` and says which of the two was given;
- export mode builds what `run_export` built and returns `compose` over it;
- telegram mode builds the relay's settings through one private function, `relay_settings or RelaySettings()`, whose `ValidationError` becomes `MissingRelaySettingsError(ValueError)` naming, for each missing or invalid field, the variable `ANALYST_TELEGRAM_` plus the field's upper-cased name; then it imports `analyst.adapters.telegram.relay` inside this branch by its module path, builds `TelegramRelay(api_id, api_hash, session, media_root, channel_id)` and `RapidOcrChartReader(media_root)`, and returns `compose(relay, str(channel_id), charts, default_registry(channel_id))`.

`app/__init__.py` exports `run`, `SourceModeMismatchError` and `MissingRelaySettingsError`, and re-exports `SourceFailedError` from `analyst.ports` so that the command can catch it through `app`; `run_export` no longer exists.

**Command.** `main` takes an optional positional `export` (`nargs="?"`) and calls `run(Path(export))`, or `run(None)` when it is absent. `UnknownSourceIdentityError`, `SourceModeMismatchError` and `MissingRelaySettingsError` write their message to standard error, print nothing to standard output and return 2. A `SourceFailedError` raised while the lines print writes its message to standard error and returns 1, the lines already printed staying printed. Every other exception, an interrupt included, propagates. The module imports `analyst.app` and the standard library only.

**Tests.**

- `tests/test_relay_settings.py`, with the `ANALYST_TELEGRAM_` variables cleared by an autouse fixture as `tests/test_settings.py` does for its own: all four set gives an `int` and two `Path`s; each missing raises a `ValidationError` located at that field; `ANALYST_TELEGRAM_API_ID=abc` raises an `int_parsing` error on `api_id`; with all four set, `AnalystSettings()` in telegram mode still constructs from its own two variables.
- `tests/test_composition.py`:
  - `test_run_export_rejects_telegram_mode` is replaced by one test for each refusal, each naming `ANALYST_SOURCE_MODE`; the other `test_run_export_*` tests call `run`;
  - telegram mode, with `TelegramRelay` replaced in its module by a fake source that records its constructor values and yields a message that opens a deal, an edit of it and a deletion of it, and `RapidOcrChartReader` replaced in composition by a stub: the constructor received the relay settings' values and the channel id, and the printed lines are a result, then an outcome of reason `edit` naming the deal, then an outcome of reason `delete` naming the deal, and no other line;
  - a missing variable and an invalid `ANALYST_TELEGRAM_API_ID` each raise `MissingRelaySettingsError` naming the variable.
- `tests/test_cli.py`, with `run` replaced in the CLI module by a stub: lines reach standard output in the order produced and nothing else does; an absent path reaches `run` as `None`; each of the three refusals returns 2 with an empty standard output and its message on standard error; a `SourceFailedError` raised after two lines prints the two lines and returns 1.
- `tests/test_import_boundary.py`: a subprocess started with `sys.executable -I -c` imports `analyst.app`, `analyst.adapters.telegram` and `analyst.adapters.cli` and finds no module named `telethon` in `sys.modules`; a second test, marked `slow`, runs `run` over the sample export in export mode, settings built explicitly, takes its first line and finds none. Both are subprocesses, since other tests in the pytest process import the SDK.

## Contact

- The callers of `run_export` are the command and `tests/test_composition.py`; the command's tests stub that name and move to `run`.
- The registry key is still the one place the profile choice is made, and both sources use the configured id as identity. Live lines are the export's printed form, one JSON line per result or outcome.
- A live run prints each line as its message arrives; an interrupt ends the run through the generator's close, which disconnects the relay.
- The source mode is read in composition only, and the command reads no settings.
- Probed: `AnalystSettings` ignores `ANALYST_TELEGRAM_*` variables set beside it; `python -I -c "import analyst.app, analyst.adapters.telegram"` resolves the installed package and loads no `telethon`, while `asyncio` is already loaded in that process, so the boundary test names `telethon`.
