from collections.abc import Iterator
from typing import assert_never

from analyst.domain.channel import (
    DealEngine,
    MessageObservation,
    MissedMessage,
    Observation,
    Photo,
)
from analyst.domain.signals import Outcome, Result
from analyst.ports import (
    ChannelProfileProtocol,
    ChartEvidenceProtocol,
    SourceObservationProtocol,
)


class ObservationFlow:
    def __init__(
        self,
        profile: ChannelProfileProtocol,
        charts: ChartEvidenceProtocol,
        engine: DealEngine,
    ) -> None:
        self._profile = profile
        self._charts = charts
        self._engine = engine

    def step(self, observation: Observation) -> tuple[Result | Outcome, ...]:
        match observation:
            case MessageObservation():
                media = observation.content.media
                evidence = self._charts.read(media) if isinstance(media, Photo) else None
                got = self._profile.interpret(observation, evidence)
                if isinstance(got, Outcome):
                    return (got,)
                if isinstance(got, MissedMessage):
                    return (self._engine.step_missed(got),)
                return self._engine.step(got)
            case _:
                assert_never(observation)

    def run(self, source: SourceObservationProtocol) -> Iterator[Result | Outcome]:
        for observation in source.observations():
            yield from self.step(observation)
