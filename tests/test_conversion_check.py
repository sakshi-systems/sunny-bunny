# pyright: reportMissingTypeStubs=false
from pathlib import Path

from native_messages import native_from

from analyst.adapters.telegram import SavedExportReader
from analyst.adapters.telegram.conversion import message_observation
from analyst.domain.channel import AbsentMedia, MessageObservation, Photo, Poll

SAMPLE = (
    Path(__file__).parents[1]
    / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)


def sample_observations() -> list[MessageObservation]:
    reader = SavedExportReader(SAMPLE, channel_id=1234567890)
    return list(reader.observations())


def test_every_sample_message_converts_back_to_its_observation() -> None:
    for item in sample_observations():
        media = item.content.media
        path = media.path if isinstance(media, Photo) else None
        assert message_observation(native_from(item), item.source, path) == item


def test_sample_holds_every_media_kind() -> None:
    media = [item.content.media for item in sample_observations()]
    assert any(isinstance(m, Photo) for m in media)
    assert any(isinstance(m, Poll) for m in media)
    for kind in ("voice message", "video", "file"):
        assert AbsentMedia(kind) in media
