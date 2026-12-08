# Plan: 7.8 — Fetch the channel's history and add the owner's step

## Context
Add the owner's one-time step. It logs in to Telegram, fetches the real channel's past messages over the export's id range and converts them to `Seen` values without downloading anything. It compares them with the export through `compare`/`statement` from 7.7. The `analyst-live-check` command prints the statement and exits 0 when both sides mean the same, 1 when they differ or the fetch fails, and 2 when a setting is missing. Governing spec: `.ai-factory/specs/trickster77777/0064-fetch-the-channels-history-and-add-the-owners-step.md` (its "After" section is binding, including the exact signatures, bounds and exit codes). Architecture: `.ai-factory/ARCHITECTURE.md`, sections "Composition root" and "Dependency Rules". Composition loads the history module only inside `check_live`, and `adapters/cli` imports only `analyst.app` and the standard library.

Assumptions, where the spec says nothing:
- `check_live` checks `ANALYST_CHANNEL_ID` before it builds the relay settings. If both are missing, only the channel id is named.
- A photo file missing from the export raises as is. The spec defines no refusal for it.

## Settings
- Testing: yes (the spec names `tests/test_telegram_history.py` and `tests/test_live_check.py`)
- Logging: minimal
- Docs: yes (README "Repository setup" only)

## Tasks

### Telegram adapter

- [ ] **Widen the client facade**
  Files: `src/analyst/adapters/telegram/client.py`
  Add three members to `ClientProtocol`, each matching the library's own call shape:
  - `def start(self) -> Awaitable[object]`: called with no arguments. Inside a running loop the library returns a coroutine to await.
  - `async def get_dialogs(self) -> object`.
  - `def iter_messages(self, entity: int, *, min_id: int, max_id: int, reverse: bool) -> AsyncIterator[types.TypeMessage]`.
  
  Keep the existing overloads, `connect`, `disconnect` and `new_client` unchanged. The relay and `tests/test_telegram_relay.py`'s `FakeClient` must still type-check. Protocol matching is structural only where the fake is passed as `ClientProtocol`. Run `uv run pyright` and, if the relay test's fake no longer satisfies the protocol, add stub members to that fake.

- [ ] **Add `fetch_history`** (depends on Widen the client facade)
  Files: `src/analyst/adapters/telegram/history.py` (new)
  The first line is `# pyright: reportMissingTypeStubs=false`. Do not export the module from `adapters/telegram/__init__.py`.
  
  Signature: `fetch_history(api_id: int, api_hash: str, session: Path, channel_id: int, first_id: int, last_id: int) -> tuple[Seen, ...]`.
  
  Follow `relay.py`'s pattern: a private `asyncio.new_event_loop()`, and the client built inside the loop by calling `_client.new_client(str(session), api_id, api_hash)` through the module attribute, so tests can monkeypatch it.
  
  In one coroutine, in this order:
  1. `await client.start()`.
  2. `await client.get_dialogs()`.
  3. `async for item in client.iter_messages(channel_id, min_id=first_id - 1, max_id=last_id + 1, reverse=True)`:
     - skip any item that is not a `types.Message`, which covers `MessageService`;
     - build `Seen(message_observation(item, str(channel_id), "photo" if photo else None), photo_size, item.edit_date is not None)`.
  
  `message_observation` needs a photo path only for `MessageMediaPhoto`. Pass the fixed name `"photo"` in that case and `None` otherwise.
  
  `photo_size` comes from a private helper:
  - When `media` is a `MessageMediaPhoto` whose `.photo` is a `types.Photo`, consider the sizes that carry `w` and `h` (`PhotoSize`, `PhotoCachedSize`, `PhotoSizeProgressive`) and return the `(w, h)` of the largest area.
  - Return `None` when the message has no photo or no size carries dimensions.
  
  Never call `download_media`.
  
  Errors:
  - If building the client, `start`, `get_dialogs` or the iteration raises, re-raise it as `SourceFailedError` (from `analyst.ports.source`) with a message and `from exc`.
  - A `SourceFailedError` passes through unchanged.
  
  In `finally`:
  - Disconnect the client if one was built: `await client.disconnect()` inside the loop. Swallow disconnect errors, as the relay does.
  - Cancel pending tasks, as the relay's `_cancel_pending` does, then close the loop.
  
  Return a tuple in ascending id order. Write the docstring in behaviour terms: the single place a login happens; it writes nothing but the session file.

### Composition

- [ ] **Add `LiveCheck` and `check_live`** (depends on Add `fetch_history`)
  Files: `src/analyst/app/composition.py`, `src/analyst/app/__init__.py`
  Add a frozen dataclass `LiveCheck(same: bool, lines: tuple[str, ...])`.
  
  Add `check_live(export_root: Path, settings: AnalystSettings | None = None, relay_settings: RelaySettings | None = None) -> LiveCheck`:
  1. `settings = settings or AnalystSettings()`. If `settings.channel_id is None`, raise `MissingRelaySettingsError(("ANALYST_CHANNEL_ID",))`.
  2. `relay_values = _relay_settings(relay_settings)`, the same helper `run` uses, so missing variables are named the same way.
  3. Build the export side: `SavedExportReader(export_root, channel_id).observations()`. Map each observation to `Seen(obs, size, False)`:
     - for a `Photo`, `size` is `Image.open(export_root / photo.path).size` from Pillow, used in a `with` block;
     - otherwise `size` is `None`.
     
     Import `Image` from `PIL`, which is already a dependency. Import `Seen`, `compare` and `statement` from `analyst.adapters.telegram.comparison`; that module is standard library and domain only, so it loads no SDK.
  4. Inside the function body, `from analyst.adapters.telegram import history`, then call `history.fetch_history(relay_values.api_id, relay_values.api_hash, relay_values.session, channel_id, min_id, max_id)`. `min_id`/`max_id` are the smallest and largest `message_id` of the export observations. The module-attribute call lets the tests monkeypatch it.
  5. `comparison = compare(export, live)`; return `LiveCheck(comparison.same, statement(comparison))`.
  
  Export `LiveCheck` and `check_live` from `app/__init__.py` in the existing `X as X` re-export style.
  
  Importing `analyst.app` must still load no Telethon. `tests/test_import_boundary.py::test_importing_the_layers_does_not_load_the_sdk` checks this.

### Command

- [ ] **Add the `analyst-live-check` command** (depends on Add `LiveCheck` and `check_live`)
  Files: `src/analyst/adapters/cli/live_check.py` (new), `pyproject.toml`
  Mirror `adapters/cli/main.py`: `main(argv: Sequence[str] | None = None) -> int` with argparse, `prog="analyst-live-check"`, a short description, and one required positional `export` path.
  
  Import only `argparse`, `sys`, `pathlib`, `collections.abc` and `from analyst.app import LiveCheck?, MissingRelaySettingsError, SourceFailedError, check_live`. Import `LiveCheck` only if it is needed for annotation.
  
  Behaviour:
  - Call `check_live(Path(export))`.
  - `MissingRelaySettingsError` → print it to stderr, return 2.
  - `SourceFailedError` → print it to stderr, print nothing to stdout, return 1.
  - Otherwise print each line of `result.lines` to stdout; return 0 if `result.same`, else 1.
  
  Leave `adapters/cli/__init__.py` unchanged (it exports `analyst-signals`' `main` alone) and add no `__main__` change.
  
  In `pyproject.toml` `[project.scripts]`, add `analyst-live-check = "analyst.adapters.cli.live_check:main"`. Run `uv sync` so the entry point installs. Run `uv lock --check`; if the lock moves, keep the change.

### README

- [ ] **Describe the owner's step in Repository setup** (depends on Add the `analyst-live-check` command)
  Files: `README.md`
  In the "Repository setup" paragraph, replace the sentence "The owner's step that compares live receipt with the export is one command that names the credentials it asks for; …" so that it states, in the present tense and in behaviour terms:
  - `analyst-live-check <export path>` is the owner's step;
  - it requires `ANALYST_CHANNEL_ID` and the four `ANALYST_TELEGRAM_` variables (`API_ID`, `API_HASH`, `SESSION`, `MEDIA_ROOT`);
  - when the session holds no authorization, it logs in at the terminal, asking for the phone, the code and the password;
  - in one line: whoever holds the session file it writes holds that Telegram account, which is why the file lies outside the repository;
  - it keeps the existing link to [Observations](docs/workloads/telegram-signals.md#observations) (Checking live receipt) for what it prints.
  
  Add no tables, no file trees and no change history.

### Tests

- [ ] **Test `fetch_history` on a fake client** (depends on Add `fetch_history`)
  Files: `tests/test_telegram_history.py` (new)
  The first line is `# pyright: reportMissingTypeStubs=false`.
  
  Build a `FakeClient` in the style of `tests/test_telegram_relay.py`:
  - it records the order of calls (`start`, `get_dialogs`, `iter_messages`, `disconnect`) and the arguments `iter_messages` receives;
  - `iter_messages` is an async generator over scripted items;
  - it has optional failure injection per call;
  - it has a `download_media` that records any call.
  
  Install it with `monkeypatch.setattr(client_module, "new_client", factory)`. Build messages with `tests/native_messages.py` (`native_message`, `photo_media`, `edit_date=`); add a helper there for photos with custom sizes if needed.
  
  Cases:
  1. `start` is called once, before `get_dialogs`, which comes before `iter_messages`.
  2. `iter_messages` receives `min_id=first_id - 1`, `max_id=last_id + 1`, `reverse=True` and the channel id.
  3. A `types.MessageService` is skipped.
  4. A photo with mixed sizes yields the `(w, h)` of the largest area, an observation whose `Photo` is `"photo"`, and no download call. Include a `PhotoStrippedSize` and a wide-but-short size, so neither the largest width nor the largest height wins on its own.
  5. A photo with no sized entries yields `photo_size is None`.
  6. `edit_date` set yields `edited` true; unset yields false.
  7. The client is disconnected once on a normal return.
  8. If `start`, `get_dialogs` or the iteration fails, the call raises `SourceFailedError` with the original exception as `__cause__`, and the client is disconnected.
  9. A failing `new_client` raises `SourceFailedError`.

- [ ] **Test the command end to end over the sample export** (depends on Add the `analyst-live-check` command)
  Files: `tests/test_live_check.py` (new)
  The first line is `# pyright: reportMissingTypeStubs=false`, because the test imports the history module.
  
  Setup:
  - Use `SAMPLE` as defined in `tests/test_composition.py`.
  - Set `ANALYST_CHANNEL_ID` and the four `ANALYST_TELEGRAM_*` variables with `monkeypatch.setenv`.
  - Replace `analyst.adapters.telegram.history.fetch_history` with a stub. The stub records its arguments and returns scripted `Seen` values built from `SavedExportReader(SAMPLE, CHANNEL_ID).observations()`, with photo sizes read by Pillow and `edited` false.
  
  Cases:
  1. When the two sides agree, `main([str(SAMPLE)]) == 0` and stdout is exactly the lines of `statement(compare(...))` in order. The stub received the export's smallest and largest ids, the channel id and the configured credentials.
  2. When one message's text differs, the exit code is 1 and stdout contains `Message <id>: text`.
  3. When `ANALYST_TELEGRAM_API_HASH` is unset (`delenv`), the exit code is 2 and stderr names it. Likewise, an unset `ANALYST_CHANNEL_ID` exits 2 naming it.
  4. A stub that raises `SourceFailedError` exits 1, with empty stdout and the message on stderr.
  
  Confirm that `tests/test_cli.py::test_cli_imports_only_the_app_and_the_standard_library` scans `live_check.py`; it globs every `*.py` in the package, so no change is needed.

### Verification

- [ ] **Run the gates** (depends on all above)
  Run `uv sync`, `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All must pass, including `tests/test_import_boundary.py` (no Telethon loaded by `analyst.app` or `analyst.adapters.cli`) and the existing relay tests after the facade change.