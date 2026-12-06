"""Composition root: resolves the source adapter, the channel profile and the chart reader from the environment-driven settings.

This is the only place that knows concrete implementations and settings; everything downstream
sees the source through :class:`~analyst.ports.source.SourceObservationProtocol`, the profile
through :class:`~analyst.ports.profile.ChannelProfileProtocol` and the chart reader through
:class:`~analyst.ports.extraction.ChartReaderProtocol`. ``source → chart → profile → engine`` is
then a few lines::

    reader = select_chart_reader(settings)
    for observation in source.observe():
        chart = chart_reading(reader, export_dir, observation, profile)
        results.extend(engine.apply(profile.interpret(observation, window, chart)))

The photo path an observation carries is export-relative, so the composition joins it to the
export directory the source was selected with; a message without a photo, or a ``none`` engine,
hands the profile no reading and its chart-sourced prices stay unread with their flags.
"""

from pathlib import Path

from analyst.adapters.ocr import BybitChartReader
from analyst.adapters.telegram.export import ExportObservationSource
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.config import AnalystSettings
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals.chart import ChartReading
from analyst.ports.extraction import ChartReaderProtocol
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

def select_chart_reader(settings: AnalystSettings) -> ChartReaderProtocol | None:
    """The chart reader named by ``settings.ocr_engine``, or ``None`` when chart reading is off.

    ``rapidocr`` is the Bybit price-axis reader over RapidOCR's recogniser, with the wheel's
    models unless ``settings.ocr_model_path`` names another recognition model. The reader is
    lazy: its engine loads on the first photo it reads.
    """
    if settings.ocr_engine == "none":
        return None
    model_path = Path(settings.ocr_model_path) if settings.ocr_model_path is not None else None
    return BybitChartReader(model_path=model_path)

def chart_reading(
    reader: ChartReaderProtocol | None,
    photo_root: Path | None,
    observation: SourceObservation,
    profile: ChannelProfileProtocol,
) -> ChartReading | None:
    """The reading of an observation's photo, asked with the profile's hint; ``None`` without a photo, a root or a reader."""
    if reader is None or observation.photo is None or photo_root is None:
        return None
    return reader.read(photo_root / observation.photo, profile.chart_hint(observation))
