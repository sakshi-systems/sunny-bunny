# Plan: 7.5 — Convert and relay edits and deletions

## Context
Right now the live Telegram relay only yields new messages, and nothing converts an edit or a deletion. This task adds `edit_observation` and `delete_observations` to `src/analyst/adapters/telegram/conversion.py`, and makes it read a link preview as no media. It then gives `TelegramRelay` a clock and handlers for `MessageEdited` and `MessageDeleted`, so all three kinds come out of one queue in the order they arrived. Governing detail is in the task spec `.ai-factory/specs/trickster77777/0061-convert-and-relay-edits-and-deletions.md` and its linked doc sections, `docs/workloads/telegram-signals.md#observations` and `#edits-and-deletes`. `EditObservation` and `DeleteObservation` already exist in `src/analyst/domain/channel/observations.py` and check that their time is timezone-aware. The flow already turns them into the "not processed" outcome, so nothing here reads an edit into facts.

## Settings
- Testing: yes (the task names `tests/test_telegram_conversion.py` and `tests/test_telegram_relay.py`)
- Logging: minimal
- Docs: no

## Tasks

### Conversion

- [ ] **Read a link preview as no media**
  Files: `src/analyst/adapters/telegram/conversion.py`
  - In `_content`, add a branch before the final `AbsentMedia("file")` fallback: when `media` is a `types.MessageMediaWebPage`, return `Content(text, None)`.
  - Do not inspect `media.webpage`. The page, empty, pending and not-modified forms are all values of this one wrapper, and all of them map to no media.
  - This applies to messages and edits alike, because both go through `_content`.

- [ ] **Add `edit_observation`**
  Files: `src/analyst/adapters/telegram/conversion.py`
  - Signature: `edit_observation(message: types.Message, source: str, photo_path: str | None, received: datetime) -> EditObservation`.
  - `message_id` is `message.id`.
  - `time` is `message.edit_date` when it is set, otherwise `received`.
  - `content` is `_content(message, photo_path)`, so a photo, a poll or an absent kind maps exactly as it does for a message.
  - Carry no reply link.
  - Do not check that `received` is timezone-aware. `EditObservation.__post_init__` already rejects a naive time.
  - Import `EditObservation` and `DeleteObservation` from `analyst.domain.channel`, plus `datetime` and `collections.abc.Sequence`.

- [ ] **Add `delete_observations`**
  Files: `src/analyst/adapters/telegram/conversion.py`
  - Signature: `delete_observations(deleted_ids: Sequence[int], source: str, received: datetime) -> tuple[DeleteObservation, ...]`.
  - Return `tuple(DeleteObservation(source, message_id, received) for message_id in sorted(deleted_ids))`. An empty sequence gives `()`.
  - Look nothing up.

- [ ] **Let the test helper build an edited message**
  Files: `tests/native_messages.py`
  - Add a keyword parameter `edit_date: datetime | None = None` to `native_message` and pass it through to `types.Message(..., edit_date=edit_date)`.
  - Existing callers, including `native_from`, stay unchanged.

- [ ] **Conversion tests** (depends on the three conversion tasks and the helper)
  Files: `tests/test_telegram_conversion.py`
  Follow the file's existing style: the `convert` helper, `UTC_DATE`, `SOURCE`, and imports from `native_messages`. Add tests for each of these:
  - A text message whose media is a `types.MessageMediaWebPage` (for example `types.MessageMediaWebPage(webpage=types.WebPageEmpty(id=1))`) converts to `Content(text, None)`.
  - An edit with an `edit_date` carries it as `time`, not `received`.
  - An edit without an `edit_date` carries `received`.
  - The edit's `message_id` is the message's id.
  - A photo edit with a `photo_path` carries `Photo(photo_path)`.
  - An edit with empty replacement text gives `None` text.
  - `delete_observations` on one id gives one observation.
  - Several ids given out of order come back ascending, and every observation carries the same `received` and `source`.
  - An empty list gives `()`.

### Relay

- [ ] **Event protocols and client facade overloads** (depends on Conversion)
  Files: `src/analyst/adapters/telegram/client.py`
  - Add `EditedMessageEventProtocol(Protocol)` with `message: types.Message`.
  - Add `DeletedMessageEventProtocol(Protocol)` with `deleted_ids: list[int]`.
  - Both sit beside `NewMessageEventProtocol` and, like it, are not exported from the package `__init__`.
  - Turn `ClientProtocol.add_event_handler` into three `@typing.overload` signatures, one per pair:
    - `(Callable[[EditedMessageEventProtocol], Awaitable[None]], events.MessageEdited)`
    - `(Callable[[DeletedMessageEventProtocol], Awaitable[None]], events.MessageDeleted)`
    - `(Callable[[NewMessageEventProtocol], Awaitable[None]], events.NewMessage)`
  - Put `MessageEdited` before `NewMessage`, because `events.MessageEdited` subclasses `events.NewMessage`.
  - The overloads must pass strict Pyright. If overloads on a Protocol method are rejected, the fallback is three separately named protocol methods; it must stay within `client.py` and `relay.py`.

- [ ] **Relay edits and deletions through the one queue** (depends on the facade)
  Files: `src/analyst/adapters/telegram/relay.py`
  - Constructor: add a keyword-only `clock: Callable[[], datetime] = <the current time in UTC>` to `TelegramRelay.__init__`, for example a module-level `_utc_now() -> datetime` that returns `datetime.now(timezone.utc)`. Store it.
  - Queue items: define private frozen dataclasses `_NewArrival(message)`, `_EditArrival(message, received)` and `_DeleteArrival(deleted_ids: tuple[int, ...], received)`. The single `asyncio.Queue` carries their union.
  - Handlers, all registered in `_register`:
    - the existing new-message handler puts a `_NewArrival` and calls no clock;
    - the edit handler for `events.MessageEdited(chats=channel_id)` calls the clock once and puts an `_EditArrival`;
    - the delete handler for `events.MessageDeleted(chats=channel_id)` calls the clock once and puts a `_DeleteArrival(tuple(event.deleted_ids), received)`.
  - Consumer `_next`: return the arrival together with its photo reference.
    - When a new message or an edit carries a `MessageMediaPhoto`, download it through the existing `_download`.
    - A deletion downloads nothing.
    - Keep the disconnection race and the error wrapping exactly as they are.
  - Yield loop: dispatch with `match` and `assert_never`.
    - New message: yield `message_observation(...)`.
    - Edit: yield `edit_observation(message, source, reference, received)`.
    - Deletion: `yield from delete_observations(deleted_ids, source, received)`. An empty deletion yields nothing, and the loop goes on to the next item.
  - Failure, closing and the empty start stay as they are now.
  - Update the class docstring so it names edits and deletions.

- [ ] **Relay tests** (depends on the relay task)
  Files: `tests/test_telegram_relay.py`
  Extend `FakeClient`:
  - It records each registered builder and callback, keyed by `type(event)`. Use the exact type because `MessageEdited` subclasses `NewMessage`.
  - It is scripted with a sequence of `("new", message)`, `("edit", message)` and `("delete", ids)` items.
  - Start delivery once all three handlers are registered (for example, create the delivery task when the third registration arrives). Deliver each item through the callback of its kind: `Event(message)` for new messages and edits, and a small `DeletedEvent(deleted_ids)` for deletions.
  - Keep the existing `messages=` path working as new-message items so the current tests stay unchanged.

  Give `install` and `relay` a fixed fake clock (a constant aware `RECEIVED` datetime) passed as `clock=`. Update `test_handler_is_registered_for_the_channel_id_as_given` so it checks all three builders carry `CHANNEL_ID`.

  Add tests for each of these:
  - An edit yields an `EditObservation` with the revised message's id and its edit date.
  - An edit without an edit date carries the clock's time.
  - A deletion of several ids yields one `DeleteObservation` per id, ascending, each with the clock's time.
  - A photo edit downloads before its yield: the file is in `media_root` and the observation carries `Photo(...)`.
  - A mixed run of message, edit and deletion yields in the order the fake delivered them.

  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`, and confirm all three pass.