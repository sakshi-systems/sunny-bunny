"""Composition root: resolves the source adapter and the channel profile from the environment-driven settings.

This is the only place that knows concrete implementations and settings; everything downstream
sees the source through :class:`~analyst.ports.source.SourceObservationProtocol` and the profile
through :class:`~analyst.ports.profile.ChannelProfileProtocol`. ``source → profile → engine`` is
then a few lines::

    for observation in source.observe():
        results.extend(engine.apply(profile.interpret(observation, window)))

"""

from pathlib import Path

from analyst.adapters.telegram.export import ExportObservationSource
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.config import AnalystSettings
from analyst.ports.profile import ChannelProfileProtocol
from analyst.ports.source import SourceObservationProtocol, SourceUnavailableError


def select_source(settings: AnalystSettings, *, export_dir: Path | None = None) -> SourceObservationProtocol:
    """The source adapter named by ``settings.source_mode``.

    ``export`` reads the saved Telegram export in ``export_dir``. ``telegram`` raises
    :class:`SourceUnavailableError` until the live Telegram adapter exists.
    """
    if settings.source_mode == "telegram":
        raise SourceUnavailableError(
            "source_mode 'telegram' is not available yet: live Telegram receipt has no adapter, "
            "use ANALYST_SOURCE_MODE=export with a saved export"
        )
    if export_dir is None:
        raise ValueError("export_dir is required when source_mode is 'export'")
    return ExportObservationSource(export_dir)


def select_profile(settings: AnalystSettings) -> ChannelProfileProtocol:
    """The channel profile for the configured channel: the first channel's text profile.

    One channel's profile exists, so every ``channel_id`` selects it; a second channel adds
    its profile and a selection on the channel identity here, never a branch in the engine.
    The profile is fresh per call and keeps recall of one run only.
    """
    return TelegramTextProfile()
