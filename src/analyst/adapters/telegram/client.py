# pyright: reportMissingTypeStubs=false
import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Protocol, cast, overload

from telethon import TelegramClient, events
from telethon.tl import types


class NewMessageEventProtocol(Protocol):
    message: types.Message


class EditedMessageEventProtocol(Protocol):
    message: types.Message


class DeletedMessageEventProtocol(Protocol):
    deleted_ids: list[int]


class ClientProtocol(Protocol):
    """The narrow surface of the Telegram client the live adapter uses.

    The facade keeps the SDK's untyped client away from strict-typed code.
    """

    @overload
    def add_event_handler(
        self,
        callback: Callable[[EditedMessageEventProtocol], Awaitable[None]],
        event: events.MessageEdited,
    ) -> None: ...

    @overload
    def add_event_handler(
        self,
        callback: Callable[[DeletedMessageEventProtocol], Awaitable[None]],
        event: events.MessageDeleted,
    ) -> None: ...

    @overload
    def add_event_handler(
        self,
        callback: Callable[[NewMessageEventProtocol], Awaitable[None]],
        event: events.NewMessage,
    ) -> None: ...

    async def connect(self) -> None: ...

    def start(self) -> Awaitable[object]:
        """Connect and, only when the session holds no authorization, log in at the terminal."""
        ...

    async def get_dialogs(self) -> object: ...

    def iter_messages(
        self, entity: int, *, min_id: int, max_id: int, reverse: bool
    ) -> AsyncIterator[types.TypeMessage]: ...

    async def is_user_authorized(self) -> bool: ...

    async def download_media(
        self, message: types.Message, file: str
    ) -> str | bytes | None: ...

    def disconnect(self) -> Awaitable[None]:
        """Disconnect; the awaitable exists when called while the client's loop runs."""
        ...

    @property
    def disconnected(self) -> asyncio.Future[None]: ...


def new_client(session: str, api_id: int, api_hash: str) -> ClientProtocol:
    """Build the client. Call it inside the running loop the client will live in.

    ``sequential_updates=True`` makes the library run its handlers one after
    another in arrival order.
    """
    return cast(
        ClientProtocol,
        TelegramClient(session, api_id, api_hash, sequential_updates=True),
    )


def close_private_loop(
    loop: asyncio.AbstractEventLoop, client: ClientProtocol | None
) -> None:
    """End a private event loop: disconnect the client, cancel what remains, close the loop.

    This is the single end of every private loop the live adapter runs. The
    client is disconnected first because the library's own disconnect stops its
    receive and send tasks and saves the session; cancelling those tasks before
    it would cut that work short. A failure in the disconnect or the cancelling
    never skips the next step and never masks the error the caller is raising.
    """

    async def _disconnect(live: ClientProtocol) -> None:
        await live.disconnect()

    async def _cancel_pending() -> None:
        current = asyncio.current_task()
        tasks = [task for task in asyncio.all_tasks() if task is not current]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    if client is not None:
        try:
            loop.run_until_complete(_disconnect(client))
        except Exception:
            pass
    try:
        loop.run_until_complete(_cancel_pending())
    except Exception:
        pass
    loop.close()
