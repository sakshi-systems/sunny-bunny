## Plan Review Summary

**Plan:** 7.3 — Convert a native Telegram message to an observation
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan matches line 7.3 in `.ai-factory/roadmaps/trickster77777.md`, the open task just after the 7.2 seam. Its `Spec:` tag resolves to `.ai-factory/specs/trickster77777/0059-convert-a-native-telegram-message-to-an-observation.md`. The plan follows that spec's After section closely: the dependency, the line-1 directive, the conversion rules, the helper and both test modules.
- **Architecture:** OK. "Dependency Rules" says only the live adapter's modules import the SDK, and the telegram package exports only the saved-export reader. The plan leaves `adapters/telegram/__init__.py` alone, reaches `conversion.py` by its module path, and adds a `sys.modules` probe to check this.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Governing spec:** OK. The plan follows `docs/workloads/telegram-signals.md#observations` (Time, Text, Media, Checking live receipt).

### Checks against the codebase
- The domain types match the plan. `MessageObservation(source, message_id, time, content, reply_to)`, `Content(text, media)`, `Photo(path)`, `AbsentMedia(kind)` with three literal kinds, and `Poll(question, answers)` are all exported from `analyst.domain.channel`. `__post_init__` rejects a naive time loudly.
- `SavedExportReader(export_root, channel_id)` stamps `str(channel_id)` as the source. In `tests/test_saved_export_reader.py`, `SAMPLE` is defined as the plan says.
- The sample-export assumption holds. With a channel id set, the reader gives 576 observations: 470 `Photo`, 1 `Poll`, 1 `video`, 1 `file`, 2 `voice message` and 101 with no media, all at `UTC+06:00`. So the "each kind at least once" assertion can pass.
- I checked the Telethon API against Telethon 1.46.0 in a throwaway environment:
  - Every constructor the plan uses exists with the expected arguments: `Message`, `MessageReplyHeader`, `MessageMediaPhoto`, `Photo`, `PhotoSize`, `MessageMediaDocument`, `Document`, `DocumentAttributeAudio(duration, voice=…)`, `DocumentAttributeVideo(duration, w, h)`, `MessageMediaPoll(poll, results)`, `Poll`, `PollAnswer(text, option)`, `PollResults()`, `TextWithEntities(text, entities)`, `MessageMediaGeo` and `GeoPoint`.
  - `types.TypeMessageMedia` exists.
  - `Poll.question` and `PollAnswer.text` are both `TextWithEntities`, so `.question.text` and `a.text.text` are right.
  - `types.Message` is the patched custom class. It turns `MessageMediaEmpty` into `media=None`, so rule 4 never wrongly turns an empty media object into `file`.
  - `date=None` is accepted, so the no-date test case can be built. A passed datetime is kept as the same object.
- I ran a sketch of `conversion.py` and of `native_messages.py`, written as the plan describes, under the repo's strict Pyright settings (pyright 1.1.414). Both gave **0 errors**, with no `cast` and no `assert` needed. Without the directive, the import gives exactly the `reportMissingTypeStubs` error, as the spec's Contact section describes.
- The test helper import style (`from native_messages import …`) matches how existing tests import `printed_oracle`, `chart_gaps` and `profile_oracle`.
- Dataclass `==` on `MessageObservation` compares aware datetimes as instants, so the round trip through `astimezone(timezone.utc)` holds.

### Critical Issues
None.

### Issues
1. **The test list needs a builder that the helper task leaves out.** File: `tests/native_messages.py`, task "Add native message builders".
   - The unit tests need "an audio attribute with `voice=False` plus no video reads as `file`".
   - The helper task lists only `voice_media()` (with `voice=True`), `video_media()`, `file_media()` (no attributes) and the voice-plus-video builder. No builder makes a document with a non-voice `DocumentAttributeAudio`.
   - Without one, the implementer has to guess: change `voice_media`'s signature, build it inline in the test, or add a new builder.
   - Fix: name it in the helper task. For example, `audio_media(voice: bool)`, with `voice_media()` defined as `audio_media(True)`. Or give the document builder an `attributes` parameter that the shape builders call.

2. **Rule 4's no-`Document` branch has no unit test.** Files: `src/analyst/adapters/telegram/conversion.py` and `tests/test_telegram_conversion.py`.
   - The plan maps "a `MessageMediaDocument` without a `types.Document`" to `AbsentMedia("file")`. That covers `document=None` and `DocumentEmpty`.
   - If that branch fell through to `None`, nothing would fail. Both test modules would still pass, because no test builds such a document.
   - Fix: add one case, `MessageMediaDocument(document=None)` gives `file`, next to the geo case. Then every first-match branch the plan names is pinned by a test.

### Positive Notes
- The voice check runs before the video check, and the plan says why. The plan also tests the audio-plus-video document, which a live voice note can actually be.
- The round-trip test asserts that every media kind appears at least once, so the check cannot pass on an empty sample.
- The verification step checks the import rule directly (`'telethon' not in sys.modules` after `import analyst.app`). It also confirms the directive is needed, so the directive keeps its job of marking the import rule.
- Keeping a private `_content` helper lets 7.5's edit conversion reuse it without changing this module's public surface.

## Deferred observations
- Affects: `docs/workloads/telegram-signals.md#observations` (Media) and task 7.7 (`.ai-factory/specs/trickster77777/0063-state-whether-live-receipt-matches-the-export.md`). The plan follows its spec: any media object other than photo, poll or document reads as `AbsentMedia("file")`. Telegram attaches a `MessageMediaWebPage` link preview to text that contains a URL. Sample message 9300 ends with `https://youtu.be/Gk0Og7R3-Bg`, and the saved export shows it with no media. So for 9300, the live conversion will likely give a `file` while the export gives `None`, and the owner's comparison will report a difference that is not a real difference in meaning. The doc's rule "a live media kind outside photo, voice message, video and poll reads as a file" does not say whether a link preview counts as a media kind. That is a decision for the governing spec, not for this task. The built-object round trip cannot catch it, because `native_from` never builds a web page.