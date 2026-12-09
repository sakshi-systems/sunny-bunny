"""The saved-export reader and the window read on the canonical export (``reference/`` is test input only).

The counts and the fidelity examples are the task's acceptance criteria; the window anchors were
derived from the export independently of the reader (a regex pass over the date titles).
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from analyst.adapters.telegram.export import ExportReader
from analyst.app.flow import observation_window
from analyst.domain.channel import SourceObservation
from analyst.ports import SourceObservationProtocol

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "reference/telegram-signals/ChatExport_2026-11-02_sample"
SINCE = datetime(2026, 4, 17, tzinfo=UTC)
UNTIL = datetime(2026, 4, 18, tzinfo=UTC)


@pytest.fixture(scope="module")
def reader() -> ExportReader:
    assert EXPORT.is_dir(), f"the canonical export is missing at {EXPORT}"
    return ExportReader(EXPORT)


@pytest.fixture(scope="module")
def observations(reader: ExportReader) -> list[SourceObservation]:
    return list(reader.observations())


def by_id(observations: list[SourceObservation], message_id: int) -> SourceObservation:
    return next(observation for observation in observations if observation.id == message_id)


def test_the_export_reader_satisfies_the_intake_port(reader: ExportReader) -> None:
    source: SourceObservationProtocol = reader
    assert isinstance(source.observations(), Iterator)


def test_canonical_counts(observations: list[SourceObservation], reader: ExportReader) -> None:
    assert [page.name for page in reader.pages()] == ["messages8.html", "messages9.html"]
    assert len(observations) == 576
    assert sum(1 for o in observations if o.id <= 8905) == 195  # messages8.html
    assert sum(1 for o in observations if o.id >= 8906) == 381  # messages9.html
    assert sum(1 for o in observations if len(o.photos) == 1) == 470
    assert not any(len(o.photos) > 1 for o in observations)  # no album (OBS-6)
    assert sum(1 for o in observations if o.reply_to is not None) == 330
    assert sum(1 for o in observations if o.edited) == 0
    assert sum(1 for o in observations if o.kind == "delete") == 0
    assert sorted(o.id for o in observations if o.voice) == [8787, 9284]
    assert all(by_id(observations, message_id).text == "" for message_id in (8787, 9284))


def test_observations_are_in_chronological_order_with_unique_ids(observations: list[SourceObservation]) -> None:
    times = [o.sent_at for o in observations]
    assert times == sorted(times)
    ids = [o.id for o in observations]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)


def test_every_observation_is_a_message_revision_as_the_source_shows_it(observations: list[SourceObservation]) -> None:
    assert all(o.source == "export" and o.kind == "message" for o in observations)
    assert all(o.observed_at == o.sent_at for o in observations)
    assert all(o.sent_at.tzinfo == UTC and o.sent_at.microsecond == 0 for o in observations)
    assert all(o.markers == () for o in observations)  # no edit, no missing photo file, nothing interpolated
    assert not any(o.forwarded for o in observations)
    assert sum(1 for o in observations if o.joined) == 350


def test_service_blocks_never_become_observations(observations: list[SourceObservation]) -> None:
    ids = {o.id for o in observations}
    assert all(message_id > 0 for message_id in ids)  # date separators carry negative ids
    assert {9279, 9290}.isdisjoint(ids)  # the pin notices carry positive ids and are service blocks


def test_message_8700_announce_with_photo(observations: list[SourceObservation]) -> None:
    first = observations[0]
    assert first.id == 8700
    assert first.sent_at == datetime(2026, 1, 5, 14, 21, 32, tzinfo=UTC)
    assert first.text == "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    assert first.text.split("\n") == ["📌 1000PEPE / USDT - 1D", "", "Отложка", "", "#1000pepe_l_25"]
    assert first.photos[0].path == "photos/photo_5759@05-01-2026_20-21-32.jpg"
    assert first.reply_to is None and first.joined is False


def test_message_8701_replies_to_8700_without_joining(observations: list[SourceObservation]) -> None:
    reply = by_id(observations, 8701)
    assert reply.reply_to == 8700
    assert reply.text == "#1000pepe_l_25 - поменял отложку"
    assert reply.joined is False


def test_cross_page_reply_8906_to_8898(observations: list[SourceObservation]) -> None:
    assert by_id(observations, 8906).reply_to == 8898
    assert by_id(observations, 8898).reply_to == 8890


def test_message_8742_is_joined(observations: list[SourceObservation]) -> None:
    joined = by_id(observations, 8742)
    assert joined.joined is True
    assert joined.text == "📌 BTC / USDT - 1D\n\nНовая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23"
    assert joined.photos[0].path == "photos/photo_5793@25-01-2026_23-57-56.jpg"


def test_reply_targets_before_the_export_are_carried(observations: list[SourceObservation]) -> None:
    ids = {o.id for o in observations}
    assert by_id(observations, 8702).reply_to == 8682 and 8682 not in ids  # OBS-7, LEDGER-8
    assert by_id(observations, 8774).reply_to == 8683 and 8683 not in ids
    assert by_id(observations, 8702).text == "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\nНа остаток тейк на 103890$\n\nСтоп в БУ"


def test_repeated_posts_reference_the_same_photo_file(observations: list[SourceObservation]) -> None:
    for first_id, second_id in ((8865, 8866), (8896, 8897), (8909, 8910), (9008, 9009)):  # OBS-6, NOSIG-4
        first, second = by_id(observations, first_id), by_id(observations, second_id)
        assert first.text == second.text and first.photos == second.photos and len(second.photos) == 1
        assert first.sent_at <= second.sent_at and first_id < second_id  # ties by message id (OBS-4)


def test_voice_file_video_and_poll_media(observations: list[SourceObservation]) -> None:
    assert by_id(observations, 8787).media[0].kind == "voice"
    assert by_id(observations, 9284).media[0].kind == "voice"
    assert by_id(observations, 9281).media[0].kind == "file"
    assert by_id(observations, 9282).media[0].kind == "video"
    assert by_id(observations, 9285).media[0].kind == "poll"
    assert by_id(observations, 9285).text == "Сначала прослушайте аудио-сообщение выше"


def test_every_photo_reference_points_at_a_file_in_the_export(observations: list[SourceObservation]) -> None:
    photos = [reference.path for observation in observations for reference in observation.photos]
    assert len(photos) == 470 and len(set(photos)) == 466
    assert all((EXPORT / path).is_file() for path in photos if path is not None)


def test_window_read_supplies_the_context_then_the_window(reader: ExportReader) -> None:
    window = list(observation_window(reader, SINCE, UNTIL))
    context, inside = window[:213], window[213:]
    assert len(window) == 242 and len(inside) == 29
    assert all(o.context_only for o in context) and not any(o.context_only for o in inside)
    assert (context[0].id, context[-1].id) == (8700, 8923)
    assert (inside[0].id, inside[-1].id) == (8924, 8952)
    assert all(o.sent_at < SINCE for o in context)
    assert all(SINCE <= o.sent_at < UNTIL for o in inside)
    ids = [o.id for o in window]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
    times = [o.sent_at for o in window]
    assert times == sorted(times)
    assert inside[-1].sent_at == datetime(2026, 4, 17, 17, 24, 8, tzinfo=UTC)


def test_window_read_without_context_and_open_ended(reader: ExportReader) -> None:
    assert [o.id for o in observation_window(reader, SINCE, UNTIL, context=False)] == list(range(8924, 8953))
    assert not any(o.context_only for o in observation_window(reader, SINCE, UNTIL, context=False))
    until_only = list(observation_window(reader, datetime.min.replace(tzinfo=UTC), UNTIL, context=False))
    assert len(until_only) == 213 + 29 and until_only[-1].id == 8952
    since_only = list(observation_window(reader, UNTIL, datetime.max.replace(tzinfo=UTC)))
    assert sum(1 for o in since_only if o.context_only) == 213 + 29  # the whole earlier export is context
    assert len(since_only) == 576 and since_only[213 + 29].id == 8953
