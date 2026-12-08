# Relay new messages from a live channel

## Now

`SourceObservationProtocol.observations() -> Iterable[Observation]` in `src/analyst/ports/source.py` is synchronous, and `ports/` holds no error type. `adapters/telegram/` holds the saved-export reader and `conversion.py` ([0059](0059-convert-a-native-telegram-message-to-an-observation.md)), whose `message_observation` takes the reference of a photo it is given. `RapidOcrChartReader(root)` resolves a `Photo.path` against its root and raises `FileNotFoundError` for a file that is not there.

[Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary) names the transport: a Telethon MTProto client under a user account, subscribed to the channel as an ordinary subscriber. [Intake and Media](../../../docs/workloads/telegram-signals.md#observations) state that live receipt yields in arrival order and starts empty, the relay replays no history; that a photo message followed at once by a text message yields in that order; and that the relay downloads a live photo into the media root before it yields the message, the reference relative to the root, and never deletes what it downloads. [ARCHITECTURE](../../ARCHITECTURE.md) ("What varies", "Dependency Rules") makes the relay's event loop private to it, so that nothing of the loop or the SDK crosses the port, and lets the live adapter alone import the SDK. The relay's constructor takes plain values and reads no environment ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root").

## After

**Port error.** `ports/source.py` declares `class SourceFailedError(Exception)`, exported from `ports/__init__.py`: iterating a source raises it when the source can no longer deliver.

**Client facade.** `adapters/telegram/client.py` declares the narrow surface the adapter uses, so the SDK's untyped client never reaches the strict-typed code:

- `ClientProtocol` with `add_event_handler`, `connect`, `is_user_authorized`, `download_media`, `disconnect` and the read-only property `disconnected`, a future of the loop the client was built in; and `NewMessageEventProtocol` with `message: types.Message`. The Protocols are private to `adapters/telegram`: nothing outside the package imports them, and `ports/` does not gain them.
- `new_client(session: str, api_id: int, api_hash: str) -> ClientProtocol` returns `cast(ClientProtocol, TelegramClient(session, api_id, api_hash, sequential_updates=True))`. It is called inside the running loop, and callers reach it as the module attribute `new_client` so that a test replaces that one name. `sequential_updates=True` makes the library run its handlers one after another in arrival order.

**Relay.** `adapters/telegram/relay.py` holds `TelegramRelay(api_id: int, api_hash: str, session: Path, media_root: Path, channel_id: int)`, a `SourceObservationProtocol` whose source string is `str(channel_id)`. `observations() -> Iterator[Observation]` is a generator:

1. It creates its own event loop with `asyncio.new_event_loop()`, never the global or a running one, and runs the open step on it: `new_client(str(session), api_id, api_hash)`, `connect()`, and a session that is not authorized raises `SourceFailedError` naming the session path.
2. It creates `media_root`, parents included, when missing, and registers a handler for `events.NewMessage(chats=channel_id)` that puts the message on one FIFO queue and awaits nothing before doing so. The channel id is the marked `-100…` form, which the library takes as given.
3. It reads `client.disconnected` after `connect()` has returned: before a connection exists the library gives an already completed future.
4. It yields one observation per queued item, driving the loop one item at a time. A message with `MessageMediaPhoto` is first downloaded with `download_media(message, file=str(media_root / str(message.id)))`; the reference is the returned path relative to `media_root`, as a POSIX string, and a download that returns `None` raises `SourceFailedError`. The library adds the file's suffix to the name given, and a name already taken gets a numbered one, so the reference is always the returned path. The observation is `message_observation(message, source, reference)`.
5. Whenever the queue is empty and it waits for an item it also watches `disconnected`; when the future completes first, which is the connection lost for good after the library's own reconnection attempts, it raises `SourceFailedError` with the future's exception as the cause. Any failure in the open step (building the client with `new_client`, `connect()`, creating `media_root`) and any client call that raises are raised as `SourceFailedError` with the original exception as the cause, and the client is disconnected when one was built (step 7's cleanup).
6. It never reads history and never asks the client to catch up: the start is empty.
7. When the generator ends by a close at a yield, by a failure or by an exception raised in it, an interrupt included, it cancels what is pending on the loop, disconnects the client when one was built and closes the loop.

The relay and the consumer meet only through these observations and the port's error: no coroutine, future, loop or SDK type crosses the port. The loop runs only while the consumer waits for the next item. `adapters/telegram/__init__.py` stays the saved-export reader's export alone, so the relay, the facade and the conversion are reached by their module paths.

**Typing.** The new modules and test modules that import Telethon carry `# pyright: reportMissingTypeStubs=false` as their first line, per [0059](0059-convert-a-native-telegram-message-to-an-observation.md)'s Typing.

**Tests.** `tests/test_telegram_relay.py`, with a fake client class that satisfies `ClientProtocol`, installed by replacing `new_client` in `adapters/telegram/client.py`, scripted to deliver its events through the handlers registered on it; silent-failure surfaces:

- observations come out in arrival order; a photo message whose download is slow followed at once by a text message yields the photo message first, the file in `media_root` before its observation, the reference relative to `media_root`;
- the registered new-message builder's `chats` is the configured channel id as given;
- the fake's `disconnected` completing raises `SourceFailedError` from the iterator, and a download returning `None` raises it; these two tests wait with a bound, so a hang fails and never stalls;
- an unauthorized fake raises `SourceFailedError` naming the session path, and its client is disconnected;
- a fake whose `connect` raises makes the iterator raise `SourceFailedError` with that exception as `__cause__`, the fake's `disconnect` is called inside the running loop, and the loop is closed;
- closing the generator at a yield, and throwing `KeyboardInterrupt` into it there, each call the fake's `disconnect` and leave the loop closed;
- a message of an unknown media kind yields a file observation and the stream continues.

## Contact

- The loop is paused while the consumer works, so during a long step such as OCR the client's updates wait in the connection. How the library behaves across such a pause is unmeasured and exercised only by the owner's run of the relay ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
- Per Telethon 1.46's `_switch_dc`, a data-center migration completes the captured `disconnected` future with no error, so the relay would end with `SourceFailedError` and no cause instead of continuing. Only the owner's run of the relay can show this ([Checking live receipt](../../../docs/workloads/telegram-signals.md#observations)).
- A failed photo download ends the run: the docs name no retry rule, and a live stream that skipped a photo would yield a message the profile reads without its chart.
- Probed on the library's source at 1.46.0: an explicitly marked negative id in `chats` is used as given, with no entity lookup; `disconnected` completes on the user's disconnection or with the error of a connection the library could not restore, and before a connection exists it is already complete; `download_media` adds the default suffix to a name without one and numbers a name already taken.
- Edits and deletions ([0061](0061-convert-and-relay-edits-and-deletions.md)) join this queue and generator.
