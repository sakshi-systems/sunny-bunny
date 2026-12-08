## Code Review Summary

**Files Reviewed:** 5 source and test files (`ports/source.py`, `ports/__init__.py`, `adapters/telegram/client.py`, `adapters/telegram/relay.py`, `tests/test_telegram_relay.py`). The iteration commit also carries the rescue's docs and spec edits, which I read only to check the code against them: the 0060 step 5 widening, the 0061 link-preview rule, the 0064 wording and the Media paragraph in `telegram-signals.md`.
**Risk Level:** 🟢 Low

I ran every gate on the iteration commit in a separate worktree, which I have removed:
- `uv run pyright` reported 0 errors.
- `uv run ruff check .` passed.
- `uv run pytest` gave 801 passed, 11 skipped and 66 deselected in one full run. The deselected tests are left out by the project's default marker selection.

### Context Gates
- **Architecture:** OK.
  - Telethon is imported only by the new live-adapter modules.
  - `adapters/telegram/__init__.py` is unchanged, so it still exports only the saved-export reader.
  - Nothing in `ports/` imports asyncio or Telethon.
  - The public signature of `observations()` is `Iterator[Observation]`, matching "What varies" and "Dependency Rules".
- **Rules:** OK. `RULES.md` sets no project-specific rules. No module in `src/` uses logging, so leaving the relay without logging is consistent with the codebase.
- **Roadmap:** OK. The work matches the open line **7.4** in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` note is `0060-relay-new-messages-from-a-live-channel.md`, which I read in full.

### Critical Issues
None.

I checked these points against the spec and the installed Telethon 1.46 sources:
- **No history replay.** `TelegramClient` defaults to `catch_up=False`, and both `connect()` and `_update_loop` call `catch_up` only when that flag is set. The relay never calls `catch_up`, `get_messages` or `iter_messages`, so spec step 6 holds.
- **Disconnect on the relay's loop.** `disconnect()` returns `asyncio.shield(loop.create_task(...))` only when `self.loop.is_running()`. `_disconnect` awaits it inside a coroutine on the relay's loop, so the shielded path is the one taken.
- **Cleanup order.** Spec step 7 orders cleanup as cancel-pending, then disconnect. Cancelling Telethon's internal tasks first does no harm: `helpers._cancel` cancels each task and awaits it, catching `CancelledError`, so tasks that were already cancelled and finished are fine.
- **Download paths.** `_get_proper_filename` makes only a `pathlib.Path` absolute, and a `str` keeps its form. The `relative_to(media_root)` call therefore lines up with `str(media_root / str(message.id))`. A mismatch would raise `ValueError`, which the `_next` wrapper turns into `SourceFailedError`.
- **Order rule.** When the queue already holds messages, `_next` takes them with `get_nowait()` before looking at `disconnected`. When `get_task` finishes, its message is returned even if `disconnected` finished in the same wait. `cancelled()` is checked before `exception()`. Nothing awaits between `asyncio.wait` returning and `get_task.cancel()`, so no message can be lost from the queue.
- **Open-step wrapping.** The client is assigned before any later step can raise. Every open-step failure that is not already a `SourceFailedError` is re-raised as one with `from exc`, and cleanup disconnects only when a client exists.
- **Every asyncio call runs on the relay's loop.** That covers the queue, `ensure_future`, `wait`, `all_tasks`, `gather` and `disconnect`. Outside a coroutine the code calls only `new_event_loop`, `run_until_complete` and `close`.

### Positive Notes
- The fake client's `disconnect` calls `asyncio.get_running_loop()` and records which loop it saw. `assert_disconnected_and_closed` then checks that this is the captured loop and that the loop is closed. This catches a disconnect made outside the relay's loop, a mistake that would otherwise do nothing visible.
- The bounded tests run `next()` on a daemon thread with `join(timeout)` and assert `not thread.is_alive()`. A hang therefore fails the test, never stalls the suite, and needs no new dependency.
- The added test `test_messages_taken_before_a_disconnection_are_not_dropped` covers a real case the plan didn't name: messages already queued are yielded before the disconnection is raised.
- Passing the closure-captured client through a separately typed `live_client: ClientProtocol` keeps strict Pyright narrowing clean without a cast.

REVIEW_PASS