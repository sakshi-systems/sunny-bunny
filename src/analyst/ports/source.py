"""Typed source port: the intake boundary every source adapter implements."""

from collections.abc import Iterator
from typing import Protocol, runtime_checkable

from analyst.domain.channel.observations import SourceObservation


class SourceReadError(RuntimeError):
    """The selected source could not be read: it is missing, unreadable or malformed."""


class SourceUnavailableError(RuntimeError):
    """The selected source mode has no adapter for what was asked: none is built, or it does not serve this path."""


@runtime_checkable
class SourceObservationProtocol(Protocol):
    """Yields the source's observations in original order.

    ``observe`` reads the source once per call and yields every observation in the order
    the source presents it, across pages when the source is paged. Reading failures raise
    :class:`SourceReadError`; nothing is interpreted or filtered here.
    """

    def observe(self) -> Iterator[SourceObservation]: ...
