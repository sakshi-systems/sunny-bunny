## Plan Review Summary

**Plan:** 8.1 — Yield nothing for an edit update with no edit date
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan matches the 8.1 contract line in `.ai-factory/roadmaps/trickster77777.md` under Phase 8, "Steady the live relay". I read its task spec (`0065-…`), the phase note (`08-steady-the-live-relay.md`) and the governing spec [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes). The plan matches the task spec's **After** section item for item: relay, conversion and both test files. The task spec and the governing doc already state the target behavior, so `Docs: no` is correct.
- **Architecture:** OK. The change stays inside `adapters/telegram/` and touches no port or domain type.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Scope boundary:** OK. The plan leaves the relay's `finally` teardown to 8.2.

### Checks against the code
- **`conversion.py`:** `edit_observation` today takes `received` and builds `time=message.edit_date or received`, as the plan says. `message_observation` already uses the `time = message.date; if time is None: raise ValueError(...)` pattern the plan copies. `datetime` is still needed after the change because `delete_observations` uses it.
- **`relay.py`:**
  - `_EditArrival(message, received)` and `on_edit` → `_EditArrival(event.message, clock())` are as the plan describes.
  - `match` has the case `_EditArrival(message=message, received=received)`.
  - `EditedMessageEventProtocol.message` is typed `types.Message`, so `event.message.edit_date is None` type-checks.
  - `datetime` is still used by `_DeleteArrival` and `_utc_now`.
  - `_next` reads `arrival.message.media` for any arrival that is not a deletion, and that still works when `_EditArrival` holds only the message.
- **Callers:** `edit_observation` is called only in `relay.py` and `tests/test_telegram_conversion.py`. `history.py` reads `edit_date` directly and does not call it.
- **New relay test:** `FakeClient._deliver` awaits each callback in delivery order. So the delivery sequence new(1), edit(1, no edit date), new(2) followed by two `next` calls gives a real check. If the dateless edit were still yielded, the second item would be an `EditObservation` for id 1 and the ids assertion would fail. `text_message`, `edited_message`, `install`, `stream` and `relay` all exist with the signatures the plan uses. `relay()` uses a clock that returns `RECEIVED`, which the deletion test still relies on.
- **Conversion tests:**
  - `RECEIVED` is still used by the three `delete_observations` tests.
  - Once the fallback test is removed, nothing passes `convert_edit`'s `edit_date` parameter. Keeping or removing it is safe, because Ruff runs only `E4, E7, E9, F, I` and has no unused-argument rule.
- **No raise test:** Leaving out a test for the `ValueError` is consistent with the task spec and with the test philosophy. The raise is a loud failure.

### Critical Issues
None.

### Positive Notes
- The plan reads `edit_date` before `clock()`, so a skipped update never reads the clock. This is what the task spec asks for.
- It keeps `clock` as a constructor keyword for deletions instead of removing a seam the deletion tests depend on.
- The new relay test brackets the skipped edit between two messages, so it checks both "nothing yielded" and "the stream continues".

PLAN_REVIEW_PASS