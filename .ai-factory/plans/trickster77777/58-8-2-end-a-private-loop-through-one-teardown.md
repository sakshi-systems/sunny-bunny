# Plan: 8.2 — End a private loop through one teardown

## Context
`TelegramRelay.observations` and `fetch_history` each end their private event loop with their own copies of `_cancel_pending` and `_disconnect`, and they run them in different orders. This task adds one teardown, `close_private_loop`, to `adapters/telegram/client.py` with the order the team chose: disconnect, then cancel, then close. Both modules will call it, and tests will pin that order. The authorities are spec `.ai-factory/specs/trickster77777/0066-end-a-private-loop-through-one-teardown.md` and Phase 8's note `08-steady-the-live-relay.md` (§ "Contracts the phase rests on", the teardown-order decision).

## Settings
- Testing: yes (the task spec names the tests)
- Logging: minimal
- Docs: no

## Tasks

### Shared teardown

- [ ] **Add `close_private_loop` to the client facade**
  Files: `src/analyst/adapters/telegram/client.py`
  Add a module-level `close_private_loop(loop: asyncio.AbstractEventLoop, client: ClientProtocol | None) -> None` after `new_client`. `asyncio` is already imported. It runs these steps in order:
  1. If `client is not None`, call `loop.run_until_complete(...)` on a local `async def` that does `await client.disconnect()`. Wrapping the call in a coroutine is required because `ClientProtocol.disconnect()` returns an awaitable only while the loop runs. Wrap the step in `try: ... except Exception: pass`.
  2. Call `loop.run_until_complete(...)` on a local coroutine that takes `asyncio.current_task()`, cancels every task in `asyncio.all_tasks()` except that one, and awaits them with `asyncio.gather(*tasks, return_exceptions=True)`. Wrap this step in its own `try/except Exception: pass`.
  3. Call `loop.close()`.
  
  The docstring says what the function is for (it is the single end of a private loop) and why the order is this one: the library's own disconnect stops its receive and send tasks and saves the session, so cancelling those tasks first would cut that work short. It also says that a failure in step 1 or 2 never skips the next step and never masks the error the caller is raising. Do not export the function from `adapters/telegram/__init__.py`.

### Callers

- [ ] **Relay ends through the shared teardown** (depends on Add `close_private_loop`)
  Files: `src/analyst/adapters/telegram/relay.py`
  In `TelegramRelay.observations`, replace the whole body of the outer `finally:` (the local `_cancel_pending` and `_disconnect`, the two try/except blocks and `loop.close()`) with `close_private_loop(loop, client)`. Add it to the existing `from analyst.adapters.telegram.client import (...)` block. Keep the `_client.new_client` module-attribute call unchanged, because tests monkeypatch `client_module.new_client`. As a result, the relay's order changes from cancel-then-disconnect to disconnect-then-cancel.

- [ ] **History fetch ends through the shared teardown** (depends on Add `close_private_loop`)
  Files: `src/analyst/adapters/telegram/history.py`
  Delete the local `_disconnect` and `_cancel_pending` coroutines. Replace the `finally:` body after `return loop.run_until_complete(_fetch())` with `close_private_loop(loop, client)`, imported next to `ClientProtocol`. The order stays disconnect, cancel, close. Update the docstring only if it contradicts the new code; its existing statement that the client is disconnected before return or raise still holds.

### Tests

- [ ] **Unit tests of the teardown order** (depends on Add `close_private_loop`)
  Files: `tests/test_telegram_client.py` (new)
  Start the file with `# pyright: reportMissingTypeStubs=false`, as the sibling Telegram tests do. Build the fakes:
  - A fake client whose `async def disconnect` appends `"disconnect"` to a shared `record: list[str]`. Pass it to the function as `cast(ClientProtocol, fake)`.
  - A failing variant whose `disconnect` raises `RuntimeError`.
  - On a fresh `asyncio.new_event_loop()`, a task created via `loop.create_task` whose coroutine awaits a never-completing future (for example `loop.create_future()`). In its `except asyncio.CancelledError:` handler it appends `"cancelled"` and re-raises. Before teardown, run the loop once (for example `loop.run_until_complete(asyncio.sleep(0))`) so the task is started and waiting.
  
  Write three tests:
  - With a working client, `record == ["disconnect", "cancelled"]` and `loop.is_closed()`.
  - With a client whose `disconnect` raises, the call raises nothing, `record == ["cancelled"]` (the task is cancelled) and the loop is closed.
  - With `client=None`, `record == ["cancelled"]` and the loop is closed.

- [ ] **Relay test of the real end order** (depends on Relay ends through the shared teardown)
  Files: `tests/test_telegram_relay.py`
  Add `self.record: list[str] = []` and `self._lingering: asyncio.Task[None] | None = None` to `FakeClient`. In `connect`, after the `_disconnected` future is created, start a task on `self.loop` that awaits a never-done future and appends `"cancelled"` to `record` on `CancelledError`, then re-raises. Keep the task on `self._lingering` so it is not garbage-collected. In `disconnect`, append `"disconnect"` next to the existing counters. Add a test, modelled on `test_close_at_a_yield_disconnects_and_closes_the_loop`: install with one text message, `next` the stream, call `iterator.close()`, then assert `installed.fake.record == ["disconnect", "cancelled"]` and `installed.assert_disconnected_and_closed()`. Existing tests and the `assert_disconnected_and_closed` helper must keep passing.

- [ ] **History test of the real end order** (depends on History fetch ends through the shared teardown)
  Files: `tests/test_telegram_history.py`
  Add `self.record: list[str] = []` and a task slot to `FakeClient`. In `start`, after its existing `calls` append, create the lingering task with `asyncio.get_running_loop().create_task(...)`. The task appends `"cancelled"` to `record` on `CancelledError`. Import `asyncio`. In `disconnect`, append `"disconnect"` to `record` as well as to `calls`, so `calls` keeps its current contents and `test_start_runs_before_dialogs_before_iteration` still holds. Add a test: a successful `fetch()` with one text message leaves `fake.record == ["disconnect", "cancelled"]`.

### Gates

- [ ] **Run the development gates** (depends on all above)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root, and fix any finding in the touched files. Confirm with a search that neither `relay.py` nor `history.py` still defines `_cancel_pending` or `_disconnect`.