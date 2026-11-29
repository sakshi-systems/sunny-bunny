"""Port: a channel text profile parser."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Protocol

from analyst.domain.channel.facts import InterpretedFact
from analyst.domain.channel.observation import SourceObservation


class ChannelProfileProtocol(Protocol):
    """Parses raw channel observations into channel-independent facts."""

    def parse_all(
        self, observations: Iterable[SourceObservation]
    ) -> Iterator[InterpretedFact]:
        """Yield interpreted facts for the observations, in source order."""
        ...
