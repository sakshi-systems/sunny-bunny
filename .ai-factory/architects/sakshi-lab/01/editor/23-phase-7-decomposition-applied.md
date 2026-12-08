Writer: `ace4156a752e6748a`, relieved 2026-12-08.

# Editor hand snapshot — the Phase 7 decomposition applied (7.1–7.8, specs 0057–0064)

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD read as `5ed2f1b`. Nothing committed. Predecessor: `22-phase-7-decomposition-and-the-telethon-probes.md`. My one round was the APPLY-EDIT of the settled cut; this snapshot follows the coordinator's relief order.

## Where the work lies

- `.ai-factory/ARCHITECTURE.md`: the `adapters/cli` line and the Composition root sentence now name two commands (the result-printing one for either source, and the owner's check). Printed form untouched.
- `.ai-factory/roadmaps/trickster77777.md`: 7.1–7.8 under `### Phase 7`, `---STOP---` moved below `---PR---` (a description under 7.8), no `---RELEASE---`, `---WON'T FIX---` last. Line lengths 876, 794, 900, 857, 851, 860, 812, 860 (engine's counting command, `Spec:` tag included).
- Specs in `.ai-factory/specs/trickster77777/`: 0057 hole the deals of an edited or deleted message (draft 7.1+7.2); 0058 register the first profile under the configured channel id; 0059 convert a native message (dependency, directive rule, conversion, helper, whole-export check); 0060 relay new messages (port error, `ClientProtocol` facade, relay); 0061 convert and relay edits and deletions; 0062 run the source the mode names (`RelaySettings`, `run`, errors, CLI, import-boundary test); 0063 compare and statement; 0064 fetch history, `check_live`, the owner's command, README.
- Verified: `uv run pytest -m "not slow" -q` 668 passed; every `Spec:` path exists; spec links resolve; `[guess]` count 0 in all eight.
- Scratch: `scratchpad/ed24/lines.py` and `lines.json` (the eight lines). The draft report and probes are at `scratchpad/ed23/` (venv with Telethon 1.46.0 under `ed23/probe/.venv`).

## What I settled beyond the draft and the order (my eight points)

1. `LiveCheck(same: bool, lines: tuple[str, ...])` in composition, returned by `check_live`; the command's exit code comes from `same`, never from reading the first line's text.
2. `SourceFailedError` in the owner's step exits 1 with empty standard output, the same code as "a difference"; the order gave the owner's step 0 and 1 only.
3. `get_dialogs()` after `start()` in `fetch_history`, added to `ClientProtocol` (see library readings).
4. The relay creates `media_root` (parents included) when missing.
5. Delete ids yielded ascending; the draft's de-duplication of a repeated id dropped.
6. The photo-cause rule read literally: one cause line only when every paired message holding a photo differs in `photo size` alone; else per-message lines. The collapse line carries the first message's two sizes. All statement wording (five lines, fixed text) is mine; the order pinned content only.
7. `native_message` gains `edit_date` in 7.5, not 7.3.
8. `api_hash` stays a plain `str`, not `SecretStr`.

Also mine: `check_live` requires `ANALYST_CHANNEL_ID` and reuses `MissingRelaySettingsError` to name it; a failed photo download ends the run; the relay yields queued items before a completed `disconnected` raises; both import-boundary tests are subprocesses; the telegram composition test replaces `TelegramRelay` in its module and `RapidOcrChartReader` in composition.

## Library readings, with where I read them

All in `scratchpad/ed23/probe/.venv/lib/python3.12/site-packages/telethon/` (1.46.0), read from source, not run against Telegram:

- `disconnected` after `connect()`: `network/mtprotosender.py`, property `disconnected` returns `asyncio.shield(self._disconnected)`; the private `_disconnected` creates an already-completed future when none exists, and `_connect` replaces a completed one with a fresh future once connected; it completes on manual disconnection or with the error when reconnection fails (`_disconnect`). So the relay reads `client.disconnected` after `connect()` returns.
- `get_dialogs()` needed: `client/users.py`, `get_input_entity` docstring and body: a negative integer id is looked up in the cache as chat or channel (`-100…`), and `ValueError` is raised when it cannot be found. A fresh session after `start()` has not seen the channel, so `iter_messages(-100…)` would raise; `fetch_history` calls `get_dialogs()` first. The relay needs no lookup: `events/common.py` `_into_id_set` uses an explicitly negative id as given (also confirmed by running `events.NewMessage(chats=-100123).chats`, which reads back `-100123`).
- `iter_messages` bounds: `client/messages.py`, the `reverse` branch stops at `message.id <= last_id or >= max_id`, so both bounds are exclusive and `reverse=True` is ascending; hence `min_id=first_id - 1`, `max_id=last_id + 1`.
- Session suffix: `sessions/sqlite.py`, `SQLiteSession` appends `.session` unless the name already ends with it; its docstring says a holder of the file gains access to the account (the README line's reason).
- `download_media` name: `client/downloads.py`, `_get_proper_filename` adds the default extension to a name without one and numbers a name already taken (`name (1).ext`), so the reference is always the returned path, and an edited photo leaves a second file.
- `start()`: `client/auth.py`, with the loop running it returns a coroutine to await; defaults prompt via `input()` and `getpass`.
- `sequential_updates`, `auto_reconnect`, `connection_retries` exist in the constructor (`client/telegrambaseclient.py`; `retries=5` in the sender).

Typing, re-run by me: `ed23/probe/dir/` with the repo's `.venv/bin/pyright -p pyrightconfig.json` gave exactly one `reportMissingTypeStubs` error for the file without the directive (`telethon.tl`) and none for the file with it.

## Unsettled live behaviours (stated plainly in the specs, unmeasured offline)

- Telegram sets `edit_date` on an edited message (the conversion falls back to `received` if not).
- The largest Telegram `PhotoSize` equals the export's full image size; the likeliest to differ. The one-cause line exists to show it.
- Deletion events of a channel arrive through `MessageDeleted(chats=...)` filtering with `deleted_ids` a list.
- The loop paused between yields (during OCR) does not break the connection or lose updates.
- Note 07's claim that arrival order is message id order for one channel is the coordinator's and unchecked.

## Flags raised to the coordinator

- ARCHITECTURE sentences I was not ordered to touch: Layer/Module Communication still says "the one thin command prints structured engine results for either source"; Dependency Rules say composition imports the live adapter "inside the telegram branch only", now also true of `check_live`'s body.
- Ctrl-C on a live run propagates as a traceback (the CLI lets every other exception propagate); the relay still closes through the generator.
- The owner's step demands `ANALYST_TELEGRAM_MEDIA_ROOT` though it downloads nothing (one `RelaySettings` class).
- A failed photo download ends the run; invalid `AnalystSettings` (telegram mode without a channel id) still surfaces as a pydantic traceback, as today.
- README still names origin `mind-systems/testlab` (not ours).

## What will slip first

- The sandbox: `uv lock` and `uv sync` for `telethon` need network (spec 0059).
- The `get_dialogs()` pin is from source reading, not a run; if the owner's step still raises on the channel lookup, the fix is in 0064's fetch.
- The statement's wording and the photo-cause collapse are mine; the navigator may reword.
- Spec 0060's relay is the largest single piece; plan review may split its seven steps.
- My context at relief: moderate, no compact.
