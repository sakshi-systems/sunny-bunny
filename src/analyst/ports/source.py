"""Port: a source of raw channel observations."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

from analyst.domain.channel.observation import SourceObservation


class SourceReader(Protocol):
    """Reads observations from some export source, in source order."""

    def read(self) -> Iterator[SourceObservation]:
        """Yield observations in source order."""
        ...
