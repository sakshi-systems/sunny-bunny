## Code Review Summary

**Files Reviewed:** 9 (4 source, 5 test), plus the `.ai-factory` run artifacts in the diff
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. All the changes stay inside `adapters/telegram/`. The predicate sits in `conversion.py` with the other native-to-observation helpers, and no new module edges appear (`history.py` and `relay.py` already imported from `conversion`).
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The work matches contract line 8.3 in `.ai-factory/roadmaps/trickster77777.md`, whose task spec is `0067-tell-a-revision-by-telegrams-hidden-edit-mark.md`.
- **Governing spec:** OK.
  - [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes) defines a revision as an edit date that Telegram has not hidden. The relay now yields nothing for a non-revision, as that section requires.
  - The owner's-step bullet under Observations ("how many messages of the range are revisions … a message with an edit date that Telegram hides … is not counted") is now what `fetch_history` and `statement` do.

### Critical Issues
None.

I checked these points:
- **`is_revision`:** it returns `message.edit_date is not None and not message.edit_hide`. Telethon's `edit_hide: Optional[bool]` is handled correctly: a `None` or `False` value counts as not hidden, as the task spec says. `edit_observation` is unchanged, and so is its `ValueError`.
- **Relay:** the guard in `on_edit` runs before `queue.put_nowait`. A hidden edit therefore never reaches the consumer, so its photo is never downloaded. `relay.py` has no other edit-date check that could bypass the predicate.
- **History:** `Seen(observation, size, is_revision(item))` replaces the last inline edit-date check in `src/`. Nothing else in `src/` now applies the revision rule on its own.
- **Statement:** the line keeps its place in the output, and the field names `Comparison.edited` and `Seen.edited` are unchanged. A repo-wide search finds no other reader of the old wording.
- **Tests:**
  - The relay test is a real check. If the hidden edit were queued, the second `next` would produce an `EditObservation`, `message_of` would fail, and the photo media makes `download_calls == 0` meaningful.
  - The history test pins the order `[False, True, False]`.
  - The three conversion cases cover the whole truth table that matters.
- **Gates:** I ran them on the iteration commit in a separate worktree. `pyright` reported 0 errors and `ruff check` passed. The four affected test modules gave 83 passed.

### Positive Notes
- The revision rule now has one home. Both callers and the printed count go through `is_revision`, which removes the risk of the relay and the history fetch disagreeing.
- The test fixture change is the smallest that works: `edit_hide` defaults to `False`, so no existing caller of `native_message` changed.
- The existing tests `test_edit_without_an_edit_date_yields_nothing` and the photo-edit download test were left as they were, so the earlier behaviour is still pinned.

REVIEW_PASS