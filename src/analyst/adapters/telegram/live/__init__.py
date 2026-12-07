"""Live Telegram intake: the transport port with its Bot API client, and the live source over it.

:class:`~analyst.adapters.telegram.live.transport.TelegramTransport` is what a live source polls
(:class:`~analyst.adapters.telegram.live.transport.BotApiTransport` is the Bot API client);
:class:`~analyst.adapters.telegram.live.source.TelegramLiveSource` turns its updates into the
same :class:`~analyst.domain.channel.observations.SourceObservation` the saved-export reader
yields, so the composition root selects either behind
:class:`~analyst.ports.source.SourceObservationProtocol`.
"""

from analyst.adapters.telegram.live.source import POLL_TIMEOUT as POLL_TIMEOUT
from analyst.adapters.telegram.live.source import (
    TelegramLiveSource as TelegramLiveSource,
)
from analyst.adapters.telegram.live.transport import ALLOWED_UPDATES as ALLOWED_UPDATES
from analyst.adapters.telegram.live.transport import (
    DEFAULT_API_BASE as DEFAULT_API_BASE,
)
from analyst.adapters.telegram.live.transport import BotApiTransport as BotApiTransport
from analyst.adapters.telegram.live.transport import DeletedMessage as DeletedMessage
from analyst.adapters.telegram.live.transport import (
    TelegramTransport as TelegramTransport,
)
from analyst.adapters.telegram.live.transport import (
    TelegramTransportError as TelegramTransportError,
)
from analyst.adapters.telegram.live.transport import Update as Update
from analyst.adapters.telegram.live.transport import parse_update as parse_update

__all__ = [
    "ALLOWED_UPDATES",
    "DEFAULT_API_BASE",
    "POLL_TIMEOUT",
    "BotApiTransport",
    "DeletedMessage",
    "TelegramLiveSource",
    "TelegramTransport",
    "TelegramTransportError",
    "Update",
    "parse_update",
]
