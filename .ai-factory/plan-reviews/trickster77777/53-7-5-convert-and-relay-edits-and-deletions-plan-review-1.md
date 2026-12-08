## Plan Review Summary

**Files Reviewed:** 9 (`conversion.py`, `client.py`, `relay.py`, the telegram package `__init__.py`, `domain/channel/observations.py`, `tests/native_messages.py`, `tests/test_telegram_conversion.py`, `tests/test_telegram_relay.py`, `pyproject.toml`), plus task spec 0061, the roadmap line for 7.5, and the doc sections `#observations` and `#edits-and-deletes`
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. All changes stay inside `adapters/telegram/` and its tests. Nothing new crosses the port, and the package `__init__` still exports only the saved-export reader, as the ARCHITECTURE import rule requires. The new event protocols stay private, matching `NewMessageEventProtocol`.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches the 7.5 contract line in `.ai-factory/roadmaps/trickster77777.md` and its spec, `0061-convert-and-relay-edits-and-deletions.md`. The phase 7 header names its phase note. The doc sections back each rule the plan relies on:
  - a link preview is not media;
  - one delete observation per id, each stamped with the time the relay received the deletion;
  - an edit carries its own event time;
  - edits and deletions are relayed in the order they arrive, and an edit's photo is downloaded before it is yielded.

### Plan vs. codebase: what I checked
- **Domain types.** `EditObservation(source, message_id, time, content)` and `DeleteObservation(source, message_id, time)` exist, are exported from `analyst.domain.channel`, and reject a naive time in `__post_init__`. So skipping a separate aware-time check is correct.
- **Telethon 1.46.0** (installed):
  - `events.MessageEdited` subclasses `events.NewMessage`. This justifies both the overload order and keying the fake on the exact `type(event)`.
  - `MessageDeleted.Event` carries `deleted_ids`.
  - `types.WebPageEmpty(id, url=None)` accepts `WebPageEmpty(id=1)`, as the test example uses.
  - `MessageMediaWebPage(webpage=...)` exists.
  - `types.Message.edit_date` is typed `datetime | None` under strict Pyright.
- **Overloads in the Protocol.** I ran a scratch file under the project's strict Pyright config, with three `@overload` signatures on a Protocol method and no implementation:
  - it type-checks with no overlap or missing-implementation errors;
  - a wrong callback/builder pairing is rejected;
  - `cast(ClientProtocol, TelegramClient(...))` still type-checks.

  So the fallback the plan names will not be needed.
- **Relay.** The new-message handler stamps nothing, while the edit and delete handlers each call the clock once. That matches the spec. The plan also keeps these parts of `_next` unchanged: the empty-queue fast path, the race against `disconnected`, and the error wrapping. The `match`/`assert_never` dispatch works on Python 3.12, the pinned version.
- **Other callers.** `clock` is keyword-only with a default. No other code in `src/` or `tests/` constructs `TelegramRelay` or uses `add_event_handler`, so nothing else breaks.
- **Tests.**
  - `native_message` gets `edit_date` as a defaulted keyword, so `native_from` and the existing callers are unaffected.
  - The fake starts delivery once all three handlers are registered. `_register` has no await between registrations, so no event can be delivered early.
  - Keeping the `messages=` path means the existing relay tests continue to work as they are.

### Critical Issues
None.

### Positive Notes
- Every link-preview form is wrapped in one `MessageMediaWebPage`. Handling it in the shared `_content` covers messages and edits alike, with no branching on `webpage`.
- The plan uses `type(event)` as the fake's key because of the `MessageEdited` subclassing, and orders the overloads the same way. Both choices are sound.
- Typed arrival dataclasses plus `assert_never` will make adding a fourth kind a compile-time error at the dispatch point.
- An empty deletion yields nothing and the loop continues. That is the right behavior and is stated explicitly.

PLAN_REVIEW_PASS