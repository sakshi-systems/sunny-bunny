from pathlib import Path

import pytest
from pydantic import SecretStr

from analyst.adapters.telegram import ExportObservationSource
from analyst.adapters.telegram.live import TelegramLiveSource
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.app import (
    chart_reading,
    select_chart_reader,
    select_live_source,
    select_profile,
    select_source,
)
from analyst.config import AnalystSettings
from analyst.domain.channel import DealEngine, SourceObservation
from analyst.domain.signals import CorrectionResult, Result
from analyst.ports import (
    ChannelProfileProtocol,
    MessageWindow,
    SourceObservationProtocol,
    SourceUnavailableError,
)
from tests.engine_support import at, dicts
from tests.profile_messages import MESSAGES
from tests.settings_support import CHANNEL, TOKEN
from tests.settings_support import (
    clear_settings_environment as _clear_settings_environment,
)
from tests.telegram_updates import FakeTransport, channel_post, unix

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"
T0 = unix(2026, 1, 5, 20, 21, 32)


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_settings_environment(monkeypatch)


def test_export_mode_selects_the_saved_export_reader() -> None:
    source = select_source(AnalystSettings(), export_dir=FIXTURE_EXPORT)

    assert isinstance(source, ExportObservationSource)
    assert isinstance(source, SourceObservationProtocol)
    assert source.export_dir == FIXTURE_EXPORT


def test_telegram_mode_selects_the_live_source_over_the_given_transport() -> None:
    """``telegram`` mode composes the live source over the transport it is handed, with the configured channel and limit."""
    settings = AnalystSettings(source_mode="telegram", channel_id=CHANNEL, telegram_bot_token=SecretStr(TOKEN))

    source = select_source(settings, transport=FakeTransport([]), limit=5)

    assert isinstance(source, TelegramLiveSource)
    assert isinstance(source, SourceObservationProtocol)
    assert source.channel_id == CHANNEL
    assert source.offset == 0
    source.close()


def test_telegram_mode_hands_the_backlog_choice_and_the_state_file_to_the_live_source(tmp_path: Path) -> None:
    """``from_backlog`` and ``state_file`` reach the source: a saved offset is resumed (no confirmation), and it is kept there as the run goes."""
    settings = AnalystSettings(source_mode="telegram", channel_id=CHANNEL, telegram_bot_token=SecretStr(TOKEN))
    state = tmp_path / "analyst-offset"
    state.write_text("41\n", encoding="utf-8")

    resumed = select_live_source(settings, transport=FakeTransport([[channel_post(9, 8700, "x", date=T0)]]), limit=1, state_file=state)
    assert resumed.offset == 41
    assert [observation.message_id for observation in resumed.observe()] == [8700]
    assert state.read_text(encoding="utf-8") == "10\n"

    from_the_start = select_live_source(settings, transport=FakeTransport([[channel_post(1, 8700, "x", date=T0)]]), limit=1, from_backlog=True, state_file=state)
    assert from_the_start.offset == 0  # the backlog is yielded from the beginning, whatever was saved
    assert [observation.message_id for observation in from_the_start.observe()] == [8700]

    through_the_selector = select_source(settings, transport=FakeTransport([]), state_file=state)
    assert isinstance(through_the_selector, TelegramLiveSource) and through_the_selector.offset == 2  # the same choice through the source selector: the backlog run wrote its own offset, past update 1
    through_the_selector.close()


def test_telegram_mode_builds_the_bot_api_client_from_the_settings() -> None:
    """Without a transport the live source polls the Bot API client the settings name; nothing is called until observed."""
    settings = AnalystSettings(
        source_mode="telegram",
        channel_id=CHANNEL,
        telegram_bot_token=SecretStr(TOKEN),
        telegram_api_base="http://127.0.0.1:9",
    )

    source = select_source(settings)

    assert isinstance(source, TelegramLiveSource)
    assert source.channel_id == CHANNEL
    assert TOKEN not in repr(source)
    source.close()


def test_telegram_mode_reads_no_saved_export(tmp_path: Path) -> None:
    settings = AnalystSettings(source_mode="telegram", channel_id=CHANNEL, telegram_bot_token=SecretStr(TOKEN))

    with pytest.raises(SourceUnavailableError, match="reads no saved export"):
        select_source(settings, export_dir=tmp_path, transport=FakeTransport([]))


def test_the_live_source_needs_the_telegram_mode() -> None:
    with pytest.raises(SourceUnavailableError, match="needs source_mode 'telegram'"):
        select_live_source(AnalystSettings(), transport=FakeTransport([]))


def test_export_mode_requires_the_export_directory() -> None:
    with pytest.raises(ValueError, match="export_dir is required"):
        select_source(AnalystSettings())


def test_the_port_yields_the_same_observations_as_the_reader() -> None:
    through_the_port: list[SourceObservation] = list(select_source(AnalystSettings(), export_dir=FIXTURE_EXPORT).observe())
    from_the_reader = list(ExportObservationSource(FIXTURE_EXPORT).observe())

    assert through_the_port == from_the_reader
    assert len(from_the_reader) == 13


def test_select_profile_returns_the_first_channels_text_profile() -> None:
    profile = select_profile(AnalystSettings(channel_id=-100123))

    assert isinstance(profile, TelegramTextProfile)
    assert isinstance(profile, ChannelProfileProtocol)
    # one profile per call, each with recall of its own run
    assert select_profile(AnalystSettings()) is not profile


def test_select_chart_reader_is_the_bybit_reader_by_default_and_none_when_off() -> None:
    from analyst.adapters.ocr import BybitChartReader
    from analyst.ports import ChartReaderProtocol

    reader = select_chart_reader(AnalystSettings())

    assert isinstance(reader, BybitChartReader)
    assert isinstance(reader, ChartReaderProtocol)
    assert select_chart_reader(AnalystSettings(ocr_engine="none")) is None


def test_chart_reading_is_none_without_a_photo_a_root_or_a_reader(tmp_path: Path) -> None:
    photo = next(message for message in MESSAGES.values() if message.photo)
    with_photo = SourceObservation(source="export", message_id=photo.message_id, time=at(photo.message_id).time, text=photo.text, photo=photo.photo, media="photo")
    without_photo = SourceObservation(source="export", message_id=8706, time=at(8706).time, text=MESSAGES[8706].text)
    profile = select_profile(AnalystSettings())
    reader = select_chart_reader(AnalystSettings())
    assert reader is not None

    assert chart_reading(None, tmp_path, with_photo, profile) is None
    assert chart_reading(reader, None, with_photo, profile) is None
    assert chart_reading(reader, tmp_path, without_photo, profile) is None
    assert chart_reading(reader, tmp_path, with_photo, profile) is not None  # a missing file reads as an unread chart, not None


def test_source_chart_profile_and_engine_compose_over_a_real_photo(tmp_path: Path) -> None:
    """The fixture export's first message carries photo_5759; its axis crop stands in for the photo under the export's name."""
    from PIL import Image

    photos = tmp_path / "photos"
    photos.mkdir()
    with Image.open(FIXTURE_EXPORT.parent / "chart_axis" / "photo_5759_axis.png") as crop:
        crop.convert("RGB").save(photos / "photo_5759@05-01-2026_20-21-32.jpg", quality=95)
    settings = AnalystSettings()
    profile = select_profile(settings)
    reader = select_chart_reader(settings)
    assert reader is not None
    engine = DealEngine()
    source = select_source(settings, export_dir=FIXTURE_EXPORT)
    observations = list(source.observe())
    window = MessageWindow(frozenset(observation.message_id for observation in observations))

    results: list[Result] = []
    for observation in observations:
        results.extend(engine.apply(profile.interpret(observation, window, chart_reading(reader, tmp_path, observation, profile))))

    first = dicts(results)[0]
    assert first["deal"] == "1000pepe_l_25" and first["execution"] == "limit"
    assert [(level["price"], level["source"]) for level in first["levels"]] == [("0.006244", "chart")]  # type: ignore[index]
    assert [(take["price"], take["source"]) for take in first["takes"]] == [("0.008815", "chart")]  # type: ignore[index]
    assert first["stop"] == {"kind": "candle_close", "price": "0.003720", "source": "chart"}  # type: ignore[index]
    assert first["flags"] == ["U-LEVEL-ON-CHART"]  # type: ignore[index]
    second = dicts(results)[1]
    assert "U-CHART-UNREAD" in second["flags"]  # type: ignore[index]  # photo_5760 is not on disk: its chart is unread, said so


def test_source_profile_and_engine_compose_in_a_few_lines() -> None:
    settings = AnalystSettings()
    profile = select_profile(settings)
    engine = DealEngine()
    source = select_source(settings, export_dir=FIXTURE_EXPORT)
    window = MessageWindow(frozenset(observation.message_id for observation in source.observe()))

    results: list[Result] = []
    for observation in select_source(settings, export_dir=FIXTURE_EXPORT).observe():
        results.extend(engine.apply(profile.interpret(observation, window)))

    # the fixture export's thirteen messages through source → profile → engine
    assert [result.kind for result in results] == [
        "entry",
        "entry_resend",
        "exit",
        "take_change",
        "stop_change",
        "correction",
        "entry",
        "no_signal",
        "no_signal",
        "no_signal",
        "no_signal",
        "entry_resend",
        "exit",
        "exit",
        "no_signal",
    ]
    first = dicts(results)[0]
    assert first["deal"] == "1000pepe_l_25" and first["execution"] == "limit" and first["flags"] == ["U-LEVEL-ON-CHART"]
    correction = next(result for result in results if isinstance(result, CorrectionResult))
    assert correction.amends == 8702 and correction.stop is not None and correction.stop.price == "86230"
