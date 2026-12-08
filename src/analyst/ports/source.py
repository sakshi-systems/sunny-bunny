from collections.abc import Iterable
from typing import Protocol

from analyst.domain.channel import Observation


class SourceFailedError(Exception):
    """Raised while iterating a source that can no longer deliver."""


class SourceObservationProtocol(Protocol):
    def observations(self) -> Iterable[Observation]: ...
