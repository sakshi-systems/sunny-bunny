# Plan: 7.4 — Relay new messages from a live channel

## Context
The repository has no live source yet. This task adds the port-level `SourceFailedError`, a private typed facade over Telethon's client, and `TelegramRelay`. The relay is a synchronous `SourceObservationProtocol` that runs a private event loop and yields one observation per item, for the channel's new messages in arrival order. A photo is downloaded into `media_root` before its observation is yielded. The governing behavior is in the task spec `.ai-factory/specs/trickster77777/0060-relay-new-messages-from-a-live-channel.md`, in `docs/workloads/telegram-signals.md` (Observations, specifically Media and Intake) and in `.ai-factory/ARCHITECTURE.md` ("What varies", "Dependency Rules", "Composition root").

## Settings
- Testing: yes (the task names `tests/test_telegram_relay.py`)
- Logging: minimal
- Docs: no

## Tasks

### Port error

- [ ] **Declare `SourceFailedError` on the source port**
  Files: `src/analyst/ports/source.py`, `src/analyst/ports/__init__.py`
  - Add `class SourceFailedError(Exception)` to `ports/source.py`. Its docstring says that iterating a source raises it when the source can no longer deliver.
  - Re-export it in `ports/__init__.py` with the existing `X as X` style.
  - Leave `SourceObservationProtocol` unchanged.
  - Import nothing new into `ports/`, and in particular no Telethon or asyncio types.

### Telegram client facade

- [ ] **Add the private client facade and `new_client`**
  Files: `src/analyst/adapters/telegram/client.py`
  - The first line is `# pyright: reportMissingTypeStubs=false`, as in `conversion.py`.
  - Declare `NewMessageEventProtocol(Protocol)` with the attribute `message: types.Message`.
  - Declare `ClientProtocol(Protocol)` with:
    - `add_event_handler(callback: Callable[[NewMessageEventProtocol], Awaitable[None]], event: events.NewMessage) -> None` (the builder may be typed as Telethon's `EventBuilder` if that is cleaner under strict Pyright);
    - `async connect() -> None`;
    - `async is_user_authorized() -> bool`;
    - `async download_media(message: types.Message, file: str) -> str | bytes | None`;
    - `disconnect() -> Awaitable[None]`. When called while the client's loop is running, Telethon returns an awaitable: a shielded task of its disconnect. Callers therefore call and await it inside a coroutine that runs on that loop.
    - A read-only `@property disconnected -> asyncio.Future[None]`.
  - Add `new_client(session: str, api_id: int, api_hash: str) -> ClientProtocol`, returning `cast(ClientProtocol, TelegramClient(session, api_id, api_hash, sequential_updates=True))`.
  - Docstrings state three things: the facade keeps the untyped SDK client away from strict-typed code; `new_client` is called inside the running loop; `sequential_updates=True` runs handlers one after another in arrival order.
  - Do not add these names to `adapters/telegram/__init__.py`, which keeps the saved-export reader as its only export.

### Relay

- [ ] **Implement `TelegramRelay`** (depends on the port error and the client facade)
  Files: `src/analyst/adapters/telegram/relay.py`
  - The first line is `# pyright: reportMissingTypeStubs=false`.
  - `TelegramRelay.__init__(self, api_id: int, api_hash: str, session: Path, media_root: Path, channel_id: int)` stores plain values and reads no environment. The source string is `str(channel_id)`.
  - Import the client module as a module (`from analyst.adapters.telegram import client as _client`, or an equivalent module import), and call `_client.new_client(...)` so a test can monkeypatch that one module attribute.
  - **Rule for every asyncio call:** every asyncio call other than `new_event_loop`, `run_until_complete` and `close` runs inside a coroutine on the relay's loop. That covers task creation, `gather`, `all_tasks`, futures, queues and the client's `disconnect`. Nothing evaluated outside the loop may fall back to the global loop.
  - `observations(self) -> Iterator[Observation]` is a generator that follows the spec's steps:
    1. **Create the loop and the client.**
       - Create `loop = asyncio.new_event_loop()`, never `get_event_loop` or a running loop.
       - Declare `client: ClientProtocol | None = None` in the generator body.
       - Build the client by itself first: `client = loop.run_until_complete(_build())`, where `async def _build()` returns `_client.new_client(str(session), api_id, api_hash)`. The client is now stored where the `finally` can see it before any later step can raise. Wrap `_build()`: an exception from `new_client` that is not already a `SourceFailedError` becomes `SourceFailedError(...)` with `raise ... from exc`. No client exists then, so cleanup skips the disconnect.
    2. **Connect and check authorization.** In a separate `run_until_complete(_connect(client))`:
       - `await client.connect()`.
       - If `await client.is_user_authorized()` is false, raise `SourceFailedError` naming the session path.
       - Right after `connect()` and still inside this coroutine, read `client.disconnected` and return it. The generator keeps that future. It is never read before `connect()` or outside the loop.
    3. **Register the handler.**
       - Run `media_root.mkdir(parents=True, exist_ok=True)`; an `OSError` from it becomes `SourceFailedError(...)` with `raise ... from exc`.
       - Create one `asyncio.Queue[types.Message]` inside a coroutine on the loop (in `_connect` or in a small coroutine of its own).
       - Register an async handler with `client.add_event_handler(handler, events.NewMessage(chats=channel_id))`. The handler calls `queue.put_nowait(event.message)` and awaits nothing before doing so. Pass the marked `-100…` id as given.
    4. **Loop, one item per yield.** Each iteration runs `loop.run_until_complete(_next())`, and `_next()` returns the next message:
       - If the queue is not empty, take the message with `get_nowait()`.
       - If the queue is empty, create `get_task = asyncio.ensure_future(queue.get())` and run `asyncio.wait({get_task, disconnected}, return_when=FIRST_COMPLETED)`.
       - **Order rule:** if `get_task` is done, return its message, even when `disconnected` finished in the same wait. The disconnection is then raised on the next wait, so a message already taken off the queue is never dropped. Only when `get_task` is not done, cancel it and raise `SourceFailedError` from the future's cause. That cause is `None` if `disconnected.cancelled()`, and otherwise `disconnected.exception()`. Check `cancelled()` before calling `exception()`.
       - For a message whose `media` is `types.MessageMediaPhoto`, `_next()` (or a following coroutine on the same loop) awaits `client.download_media(message, file=str(media_root / str(message.id)))`.
         - Pass a `str`, not a `Path`, because Telethon makes a `Path` absolute.
         - A result that is `None`, or anything other than a `str`, raises `SourceFailedError`.
         - Otherwise the reference is `Path(result).relative_to(media_root).as_posix()`.
       - The generator then yields `message_observation(message, source, reference)` from `conversion.py`. A message without a photo passes `None` as the reference.
    5. **Wrap open-step and client errors.** Any failure in the open step (`new_client` in `_build()`, `connect`, `is_user_authorized`, creating `media_root`, `add_event_handler`) and any exception from a client call (`download_media` among them) that is not already a `SourceFailedError` becomes `SourceFailedError(...)`, using `raise ... from exc`. The client is disconnected when one was built (step 7).
    6. **No history.** Make no history or catch-up calls: never call `catch_up`, `get_messages` or `iter_messages`.
    7. **Clean up.** A `try/finally` around the whole body after the loop is created runs on `GeneratorExit` at a yield, on a failure, and on a thrown `KeyboardInterrupt`. It runs three steps in order. Wrap each of the first two in its own `try/except Exception`, so that a failure in either cannot mask the original exception or skip a later step.
       - **Cancel what is pending,** inside a coroutine on the relay's loop:
         ```python
         async def _cancel_pending() -> None:
             current = asyncio.current_task()
             tasks = [task for task in asyncio.all_tasks() if task is not current]
             for task in tasks:
                 task.cancel()
             await asyncio.gather(*tasks, return_exceptions=True)

         loop.run_until_complete(_cancel_pending())
         ```
         This is safe with no pending tasks, because `gather()` runs inside the running loop and never reaches the global one.
       - **Disconnect,** if `client is not None`:
         ```python
         async def _disconnect(client: ClientProtocol) -> None:
             await client.disconnect()

         loop.run_until_complete(_disconnect(client))
         ```
         Because the call happens while the relay's loop is running, Telethon returns its shielded disconnect task on that loop. This covers an unauthorized client and a client whose `connect` raised.
       - **Close the loop:** `loop.close()`.
  - No coroutine, future, loop or Telethon type appears in the public signature. `observations()` returns `Iterator[Observation]` and only raises `SourceFailedError`, or whatever the consumer throws in.
  - Strict Pyright must pass. Keep local annotations explicit where Telethon values flow, as `conversion.py` does (`media: types.TypeMessageMedia | None = message.media`).

### Tests

- [ ] **Add `tests/test_telegram_relay.py` on a fake client** (depends on the relay)
  Files: `tests/test_telegram_relay.py`
  - The first line is `# pyright: reportMissingTypeStubs=false`.
  - Build messages with `native_message` and `photo_media` from `tests/native_messages.py`, plus a media kind the relay does not know, such as `geo_media`.
  - **`FakeClient`** satisfies `ClientProtocol`:
    - It records the handler, the builder and the loop it was built in (`asyncio.get_running_loop()` in the factory).
    - `connect` creates `disconnected` as a future of the running loop. It can be scripted to raise.
    - `is_user_authorized` returns a configured value.
    - `download_media` optionally sleeps, then writes a file at `file + ".jpg"` and returns that path. It returns `None` when scripted to.
    - `disconnect` first calls `asyncio.get_running_loop()`, which raises `RuntimeError` when no loop is running. That makes a test fail if the relay calls `disconnect` outside its running loop. It then records the call and returns an awaitable.
    - A scripted delivery runs on the relay's loop: `add_event_handler` schedules a task that awaits the handler for each scripted message in turn.
    - The fake can be scripted with a disconnection error. After the scripted messages, the same delivery task, still on the loop, calls `disconnected.set_exception(error)` (or schedules it with `loop.call_soon`). The test never completes the future from the main thread.
  - Install the fake with `monkeypatch.setattr(client_module, "new_client", factory)`. The factory also captures the session string and the fake instance.
  - **Bounded runs.** The disconnect and `None`-download cases run `next()` in a `threading.Thread(..., daemon=True)`:
    - The thread passes its result or exception back through a container.
    - The test calls `join(timeout=...)`, then asserts `not thread.is_alive()` before checking the result.
    - A hang therefore fails the test and never keeps the interpreter from exiting.
  - **Test cases:**
    - Two text messages come out in arrival order.
    - A photo message with a slow download, followed at once by a text message, yields the photo first. Its file exists in `media_root` at the moment it is yielded, and its `Photo.path` is relative to `media_root`.
    - The registered builder's `chats` is the configured channel id as given, for example `-1001234567890`. Telethon's builder attribute is untyped, so read it as `chats: object = getattr(builder, "chats")` and assert `chats == -1001234567890`. Strict Pyright then passes.
    - A fake scripted with a disconnection error makes the iterator raise `SourceFailedError` with that error as `__cause__`. This case is bounded.
    - A download that returns `None` raises `SourceFailedError`. This case is bounded.
    - A fake scripted so that `connect` raises makes the iterator raise `SourceFailedError` with that exception as `__cause__`. The fake's `disconnect` was called inside the running loop, and the captured loop reports `is_closed()`.
    - An unauthorized fake raises `SourceFailedError` whose message contains the session path. The fake's `disconnect` was called inside the running loop, and the captured loop reports `is_closed()`. No task is pending here, so this case also exercises cleanup with an empty task set.
    - Calling `gen.close()` at a yield, and `gen.throw(KeyboardInterrupt)` at a yield (the latter under `pytest.raises(KeyboardInterrupt)`), both call the fake's `disconnect` inside the running loop. In each case the captured loop then reports `is_closed()`.
    - A message with an unknown media kind yields an observation with `AbsentMedia("file")`, and the stream then yields the next message.
  - Gates: `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass.

---

*Assumptions:*
- The spec names no timeout mechanism and the project declares no `pytest-timeout`. The bounded tests therefore use a daemon worker thread joined with a timeout, rather than adding a dependency.
- These Telethon 1.46 facts were checked in the installed sources:
  - `disconnect()`, when called with the client's loop running, returns `asyncio.shield(loop.create_task(...))`, an awaitable task. Called otherwise, it tries another loop and silently fails. The relay therefore awaits it inside a coroutine on its own loop.
  - `disconnected` returns a shielded future of the sender, which `connect()` replaces. The relay reads it inside the loop, right after `connect()`.
- Out of scope: a link preview (`MessageMediaWebPage`) is decided by the docs' Media rule and lands with the edits-and-deletions task (0061). This task leaves `conversion.py` unchanged.