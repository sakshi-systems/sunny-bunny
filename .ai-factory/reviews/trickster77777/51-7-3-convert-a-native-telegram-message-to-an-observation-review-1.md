## Code Review Summary

**Files Reviewed:** 6 (`pyproject.toml`, `uv.lock`, `src/analyst/adapters/telegram/conversion.py`, `tests/native_messages.py`, `tests/test_telegram_conversion.py`, `tests/test_conversion_check.py`), plus the run's own plan, plan-review and sidecar files.
**Risk Level:** 🟢 Low

I checked out the iteration commit in a separate temporary worktree, then removed it; the run's HEAD was not moved. All gates passed there:
- `uv run pyright` reported 0 errors.
- `uv run ruff check .` passed.
- The two new test modules passed: 18 tests.
- Importing `analyst.app` and `analyst.adapters.telegram` leaves `telethon` out of `sys.modules`.

### Context Gates
- **Architecture: OK.** ARCHITECTURE "Dependency Rules" says only the live adapter's modules import the relay SDK, and the telegram package exports only the saved-export reader. `conversion.py` sits under `adapters/telegram/` and is reached only by its module path. `__init__.py` is unchanged, so a saved-export run never loads Telethon, which I confirmed at runtime.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The change matches task 7.3 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag points to `0059-convert-a-native-telegram-message-to-an-observation.md`, and the change follows that spec's After section:
  - the dependency, in the capped style of the existing entries;
  - the line-1 pyright directive on every module that imports Telethon, with `[tool.pyright]` unchanged;
  - the conversion's field and media rules;
  - the test helper and both test modules.
- **Governing spec: OK.** The change meets `docs/workloads/telegram-signals.md` § Observations:
  - **Media:** a live kind outside photo, voice message, video and poll reads as a file.
  - **Text:** a message without text has `None`, not empty text.
  - **Time:** time is compared as an instant.
  - **Checking live receipt:** the check uses built native objects, not recorded ones.

### Critical Issues
None.

### Positive Notes
- **Media order:** the first-match order is clear and strict-typed with `isinstance` alone, with no `cast`. The voice check comes before the video check, so a voice note that also carries a video attribute still reads as a voice message. A test pins that case.
- **Fallback to file:** `MessageMediaDocument` with no document or with `DocumentEmpty`, and any other media object, all read as a file. This keeps the live stream from stopping on a kind it does not know, as the governing spec requires.
- **Time:** `message.date` is kept as the aware datetime it is, with no conversion. The test compares a UTC date with an export-style `UTC+06:00` time using dataclass `==`, which checks the instant the spec means.
- **Round-trip guard:** the round trip runs over every message in the sample export. `test_sample_holds_every_media_kind` makes sure the round trip cannot pass on a sample that lacks a media kind.
- **Error messages:** `ValueError` messages are specific. A missing photo path raises; it is never silently turned into `Photo(None)`.
- **`native_from`:** its `match` is exhaustive and raises on any shape it does not know, so a new domain media type cannot pass the round trip unnoticed.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0060-relay-new-messages-from-a-live-channel.md` — Every `MessageMediaPhoto` reads as `Photo(photo_path)` and raises `ValueError` when `photo_path` is `None`. This includes a `MessageMediaPhoto` whose `photo` is `None` or `PhotoEmpty`, which Telegram sends for an expired or self-destructing photo. The conversion follows its spec. But when the relay in 0060 cannot download such a photo, it must still supply a path or handle the error. Otherwise one message like this would raise inside the live stream, which the governing spec's Media rule says must never stop on what it does not know.

REVIEW_PASS