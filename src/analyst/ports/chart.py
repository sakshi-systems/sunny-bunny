from typing import Protocol

from analyst.domain.channel import Photo
from analyst.domain.signals import ChartEvidence


class ChartEvidenceProtocol(Protocol):
    def read(self, photo: Photo) -> ChartEvidence | None: ...
