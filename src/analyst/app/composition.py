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

The photo path an observation carries is relative to its source's root — the export directory
for a saved export, the live source's run-scoped photo directory for live receipt — so the
composition joins it to that root; a message without a photo, or a ``none`` engine, hands the
profile no reading and its chart-sourced prices stay unread with their flags.
"""

from pathlib import Path

from analyst.adapters.ocr import BybitChartReader
from analyst.adapters.telegram.export import ExportObservationSource
from analyst.adapters.telegram.live.source import TelegramLiveSource
from analyst.adapters.telegram.live.transport import BotApiTransport
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.config import AnalystSettings
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals.chart import ChartReading
from analyst.ports.extraction import ChartReaderProtocol
from analyst.ports.profile import ChannelProfileProtocol
from analyst.ports.source import SourceObservationProtocol, SourceUnavailableError
from analyst.ports.transport import TransportProtocol


def select_source(
    settings: AnalystSettings,
    *,
    export_dir: Path | None = None,
    transport: TransportProtocol | None = None,
    limit: int | None = None,
    from_backlog: bool = False,
    state_file: Path | None = None,
) -> SourceObservationProtocol:
    """The source adapter named by ``settings.source_mode``.

    ``export`` reads the saved Telegram export in ``export_dir``. ``telegram`` receives the
    channel's posts live (:func:`select_live_source`), over ``transport`` when one is given and
    otherwise over the Bot API client the settings name, stopping after ``limit`` updates when
    one is given, confirming the backlog unless ``from_backlog`` and keeping the offset in
    ``state_file`` when one is given; it reads no saved export, so ``export_dir`` beside it is
    refused.
    """
    if settings.source_mode == "telegram":
        if export_dir is not None:
            raise SourceUnavailableError(
                "source_mode 'telegram' receives live posts and reads no saved export: use analyst live, or ANALYST_SOURCE_MODE=export"
            )
        return select_live_source(settings, transport=transport, limit=limit, from_backlog=from_backlog, state_file=state_file)
    if export_dir is None:
        raise ValueError("export_dir is required when source_mode is 'export'")
    return ExportObservationSource(export_dir)


def select_live_source(
    settings: AnalystSettings,
    *,
    transport: TransportProtocol | None = None,
    limit: int | None = None,
    from_backlog: bool = False,
    state_file: Path | None = None,
) -> TelegramLiveSource:
    """The live source for the configured channel: :class:`TelegramLiveSource` over ``transport`` or the Bot API client.

    ``telegram`` mode with its channel id and bot token is required (the settings validation
    asks for both); the client polls ``settings.telegram_api_base``. A relay or a test feeder
    passes its own ``transport`` and the token is not read. ``from_backlog`` yields what the Bot
    API queued from before instead of confirming it; ``state_file`` carries the offset between
    runs.
    """
    if settings.source_mode != "telegram":
        raise SourceUnavailableError(
            "live receipt needs source_mode 'telegram': set ANALYST_SOURCE_MODE=telegram with ANALYST_CHANNEL_ID and ANALYST_TELEGRAM_BOT_TOKEN"
        )
    channel_id = settings.channel_id
    token = settings.telegram_bot_token
    if channel_id is None or token is None:
        raise SourceUnavailableError("source_mode 'telegram' needs ANALYST_CHANNEL_ID and ANALYST_TELEGRAM_BOT_TOKEN")
    if transport is None:
        transport = BotApiTransport(token, api_base=settings.telegram_api_base)
    return TelegramLiveSource(transport, channel_id, limit=limit, from_backlog=from_backlog, state_file=state_file)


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
