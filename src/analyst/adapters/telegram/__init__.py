"""Telegram intake: the saved-export reader and live receipt, both behind the source port.

``export`` reads a Telegram Desktop export into observations; ``live`` polls the Bot API for a
channel's posts over a :class:`~analyst.adapters.telegram.live.transport.TelegramTransport` and
yields the same observation shape; ``profile`` is the first channel's text profile.
"""

from .export import ExportObservationSource as ExportObservationSource
from .export import ExportReadError as ExportReadError
from .live import BotApiTransport as BotApiTransport
from .live import TelegramLiveSource as TelegramLiveSource
from .live import TelegramTransport as TelegramTransport
from .live import TelegramTransportError as TelegramTransportError
