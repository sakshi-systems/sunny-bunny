# State whether live receipt matches the export

## Now

`src/analyst/adapters/telegram/` holds the saved-export reader, the conversion, the client facade and the relay. Nothing compares two sequences of observations.

[Checking live receipt](../../../docs/workloads/telegram-signals.md#observations), the owner's step: it fetches the real channel's past messages for the export's range, converts them and compares them with the export's observations, by observations and not by printed results, and without OCR. For a photo message it compares that the message carries a photo and the image's pixel size, never the downloaded file's name, path or bytes, so the statement neither flags every photo nor passes photos silently. It prints a statement: the same meaning as the export, or the messages where it differs, and how many messages of the range Telegram reports as edited, the first measure of the edit rate. It says that a live start is empty, so that the marks of the first days are not read as defects, and it proves the login, the session and the conversion on real native messages and nothing of the arrival path.

## After

`adapters/telegram/comparison.py` imports `analyst.domain.channel` and the standard library only, and is reached by its module path.

**Types.** All frozen and slotted:

- `Seen(observation: MessageObservation, photo_size: tuple[int, int] | None, edited: bool)`: one message of one side; `photo_size` is the pixel width and height of a photo message's image and `None` otherwise;
- `Difference(message_id: int, fields: tuple[str, ...], export: Seen | None, live: Seen | None)`, the fields in the order of the closed list `source`, `time`, `text`, `reply`, `media`, `photo size`; a message found on one side only has the single field `missing in export` or `missing live`;
- `Comparison(messages: int, differences: tuple[Difference, ...], edited: int)` with the property `same`, true when `differences` is empty; `messages` is the number of distinct message ids on the two sides together and `edited` the number of live `Seen` whose `edited` is true.

**Comparison.** `compare(export: Sequence[Seen], live: Sequence[Seen]) -> Comparison` pairs the two sides by `observation.message_id` and lists the differences in message id order. A paired message differs in:

- `source`, `text` and `reply` when `observation.source`, `content.text` and `reply_to` are unequal;
- `time` when the two times are unequal as instants, whatever their offsets;
- `media` unless the two are both `None`, both `AbsentMedia` of one kind, both `Poll` with one question and one answer tuple, or both `Photo`, the two paths never read;
- `photo size` when both are `Photo` and the two `photo_size` values are unequal or either is `None`.

**Statement.** `statement(comparison: Comparison) -> tuple[str, ...]` returns, in this order:

1. `Same meaning as the export in all {messages} messages.` when `same`, else `Differs from the export in {d} of {messages} messages.` with `d` the number of differences;
2. the differences, in message id order, one line each, `Message {id}: {fields}` with the fields joined by `, `; when at least one paired message holds a photo on either side and every such paired message differs in `photo size` alone, those messages' lines are replaced by one line placed first, `All {k} photo messages differ in pixel size alone; the first, message {id}, is {w}x{h} in the export and {w}x{h} live.`, with `unknown` for a size that is `None`;
3. `Telegram reports {edited} messages of the range as edited.`;
4. `A live start is empty: deals open at the start are read as deals from before the source, so the marks of the first days are not defects.`;
5. `Not compared: the arrival path, meaning new, edit and delete updates and the photo download before the yield, which first runs when the relay is left on.`

**Tests.** `tests/test_telegram_comparison.py`: equal sequences give `same` and the first line's same form; the same instant at another offset is the same; a differing text, reply, source, kind of media, poll answer and photo size each name their field; a photo with different paths and equal sizes is the same; a message on one side only is `missing in export` or `missing live`; the edited count counts the live side; the statement's five parts in order on a difference, with the photo cause as one line when every photo message differs in size alone and as per-message lines when one photo message agrees or a photo message also differs in its text.

## Contact

- The photo size is the one value the export and the server may hold differently: the export keeps the full image and the live side reads the largest size Telegram holds. A systematic difference shows as the one cause line of the statement, and what it says is the owner's reading ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
- The fetch that produces the live `Seen` values and the command that prints the statement are [0064](0064-fetch-the-channels-history-and-add-the-owners-step.md).
- A message the channel deleted since the export shows as `missing live`, and a message sent after the export's last message is outside the range the fetch reads.
