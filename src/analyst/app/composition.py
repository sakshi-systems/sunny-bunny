from collections.abc import Iterator, Mapping
from pathlib import Path

from analyst.adapters.ocr import RapidOcrChartReader
from analyst.adapters.output import serialize
from analyst.adapters.telegram import SavedExportReader
from analyst.config import AnalystSettings
from analyst.domain.channel import DealEngine
from analyst.ports import (
    ChannelProfileProtocol,
    ChartEvidenceProtocol,
    SourceObservationProtocol,
)
from analyst.profiles.traders_team import TradersTeamProfile

from .flow import ObservationFlow

TRADERS_TEAM_IDENTITY = "Traders team by Mozart"


class UnknownSourceIdentityError(ValueError):
    """No channel profile is registered for the source identity."""

    def __init__(self, identity: str) -> None:
        super().__init__(
            f"no channel profile registered for source identity {identity!r}"
        )
        self.identity = identity


def default_registry(
    channel_id: int | None = None,
) -> dict[str, ChannelProfileProtocol]:
    """Register the first profile under the export title and, when set, the channel id."""
    profile = TradersTeamProfile()
    registry: dict[str, ChannelProfileProtocol] = {TRADERS_TEAM_IDENTITY: profile}
    if channel_id is not None:
        registry[str(channel_id)] = profile
    return registry


def compose(
    source: SourceObservationProtocol,
    identity: str,
    charts: ChartEvidenceProtocol,
    registry: Mapping[str, ChannelProfileProtocol],
) -> Iterator[str]:
    """Wire the profile registered for `identity` into one flow of printed lines.

    The identity is checked before anything reads the source; the lines are lazy.
    """
    profile = registry.get(identity)
    if profile is None:
        raise UnknownSourceIdentityError(identity)
    flow = ObservationFlow(profile, charts, DealEngine())
    return map(serialize, flow.run(source))


def run_export(
    export_root: Path, settings: AnalystSettings | None = None
) -> Iterator[str]:
    settings = settings or AnalystSettings()
    if settings.source_mode == "telegram":
        raise ValueError(
            "ANALYST_SOURCE_MODE telegram is not supported by the saved-export run"
        )
    reader = SavedExportReader(export_root, settings.channel_id)
    charts = RapidOcrChartReader(export_root)
    identity = reader.identity
    return compose(reader, identity, charts, default_registry(settings.channel_id))
