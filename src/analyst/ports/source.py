"""The source intake port."""

from collections.abc import Iterator
from typing import Protocol

from analyst.domain.channel import SourceObservation


class SourceObservationProtocol(Protocol):
    """A source intake: supplies observations in original order (OBS-4), and nothing more.

    The saved-export reader and the live Telegram receipt both implement it with the same observation
    shape; the composition root selects one. Windowing, clocking and look-ahead are not the source's.
    """

    def observations(self) -> Iterator[SourceObservation]: ...
