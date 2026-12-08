# Convert and relay edits and deletions

## Now

`conversion.py` in `src/analyst/adapters/telegram/` converts a native message through `message_observation` and one private content helper, and `tests/native_messages.py` builds native messages ([0059](0059-convert-a-native-telegram-message-to-an-observation.md)). `TelegramRelay` subscribes new messages only and yields them in arrival order through one queue, and `ClientProtocol` has the new-message event Protocol alone ([0060](0060-relay-new-messages-from-a-live-channel.md)). `EditObservation(source, message_id, time, content)` and `DeleteObservation(source, message_id, time)` exist ([0057](0057-hole-the-deals-of-an-edited-or-deleted-message.md)).

[Kinds](../../../docs/workloads/telegram-signals.md#observations): an edit links the message it revises, Telegram keeps that message's id through the revision, so the edit names it by that id, and it carries its own event time and the replacement content; a deletion that names several messages makes one delete observation for each, stamping each with the time the relay received the deletion; the adapter supplies the time the source leaves open. [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes): a user client receives deletions, which a Bot API client does not.

## After

**Edit conversion.** `edit_observation(message: types.Message, source: str, photo_path: str | None, received: datetime) -> EditObservation` in `conversion.py`:

- `message_id` is `message.id`, the revised message's id;
- `time` is `message.edit_date` when it is set, and `received` when it is `None`;
- `content` is what the content helper builds from the message and `photo_path`, so a photo, a poll and an absent kind map as they do for a message;
- no reply link is carried; a naive `received` reaches the class's own aware-time check.

**Deletion conversion.** `delete_observations(deleted_ids: Sequence[int], source: str, received: datetime) -> tuple[DeleteObservation, ...]` returns one `DeleteObservation(source, id, received)` for each id in ascending id order, the order of the engine's original order, and `()` for an empty sequence. No id is looked up anywhere.

**Link preview.** `_content` reads `types.MessageMediaWebPage` as no media, whatever its `webpage` holds (the library's page, empty, pending and not-modified forms are all values of that one wrapper), for a message and for an edit alike: the observation carries the text and `None` media, per the [Media rule](../../../docs/workloads/telegram-signals.md#observations).

**Helper.** `native_message` in `tests/native_messages.py` gains `edit_date`.

**Facade.** `adapters/telegram/client.py` gains `EditedMessageEventProtocol` with `message: types.Message` and `DeletedMessageEventProtocol` with `deleted_ids: list[int]`, private to the package like the others.

**Relay.** `TelegramRelay` takes a keyword `clock: Callable[[], datetime]`, defaulting to the current time in UTC. Beside the new-message handler it registers handlers for `events.MessageEdited(chats=channel_id)` and `events.MessageDeleted(chats=channel_id)`. Each handler calls the clock once and puts its arrival, with that time, on the one queue, so arrival order holds across the three kinds; the new-message handler stamps nothing. The consumer yields, for an edit, the photo downloaded as a message's is when the edit carries one, then `edit_observation(message, source, reference, received)`; for a deletion, `delete_observations(deleted_ids, source, received)`, each observation yielded in the order returned. An edit's photo is downloaded as a message's is, so the conversion stays one shape and the flow never reads it. Failure, closing and the empty start behave for the new handlers as [0060](0060-relay-new-messages-from-a-live-channel.md) states for the first.

**Tests.**

- `tests/test_telegram_conversion.py`: a native text message carrying a `types.MessageMediaWebPage` converts to an observation with its text and no media;
- `tests/test_telegram_conversion.py`: an edit with an `edit_date` carries it as `time` and not `received`; one without carries `received`; the id is the message's; a replacement with a photo carries `Photo(photo_path)`; an empty replacement text gives `None` text; one id, several ids given out of order come back ascending, every observation carries the same `received`, and an empty list gives `()`.
- `tests/test_telegram_relay.py`: an edit yields an `EditObservation` of the revised message's id with its edit date; a deletion of several ids yields one `DeleteObservation` per id, each with the fixed fake clock's time; a photo edit downloads before its yield; a mixed run of message, edit and deletion yields in the order the fake delivered them; an edit without an edit date carries the clock's time; the registered builders of the three kinds each carry the configured channel id.

## Contact

- Nothing here reads an edit into facts: the flow turns each into the not-processed outcome and the engine holes the deals ([0057](0057-hole-the-deals-of-an-edited-or-deleted-message.md)).
- A deletion event of a channel carries no time, so `received` is the only time a delete has; an edit's own time is its `edit_date`, and the conversion falls back to `received` only when it is absent.
- A photo edit downloads again into the media root under the name the library gives a name already taken, so an edited photo message leaves a second file, and the relay deletes neither ([Media](../../../docs/workloads/telegram-signals.md#observations)).
