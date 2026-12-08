from collections.abc import Iterator, Mapping
from pathlib import Path

from pydantic import ValidationError

from analyst.adapters.ocr import RapidOcrChartReader
from analyst.adapters.output import serialize
from analyst.adapters.telegram import SavedExportReader
from analyst.config import AnalystSettings, RelaySettings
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


class SourceModeMismatchError(ValueError):
    """The saved-export path given and the configured source mode disagree."""

    def __init__(self, mode: str, path_given: bool) -> None:
        super().__init__(
            f"ANALYST_SOURCE_MODE is {mode} but "
            f"{'a' if path_given else 'no'} saved-export path was given"
        )
        self.mode = mode
        self.path_given = path_given


class MissingRelaySettingsError(ValueError):
    """The relay's settings are missing or invalid in the environment."""

    def __init__(self, variables: tuple[str, ...]) -> None:
        super().__init__("missing or invalid relay settings: " + ", ".join(variables))
        self.variables = variables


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


def _relay_settings(given: RelaySettings | None) -> RelaySettings:
    try:
        return given or RelaySettings()  # pyright: ignore[reportCallIssue]
    except ValidationError as error:
        variables: list[str] = []
        for entry in error.errors():
            name = "ANALYST_TELEGRAM_" + str(entry["loc"][0]).upper()
            if name not in variables:
                variables.append(name)
        raise MissingRelaySettingsError(tuple(variables)) from error


def run(
    export_root: Path | None,
    settings: AnalystSettings | None = None,
    relay_settings: RelaySettings | None = None,
) -> Iterator[str]:
    """Run the source the configured mode names and return its printed lines.

    Export mode reads the saved export at `export_root`; telegram mode takes no
    path and relays the configured live channel. The refusals raise before any
    line, and the telegram adapter is imported only in the telegram branch.
    """
    settings = settings or AnalystSettings()
    if settings.source_mode == "telegram":
        if export_root is not None:
            raise SourceModeMismatchError("telegram", True)
        relay_values = _relay_settings(relay_settings)
        channel_id = settings.channel_id
        assert channel_id is not None
        from analyst.adapters.telegram import relay as live

        relay = live.TelegramRelay(
            relay_values.api_id,
            relay_values.api_hash,
            relay_values.session,
            relay_values.media_root,
            channel_id,
        )
        live_charts = RapidOcrChartReader(relay_values.media_root)
        return compose(
            relay, str(channel_id), live_charts, default_registry(channel_id)
        )
    if export_root is None:
        raise SourceModeMismatchError("export", False)
    reader = SavedExportReader(export_root, settings.channel_id)
    charts = RapidOcrChartReader(export_root)
    identity = reader.identity
    return compose(reader, identity, charts, default_registry(settings.channel_id))
