"""MTProto live source tests: fake transport, zero real network.

The fake implements the batch/ack delivery contract in memory (an
un-acked batch is re-served verbatim), so every mapping and retry
behavior is pinned without a wire; the cross-wire parity group
builds the same logical message on the Bot API seam with its own
in-memory fake — no test opens a socket, and no test imports
telethon (the real transport is the next task's).
"""

from __future__ import annotations

import threading
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from analyst.adapters.telegram.bot_api import TelegramLiveSource
from analyst.adapters.telegram.mtproto import (
    MTPROTO_POLL_TIMEOUT,
    MtprotoBatchQueue,
    MtprotoDeletedMessages,
    MtprotoEditedMessage,
    MtprotoEvent,
    MtprotoLiveSource,
    MtprotoNewMessage,
    MtprotoTransportError,
)

CHANNEL_ID = -1001234567890
PHOTO_BYTES = b"\xff\xd8planted-mtproto-jpeg-bytes"
UTC_DATE = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone.utc)


def _new_message(
    message_id: int,
    *,
    chat_id: int = CHANNEL_ID,
    from_name: str | None = "Traders team by Mozart",
    text: str = "Сигнал по 1000PEPE\nОтложка",
    photo_handle: str | None = None,
    reply_to_message_id: int | None = None,
) -> MtprotoNewMessage:
    return MtprotoNewMessage(
        chat_id=chat_id,
        message_id=message_id,
        date=UTC_DATE,
        from_name=from_name,
        text=text,
        photo_handle=photo_handle,
        reply_to_message_id=reply_to_message_id,
    )


def _edited_message(
    message_id: int,
    *,
    chat_id: int = CHANNEL_ID,
    text: str = "Исправил цену",
) -> MtprotoEditedMessage:
    return MtprotoEditedMessage(
        chat_id=chat_id,
        message_id=message_id,
        date=UTC_DATE,
        from_name="Traders team by Mozart",
        text=text,
        photo_handle=None,
        reply_to_message_id=None,
    )


class FakeMtprotoTransport:
    """In-memory MtprotoTransport: the delivery contract itself.

    ``batches`` is a script: each ``poll_events`` call serves the
    next batch and HOLDS it until ``ack`` (an un-acked batch is
    re-served verbatim, exactly the contract the real transport's
    queue implements). ``photos`` maps handles to bytes;
    ``pending_download_errors`` raises one queued error per
    ``download_photo`` call before bytes are served.
    """

    def __init__(self, batches: list[list[MtprotoEvent]] | None = None) -> None:
        self._batches = [list(batch) for batch in (batches or [])]
        self._served: list[MtprotoEvent] | None = None
        self.ack_calls = 0
        self.poll_calls: list[float] = []
        self.download_calls: list[str] = []
        self.photos: dict[str, bytes] = {}
        self.pending_download_errors: list[MtprotoTransportError] = []

    def poll_events(self, timeout: float) -> list[MtprotoEvent]:
        self.poll_calls.append(timeout)
        if self._served is not None:
            return list(self._served)
        batch = self._batches.pop(0) if self._batches else []
        self._served = batch
        return list(batch)

    def download_photo(self, handle: str) -> bytes:
        self.download_calls.append(handle)
        if self.pending_download_errors:
            raise self.pending_download_errors.pop(0)
        return self.photos[handle]

    def ack(self) -> None:
        self.ack_calls += 1
        self._served = None


def test_text_message_field_by_field_mapping(tmp_path: Path) -> None:
    event = _new_message(
        100,
        from_name="Mozart",
        text="Лонг   по\tтекущим\nцена   0.9",
        reply_to_message_id=99,
    )
    transport = FakeMtprotoTransport([[event]])
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, deletions = source.poll()

    assert transport.poll_calls == [MTPROTO_POLL_TIMEOUT]
    assert transport.ack_calls == 1
    assert transport.download_calls == []
    assert deletions == []
    assert len(observations) == 1
    obs = observations[0]
    assert obs.message_id == 100
    observed_time = obs.time
    assert observed_time is not None
    assert observed_time == UTC_DATE
    assert observed_time.utcoffset() == timedelta(0)
    assert obs.from_name == "Mozart"
    assert obs.text == "Лонг по текущим\nцена 0.9"
    assert obs.photo_paths == ()
    assert obs.thumb_paths == ()
    assert obs.edited is False
    assert obs.reply_to_message_id == 99
    assert obs.source_page == "telegram_mtproto"


def test_edited_event_is_flagged(tmp_path: Path) -> None:
    transport = FakeMtprotoTransport(
        [[_new_message(100), _edited_message(100)]]
    )
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, _ = source.poll()

    assert [obs.message_id for obs in observations] == [100, 100]
    assert [obs.edited for obs in observations] == [False, True]


def test_foreign_chat_events_skipped(tmp_path: Path) -> None:
    transport = FakeMtprotoTransport(
        [
            [
                _new_message(100, chat_id=CHANNEL_ID + 1),
                _edited_message(101, chat_id=CHANNEL_ID + 1),
            ]
        ]
    )
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, deletions = source.poll()

    # Foreign-chat events map to nothing, but the batch still
    # succeeded — it was delivered, ack and all.
    assert observations == []
    assert deletions == []
    assert transport.ack_calls == 1


def test_photo_downloaded_saved_and_resolved(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    event = _new_message(100, text="Вход по графику", photo_handle="handle-1")
    transport = FakeMtprotoTransport([[event]])
    transport.photos["handle-1"] = PHOTO_BYTES

    observations, _ = MtprotoLiveSource(transport, CHANNEL_ID, media_dir).poll()

    assert transport.download_calls == ["handle-1"]
    saved = media_dir / f"{CHANNEL_ID}_100_0.jpg"
    assert saved.read_bytes() == PHOTO_BYTES
    obs = observations[0]
    assert obs.photo_paths == (str(saved.resolve()),)
    assert Path(obs.photo_paths[0]).is_absolute()
    assert Path(obs.photo_paths[0]).read_bytes() == PHOTO_BYTES
    assert obs.thumb_paths == ()
    assert transport.ack_calls == 1


def test_download_failure_no_ack_then_batch_reserved(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    event = _new_message(100, photo_handle="handle-1")
    transport = FakeMtprotoTransport([[event]])
    transport.photos["handle-1"] = PHOTO_BYTES
    transport.pending_download_errors.append(
        MtprotoTransportError("download_photo", "network failure")
    )
    source = MtprotoLiveSource(transport, CHANNEL_ID, media_dir)

    with pytest.raises(MtprotoTransportError) as exc_info:
        source.poll()

    # The failure propagates with the operation named, and the batch
    # was NOT acked — the delivery contract's lossless half.
    assert "download_photo" in str(exc_info.value)
    assert transport.ack_calls == 0

    # The fake now serves bytes: the NEXT poll re-serves the SAME
    # batch and succeeds (observations are built fresh per poll —
    # the photo is downloaded again).
    observations, deletions = source.poll()

    assert transport.download_calls == ["handle-1", "handle-1"]
    assert [obs.message_id for obs in observations] == [100]
    assert (media_dir / f"{CHANNEL_ID}_100_0.jpg").read_bytes() == PHOTO_BYTES
    assert deletions == []
    assert transport.ack_calls == 1


def test_deletions_watched_foreign_and_unattributable(
    tmp_path: Path,
) -> None:
    transport = FakeMtprotoTransport(
        [
            [
                MtprotoDeletedMessages(CHANNEL_ID, (100, 101)),
                MtprotoDeletedMessages(CHANNEL_ID + 1, (7,)),
                MtprotoDeletedMessages(None, (9,)),
            ]
        ]
    )
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, deletions = source.poll()

    # Watched-channel deletes surface their ids; a foreign chat's and
    # an unattributable (private-box) delete are skipped honestly.
    assert observations == []
    assert deletions == [100, 101]
    assert transport.ack_calls == 1


def test_mixed_batch_preserves_order(tmp_path: Path) -> None:
    transport = FakeMtprotoTransport(
        [
            [
                _new_message(100),
                MtprotoDeletedMessages(CHANNEL_ID, (50,)),
                _edited_message(101),
            ]
        ]
    )
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, deletions = source.poll()

    assert [obs.message_id for obs in observations] == [100, 101]
    assert [obs.edited for obs in observations] == [False, True]
    assert deletions == [50]
    assert transport.ack_calls == 1


def test_empty_batch_empty_lists_ack_called(tmp_path: Path) -> None:
    transport = FakeMtprotoTransport([])
    source = MtprotoLiveSource(transport, CHANNEL_ID, tmp_path / "media")

    observations, deletions = source.poll()

    # A poll that times out with nothing queued is still a
    # SUCCESSFUL poll: the (empty) batch is acked.
    assert observations == []
    assert deletions == []
    assert transport.ack_calls == 1


def test_cross_wire_parity_with_the_bot_api(tmp_path: Path) -> None:
    # The same logical message on BOTH seams: identical observations
    # except source_page — the neutral-field contract pinned against
    # 012's mapping. Both sides save the photo under the same media
    # dir (same channel, same message id, same bytes), so the
    # absolute resolved paths are identical strings.
    text = "1000PEPE / USDT - 1D\n\nОтложка   по   графику"
    post: dict[str, Any] = {
        "message_id": 100,
        "date": int(UTC_DATE.timestamp()),
        "chat": {"id": CHANNEL_ID, "title": "Traders team"},
        "author_signature": "Traders team by Mozart",
        "text": text,
        "reply_to_message": {"message_id": 99, "chat": {"id": CHANNEL_ID}},
        "photo": [{"file_id": "photo-1", "width": 1280, "height": 800}],
    }
    bot_transport = _FakeBotApiTransport([{"update_id": 10, "channel_post": post}])
    bot_transport.file_paths["photo-1"] = "photos/file_1.jpg"
    bot_transport.file_contents["photos/file_1.jpg"] = PHOTO_BYTES

    bot_obs = TelegramLiveSource(
        bot_transport, CHANNEL_ID, tmp_path / "media"
    ).poll(None)[0][0]

    event = _new_message(
        100,
        from_name="Traders team by Mozart",
        text=text,
        photo_handle="handle-1",
        reply_to_message_id=99,
    )
    mtproto_transport = FakeMtprotoTransport([[event]])
    mtproto_transport.photos["handle-1"] = PHOTO_BYTES

    mtproto_obs = MtprotoLiveSource(
        mtproto_transport, CHANNEL_ID, tmp_path / "media"
    ).poll()[0][0]

    assert mtproto_obs == replace(bot_obs, source_page="telegram_mtproto")
    assert bot_obs.source_page == "telegram_live"
    assert mtproto_obs.source_page == "telegram_mtproto"
    assert len(mtproto_obs.photo_paths) == 1
    assert Path(mtproto_obs.photo_paths[0]).is_absolute()


class _FakeBotApiTransport:
    """In-memory TelegramTransport for the cross-wire parity test."""

    def __init__(self, updates: list[dict[str, Any]]) -> None:
        self._updates = list(updates)
        self.file_paths: dict[str, str] = {}
        self.file_contents: dict[str, bytes] = {}

    def get_updates(
        self, offset: int | None, timeout: int
    ) -> list[dict[str, Any]]:
        updates, self._updates = self._updates, []
        return updates

    def get_file(self, file_id: str) -> str:
        return self.file_paths[file_id]

    def download_file(self, file_path: str) -> bytes:
        return self.file_contents[file_path]


# -- the batch/ack queue (the delivery contract's own units) --------


def test_batch_queue_push_serve_ack_contract() -> None:
    queue = MtprotoBatchQueue()
    first = _new_message(100)
    second = _edited_message(101)
    queue.push(first)
    queue.push(second)

    assert queue.serve(0.0) == [first, second]
    # An un-acked batch is re-served VERBATIM, immediately, without
    # waiting for anything new.
    assert queue.serve(5.0) == [first, second]
    # A push while a batch is served does not extend that batch.
    third = MtprotoDeletedMessages(CHANNEL_ID, (7,))
    queue.push(third)
    assert queue.serve(0.0) == [first, second]
    # ack drops the served batch: the next serve drains the new
    # events instead of waiting.
    queue.ack()
    assert queue.serve(0.0) == [third]
    queue.ack()
    assert queue.serve(0.0) == []


def test_batch_queue_timeout_and_cross_thread_push() -> None:
    queue = MtprotoBatchQueue()

    # A timeout with nothing queued serves nothing.
    assert queue.serve(0.05) == []

    event = _new_message(100)
    pushed = threading.Event()

    def _push() -> None:
        queue.push(event)
        pushed.set()

    # The relay-thread half of the thread-safety contract: a push
    # from another thread wakes a serve that is already waiting.
    thread = threading.Thread(target=_push)
    thread.start()
    try:
        served = queue.serve(5.0)
    finally:
        thread.join()

    assert served == [event]
    assert pushed.is_set()
