"""Live Telegram intake: the Bot API client behind the transport port, and the live source over it.

:class:`~analyst.ports.transport.TransportProtocol` is the port a live source polls; its Bot API
client is :class:`~analyst.adapters.telegram.live.transport.BotApiTransport`, and
:func:`~analyst.adapters.telegram.live.transport.parse_update` turns one Bot API update into the
port's :class:`~analyst.ports.transport.Update`.
:class:`~analyst.adapters.telegram.live.source.TelegramLiveSource` turns updates into the same
:class:`~analyst.domain.channel.observations.SourceObservation` the saved-export reader yields, so
the composition root selects either behind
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
from analyst.adapters.telegram.live.transport import (
    TelegramTransportError as TelegramTransportError,
)
from analyst.adapters.telegram.live.transport import parse_update as parse_update
from analyst.ports.transport import DeletedMessage as DeletedMessage
from analyst.ports.transport import Update as Update

__all__ = [
    "ALLOWED_UPDATES",
    "DEFAULT_API_BASE",
    "POLL_TIMEOUT",
    "BotApiTransport",
    "DeletedMessage",
    "TelegramLiveSource",
    "TelegramTransportError",
    "Update",
    "parse_update",
]
