`is_revision` is now the one place that decides what a revision is, and the relay, the history fetch and the statement all use it. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (882 passed, 11 skipped, 66 deselected). `ruff format --check` reports 56 files it would reformat. I ran it as an extra and did not reformat anything.

**What changed**
- **`conversion.py`:** `is_revision(message)` sits just before `edit_observation`. It returns `message.edit_date is not None and not message.edit_hide`. It is public in the module and not exported from the package `__init__`. `edit_observation` is unchanged.
- **`relay.py`:** `on_edit` now drops any update where `not is_revision(event.message)`, so a hidden photo edit never reaches the queue and is never downloaded. I also changed the class docstring to "An edit update whose message is not a revision yields nothing."
- **`history.py`:** `_fetch` builds `Seen(observation, size, is_revision(item))`.
- **`comparison.py`:** the statement line is now `"{n} messages of the range are revisions."`. Its position and the field names are unchanged.

**Tests**
- **`native_messages.py`:** `native_message` takes `edit_hide: bool = False` after `edit_date` and passes it to `types.Message`.
- **`test_telegram_conversion.py`:** three `is_revision` tests: no edit date, a hidden edit and a visible edit.
- **`test_telegram_relay.py`:** `FakeClient.download_calls` is counted in `download_media`. A new test delivers a message, a hidden photo edit, then another message. It asserts the ids `[1, 2]` and `download_calls == 0`, reading the fake through `installed.fake`.
- **`test_telegram_history.py`:** `text_message` takes `edit_hide`. A new test asserts the `edited` flags are `[False, True, False]`.
- **`test_telegram_comparison.py`:** the first `TAIL` entry is now `"0 messages of the range are revisions."`.

I found no disagreements between the plan and the files, so there are no `DEVIATION` lines.