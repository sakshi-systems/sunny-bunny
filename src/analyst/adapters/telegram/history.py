# pyright: reportMissingTypeStubs=false
import asyncio
from pathlib import Path

from telethon.tl import types

from analyst.adapters.telegram import client as _client
from analyst.adapters.telegram.client import ClientProtocol, close_private_loop
from analyst.adapters.telegram.comparison import Seen
from analyst.adapters.telegram.conversion import (
    is_revision,
    message_observation,
)
from analyst.ports.source import SourceFailedError

_PHOTO_REFERENCE = "photo"


def _photo_size(message: types.Message) -> tuple[int, int] | None:
    media = message.media
    if not isinstance(media, types.MessageMediaPhoto):
        return None
    photo = media.photo
    if not isinstance(photo, types.Photo):
        return None
    best: tuple[int, int] | None = None
    for size in photo.sizes:
        if isinstance(
            size,
            (types.PhotoSize, types.PhotoCachedSize, types.PhotoSizeProgressive),
        ):
            if best is None or size.w * size.h > best[0] * best[1]:
                best = (size.w, size.h)
    return best


def fetch_history(
    api_id: int,
    api_hash: str,
    session: Path,
    channel_id: int,
    first_id: int,
    last_id: int,
) -> tuple[Seen, ...]:
    """Fetch the channel's messages with ids from `first_id` to `last_id`, ascending.

    This is the single place a login happens: when the session holds no
    authorization, the client asks for the phone, the code and the password at
    the terminal. Nothing is downloaded, and nothing but the session file is
    written to disk. Any failure of the client is raised as `SourceFailedError`
    with the original exception as its cause, and the client is disconnected
    before the call returns or raises.
    """
    source = str(channel_id)
    loop = asyncio.new_event_loop()
    client: ClientProtocol | None = None

    async def _fetch() -> tuple[Seen, ...]:
        nonlocal client
        try:
            client = _client.new_client(str(session), api_id, api_hash)
            await client.start()
            await client.get_dialogs()
            seen: list[Seen] = []
            async for item in client.iter_messages(
                channel_id, min_id=first_id - 1, max_id=last_id + 1, reverse=True
            ):
                if not isinstance(item, types.Message):
                    continue
                size = _photo_size(item)
                has_photo = isinstance(item.media, types.MessageMediaPhoto)
                observation = message_observation(
                    item, source, _PHOTO_REFERENCE if has_photo else None
                )
                seen.append(Seen(observation, size, is_revision(item)))
            return tuple(seen)
        except SourceFailedError:
            raise
        except Exception as exc:
            raise SourceFailedError(
                f"the Telegram history could not be fetched: {exc}"
            ) from exc

    try:
        return loop.run_until_complete(_fetch())
    finally:
        close_private_loop(loop, client)
