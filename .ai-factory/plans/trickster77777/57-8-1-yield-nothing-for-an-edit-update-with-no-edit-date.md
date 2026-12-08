# Plan: 8.1 — Yield nothing for an edit update with no edit date

## Context
Right now the live relay turns every `MessageEdited` update into an `EditObservation`. When the message has no edit date, it uses the clock reading at arrival instead. As a result, reactions, reply counters and pins on unedited posts put holes in those posts' deals. This change makes the relay yield nothing for an edit update with no edit date, and makes an edit's time always its edit date. That is what [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes) already requires. The governing doc needs no change.

## Settings
- Testing: yes (the task names the test changes in `test_telegram_relay.py` and `test_telegram_conversion.py`)
- Logging: minimal
- Docs: no (the governing doc already describes the target behavior)

## Tasks

### Conversion

- [ ] **Make `edit_observation` take its time from the edit date only**
  Files: `src/analyst/adapters/telegram/conversion.py`
  - Change the signature to `edit_observation(message: types.Message, source: str, photo_path: str | None) -> EditObservation` by dropping the `received` parameter.
  - Read `time = message.edit_date`.
  - If it is `None`, raise `ValueError("the edit carries no edit date")`. Use the same pattern as `message_observation` and its `"the message carries no date"` guard.
  - Build `EditObservation(source=source, message_id=message.id, time=time, content=_content(message, photo_path))` as before. Message id and content mapping stay the same.
  - Rewrite the docstring to say the edit's time is the message's edit date, and drop the "or `received`" clause.
  - Leave `delete_observations` unchanged; it keeps its `received` argument.
  - Check whether `datetime` is still used in the module's imports after the change. `delete_observations` uses it, so it most likely stays.

### Relay

- [ ] **Drop dateless edit updates in `on_edit` and stop stamping edits with the clock** (depends on the conversion task)
  Files: `src/analyst/adapters/telegram/relay.py`
  - `_EditArrival` keeps only `message: types.Message`; remove the `received` field.
  - In `_register`, `on_edit` returns immediately when `event.message.edit_date is None`, before it reads `clock()` and before it queues anything. Otherwise it queues `_EditArrival(event.message)`.
  - In the consumer's `match`, the edit case becomes `case _EditArrival(message=message): yield edit_observation(message, source, reference)`.
  - `on_delete` keeps using `clock()` exactly as now. `clock` stays a constructor keyword and is now read only by deletions.
  - Rewrite the class docstring: a deletion, which carries no time of its own, takes the relay clock's reading at arrival. Drop the "an edit or a deletion" wording. Do not add a sentence about skipped edits beyond what is needed. One short sentence is acceptable: an edit update whose message carries no edit date yields nothing.
  - Leave the photo download in `_next` and the `finally` teardown alone. The teardown belongs to task 8.2.

### Tests

- [ ] **Update the conversion tests** (depends on the conversion task)
  Files: `tests/test_telegram_conversion.py`
  - The `convert_edit` helper calls `edit_observation(message, SOURCE, photo_path)` without `RECEIVED`.
  - Remove `test_edit_without_an_edit_date_carries_the_received_time`. Do not add a raise test, because the spec only asks for the removal.
  - Keep `RECEIVED`, since the `delete_observations` tests still use it.
  - The `edit_date` parameter of `convert_edit` may stay, or be removed if nothing passes it anymore. Keep pyright and ruff clean.

- [ ] **Replace the clock-time relay test** (depends on the relay task)
  Files: `tests/test_telegram_relay.py`
  - Delete `test_edit_without_an_edit_date_carries_the_clock_time`.
  - In its place, add a test such as `test_edit_without_an_edit_date_yields_nothing`, using `install`, `stream`, `relay` and the helpers `text_message` and `edited_message`:
    - Deliveries, in order: `("new", text_message(1, "first"))`, `("edit", edited_message(1, "reaction", None))`, `("new", text_message(2, "last"))`.
    - Take two items with `next`, then close the iterator.
    - Assert both items are `MessageObservation` with message ids `[1, 2]`, so nothing was yielded between them.
  - All other edit tests already pass `EDIT_DATE` and stay as they are. The deletion test stays as it is; it still expects `RECEIVED` from the clock.

### Verification

- [ ] **Run the gates** (depends on all tasks above)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root. All three must pass. No caller of `edit_observation` exists outside `relay.py` and the conversion tests, so the signature change reaches nothing else.