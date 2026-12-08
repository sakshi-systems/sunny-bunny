## Code Review Summary

**Files Reviewed:** 5. Between the previous iteration commit (`995c3a1`) and this one, only `src/analyst/adapters/telegram/saved_export.py` changed. `src/analyst/app/composition.py`, `src/analyst/app/__init__.py`, `tests/test_composition.py` and `tests/test_saved_export_reader.py` are byte-identical to what I reviewed last time.
**Risk Level:** 🟢 Low

The implementer re-ran only two test files, so I ran the full gates on a separate worktree of `6933a8e`, which I have since removed:
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: clean.
- `uv run pytest`: 689 passed, including the `slow` test.

### Previous findings

1. **The "no channel title" error is still built in two places: Fixed.**
   - The f-string now appears only in `_source`:
     ```python
     title = _channel_title(document)
     if title is None:
         raise UnrecognizedExportInputError(
             f"{first.name}: the page has no channel title"
         )
     return title
     ```
   - The loop in `observations()` now calls the helper instead of building its own message:
     ```python
     source = self._source(documents[0][0], documents[0][1])
     if self._channel_id is None:
         for path, document in documents[1:]:
             self._source(path, document)
     ```
   - Behavior is unchanged. With no `channel_id`, page 1 fails inside the first `_source` call, and any later untitled page fails in the loop with an error naming that page. With a `channel_id`, the loop is skipped as before. `test_missing_title_names_the_page` and the identity tests pass.

### Context Gates

- **Architecture: OK.** No change since the previous pass. `composition.py` is still the only `app` module that imports adapters, profiles and `config`, and `app/flow.py` is untouched.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** Task 6.9 in `.ai-factory/roadmaps/trickster77777.md` is still met as its spec `0052-…` describes. The fix keeps the spec's requirement that `identity` and the stamped source come from the same helper.
- **Governing spec: OK.** The behavior still matches "Source identity" in `telegram-signals.md`.

### Critical Issues

None.

### Minor Issues

1. **`_source`'s parameter name `first` is now wrong for most of its callers** (`src/analyst/adapters/telegram/saved_export.py`, `SavedExportReader._source`).
   - The fix calls the helper on every later page (`for path, document in documents[1:]: self._source(path, document)`), but the signature is still `def _source(self, first: Path, document: _Node | None = None) -> str`.
   - A reader of `_source` sees `first.name` in the error and assumes it always names page 1. In fact it names whichever page has no title. The error message is correct; the name is what misleads.
   - Fix: rename the parameter to describe any page, for example `page`:
     ```python
     def _source(self, page: Path, document: _Node | None = None) -> str:
         if self._channel_id is not None:
             return str(self._channel_id)
         if document is None:
             document = _parse(page.read_text(encoding="utf-8"))
         title = _channel_title(document)
         if title is None:
             raise UnrecognizedExportInputError(
                 f"{page.name}: the page has no channel title"
             )
         return title
     ```

### Positive Notes

- The fix removed the duplicate error message rather than adding a test to keep two copies in sync, so the title check now lives only in `_source`.
- Slicing with `documents[1:]` means page 1's title is now looked up only once.
- The fix kept the previous behavior exactly; nothing outside the per-page title check changed.