# Plan: Convert a native Telegram message to an observation

## Context
Declare Telethon and add a pure conversion from a native `telethon.tl.types.Message` to the domain's `MessageObservation`. Two kinds of test check it with built native objects. Unit tests cover each field and every first-match media branch. A round-trip test confirms that every sample-export message, rebuilt as a native message, converts back to exactly the observation `SavedExportReader` gives.

Ground truth comes from three sources:
- the task spec `.ai-factory/specs/trickster77777/0059-convert-a-native-telegram-message-to-an-observation.md`;
- [Observations](docs/workloads/telegram-signals.md#observations), sections Media, Time, Text and Checking live receipt;
- ARCHITECTURE "Dependency Rules": only the live adapter's modules import the SDK, and the telegram package `__init__` exports only the saved-export reader.

Assumptions taken from the spec and the code:
- Tests import their helpers as top-level modules, as in `from printed_oracle import …`. The new helper is therefore imported with `from native_messages import …`.
- The sample export (`reference/telegram-signals/ChatExport_2026-11-02_sample`) holds photos, one poll, one video, one file and two voice messages. The round trip therefore covers every media kind.

A link preview (`MessageMediaWebPage`) reads as a file under the spec's rule. Whether that is right is a question for the governing spec and task 7.7, not for this task. This plan follows the spec as written.

## Settings
- Testing: yes (the task names two test modules)
- Logging: none
- Docs: no

## Tasks

### Dependency

- [ ] **Declare Telethon**
  Files: `pyproject.toml`, `uv.lock`
  - Add `"telethon>=1.46,<2"` to `[project].dependencies`, in the same major-capped style as the existing entries.
  - Run `uv lock` and `uv sync` so the lock file moves and the package installs into `.venv`. This needs network access.
  - Leave `[tool.pyright]` unchanged: add no `reportMissingTypeStubs` setting and no stub path.

### Conversion

- [ ] **Add `message_observation`** (depends on Declare Telethon)
  Files: `src/analyst/adapters/telegram/conversion.py` (new)
  - Line 1 must be exactly `# pyright: reportMissingTypeStubs=false`.
  - Then import `from telethon.tl import types`, and import `AbsentMedia`, `Content`, `MessageObservation`, `Photo` and `Poll` from `analyst.domain.channel`.
  - Do **not** touch `src/analyst/adapters/telegram/__init__.py`. Code reaches this module only by its path, so importing the package or `analyst.app` never loads Telethon.
  - The public function is `message_observation(message: types.Message, source: str, photo_path: str | None) -> MessageObservation`. It is built on one private helper, `_content(message, photo_path) -> Content`, which task 7.5's edit conversion will reuse.
  - Field rules:
    - `message_id` is `message.id`.
    - `time` is `message.date`, kept as the aware datetime it is, with no conversion. A `None` date raises `ValueError`.
    - `text` is `message.message or None`, so empty text gives `None`.
    - `reply_to` is `message.reply_to.reply_to_msg_id` when `isinstance(message.reply_to, types.MessageReplyHeader)`, and `None` otherwise.
    - `source` is stamped exactly as given.
  - Media rules, first match wins:
    1. `MessageMediaPhoto` gives `Photo(photo_path)`. A `None` `photo_path` raises `ValueError`.
    2. `MessageMediaPoll` gives `Poll(media.poll.question.text, tuple(a.text.text for a in media.poll.answers))`.
    3. `MessageMediaDocument` whose `document` is a `types.Document`:
       - If any `DocumentAttributeAudio` has `voice` true, it gives `AbsentMedia("voice message")`. This check comes first, so a voice document that also holds a video attribute is still a voice message.
       - Otherwise, if any `DocumentAttributeVideo` is present, it gives `AbsentMedia("video")`.
       - Otherwise it gives `AbsentMedia("file")`.
    4. `AbsentMedia("file")` for both of these:
       - a `MessageMediaDocument` whose `document` is not a `types.Document` (`None` or `DocumentEmpty`);
       - any other media object, such as geo.
    5. No media (`None`) gives `None`.
  - Narrow with `isinstance` throughout so the file passes strict Pyright. Where Telethon gives an `Any` or unknown value, annotate a local variable or narrow it with `isinstance`. Do not use `cast` or a broader ignore. The line-1 directive is the only suppression.
  - No logging.

### Test helper

- [ ] **Add native message builders** (depends on Declare Telethon)
  Files: `tests/native_messages.py` (new)
  - Line 1 must be `# pyright: reportMissingTypeStubs=false`. Then import `from telethon.tl import types`.
  - Add `native_message(message_id: int, date: datetime | None, text: str, media: types.TypeMessageMedia | None, reply_to_id: int | None) -> types.Message`:
    - It builds `types.Message` with `peer_id=types.PeerChannel(<fixed id>)`.
    - It sets `reply_to=types.MessageReplyHeader(reply_to_msg_id=reply_to_id)` when an id is given.
    - It passes `date` through unchanged, so the no-date case can be built.
  - Add one builder for each media shape:
    - `photo_media()`: a `MessageMediaPhoto` holding a `types.Photo` with one `PhotoSize`.
    - `document_media(attributes: list[types.TypeDocumentAttribute])`: a `MessageMediaDocument` wrapping a `types.Document` with the given attributes. The shape builders below are built on it:
      - `audio_media(voice: bool)`: one `DocumentAttributeAudio(duration, voice=voice)`.
      - `voice_media()`: `audio_media(True)`.
      - `video_media()`: one `DocumentAttributeVideo(duration, w, h)`.
      - `file_media()`: no attributes.
      - `voice_video_media()`: both a voice `DocumentAttributeAudio` and a `DocumentAttributeVideo`.
    - `documentless_media()`: `MessageMediaDocument(document=None)`.
    - `poll_media(question, answers)`: a `MessageMediaPoll` holding a `types.Poll`. Build the question and answers from `TextWithEntities`, give the `PollAnswer`s distinct `option` bytes, and use an empty `PollResults`.
    - `geo_media()`: `MessageMediaGeo(GeoPoint(...))`, the case for "any other media".
  - Add `native_from(observation: MessageObservation) -> types.Message`, which builds the message an observation came from:
    - its id is the observation's id;
    - its text is `observation.content.text or ""`;
    - its reply is a `MessageReplyHeader`;
    - its date is `observation.time.astimezone(timezone.utc)`, the same instant at another offset;
    - its media is chosen with a `match`:
      - `Photo` → `photo_media()`;
      - `AbsentMedia` of kind `voice message`, `video` or `file` → `voice_media()`, `video_media()` or `file_media()`;
      - `Poll` → `poll_media(...)`;
      - `None` → no media;
      - any other shape raises, for example with `case _: raise ValueError(...)`.

### Tests

- [ ] **Unit tests for the conversion** (depends on Add `message_observation`, Add native message builders)
  Files: `tests/test_telegram_conversion.py` (new)
  - Line 1 carries the same pyright directive, because the test builds Telethon objects.
  - Import `message_observation` from `analyst.adapters.telegram.conversion` and the builders from `native_messages`.
  - Cases, each guarding against a silent failure:
    - The id, text, reply id and source map through.
    - A `UTC+00:00` date gives an observation equal to one with an export-style `UTC+06:00` time for the same instant, compared with `==`.
    - Empty text gives `None`.
    - No reply header gives `None`.
    - A photo with a path gives `Photo(path)`.
    - A poll gives its question and its answers in order.
    - A voice document (`voice_media()`) gives `voice message`.
    - A video document gives `video`.
    - A plain document gives `file`.
    - A document with both the voice audio attribute and the video attribute (`voice_video_media()`) reads as `voice message`.
    - An audio attribute with `voice=False` and no video attribute (`audio_media(False)`) reads as `file`.
    - A `MessageMediaDocument` with no document (`documentless_media()`) reads as `file`.
    - Geo media reads as `file`.
    - No media gives `None`.
    - A photo without a path raises `ValueError`.
    - A message whose date is `None` raises `ValueError`.

- [ ] **Conversion check against the saved export** (depends on Add `message_observation`, Add native message builders)
  Files: `tests/test_conversion_check.py` (new)
  - Line 1 carries the pyright directive.
  - Read `SavedExportReader(SAMPLE, channel_id=<some int>)`, with `SAMPLE` defined as in `tests/test_saved_export_reader.py`. Every `o.source` is then the live identity string.
  - For every observation `o`:
    - `path` is `o.content.media.path` when the media is a `Photo`, and `None` otherwise.
    - Assert `message_observation(native_from(o), o.source, path) == o`. This is dataclass equality, so time compares as an instant.
  - Also assert that the sample yields at least one observation of each media kind: `Photo`, `Poll`, and the three `AbsentMedia` kinds. This keeps the check from passing on a sample that lacks a kind.
  - Do not mark the test `slow`, because it involves no OCR.

### Verification

- [ ] **Run the gates** (depends on all above)
  Files: none
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All must pass.
  - Remove the line-1 directive from `conversion.py` and confirm that a `reportMissingTypeStubs` error appears. Then restore the line.
  - Confirm that importing `analyst.app` or `analyst.adapters.telegram` does not load `telethon`, for example with `uv run python -c "import analyst.app, analyst.adapters.telegram, sys; assert 'telethon' not in sys.modules"`.