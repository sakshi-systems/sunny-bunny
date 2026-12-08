# pyright: reportMissingTypeStubs=false
import asyncio
from collections.abc import Iterator
from pathlib import Path

from telethon import events
from telethon.tl import types

from analyst.adapters.telegram import client as _client
from analyst.adapters.telegram.client import ClientProtocol, NewMessageEventProtocol
from analyst.adapters.telegram.conversion import message_observation
from analyst.domain.channel import Observation
from analyst.ports.source import SourceFailedError


class TelegramRelay:
    """Relays the new messages of a live channel as observations.

    The relay runs a private event loop that only runs while the consumer waits
    for the next item; nothing of the loop or the SDK crosses the port.
    """

    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session: Path,
        media_root: Path,
        channel_id: int,
    ) -> None:
        self._api_id = api_id
        self._api_hash = api_hash
        self._session = session
        self._media_root = media_root
        self._channel_id = channel_id

    def observations(self) -> Iterator[Observation]:
        api_id = self._api_id
        api_hash = self._api_hash
        session = self._session
        media_root = self._media_root
        channel_id = self._channel_id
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

            async def _register(live: ClientProtocol) -> asyncio.Queue[types.Message]:
                queue: asyncio.Queue[types.Message] = asyncio.Queue()

                async def handler(event: NewMessageEventProtocol) -> None:
                    queue.put_nowait(event.message)

                live.add_event_handler(handler, events.NewMessage(chats=channel_id))
                return queue

            try:
                client = loop.run_until_complete(_build())
                disconnected = loop.run_until_complete(_connect(client))
                media_root.mkdir(parents=True, exist_ok=True)
                messages = loop.run_until_complete(_register(client))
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

            async def _next() -> tuple[types.Message, str | None]:
                if not messages.empty():
                    message = messages.get_nowait()
                else:
                    get_task = asyncio.ensure_future(messages.get())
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
                    message = get_task.result()
                media: types.TypeMessageMedia | None = message.media
                if isinstance(media, types.MessageMediaPhoto):
                    return message, await _download(message)
                return message, None

            while True:
                try:
                    item, reference = loop.run_until_complete(_next())
                except SourceFailedError:
                    raise
                except Exception as exc:
                    raise SourceFailedError(
                        f"the Telegram relay failed: {exc}"
                    ) from exc
                yield message_observation(item, source, reference)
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
