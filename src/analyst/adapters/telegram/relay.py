# pyright: reportMissingTypeStubs=false
import asyncio
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import assert_never

from telethon import events
from telethon.tl import types

from analyst.adapters.telegram import client as _client
from analyst.adapters.telegram.client import (
    ClientProtocol,
    DeletedMessageEventProtocol,
    EditedMessageEventProtocol,
    NewMessageEventProtocol,
)
from analyst.adapters.telegram.conversion import (
    delete_observations,
    edit_observation,
    message_observation,
)
from analyst.domain.channel import Observation
from analyst.ports.source import SourceFailedError


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True)
class _NewArrival:
    message: types.Message


@dataclass(frozen=True, slots=True)
class _EditArrival:
    message: types.Message


@dataclass(frozen=True, slots=True)
class _DeleteArrival:
    deleted_ids: tuple[int, ...]
    received: datetime


_Arrival = _NewArrival | _EditArrival | _DeleteArrival


class TelegramRelay:
    """Relays the new messages, edits and deletions of a live channel as observations.

    All three kinds come out of one queue in the order they arrived. A deletion,
    which carries no time of its own, takes the relay clock's reading at arrival.
    An edit update whose message carries no edit date yields nothing. The relay
    runs a private event loop that only runs while the consumer waits for the
    next item; nothing of the loop or the SDK crosses the port.
    """

    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session: Path,
        media_root: Path,
        channel_id: int,
        *,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._api_id = api_id
        self._api_hash = api_hash
        self._session = session
        self._media_root = media_root
        self._channel_id = channel_id
        self._clock = clock

    def observations(self) -> Iterator[Observation]:
        api_id = self._api_id
        api_hash = self._api_hash
        session = self._session
        media_root = self._media_root
        channel_id = self._channel_id
        clock = self._clock
        source = str(channel_id)

        loop = asyncio.new_event_loop()
        client: ClientProtocol | None = None
        try:

            async def _build() -> ClientProtocol:
                return _client.new_client(str(session), api_id, api_hash)

            async def _connect(live: ClientProtocol) -> asyncio.Future[None]:
                await live.connect()
                if not await live.is_user_authorized():
                    raise SourceFailedError(
                        f"the Telegram session {session} is not authorized"
                    )
                return live.disconnected

            async def _register(live: ClientProtocol) -> asyncio.Queue[_Arrival]:
                queue: asyncio.Queue[_Arrival] = asyncio.Queue()

                async def on_new(event: NewMessageEventProtocol) -> None:
                    queue.put_nowait(_NewArrival(event.message))

                async def on_edit(event: EditedMessageEventProtocol) -> None:
                    if event.message.edit_date is None:
                        return
                    queue.put_nowait(_EditArrival(event.message))

                async def on_delete(event: DeletedMessageEventProtocol) -> None:
                    queue.put_nowait(_DeleteArrival(tuple(event.deleted_ids), clock()))

                live.add_event_handler(on_new, events.NewMessage(chats=channel_id))
                live.add_event_handler(on_edit, events.MessageEdited(chats=channel_id))
                live.add_event_handler(
                    on_delete, events.MessageDeleted(chats=channel_id)
                )
                return queue

            try:
                client = loop.run_until_complete(_build())
                disconnected = loop.run_until_complete(_connect(client))
                media_root.mkdir(parents=True, exist_ok=True)
                arrivals = loop.run_until_complete(_register(client))
            except SourceFailedError:
                raise
            except Exception as exc:
                raise SourceFailedError(
                    f"the Telegram relay could not open: {exc}"
                ) from exc

            live_client: ClientProtocol = client

            async def _download(message: types.Message) -> str:
                result = await live_client.download_media(
                    message, file=str(media_root / str(message.id))
                )
                if not isinstance(result, str):
                    raise SourceFailedError(
                        f"the photo of message {message.id} was not downloaded"
                    )
                return Path(result).relative_to(media_root).as_posix()

            async def _next() -> tuple[_Arrival, str | None]:
                if not arrivals.empty():
                    arrival = arrivals.get_nowait()
                else:
                    get_task = asyncio.ensure_future(arrivals.get())
                    await asyncio.wait(
                        {get_task, disconnected},
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    if not get_task.done():
                        get_task.cancel()
                        cause = (
                            None
                            if disconnected.cancelled()
                            else disconnected.exception()
                        )
                        raise SourceFailedError(
                            "the Telegram connection was lost"
                        ) from cause
                    arrival = get_task.result()
                if isinstance(arrival, _DeleteArrival):
                    return arrival, None
                media: types.TypeMessageMedia | None = arrival.message.media
                if isinstance(media, types.MessageMediaPhoto):
                    return arrival, await _download(arrival.message)
                return arrival, None

            while True:
                try:
                    arrival, reference = loop.run_until_complete(_next())
                except SourceFailedError:
                    raise
                except Exception as exc:
                    raise SourceFailedError(
                        f"the Telegram relay failed: {exc}"
                    ) from exc
                match arrival:
                    case _NewArrival(message=message):
                        yield message_observation(message, source, reference)
                    case _EditArrival(message=message):
                        yield edit_observation(message, source, reference)
                    case _DeleteArrival(deleted_ids=deleted_ids, received=received):
                        yield from delete_observations(deleted_ids, source, received)
                    case _:
                        assert_never(arrival)
        finally:

            async def _cancel_pending() -> None:
                current = asyncio.current_task()
                tasks = [task for task in asyncio.all_tasks() if task is not current]
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)

            async def _disconnect(live: ClientProtocol) -> None:
                await live.disconnect()

            try:
                loop.run_until_complete(_cancel_pending())
            except Exception:
                pass
            if client is not None:
                try:
                    loop.run_until_complete(_disconnect(client))
                except Exception:
                    pass
            loop.close()
