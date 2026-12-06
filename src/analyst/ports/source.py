from collections.abc import Iterable
from typing import Protocol

from analyst.domain.channel import Observation


class SourceObservationProtocol(Protocol):
    def observations(self) -> Iterable[Observation]: ...
