from typing import Protocol

from analyst.domain.channel import Fact, MessageObservation
from analyst.domain.signals import Outcome


class ChannelProfileProtocol(Protocol):
    def interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome: ...
