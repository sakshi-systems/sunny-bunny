I found no problems in the plan, so the review below ends with PLAN_REVIEW_PASS. I tested it directly: a scratch build of the conversion and test helper, written as the plan describes against cached Telethon 1.46.0, passed strict Pyright and converted all 576 sample-export messages back to exactly what `SavedExportReader` gives.

## Plan Review Summary

**Plan:** 7.3 — Convert a native Telegram message to an observation
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** The plan matches the contract line for 7.3 in the named roadmap `trickster77777.md` and its task spec 0059. Every item in the spec's "After" section has a plan task: the dependency, the typing directive, the conversion's field and media rules, the test helper, and both test modules. The governing spec is `docs/workloads/telegram-signals.md#observations`. Its Media section says a live media kind outside photo, voice message, video and poll reads as a file, and the plan's rule 4 follows that.
- **Architecture:** The plan follows the "Dependency Rules" section. The package `__init__` is left alone, `conversion.py` is reached only by its module path, and the verification step checks that importing `analyst.app` or `analyst.adapters.telegram` does not load `telethon`. The test helper also imports Telethon, which the spec allows in its Typing paragraph. OK.
- **Rules:** `RULES.md` sets no project-specific rules. OK.

### Checked against the code
- **Domain types:** `MessageObservation`, `Content`, `Photo`, `AbsentMedia` and `Poll` are exported from `analyst.domain.channel` as the plan says. `reply_to: int | None` matches `MessageReplyHeader.reply_to_msg_id`, which Telethon types as `Optional[int]`.
- **Reader:** `SavedExportReader.observations()` returns `tuple[MessageObservation, ...]`, so the round-trip test needs no narrowing. With a `channel_id` set, it stamps `str(channel_id)` as the source of every observation.
- **Sample export:** it holds 576 messages: 470 `Photo`, 101 with no media, 2 voice messages, 1 video, 1 file and 1 poll. All times are at offset +06:00. The plan's assertion that every media kind appears at least once will hold.
- **Telethon 1.46.0 source (from the uv cache):**
  - Every constructor the builders use has the arguments the plan assumes: `Message`, `Photo`, `PhotoSize`, `Document`, `DocumentAttributeAudio(duration, voice=)`, `DocumentAttributeVideo(duration, w, h)`, `Poll`, `PollAnswer(text, option)`, `PollResults()`, `TextWithEntities`, `MessageMediaGeo` and `GeoPoint`.
  - `TypeMessageMedia` and `TypeDocumentAttribute` exist as module-level aliases.
  - `TypePoll` is `Poll`. `TypePollAnswer` also includes `InputPollAnswer`, but that type has `.text` too, so `a.text.text` type-checks.
- **Scratch build under strict Pyright (repo's pyright, same settings):**
  - `conversion.py` gave 0 errors with only the line-1 directive. It needed no `cast`.
  - The helper's `match` needs the plan's `case _: raise`, because Pyright cannot narrow the `AbsentMedia` kind through class patterns. The plan already includes that case.
- **Runtime checks on the scratch build:**
  - The round trip over all 576 sample messages gave 0 mismatches.
  - Geo media, `MessageMediaDocument(document=None)`, and an audio attribute with `voice=False` each gave `file`. A document with both a voice audio attribute and a video attribute gave `voice message`. No media gave `None`.
  - A missing date and a photo without a path each raised `ValueError`.
  - `types.Message` is the patched Telethon class at runtime. It builds with `date=None`.
- **Test imports:** tests import helpers as top-level modules (`printed_oracle`, `profile_oracle`), so `from native_messages import …` resolves under both pytest and Pyright.
- **Earlier review:** both issues from plan review 1 are fixed. `audio_media(voice)` and `document_media(attributes)` are now named, and the `documentless_media()` case is now in the test list.

### Critical Issues
None.

### Positive Notes
- The order of the media rules is stated plainly, including voice before video. Every branch, including the no-`Document` branch and the "any other media" branch, has its own unit test.
- The round-trip test also asserts that each media kind is present. This stops the check from passing on a sample that lacks a kind.
- The verification step removes the directive to confirm it is needed. This keeps the directive's second job of marking the import rule.
- The private `_content` helper is set up for 7.5's edit conversion to reuse, and it adds nothing to this module's public surface.

## Deferred observations
- Affects: `docs/workloads/telegram-signals.md#observations` (Media) and task 7.7 (`.ai-factory/specs/trickster77777/0063-state-whether-live-receipt-matches-the-export.md`) — The plan's Context notes that a `MessageMediaWebPage` link preview reads as `AbsentMedia("file")` under the current rule "a live media kind outside photo, voice message, video and poll reads as a file". In the saved export, a text message with a URL (for example sample message 9300) has no media. So on live receipt that message would likely convert to `file` while the export gives `None`, and 7.7's comparison would report a difference that does not change the meaning. The governing spec does not say whether a link preview counts as a media kind. The round trip cannot catch this, because `native_from` never builds a web page. The decision belongs in the governing spec before 7.7 lands.

PLAN_REVIEW_PASS