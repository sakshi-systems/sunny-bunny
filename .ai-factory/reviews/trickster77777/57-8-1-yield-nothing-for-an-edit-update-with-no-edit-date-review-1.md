## Code Review Summary

**Files Reviewed:** 4 (`conversion.py`, `relay.py`, `test_telegram_conversion.py`, `test_telegram_relay.py`)
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays inside the Telegram adapter (`adapters/telegram`). It adds no new dependencies and moves no boundaries.
- **Rules:** WARN. `.ai-factory/RULES.md` is not present at this commit, so this gate had nothing to check.
- **Roadmap:** OK. The change matches the 8.1 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0065-yield-nothing-for-an-edit-update-with-no-edit-date.md`:
  - `on_edit` returns before it reads the clock or queues anything when `edit_date` is `None`.
  - `_EditArrival` holds only the message.
  - `edit_observation(message, source, photo_path)` raises `ValueError("the edit carries no edit date")`.
  - The clock now stamps deletions only.
  - The test changes match the spec exactly.
- **Governing spec:** OK. The behavior matches [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes): an edit's time is its edit date, and the relay yields nothing for an edit update with no edit date. `edit_observation` has no callers outside `relay.py` and the conversion tests, so dropping the parameter affects nothing else.

### Critical Issues
None.

### Minor Issues
1. **`src/analyst/adapters/telegram/relay.py`, `TelegramRelay` class docstring: the edited paragraph was not rewrapped.**
   - The new sentence "An edit update whose message carries no edit date yields nothing." was joined to the start of the next sentence on one line. That line is now 130 characters, while the rest of the paragraph wraps at about 84.
   - Ruff does not catch this, because `E501` is not in the selected rules and the formatter does not reflow docstrings. Even so, this diff introduced the defect, and it is in a file this task owns.
   - Fix: reflow the paragraph to match the rest of the docstring:
     ```python
     """Relays the new messages, edits and deletions of a live channel as observations.

     All three kinds come out of one queue in the order they arrived. A deletion,
     which carries no time of its own, takes the relay clock's reading at arrival.
     An edit update whose message carries no edit date yields nothing. The relay
     runs a private event loop that only runs while the consumer waits for the
     next item; nothing of the loop or the SDK crosses the port.
     """
     ```

### Positive Notes
- The `edit_date` check in `on_edit` happens at intake, before the queue. A dateless edit therefore never starts a photo download in `_next`, which is the cheapest place to drop it.
- `edit_observation` now refuses a dateless edit the same way `message_observation` refuses a dateless message. The relay's filter and the conversion's guard agree, and the narrowed `time` lets pyright check it without a cast.
- The replacement relay test puts the dateless edit between two new messages and asserts ids `[1, 2]`. This shows the edit was dropped, not delayed or reordered.
- `clock` stays a constructor keyword and is now read only in `on_delete`, as the spec requires. The deletion test still checks the clock's reading.
- Removing `convert_edit`'s now-unused `edit_date` parameter keeps the helper tidy.