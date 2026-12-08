## Code Review Summary

**Files Reviewed:** 2 code files: `src/analyst/adapters/telegram/comparison.py` and `tests/test_telegram_comparison.py`, both new and read in full. The committed `.ai-factory/` plan, plan-review, sidecar and implementer artifacts are orchestrator bookkeeping and were not reviewed as code.
**Risk Level:** 🟢 Low

I ran the gates in a separate worktree at `6900b752`, without moving the run's HEAD:
- `uv run pyright` on both files: 0 errors.
- `uv run ruff check .`: clean.
- `uv run pytest` on `tests/test_telegram_comparison.py` and `tests/test_import_boundary.py`: 25 passed.

### Context Gates
- **Architecture:** OK. `adapters/telegram/` is the place for live Telegram input and saved-export input. The new module imports only the standard library and `analyst.domain.channel`. It is not re-exported from `adapters/telegram/__init__.py`, so the import-boundary test still passes and no Telethon is loaded.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The work matches open line 7.7 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0063-state-whether-live-receipt-matches-the-export.md`. Task 7.8 (spec 0064) uses only `Seen`, `compare`, `statement` and `Comparison.same`, so the extra `Comparison` field does not change what 7.8 builds against.

### Critical Issues
None.

I checked the code against the spec's "After" section:
- **Pairing:** messages are paired by id through one mapping per side and walked in sorted id order. A message on one side only gets `missing live` or `missing in export`, and `messages` counts the union of ids.
- **Field order:** fields come in the spec's closed order. `time` uses aware-datetime inequality, so the same instant at another offset counts as equal. `MessageObservation.__post_init__` makes sure both sides are aware, so naive/aware mixing cannot happen.
- **Media:** two photos never produce `media` and their paths are never read. Every other pair relies on dataclass equality: `AbsentMedia` of the same kind, `Poll` with the same question and answers, both `None`, and mismatched classes.
- **Photo size:** `photo size` appears only when both sides are `Photo` and the sizes differ or either size is `None`.
- **Collapse rule:** it matches the spec's wording that every paired photo message differs in `photo size` alone:
  - `photo_messages` counts paired messages that hold a photo on either side.
  - A paired Photo-vs-non-Photo message carries `media`, so it correctly blocks the collapse.
  - The cause line takes the lowest id, because `photo_differences` keeps id order, and it is placed before the remaining lines.
- **Counts:** `edited` counts the live side only.
- **Statement text:** all five statement strings match the spec's "Statement" list byte for byte. The first line's `d` counts every difference, including the collapsed ones, as the spec defines `d`.
- **The `assert` in `statement`:** it is only there to narrow types. `_photo_difference` has already guaranteed both sides are set, so stripping asserts with `-O` does not change behaviour.

The `DEVIATION` adds the `photo_messages` field. It is justified: a photo message that agrees never appears in `differences`, so the spec's three fields cannot tell "every photo message" from "some photo messages". The test "one agreeing photo message gives per-message lines" needs exactly that count. The field is public, required, set only by `compare`, and has a one-line comment, as the plan pinned.

### Positive Notes
- The tests follow the spec's case list and add useful ones: closed field order, `AbsentMedia` of another kind, media against `None`, an equal poll, and `unknown` on both sides. No test builds a `Comparison` by hand.
- Field names and the one-side markers are module constants, so `compare` and the collapse check (`(PHOTO_SIZE,)`) cannot drift apart.
- The `_fields` / `_photo_difference` / `_size` helpers keep `compare` and `statement` flat and easy to read.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0063-state-whether-live-receipt-matches-the-export.md` — The spec's "After → Types" section still pins `Comparison(messages: int, differences: tuple[Difference, ...], edited: int)`. The code now also carries the required public field `photo_messages: int`, defined as the number of paired messages (ids on both sides) where either side's `content.media` is a `Photo`, set only by `compare`. The Statement collapse rule depends on that count. The spec's Types section should gain this field so the task spec and its code agree again. Spec 0064 (task 7.8) does not need a change, because it never builds a `Comparison`.

REVIEW_PASS