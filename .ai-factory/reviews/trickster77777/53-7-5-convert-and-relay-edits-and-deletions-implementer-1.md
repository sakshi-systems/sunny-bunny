The relay now yields new messages, edits and deletions in arrival order from one queue, and a link preview converts as no media. All three gates pass. `uv run pyright` reports 0 errors and `uv run ruff check .` is clean. `uv run pytest` gives 815 passed, 11 skipped, 66 deselected in about 139 seconds. The full suite is slow even without my changes, so give it a long timeout.

- **Conversion** (`conversion.py`): `_content` now returns `Content(text, None)` for `MessageMediaWebPage` and never inspects the page. I added `edit_observation` and `delete_observations` as specified. Edit time falls back to `received` when there is no edit date. Deletions come back as a sorted tuple, empty for no ids.
- **Test helper** (`native_messages.py`): `native_message` takes `edit_date: datetime | None = None`, so existing callers are unchanged.
- **Client facade** (`client.py`): I added `EditedMessageEventProtocol` and `DeletedMessageEventProtocol`. `add_event_handler` is now three overloads, with `MessageEdited` before `NewMessage`. Strict Pyright accepts them, so the separate-methods fallback wasn't needed.
- **Relay** (`relay.py`): `TelegramRelay` takes a keyword-only `clock`, defaulting to `datetime.now(timezone.utc)`.
  - The single queue carries `_NewArrival`, `_EditArrival` and `_DeleteArrival`.
  - The edit and delete handlers each call the clock once. The new-message handler doesn't call it.
  - `_next` downloads a photo for new messages and edits, and nothing for deletions.
  - The yield loop uses `match` with `assert_never`, and `yield from` for deletions.
  - The disconnection race and error wrapping are untouched, and the class docstring names edits and deletions.
- **Tests**:
  - **Conversion:** link preview, edit date vs received time, edit message id, photo edit, empty edit text, and the deletion cases (one id, unordered ids, empty).
  - **Relay:** `FakeClient` now records builders and callbacks per exact event type, and starts delivery once all three handlers are registered. It takes scripted `new`/`edit`/`delete` items, and the old `messages=` path still works. The relay tests use a fixed fake clock. I added tests for an edit with and without an edit date, a multi-id deletion, a photo edit downloading before its yield, and a mixed run in delivery order. The handler-registration test now checks all three builders carry `CHANNEL_ID`.

I ran `ruff format` once by mistake and it reformatted unrelated files. I reverted every file I hadn't intended to change, so the diff holds only the six files for this task.

I found no disagreements between the plan and the files, so there are no `DEVIATION` lines.