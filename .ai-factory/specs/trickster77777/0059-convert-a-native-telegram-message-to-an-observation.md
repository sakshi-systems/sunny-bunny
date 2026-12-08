# Convert a native Telegram message to an observation

## Now

`pyproject.toml` declares no Telegram library, and `[tool.pyright]` is `typeCheckingMode = "strict"`. `src/analyst/adapters/telegram/__init__.py` exports the saved-export reader alone, and nothing in `src` converts a native message. `MessageObservation(source, message_id, time, content, reply_to)` holds `Content(text, media)` with `media` one of `Photo(path)`, `AbsentMedia(kind)` for `voice message`, `video` or `file`, `Poll(question, answers)` or `None`. `SavedExportReader(export_root, channel_id)` stamps `str(channel_id)` as the source of every observation when a channel id is given.

[Observations](../../../docs/workloads/telegram-signals.md#observations) (Media, Time, Text) states the kinds; that a live photo's reference is whatever live receipt supplies; that a live media kind outside photo, voice message, video and poll reads as a file; that a message without text has no text and not empty text; and that a live source may give another UTC offset than the export's, so time is compared as an instant. [Checking live receipt](../../../docs/workloads/telegram-signals.md#observations) states the conversion check: native messages built from export messages as the library's own types, built and not recorded, and the observation the conversion gives equal to the saved-export reader's for the same message. The library is Telethon ([Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary)).

## After

**Dependency.** `pyproject.toml` declares `telethon>=1.46,<2` in the major-capped style of the existing entries, and `uv.lock` moves; resolving it needs network access.

**Typing.** Telethon ships no `py.typed`, so a strict file that imports it reports `reportMissingTypeStubs`. Each module that imports Telethon carries `# pyright: reportMissingTypeStubs=false` as its first line: `adapters/telegram/conversion.py`, the test helper `tests/native_messages.py`, and every later adapter module and test module that imports the SDK. `[tool.pyright]` holds no setting for it. The directive is also the mark of the import rule that the live adapter alone imports the SDK ([ARCHITECTURE](../../ARCHITECTURE.md) "Dependency Rules"): a new file that imports the SDK fails strict pyright until the line is added on purpose.

**Conversion.** `adapters/telegram/conversion.py`, reached by its module path and never from the package's `__init__`: `message_observation(message: types.Message, source: str, photo_path: str | None) -> MessageObservation`, built on one private helper that makes the `Content` from a message and a photo path.

- `message_id` is `message.id`; `time` is `message.date`, which Telethon gives aware in UTC, kept as the instant; a message whose `date` is `None` raises `ValueError`.
- `text` is `message.message`, and `None` when it is empty.
- `reply_to` is `message.reply_to.reply_to_msg_id` when `message.reply_to` is a `types.MessageReplyHeader`, else `None`.
- Media, by the first match:
  - `MessageMediaPhoto` gives `Photo(photo_path)`, and `ValueError` when `photo_path` is `None`;
  - `MessageMediaPoll` gives `Poll(poll.question.text, tuple(answer.text.text for answer in poll.answers))`;
  - `MessageMediaDocument` whose `document` is a `types.Document` holding a `DocumentAttributeAudio` whose `voice` is true gives `AbsentMedia("voice message")`; holding a `DocumentAttributeVideo`, `AbsentMedia("video")`; any other document, `AbsentMedia("file")`;
  - any other media object gives `AbsentMedia("file")`; no media gives `None`.
- `source` is stamped as given.

**Helper.** `tests/native_messages.py` builds native messages from the library's own types: `native_message(message_id, date, text, media, reply_to_id)`, one builder for each media shape above, and `native_from(observation: MessageObservation) -> types.Message`, which builds the message an observation came from: its text, its reply as a `MessageReplyHeader`, its time as the UTC instant, and its media as a `MessageMediaPhoto` holding one `PhotoSize`, a voice, video or plain `MessageMediaDocument`, or a `MessageMediaPoll`. A media shape it cannot build raises.

**Tests.**

- `tests/test_telegram_conversion.py`, silent-failure surfaces: each field above on a built message; a date in another offset keeps its instant, compared as an instant with an export-style `UTC+06:00` time; empty text gives `None`; voice is told from video and from a plain document; a document with both attributes reads as voice when the audio attribute says voice; geo or any other media reads as a file; a photo without a path raises; a message without a date raises.
- `tests/test_conversion_check.py`: for every observation `SavedExportReader` gives on the sample export with a channel id set, so that `source` is the live identity string, `message_observation(native_from(o), o.source, path)` equals `o`, where `path` is the observation's own photo path when it holds one. The equality is the dataclass's, so time compares as an instant.

## Contact

- Probed on Telethon 1.46.0 under the repo's Pyright: a strict file importing `telethon.tl.types` and building a `types.Message` reports no error with the directive, and exactly one `reportMissingTypeStubs` error without it. `Message`, `MessageMediaPhoto`, `MessageMediaDocument`, `Document`, `DocumentAttributeAudio`, `DocumentAttributeVideo`, `MessageMediaPoll`, `Poll`, `PollAnswer`, `TextWithEntities`, `MessageReplyHeader`, `PeerChannel` and `PhotoSize` construct and read under strict with the directive, and construct at runtime. The client's surface does not type even with the directive and is narrowed in [0060](0060-relay-new-messages-from-a-live-channel.md).
- Importing `conversion.py` loads Telethon, so only the relay, the history fetch and composition's telegram branch import it, each by module path ([ARCHITECTURE](../../ARCHITECTURE.md) "Dependency Rules").
- The edit and delete conversions ([0061](0061-convert-and-relay-edits-and-deletions.md)) extend this module and this helper.
- The photo reference is supplied to the conversion, so the check proves that a photo message converts to a photo and every other field; the relay's download naming is [0060](0060-relay-new-messages-from-a-live-channel.md)'s. The saved export holds no edit and no delete, so the check covers messages only.
- Built objects encode the team's reading of the library's shape and guarantee nothing of it; a pass leaves the arrival path unchecked until the owner's run ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
