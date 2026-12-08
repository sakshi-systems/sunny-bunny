# Fetch the channel's history and add the owner's step

## Now

Only the relay talks to Telegram, and it replays no history. `ClientProtocol` in `src/analyst/adapters/telegram/client.py` carries the relay's calls ([0060](0060-relay-new-messages-from-a-live-channel.md)); `Seen`, `compare` and `statement` exist ([0063](0063-state-whether-live-receipt-matches-the-export.md)); `message_observation` converts a message ([0059](0059-convert-a-native-telegram-message-to-an-observation.md)); `native_message` builds native messages ([0061](0061-convert-and-relay-edits-and-deletions.md)). `run`, `RelaySettings` and `MissingRelaySettingsError` exist, and `analyst-signals` returns 2 for a refusal and 1 for `SourceFailedError` ([0062](0062-run-the-source-the-mode-names.md)); `pyproject.toml` declares one script, `analyst-signals`. A session the relay finds unauthorized makes it raise; no step logs in.

[Checking live receipt](../../../docs/workloads/telegram-signals.md#observations): the owner's step is one command, separate from the relay's path and naming the credentials it asks for; with the owner's login it fetches the real channel's past messages for the export's range, converts them and compares them with the export's observations; it proves the login, the session and the conversion on real native messages, and nothing of the arrival path; the final verdict on the build is the owner's, deferred until after the relay. README "Repository setup" says the same in behaviour and names no command.

## After

**Facade.** `ClientProtocol` gains `start`, `get_dialogs` and `iter_messages`, each awaitable or async-iterable as the library's own call is; `start` is called with no arguments.

**Fetch.** `adapters/telegram/history.py` holds `fetch_history(api_id: int, api_hash: str, session: Path, channel_id: int, first_id: int, last_id: int) -> tuple[Seen, ...]`, reached by its module path; nothing in the relay's path imports it:

1. it opens a client with `new_client` on its own loop and calls `start()`, which connects and, only when the session holds no authorization, asks for the phone, the code and the password at the terminal and writes the session file; this is the one place a login happens;
2. it calls `get_dialogs()`, so that the session knows the channel: the library finds a marked channel id for `iter_messages` in the session's cache, and raises `ValueError` for a channel the session has not seen;
3. it reads the channel's messages with ids from `first_id` to `last_id` inclusive, in ascending id order, with `iter_messages(channel_id, min_id=first_id - 1, max_id=last_id + 1, reverse=True)`: both bounds are exclusive in the library and `reverse` gives ascending order;
4. it skips every item that is not a `types.Message`, a pin notice among them;
5. each message becomes a `Seen`: `message_observation(message, str(channel_id), "photo")`, the reference a fixed name since nothing is downloaded; `photo_size` the width and height of the size of the largest area among the photo's sizes that carry a width and a height, `None` when the message holds no photo or none carries them; `edited` true when `message.edit_date` is not `None`;
6. it disconnects before it returns; any failure in the open step (building the client with `new_client`, `start`, `get_dialogs`) and any client call that raises are raised as `SourceFailedError` with the original exception as the cause, and the client is disconnected when one was built.

Nothing is downloaded and nothing but the session file is written to disk.

**Assembly.** `app/composition.py` gains the frozen `LiveCheck(same: bool, lines: tuple[str, ...])`, exported from `app/__init__.py`, and `check_live(export_root: Path, settings: AnalystSettings | None = None, relay_settings: RelaySettings | None = None) -> LiveCheck`:

- it requires `settings.channel_id`, and `MissingRelaySettingsError` names `ANALYST_CHANNEL_ID` when none is set; it builds `RelaySettings` through the function `run` uses, so a missing variable is named alike;
- the export side is `SavedExportReader(export_root, channel_id).observations()` as `Seen` values, each photo's size read with Pillow from the export's image file under `export_root` and `edited` false;
- the live side is `fetch_history`, imported inside this function by its module path, over the smallest and the largest message id of the export;
- it returns `LiveCheck(comparison.same, statement(comparison))` for `comparison = compare(export, live)`.

**Command.** `adapters/cli/live_check.py` holds `main(argv: Sequence[str] | None = None) -> int` over one positional export path, with `prog` `analyst-live-check`, and imports `analyst.app` and the standard library only. It prints each line of the statement and returns 0 when `same` and 1 when not; `MissingRelaySettingsError` writes its message to standard error and returns 2; a `SourceFailedError` writes its message to standard error, prints nothing to standard output and returns 1. `pyproject.toml` gains `analyst-live-check = "analyst.adapters.cli.live_check:main"` under `[project.scripts]`. `adapters/cli/__init__.py` exports the `main` of `analyst-signals` alone, so the new command is reached by its module path.

**README.** "Repository setup" names `analyst-live-check`, says it asks for `ANALYST_CHANNEL_ID` and the four relay variables, that it logs in at the terminal when the session holds no authorization, and in one line that the session file it writes gives whoever holds it that Telegram account, which is why it lies outside the repository.

**Typing.** The new modules and test modules that import Telethon carry `# pyright: reportMissingTypeStubs=false` as their first line, per [0059](0059-convert-a-native-telegram-message-to-an-observation.md)'s Typing.

**Tests.**

- `tests/test_telegram_history.py`, with a fake client satisfying `ClientProtocol`, installed by replacing `new_client`: `start` is called once and before `get_dialogs`, which is called before `iter_messages`; the bounds reach `iter_messages` as `first_id - 1` and `last_id + 1` with `reverse` true; a `MessageService` is skipped; a photo message gives the largest area among sizes of mixed width and height and no download call; a message with no sized photo gives `None`; an edited message sets `edited`; the fake is disconnected on return and on failure; a failing fake raises `SourceFailedError`.
- `tests/test_live_check.py`, with `fetch_history` replaced in its module by a stub returning scripted `Seen` values over the sample export: an export and a history that agree give `same` and exit 0 with the statement's lines in order; one differing message is listed and exits 1; a missing variable exits 2 naming it; a `SourceFailedError` exits 1 with an empty standard output. The existing `ast` scan of `adapters/cli` in `tests/test_cli.py` covers the new module.

## Contact

- The export's first and last message ids bound the range ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations): the export's range); a message of the range that Telegram no longer holds is absent from the history and shows as `missing live`.
- The owner's step demands every relay variable including `ANALYST_TELEGRAM_MEDIA_ROOT`, though it downloads nothing, since `RelaySettings` is one class.
- It is the one command that logs in; the relay never prompts and refuses an unauthorized session naming its path, so the owner runs the step once before the relay.
- Read from the library's source at 1.46.0: `start()` called inside a running loop returns a coroutine to await; `iter_messages` bounds are exclusive and `reverse` is ascending; the session's entity lookup for a marked id reads the cache and raises `ValueError` when absent.
