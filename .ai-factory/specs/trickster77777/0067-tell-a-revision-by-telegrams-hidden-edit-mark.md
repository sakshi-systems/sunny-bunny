# Tell a revision by Telegram's hidden-edit mark

## Now

`TelegramRelay.observations` in `src/analyst/adapters/telegram/relay.py` registers `on_edit`, which returns when `event.message.edit_date` is `None` and otherwise queues `_EditArrival(event.message)` ([0065](0065-yield-nothing-for-an-edit-update-with-no-edit-date.md)); the consumer downloads a photo for every arrival it takes off the queue whose message carries one, edits included, then yields `edit_observation(message, source, reference)`. The class docstring says an edit update whose message carries no edit date yields nothing. `edit_observation(message, source, photo_path)` in `adapters/telegram/conversion.py` takes `message.edit_date` as the time and raises `ValueError("the edit carries no edit date")` when it is `None`. `fetch_history` in `adapters/telegram/history.py` builds `Seen(observation, size, item.edit_date is not None)` for each message. `statement` in `adapters/telegram/comparison.py` ([0063](0063-state-whether-live-receipt-matches-the-export.md)) prints the live side's `edited` count as the line `Telegram reports {comparison.edited} messages of the range as edited.`, after the differences and before the live-start line, and `TAIL` in `tests/test_telegram_comparison.py` holds that line as `Telegram reports 0 messages of the range as edited.`. `types.Message` in the installed Telethon declares `edit_hide: Optional[bool]` beside `edit_date: Optional[datetime]`. `native_message` in `tests/native_messages.py` takes `edit_date` with default `None` and has no `edit_hide`.

[Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes): a message is a revision when it carries an edit date and Telegram has not hidden the edit from readers, as it hides a reaction; the relay yields nothing for an edit update whose message is not a revision. The [owner's step](../../../docs/workloads/telegram-signals.md#observations) (Checking live receipt) counts as edited the messages that are revisions by that rule.

## After

**Predicate.** `is_revision(message: types.Message) -> bool` in `conversion.py`, beside `edit_observation`, the one home of the rule: `True` when `message.edit_date` is not `None` and `message.edit_hide` is not set, `None` and `False` both reading as not set. Its docstring says a message is a revision when it carries an edit date that Telegram has not hidden. It is public in its module and not exported by `adapters/telegram/__init__`. `edit_observation` is unchanged, including its `ValueError` for a missing edit date.

**Relay.** `on_edit` returns at once, before anything is queued, when `is_revision(event.message)` is `False`; otherwise it queues `_EditArrival(event.message)`. A hidden edit never reaches the queue, so its photo is never downloaded. The class docstring says an edit update whose message is not a revision yields nothing.

**History.** `fetch_history` passes `is_revision(item)` as the third field of `Seen`, where it passed `item.edit_date is not None`.

**Statement.** The line becomes `{comparison.edited} messages of the range are revisions.`, the docs' bullet in [Checking live receipt](../../../docs/workloads/telegram-signals.md#observations) worded as a printed line. The `Comparison` field stays `edited`, and so do the two lines after it.

**Tests.**

- `tests/native_messages.py`: `native_message` gains `edit_hide: bool = False` after `edit_date` and passes it to `types.Message`.
- `tests/test_telegram_conversion.py`: `is_revision` on a message built by `native_message(77, UTC_DATE, "hello", None, None, edit_date, edit_hide)` with the module's `EDIT_DATE`: no edit date is `False`; an edit date with `edit_hide=True` is `False`; an edit date with `edit_hide=False` is `True`.
- `tests/test_telegram_relay.py`: the fake client counts its `download_media` calls in `download_calls`, as the history fake does. One test delivers a new text message with id 1, an edit update whose message is `native_message(10, DATE, "chart", photo_media(), None, EDIT_DATE, edit_hide=True)`, and a new text message with id 2; it yields the two messages in that order and nothing between them, and `download_calls` is `0`. The photo makes the zero mean something.
- `tests/test_telegram_comparison.py`: the first entry of `TAIL`, the tail constant the statement tests spread into their expected lines, changes from `Telegram reports 0 messages of the range as edited.` to `0 messages of the range are revisions.`; no other test pins the line.
- `tests/test_telegram_history.py`: `text_message` gains an `edit_hide: bool = False` keyword and passes it on; one test fetches a message with `EDIT_DATE` and `edit_hide=True`, one with `EDIT_DATE` alone and one with neither, and the `edited` flags are `False`, `True`, `False` in that order.

## Contact

- A reaction on a channel post carries an edit date and the hidden mark, so it no longer holes the post's deals; a content edit still does, through the unchanged flow branch and `DealEngine.step_revised` ([0057](0057-hole-the-deals-of-an-edited-or-deleted-message.md)). The owner's step no longer counts a reacted post as edited.
- [0065](0065-yield-nothing-for-an-edit-update-with-no-edit-date.md) states the rule as the edit date alone, and [0063](0063-state-whether-live-receipt-matches-the-export.md) words the printed line as Telegram's report of edited messages; each describes the moment of its own landing.
- The mark was read back from the message through `get_messages` after the run, not seen on the update the relay's handler received. The test's native message with `edit_hide` set is the team's reading of the update's shape, not a recording of it.
- The measurement read through `get_messages`, while `fetch_history` reads through `iter_messages`. Both return `Message`, but the history path was never run against the hidden mark.
- A content edit of a photo post still downloads its photo a second time, which nothing reads. This is a stated decision, kept.
- Unchecked ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)): that no content edit is marked hidden, whose far side is silent, since such an edit would yield nothing, so it would leave no hole and no line; what a reply counter or a pin carries; and all of it on a user account, where a reaction may arrive as an update of its own. Only a live run of the relay shows them ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
