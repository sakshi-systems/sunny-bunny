## Plan Review Summary

**Plan:** 7.4 — Relay new messages from a live channel
**Risk Level:** 🟡 Medium. The relay lifecycle against Telethon is delicate, but the plan pins every hazard I could find.

### Context Gates

- **Architecture: OK.** The plan follows `.ai-factory/ARCHITECTURE.md`:
  - "What varies": the relay's event loop stays private, and only `Iterator[Observation]` and `SourceFailedError` cross the port.
  - "Dependency Rules": only `client.py` and `relay.py` import Telethon, and `adapters/telegram/__init__.py` keeps the saved-export reader as its only export.
  - "Composition root": the constructor takes plain values and reads no environment.
- **Rules: OK.** `.ai-factory/RULES.md` sets no rules specific to this project.
- **Roadmap: OK.** The plan matches contract line 7.4 in `.ai-factory/roadmaps/trickster77777.md`, and that line's `Spec:` tag points to `0060-relay-new-messages-from-a-live-channel.md`. The plan covers every step of the spec's "After" section and every case in its Tests list, including the cases the rescue added: open-step failures are wrapped as `SourceFailedError`, and a test covers a `connect` that raises.
- **Governing spec: WARN (non-blocking, already routed).** The Media rule in `docs/workloads/telegram-signals.md` says a link preview is not media. Until 7.5 lands, the relay turns `MessageMediaWebPage` into `AbsentMedia("file")`. Rescue 0008 sent this to spec 0061, which `conversion.py` changes next, and the plan's Assumptions say so. Docs and code will disagree only between 7.4 and 7.5, and that gap is planned.

### Verification against the installed Telethon 1.46.0 sources

- **`disconnect()`:** with the loop running it returns `asyncio.shield(self.loop.create_task(self._disconnect_coro()))`. Otherwise it calls `run_until_complete` on `helpers.get_running_loop()` (which falls back to `get_event_loop`) and swallows `RuntimeError`. The plan's `_disconnect` coroutine on the relay's loop is the right approach.
- **`disconnected`:** this is `asyncio.shield(self._sender._disconnected)`. Before any connection exists it is already complete. `MTProtoSender._connect` replaces it with a fresh future once connected, so reading it inside the loop right after `connect()` is correct.
- **Transient drops do not complete `disconnected`.** `_reconnect` closes the connection without calling `_disconnect(error=…)`. It reaches `_disconnect(error=e)` only after the retries run out, which matches the spec's "lost for good".
- **`catch_up` defaults to `False`.** `connect()` then skips loading the saved update state, and `is_empty()` leads to `get_me` and `_on_login`, which seeds fresh state. Not passing `catch_up` and never calling `catch_up`, `get_messages` or `iter_messages` therefore gives an empty start.
- **`sequential_updates=True`** makes `_update_loop` await `_dispatch_update` in order, so the handler's `put_nowait` keeps arrival order.
- **`EventBuilder.__init__`** stores `self.chats = chats` as given, and `_into_id_set` uses a negative int unchanged. The builder-`chats` test reads the value before it is resolved.
- **`_get_proper_filename`** makes only a `pathlib.Path` absolute and adds the suffix to a plain `str`. The plan's `str(media_root / str(message.id))` followed by `Path(result).relative_to(media_root)` works for both relative and absolute media roots.
- **Cleanup order (cancel, then disconnect, then close).** This is the spec's order, and Telethon tolerates it:
  - When cancelled, `Connection._recv_loop` breaks and disconnects in its `finally`.
  - When cancelled, `MTProtoSender._recv_loop` re-raises and so never reaches `_start_reconnect`.
  - `_update_loop` swallows `CancelledError`.
  - The later `_disconnect_coro` passes the already-cancelled handles to `helpers._cancel`, which suppresses `CancelledError`.
- **Typing.** I ran the plan's key typed expressions through strict Pyright under the project config in a scratch file outside the repo. That covered the `ClientProtocol` and `NewMessageEventProtocol` shapes, `cast(ClientProtocol, TelegramClient(...))`, `events.NewMessage(chats=…)`, `asyncio.Queue[types.Message]`, `asyncio.wait({get_task, disconnected}, …)` and `chats: object = getattr(builder, "chats")`. It reported 0 errors. I confirmed strict mode was active by adding an untyped function, which Pyright flagged.
- **Order rule.** When the fake's delivery task enqueues messages and then calls `set_exception` in the same step, `get_task` finishes before `asyncio.wait`'s waiter wakes. The rule "if `get_task` is done, return its message" then keeps the message, and the disconnection is raised on the next wait, as the plan says.

### Critical Issues

None.

### Positive Notes

- The plan states one rule for asyncio calls ("every asyncio call other than `new_event_loop`, `run_until_complete` and `close` runs inside a coroutine on the relay's loop") and applies it everywhere. That rules out falling back to the global loop, including the `gather()` call when no task is pending.
- Building the client in its own `run_until_complete(_build())` before `connect` means `finally` always sees a client that exists, and never sees one that doesn't.
- Each of the first two cleanup steps is wrapped in its own `try/except Exception`. A failure in one cannot hide the original error or skip `loop.close()`, and `KeyboardInterrupt` and `GeneratorExit` still pass through.
- The fake's `disconnect` calls `asyncio.get_running_loop()` first. A test therefore fails if the relay disconnects outside its running loop, which a check on the call alone would miss.
- The bounded tests run in daemon threads, are joined with a timeout and check `is_alive()`. A hang fails the test and needs no new dependency.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0060-relay-new-messages-from-a-live-channel.md` (Contact) — In Telethon 1.46, `_update_loop` handles a fatal update error by setting `self._updates_error = e` and then calling `await self.disconnect()`. This covers a session that was logged out (`UnauthorizedError` or `AuthKeyError` after `was_once_logged_in`), the misuse branch (`TypeNotFoundError` or `OperationalError`) and any unexpected exception. That ordinary disconnect completes `disconnected` with `None`, not with the error. The relay will therefore end with `SourceFailedError` and no `__cause__`, and the reason exists only in the client's private `_updates_error`. This is the same kind of gap as the data-center migration case already listed under Contact. The spec ties the cause to the future's exception, so the plan cannot add this. Whether to name it as a known unknown or to read the reason from somewhere else is a decision for the spec's owner, and it affects what the 7.6 command prints when the relay fails for good.

PLAN_REVIEW_PASS