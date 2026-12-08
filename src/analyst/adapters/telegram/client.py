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
