# End a private loop through one teardown

## Now

`TelegramRelay.observations` in `src/analyst/adapters/telegram/relay.py` ends in a `finally` that defines `_cancel_pending` and `_disconnect`, runs `loop.run_until_complete(_cancel_pending())` inside `try/except Exception: pass`, then, when `client is not None`, runs `_disconnect(client)` the same way, then `loop.close()`. `fetch_history` in `adapters/telegram/history.py` carries copies of both coroutines and runs them in its own `finally` in the other order: the disconnect when `client is not None`, then the cancel, then `loop.close()`. `_cancel_pending` cancels every task of the loop but the current one and awaits them with `gather(..., return_exceptions=True)`; `_disconnect` awaits `client.disconnect()` inside a coroutine, as the library's `disconnect()` returns an awaitable only while its client's loop runs. `adapters/telegram/client.py` holds `ClientProtocol` and `new_client` and no teardown.

## After

`adapters/telegram/client.py` gains `close_private_loop(loop: asyncio.AbstractEventLoop, client: ClientProtocol | None) -> None`, the single end of a private loop, in this order:

1. when `client` is not `None`, `loop.run_until_complete` of a coroutine that awaits `client.disconnect()`;
2. `loop.run_until_complete` of a coroutine that cancels every task of the loop but its own and awaits them with `return_exceptions=True`;
3. `loop.close()`.

Steps 1 and 2 each sit in `try/except Exception: pass`, so a failure in one never skips the next step or masks the error the caller is raising. The docstring says why the order is this one: the library's own disconnect stops its tasks and saves the session, so cancelling them first would cut that work short.

`relay.py` and `history.py` each call it from their `finally` with their `loop` and their `client`, and no longer define `_cancel_pending` or `_disconnect`. `close_private_loop` is private to the package like the facade: `adapters/telegram/__init__` does not export it, and nothing outside the package calls it.

**Tests.**

- `tests/test_telegram_client.py`, a fake client cast to `ClientProtocol` whose `disconnect` records `"disconnect"`, and a task on the loop that records `"cancelled"` in its `CancelledError` handler: the record is `["disconnect", "cancelled"]` and the loop is closed; a fake whose `disconnect` raises leaves the task cancelled and the loop closed with nothing raised; with `client` `None` the task is cancelled and the loop closed.
- `tests/test_telegram_relay.py`: the fake client starts such a task in `connect` and records `"disconnect"` in `disconnect`; closing the generator at a yield leaves the fake's record `["disconnect", "cancelled"]`.
- `tests/test_telegram_history.py`: the fake client starts such a task in `start`, with its own record beside `calls`; a successful fetch leaves `["disconnect", "cancelled"]`.

## Contact

- The relay's order changes from cancel, disconnect to disconnect, cancel; the history fetch's order stays.
- A pending task of the relay's loop at its end is the library's own, or the fake's delivery task in tests.
- Whether the real library saves the session on that disconnect and leaves nothing to cancel is shown only by a live run of the relay, not by the owner's check, which reads history ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
