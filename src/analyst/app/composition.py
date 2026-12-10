"""The composition root (architecture, "Composition root"; roadmap Phases 6 and 7).

``compose(settings)`` is the one place that knows the concrete implementations. It reads the environment
through ``AnalystSettings`` and selects:

- the source behind ``SourceObservationProtocol`` — the saved-export reader over ``ANALYST_EXPORT_PATH``
  when ``ANALYST_SOURCE_MODE`` is ``export``, or the live Telegram source over the Bot API when it is
  ``telegram``: ``LiveTelegramSource`` reading through ``BotApiTelegramClient``, built here from the
  token — the one place and the one mode in which the Bot API library is used — or through the client a
  test hands (roadmap Phase 7, N4). Both supply the same observation shape;
- the channel profile behind ``ChannelProfileProtocol`` — the first channel's ``MozartProfile``, selected
  by ``ANALYST_PROFILE``;
- the chart evidence behind ``SignalExtractionProtocol`` — the RapidOCR chart extractor over the export's
  photo files, or over what the live client fetches for a photo reference, when ``ANALYST_CHARTS`` is
  ``on`` (the prices are on the chart, O8; the OCR runs in process on the CPU, N1), or no provider when
  it is ``off``: the profile then leaves every chart level unresolved, exactly as the text alone read
  it. A photo whose file the export does not hold costs nothing either way — the extractor never calls
  the OCR on a file it cannot open;
- the ``DealEngine``, folded by the pipeline.

The JSON output adapter is the single projection of the result (``adapters/output/json.py``): the CLI
applies it to what the pipeline yields. Nothing of the selection reaches the domain, the profile or the
engine (architecture, "The rule"): a source or provider choice is resolved here once, so a new source, a
new channel or a new OCR provider is a new adapter behind its port and a new line here — never a branch
through deal logic.

``image_text`` is the image-text provider behind the chart extractor: the RapidOCR engine by default; the
tests of the composition hand a scripted or cached one, so the extractor's logic runs without loading
the models. It is the same injection point a later provider would take. ``telegram_client`` is the
client the live source reads through: the real one by default, a fake in the tests.
"""

from __future__ import annotations

from analyst.adapters.ocr.chart import ChartExtractor
from analyst.adapters.ocr.rapidocr import RapidOcrEngine
from analyst.adapters.telegram.export import ExportReader
from analyst.adapters.telegram.live import (
    BotApiTelegramClient,
    LivePhotos,
    LiveTelegramSource,
    TelegramClient,
)
from analyst.app.pipeline import ChartReads, SignalPipeline
from analyst.config.settings import AnalystSettings
from analyst.ports import ImageTextProtocol, SignalExtractionProtocol
from analyst.profiles.mozart import MozartProfile


class CompositionError(ValueError):
    """The settings name no composition: no export to read, or a live setting the validator was bypassed on."""


def compose(
    settings: AnalystSettings,
    *,
    image_text: ImageTextProtocol | None = None,
    telegram_client: TelegramClient | None = None,
) -> SignalPipeline:
    """Compose the pipeline the settings select: the source, the profile over its chart provider, the engine."""
    if settings.source_mode == "telegram":
        return _live(settings, image_text=image_text, telegram_client=telegram_client)
    if settings.export_path is None:
        raise CompositionError("no export to read: set ANALYST_EXPORT_PATH or pass --export DIR")
    root = settings.export_path
    reads: ChartReads | None = None
    charts: SignalExtractionProtocol | None = None
    if settings.charts == "on":
        text: ImageTextProtocol = RapidOcrEngine() if image_text is None else image_text
        reads = ChartReads(ChartExtractor(text, root=root))
        charts = reads
    # ``MozartProfile(charts=None)`` is the text-only composition: every level the text leaves to the
    # chart stays unresolved with its marker (O8, UNC-1), as in the text phase.
    profile = MozartProfile(charts=charts)
    return SignalPipeline(profile, source=ExportReader(root), reads=reads)


def _live(
    settings: AnalystSettings,
    *,
    image_text: ImageTextProtocol | None,
    telegram_client: TelegramClient | None,
) -> SignalPipeline:
    """The telegram composition: the live source over the Bot API, and the profile, the chart provider
    and the engine the export composes — the same path behind the same port."""
    token = settings.telegram_bot_token
    channel = settings.channel_id
    if token is None or channel is None:
        # The settings' validator requires both in telegram mode; a copy that skipped it is refused here.
        raise CompositionError("ANALYST_SOURCE_MODE is telegram: ANALYST_TELEGRAM_BOT_TOKEN and ANALYST_CHANNEL_ID are required")
    client = telegram_client if telegram_client is not None else BotApiTelegramClient(token.get_secret_value())
    source = LiveTelegramSource(client, channel)
    reads: ChartReads | None = None
    charts: SignalExtractionProtocol | None = None
    if settings.charts == "on":
        text: ImageTextProtocol = RapidOcrEngine() if image_text is None else image_text
        reads = ChartReads(ChartExtractor(text, loader=LivePhotos(client)))
        charts = reads
    profile = MozartProfile(charts=charts)
    return SignalPipeline(profile, source=source, reads=reads)


__all__ = ["CompositionError", "compose"]
