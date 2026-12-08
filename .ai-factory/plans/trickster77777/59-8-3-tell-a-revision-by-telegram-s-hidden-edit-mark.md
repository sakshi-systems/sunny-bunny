# Plan: Tell a revision by Telegram's hidden-edit mark

## Context
Telegram delivers a reaction on a channel post as an edit update that has an edit date and has `edit_hide` set. Today the relay turns that update into an `EditObservation`, which holes the post's deals, and `fetch_history` counts the post as edited. This task adds one predicate, `is_revision`, as the single home of the revision rule in [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes). The relay, the history fetch and the owner's statement all go through it. The full task spec is `.ai-factory/specs/trickster77777/0067-tell-a-revision-by-telegrams-hidden-edit-mark.md`.

## Settings
- Testing: yes (the contract line and task spec list the tests)
- Logging: minimal
- Docs: no (the governing spec already states the rule)

## Tasks

### Predicate

- [ ] **Add `is_revision` to the conversion module**
  Files: `src/analyst/adapters/telegram/conversion.py`
  - Add `def is_revision(message: types.Message) -> bool`. Put it beside `edit_observation`, directly before it.
  - It returns `message.edit_date is not None and not message.edit_hide`. A `None` or `False` `edit_hide` both count as not set, so `not message.edit_hide` covers them.
  - Docstring: a message is a revision when it carries an edit date that Telegram has not hidden from readers.
  - Make it public in the module, but do not export it from `adapters/telegram/__init__.py`.
  - Leave `edit_observation` exactly as it is, including `ValueError("the edit carries no edit date")`.

### Callers

- [ ] **Relay drops non-revision edit updates** (depends on Add `is_revision`)
  Files: `src/analyst/adapters/telegram/relay.py`
  - Import `is_revision` alongside the existing imports from `analyst.adapters.telegram.conversion`.
  - In `on_edit` inside `_register`, replace `if event.message.edit_date is None: return` with `if not is_revision(event.message): return`. It then queues `_EditArrival(event.message)` as before.
  - A hidden edit never reaches the queue, so the consumer never downloads its photo.
  - In the `TelegramRelay` class docstring, change "An edit update whose message carries no edit date yields nothing." to "An edit update whose message is not a revision yields nothing."

- [ ] **History sets `Seen.edited` through the predicate** (depends on Add `is_revision`)
  Files: `src/analyst/adapters/telegram/history.py`
  - Import `is_revision` next to `message_observation`.
  - In `_fetch`, build `Seen(observation, size, is_revision(item))` instead of `Seen(observation, size, item.edit_date is not None)`.

- [ ] **Statement prints the count as revisions**
  Files: `src/analyst/adapters/telegram/comparison.py`
  - In `statement`, replace `f"Telegram reports {comparison.edited} messages of the range as edited."` with `f"{comparison.edited} messages of the range are revisions."`.
  - Keep the `Comparison.edited` and `Seen.edited` field names, the line's position (after the differences, before the live-start line) and the lines that follow it.

### Tests

- [ ] **`native_message` takes `edit_hide`**
  Files: `tests/native_messages.py`
  - Add the parameter `edit_hide: bool = False` after `edit_date`.
  - Pass `edit_hide=edit_hide` to `types.Message(...)`.
  - `native_from` needs no change.

- [ ] **Conversion tests for the three cases** (depends on Add `is_revision`, `native_message` takes `edit_hide`)
  Files: `tests/test_telegram_conversion.py`
  - Import `is_revision`.
  - Build each message with `native_message(77, UTC_DATE, "hello", None, None, edit_date, edit_hide)`, using the module's `EDIT_DATE`.
  - Add three tests:
    - no edit date → `False`;
    - `EDIT_DATE` with `edit_hide=True` → `False`;
    - `EDIT_DATE` with `edit_hide=False` → `True`.
  - Keep the existing `edit_observation` tests.

- [ ] **Relay test: a hidden photo edit between two messages, no download** (depends on Relay drops non-revision edit updates, `native_message` takes `edit_hide`)
  Files: `tests/test_telegram_relay.py`
  - In `FakeClient.__init__`, add `self.download_calls = 0`. Increment it in `download_media`, following the history test's fake.
  - Make sure the test can reach the fake: either `install` already returns it, or the test reads it the same way other tests do.
  - Add a test that delivers, in order:
    1. `("new", text_message(1, ...))`;
    2. `("edit", native_message(10, DATE, "chart", photo_media(), None, EDIT_DATE, edit_hide=True))`;
    3. `("new", text_message(2, ...))`.
  - Assert that two `next` calls yield `MessageObservation`s with ids `[1, 2]`, and that `download_calls == 0`.
  - Keep `test_edit_without_an_edit_date_yields_nothing` and the photo-edit download test unchanged.

- [ ] **History test: a hidden edit counts as unedited** (depends on History sets `Seen.edited`, `native_message` takes `edit_hide`)
  Files: `tests/test_telegram_history.py`
  - Give `text_message` a keyword `edit_hide: bool = False` and pass it on to `native_message`.
  - Add a test that fetches three messages:
    - `text_message(1, EDIT_DATE, edit_hide=True)`;
    - `text_message(2, EDIT_DATE)`;
    - `text_message(3)`.
  - Assert the `edited` flags are `[False, True, False]`.

- [ ] **Comparison test pins the new line** (depends on Statement prints the count as revisions)
  Files: `tests/test_telegram_comparison.py`
  - Change the first entry of `TAIL` from `"Telegram reports 0 messages of the range as edited."` to `"0 messages of the range are revisions."`. No other test pins this line.

### Verification

- [ ] **Run the gates** (depends on all above)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root.
  - All three must pass.