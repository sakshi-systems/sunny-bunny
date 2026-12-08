# Yield nothing for an edit update with no edit date

## Now

`TelegramRelay.observations` in `src/analyst/adapters/telegram/relay.py` registers `on_edit`, which puts `_EditArrival(event.message, clock())` on the one queue for every `MessageEdited` update; `_EditArrival` holds `message: types.Message` and `received: datetime`, and the consumer yields `edit_observation(message, source, reference, received)` after downloading a photo as it does for a message. `TelegramRelay`'s docstring says an edit or a deletion that carries no time of its own takes the relay clock's reading. `edit_observation(message, source, photo_path, received)` in `adapters/telegram/conversion.py` builds `time=message.edit_date or received`, and its docstring says the same; `types.Message.edit_date` is `datetime | None`. `message_observation` in the same module raises `ValueError("the message carries no date")` for a message without a date.

[Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes): an edit update whose message carries no edit date is not a revision, the relay yields nothing for it, and an edit's time is its edit date. `fetch_history` in `history.py` already reads `item.edit_date is not None` as the history's `edited` flag.

## After

**Relay.** `on_edit` returns at once, before the clock is read and before anything is queued, when `event.message.edit_date` is `None`; otherwise it queues `_EditArrival(event.message)`. `_EditArrival` holds the message alone, and the consumer calls `edit_observation(message, source, reference)`. The class docstring says a deletion, which carries no time of its own, takes the relay clock's reading at arrival; `clock` stays a constructor keyword read by `on_delete` alone.

**Conversion.** `edit_observation(message: types.Message, source: str, photo_path: str | None) -> EditObservation`: `time` is `message.edit_date`; a message with no edit date raises `ValueError("the edit carries no edit date")`, as `message_observation` does for a missing date. Message id and content are as before. The docstring says the edit's time is the message's edit date.

**Tests.**

- `tests/test_telegram_conversion.py`: `convert_edit` calls `edit_observation` without `RECEIVED`; the test of the received-time fallback is removed.
- `tests/test_telegram_relay.py`: the clock-time test is replaced by one delivering a new message, an edit update whose message has no edit date, and a new message, which yields the two messages in order and nothing between them.

## Contact

- A reaction, a reply counter or a pin on an unedited post no longer holes the post's deals; a content edit still does, through the unchanged flow branch and `DealEngine.step_revised` ([0057](0057-hole-the-deals-of-an-edited-or-deleted-message.md)).
- Specs [0061](0061-convert-and-relay-edits-and-deletions.md) and [0060](0060-relay-new-messages-from-a-live-channel.md) and the 7.5 line state the fallback; they describe the moment of their own landing.
- That Telegram sets the edit date on every content edit and on no reaction, counter or pin update is the team's premise, unchecked, and its far side is silent: a content edit that arrives with no edit date yields nothing, so it leaves no hole and no line. Only a live run of the relay shows the premise; the owner's check (`analyst-live-check`) reads history and cannot show what a live reaction or pin update carries ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
