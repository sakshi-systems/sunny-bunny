## Plan Review Summary

**Files reviewed:** `conversion.py`, `relay.py`, `history.py`, `comparison.py`, `adapters/telegram/__init__.py`, `tests/native_messages.py`, `tests/test_telegram_conversion.py`, `tests/test_telegram_relay.py`, `tests/test_telegram_history.py`, `tests/test_telegram_comparison.py`, task spec 0067, roadmap line 8.3, `docs/workloads/telegram-signals.md` (Edits and deletes; Observations)
**Risk level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The predicate lives in `adapters/telegram/conversion.py`, which is part of the live adapter and already imports Telethon. Not exporting it from `adapters/telegram/__init__.py` follows the rule that the package's exports name only the saved-export reader, so the export path never loads the relay SDK.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches roadmap line 8.3 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag resolves to `0067-tell-a-revision-by-telegrams-hidden-edit-mark.md`. The plan follows the task spec's **After** section point by point.
- **Governing spec:** OK. [Edits and deletes](docs/workloads/telegram-signals.md#edits-and-deletes) defines a revision as a message with an edit date that Telegram has not hidden, and says the relay yields nothing for an edit update that is not a revision. The Observations bullet says the owner's step prints how many messages of the range are revisions. The new statement line puts that bullet into words.

### Checks against the code
- **Telethon types:** `types.Message.__init__` takes `edit_hide: Optional[bool] = None` and `edit_date: Optional[datetime] = None`. Since `not message.edit_hide` treats `None` and `False` the same, the predicate's expression is right and returns a plain `bool`, which strict Pyright accepts.
- **Relay:** `on_edit` currently returns early on `event.message.edit_date is None`. Putting the predicate in its place filters the update before it is queued, so `_next` never sees it and never downloads its photo. The class docstring sentence the plan quotes is word-for-word what is in the file.
- **History:** `_fetch` builds `Seen(observation, size, item.edit_date is not None)`, and the plan replaces exactly that third argument.
- **Comparison:** the line in `statement` is `f"Telegram reports {comparison.edited} messages of the range as edited."`. A grep of `src`, `tests` and `docs` finds that text pinned in one place only, the first entry of `TAIL` in `tests/test_telegram_comparison.py`, so "no other test pins this line" is correct.
- **Test helpers:**
  - `native_message` takes `edit_date` as its sixth positional parameter, so adding `edit_hide` after it fits the calls the plan writes.
  - `EDIT_DATE` and `UTC_DATE` exist in the conversion test module.
  - The history test's `text_message(message_id, edit_date=None)` can take an extra keyword.
  - The history fake already counts `download_calls`, which gives the relay fake a pattern to copy.
- **Relay test fake:** the plan leaves this open ("either `install` already returns it…"). In the code, `install` returns `Installed`, and `installed.fake` returns the single `FakeClient`. Existing tests reach it the same way (`installed = install(...)`), so the new test reads `installed.fake.download_calls`.
- **Existing tests:** `test_edit_without_an_edit_date_yields_nothing`, `test_photo_edit_downloads_before_its_yield`, `test_mixed_run_yields_in_delivery_order` and `test_an_edit_date_sets_edited` all build messages with `edit_hide` left at its default (`False`), so they still pass with the predicate.

### Critical Issues
None.

### Positive Notes
- The revision rule has one home in the code, and the relay, the history fetch and the statement all call it. This matches the spec's "one home of the rule" requirement.
- The relay test uses a photo edit with the hidden mark set, so `download_calls == 0` actually proves the filter runs before the queue.
- Leaving `edit_observation` and its `ValueError` unchanged keeps the conversion contract stable. The relay's filter guarantees an edit date is present on every path that reaches it.

PLAN_REVIEW_PASS