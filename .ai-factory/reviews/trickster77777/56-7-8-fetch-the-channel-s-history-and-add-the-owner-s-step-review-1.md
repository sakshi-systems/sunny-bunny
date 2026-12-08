## Code Review Summary

**Files Reviewed:** 10 (`README.md`, `pyproject.toml`, `adapters/cli/live_check.py`, `adapters/telegram/client.py`, `adapters/telegram/history.py`, `app/__init__.py`, `app/composition.py`, `tests/native_messages.py`, `tests/test_telegram_history.py`, `tests/test_live_check.py`)
**Risk Level:** 🟢 Low

I ran the gates in a separate detached worktree at `bb716b0`. `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` gives 873 passed, 11 skipped and 66 deselected. These match the implementer's report.

### Context Gates

- **Architecture: OK.**
  - `check_live` imports `analyst.adapters.telegram.history` only inside its body.
  - `adapters/telegram/__init__.py` is unchanged and still exports only the saved-export reader.
  - At module level, composition adds only `analyst.adapters.telegram.comparison` and `PIL`. `comparison` uses only the standard library and the domain, so importing `analyst.app` still loads no Telethon, and `test_import_boundary` passes.
  - `adapters/cli/live_check.py` imports only `analyst.app` and the standard library. The existing `ast` scan in `tests/test_cli.py` covers it.
  - The relay settings are built only in the owner's check, which matches "Composition root".
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work matches the contract line `7.8` in `.ai-factory/roadmaps/trickster77777.md` and its spec `0064`.
  - The spec's "After" section is met: the signatures, the exclusive `first_id - 1` / `last_id + 1` bounds with `reverse=True`, skipping non-`Message` items, the largest-area photo size, the `edited` flag, the exit codes 0, 1 and 2, the script entry point, and the README content.
  - Spec item 5 always passes `"photo"` as the reference. The code passes it only for `MessageMediaPhoto` and `None` otherwise. Since `_content` reads the path only for a photo, the result is the same.
  - The export side and the live side both use `str(channel_id)` as the source, so the `source` comparison in `compare` does not flag every message.

### Critical Issues

None.

### Findings

1. **The largest-area test does not rule out "tallest wins"** (`tests/test_telegram_history.py`, `test_a_photo_takes_the_largest_area_and_downloads_nothing`).
   - The plan asks for sizes chosen "so neither the largest width nor the largest height wins on its own".
   - The fixture's widest entry is `PhotoCachedSize` 1200×100, which does lose. But its tallest entry is `PhotoSizeProgressive` 700×900, which is also the largest by area (630000). A selection by height alone gives the same answer.
   - I checked this by changing `_photo_size` in the worktree to keep the entry with the largest `size.h` (`if best is None or size.h > best[1]`). All 13 tests in `tests/test_telegram_history.py` still passed.
   - This is a silent failure: a wrong pick only makes the owner's statement report a wrong `photo size`, with no error. Under the test philosophy, this surface needs a test that can tell the two apart.
   - **Fix:** add a tall but small-area entry, so that the tallest, the widest and the largest-area entries are three different sizes. For example:
     ```python
     types.PhotoSize(type="s", w=100, h=1000, size=1),  # tallest, area 100000
     ```
     With this entry, the expected `(700, 900)` holds only for selection by area.

### Positive Notes

- `fetch_history` assigns `client` before the first `await`, so the `finally` block disconnects any client that was built, whether the failure comes in `start`, `get_dialogs` or the iteration. The tests check all three, each with `__cause__`.
- The teardown disconnects first and then cancels pending tasks, in the order the plan's `finally` lists. This lets Telethon close its own connection before its tasks are cancelled, and the answer explains the choice.
- `check_live` raises `MissingRelaySettingsError` for the channel id and for the relay variables before it reads the export or touches the network. The CLI tests check that the stub is never called in those cases.
- `test_live_check.py` checks the exact credentials, channel id and id bounds that reach `fetch_history`, and the order of the statement lines on stdout.
- The Pillow images are opened in a `with` block, so no file handles leak over a large export.

## Deferred observations

- Affects: `.ai-factory/specs/trickster77777/0064-fetch-the-channels-history-and-add-the-owners-step.md` — If an export directory has pages but no messages, `check_live` calls `min(ids)` on an empty list. The resulting `ValueError` escapes `analyst-live-check` as a traceback with exit code 1, where the command would normally print a statement. A missing photo file or an unreadable export also escapes as a traceback. `analyst-signals` handles a bad export the same way. The spec defines no exit code or message for any of these inputs, so choosing one is the spec's decision, not this review's.
- Affects: `src/analyst/adapters/telegram/relay.py` / unknown future task — `history.py` copies the relay's private-loop teardown (`_cancel_pending`, `_disconnect` with swallowed errors, `loop.close()`), as the plan directed. The two copies already order the steps differently. If a third live adapter appears, this teardown should become one shared helper next to `new_client` in `client.py`. That change edits `relay.py`, which is outside this task's files.