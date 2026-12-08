`close_private_loop` is now the single end of a private loop. The relay and the history fetch both call it. Pyright and ruff are clean, and the full pytest run passed (877 passed, 11 skipped, 66 deselected). It takes about 144 s, so my first run hit the 2-minute tool timeout. A search finds no `_cancel_pending` or `_disconnect` left in `relay.py` or `history.py`.

- **Teardown:** the function is in `adapters/telegram/client.py`, after `new_client`. It disconnects the client, then cancels the remaining tasks, then closes the loop. A failure in the first two steps skips neither the next step nor the caller's own error. I did not export it from the package `__init__`.
- **Relay:** the outer `finally` in `TelegramRelay.observations` is now `close_private_loop(loop, client)`. The relay's order changes from cancel-then-disconnect to disconnect-then-cancel.
- **History fetch:** the local `_disconnect` and `_cancel_pending` are deleted, and the `finally` now calls the shared function. The docstring still holds, so I left it.
- **Tests:**
  - `tests/test_telegram_client.py` is new and has the three teardown-order tests.
  - `tests/test_telegram_relay.py` gets a lingering task and a record on `FakeClient`, plus one test asserting `["disconnect", "cancelled"]`.
  - `tests/test_telegram_history.py` gets the same record and lingering task, plus one test asserting `["disconnect", "cancelled"]`. `calls` is unchanged, so the existing call-order test still passes.

In the relay `FakeClient`, the lingering task is started in `connect` right after the `_disconnected` future is created, which is before the `connect_error` check. That means the connect-error tests also have a task to cancel; they still pass.

No `DEVIATION` lines: the files matched the plan.