from typing import Protocol

from analyst.domain.channel import Fact, MessageObservation, MissedMessage
from analyst.domain.signals import ChartEvidence, Outcome


class ChannelProfileProtocol(Protocol):
    def interpret(
        self, observation: MessageObservation, evidence: ChartEvidence | None = None
    ) -> tuple[Fact, ...] | Outcome | MissedMessage: ...
