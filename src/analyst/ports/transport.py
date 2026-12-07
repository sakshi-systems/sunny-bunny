"""Typed transport port: the live intake boundary a polling source reads through.

A transport moves two things and understands nothing of the channel: the updates the source's
service has queued (:class:`Update`), and a file's bytes by its identifier. The live source turns
updates into observations; nothing here knows a channel, a deal or an observation, nor the
service's own vocabulary of update types: the client behind the port names those. One client
lives in ``adapters/telegram/live/``, and a relay (another client, a test feeder) can stand in
for it: the flow depends on this port, and only the composition knows the client.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

__all__ = ["DeletedMessage", "TransportProtocol", "Update"]


@dataclass(frozen=True, slots=True)
class DeletedMessage:
    """A deletion a relay reports: the chat, the message and when the relay saw it (the service's unix time).

    Long polling never delivers one; the field exists so that a relay can, and the live source
    yields a ``deleted`` observation from it.
    """

    chat_id: int
    message_id: int
    date: int


@dataclass(frozen=True, slots=True)
class Update:
    """One update as the transport hands it to the source.

    ``message`` is the message the update carries, as the service's client parsed it: a post as
    it was sent, or an edited one with ``edited`` set — which of the service's update types it
    came from is the client's to know; ``deleted`` is a relay's deletion report. An update
    carries one of them.
    """

    update_id: int
    message: Mapping[str, Any] | None = None
    edited: bool = False
    deleted: DeletedMessage | None = None


@runtime_checkable
class TransportProtocol(Protocol):
    """What a live source needs from the transport: the queued updates, and a file's bytes.

    A call that fails after the implementation's own retries raises
    :class:`~analyst.ports.source.SourceReadError`; its message never carries a credential.
    """

    def get_updates(self, offset: int, timeout: int) -> list[Update]:
        """The next updates from ``offset`` on, long-polling up to ``timeout`` seconds for the first.

        ``timeout`` ``0`` asks once and returns at once, with whatever is queued; an offset
        confirms every update below it, so the source resumes from where it last stood.
        """
        ...

    def get_file(self, file_id: str) -> bytes:
        """The bytes behind a ``file_id``."""
        ...
