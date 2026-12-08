## Code Review Summary

**Files Reviewed:** 6 (`client.py`, `conversion.py`, `relay.py`, `tests/native_messages.py`, `tests/test_telegram_conversion.py`, `tests/test_telegram_relay.py`)
**Risk Level:** 🟢 Low

I checked the iteration in a temporary detached worktree and left the run's HEAD alone. Results there:
- **Pyright:** strict Pyright reports 0 errors on the touched source and test files.
- **Ruff:** `ruff check .` passes.
- **Tests:** `pytest tests/test_telegram_relay.py tests/test_telegram_conversion.py` gives 41 passed.
- **Formatting:** `ruff format --check` flags only `saved_export.py`. This diff doesn't touch that file, and the issue is not part of the gates.

### Context Gates
- **Architecture:** OK. Only the live adapter's modules (`client.py`, `relay.py`, `conversion.py`) import the relay SDK. Nothing new is exported from the telegram package `__init__`, so the rule in `ARCHITECTURE.md` that "the telegram package's own exports name the saved-export reader alone" still holds. The event loop and the SDK stay behind the port.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The work matches the contract line for 7.5 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0061-convert-and-relay-edits-and-deletions.md`.
- **Task spec conformance:**
  - Conversion:
    - The edit time is `edit_date`, falling back to `received`.
    - Deletions come back ascending, and an empty input gives `()`. No lookup happens.
    - A link preview reads as no media for messages and edits alike.
  - Handlers:
    - Only the edit and delete handlers call the clock.
    - All three kinds share one queue, which keeps arrival order.
    - A photo edit downloads before it is yielded.
    - The disconnection race and error wrapping are unchanged.
  - Every test the spec lists is present.
- **Doc conformance:** the link-preview rule matches `docs/workloads/telegram-signals.md#observations` (Media). I confirmed Telethon behavior against the installed v1.46.0:
  - `events.NewMessage.build` does not match edit updates, so no edit is delivered twice. `MessageEdited` subclasses `NewMessage`, so the overload order and the fake's exact-type keying are both correct.
  - For channels, `MessageDeleted` gets its peer from `UpdateDeleteChannelMessages.channel_id`, so filtering with `chats=channel_id` works for a channel source.

### Critical Issues
None.

### Positive Notes
- **Typed queue:** the `_NewArrival`, `_EditArrival` and `_DeleteArrival` classes, with `match` plus `assert_never`, make the queue a closed union. Adding a fourth kind would fail type-checking instead of falling through silently.
- **Clock timing:** the clock is read inside the handler, at arrival, not when the consumer dequeues. That is the right moment for "the time the relay received the deletion".
- **Overloads:** `add_event_handler` uses overloads instead of a loosened `Callable[..., ...]`, so the strict-typed relay code stays checked per event kind. The fake mirrors the overloads, so the test double stays in step with the facade.
- **Delete ids are copied:** `tuple(event.deleted_ids)` snapshots the ids when the event arrives, so the queued item doesn't hold the SDK's mutable list.
- **Test compatibility:** `FakeClient` maps the old `messages=` argument onto `("new", …)` items, so the existing relay tests run unchanged.
- **Ordering test:** the mixed-run test runs new → edit → delete → new on the same message id, which checks ordering across all three kinds.

## Deferred observations
- Affects: `docs/workloads/telegram-signals.md#edits-and-deletes` — Telegram can send an edit update for changes that are not content revisions. Pins, reaction changes and comment counters on channel posts can arrive as `UpdateEditChannelMessage`, often with no new `edit_date`. As specified, each of these becomes an `EditObservation` carrying the clock's time, and the engine then holes the message's deals for life. The relay matches its task spec. Whether a non-content edit should hole a deal is a question for the governing spec. Today the doc names only the typo-fix case, and the edit rate is unmeasured. The owner's edit-count measurement in "Checking live receipt" counts edited messages from history, so it would not show this live-only noise.

REVIEW_PASS