"""The live source over a fake transport: Bot API updates as the source reads them into observations.

No network is touched: :class:`~tests.telegram_updates.FakeTransport` hands over canned updates
in the Bot API's own JSON shape, parsed by the same ``parse_update`` the client uses. The tests
read the scripted updates as what is to be processed (``from_backlog``); the tests at the end
cover a fresh start, which confirms what is queued, and the state file that carries the offset
between runs. The last test stands the saved-export reader beside the live source over the same
fixture messages: for the same text, both yield the same observation shape.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from analyst.adapters.telegram import ExportObservationSource
from analyst.adapters.telegram.live import TelegramLiveSource
from analyst.adapters.telegram.live.transport import parse_update
from analyst.domain.channel import SourceObservation
from analyst.ports import (
    SourceObservationProtocol,
    SourceReadError,
    SourceUnavailableError,
)
from analyst.ports.transport import TransportProtocol, Update
from tests.profile_messages import MESSAGES
from tests.settings_support import CHANNEL
from tests.telegram_updates import (
    BOT_CHAT,
    OTHER_CHANNEL,
    PHOTO_BYTES,
    FakeTransport,
    channel_post,
    deletion,
    edited_channel_post,
    foreign_post,
    forwarded_post,
    photo_sizes,
    unix,
)

T8700 = unix(2026, 1, 5, 20, 21, 32)
"""The export's time of message 8700 (``05.01.2026 20:21:32 +06:00``) as the Bot API would give it."""
DAY = 86_400


def utc(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def observe(
    batches: list[list[dict[str, Any] | Update]],
    *,
    files: dict[str, bytes] | None = None,
    limit: int | None = None,
    photo_dir: Path | None = None,
    from_backlog: bool = True,
    state_file: Path | None = None,
) -> tuple[list[SourceObservation], FakeTransport, TelegramLiveSource]:
    """Reads one live source over the fake to the end (with a limit), returning the observations, the fake and the source.

    Without a given limit the limit is the number of canned updates, so the read ends with them
    instead of polling an exhausted fake forever. The scripted updates are read as what is to be
    processed unless the test asks for a fresh start's confirmation (``from_backlog`` off).
    """
    if limit is None:
        limit = sum(len(batch) for batch in batches)
    transport = FakeTransport(batches, files)
    source = TelegramLiveSource(transport, CHANNEL, limit=limit, photo_dir=photo_dir, from_backlog=from_backlog, state_file=state_file)
    observations = list(source.observe())
    return observations, transport, source


# -- the source is the port --------------------------------------------------------------------------------


def test_the_live_source_is_a_source_observation_protocol_and_the_fake_is_a_transport() -> None:
    source = TelegramLiveSource(FakeTransport([]), CHANNEL)
    try:
        assert isinstance(source, SourceObservationProtocol)
        assert isinstance(FakeTransport([]), TransportProtocol)
    finally:
        source.close()


def test_a_channel_post_is_yielded_as_an_observation_with_the_channels_identity() -> None:
    text = MESSAGES[8702].text
    assert text is not None
    observations, transport, _ = observe([[channel_post(1, 8702, text, date=T8700)]])

    assert transport.calls == [(0, 30)]
    assert len(observations) == 1
    post = observations[0]
    assert post.source == "telegram"
    assert post.message_id == 8702
    assert post.time == utc(T8700) and post.time.tzinfo is timezone.utc
    assert post.text == text
    assert post.photo is None and post.media == "none"
    assert post.reply_to is None and post.edited is False and post.deleted is False and post.joined is False


def test_the_offset_advances_past_each_update_and_the_poll_timeout_is_the_long_poll() -> None:
    _, transport, source = observe([[channel_post(5, 1, "a", date=T8700), channel_post(6, 2, "b", date=T8700)], [channel_post(9, 3, "c", date=T8700)]], limit=3)

    assert transport.calls == [(0, 30), (7, 30)]
    assert source.offset == 10


def test_the_source_is_iterated_once() -> None:
    _, _, source = observe([[channel_post(1, 1, "a", date=T8700)]], limit=1)

    with pytest.raises(RuntimeError, match="iterated once"):
        list(source.observe())


def test_a_limit_stops_the_source_after_that_many_updates_even_when_some_were_skipped() -> None:
    """``limit`` counts Bot API updates: a post of another chat is one too, and nothing is yielded for it."""
    observations, transport, _ = observe([[foreign_post(1, 1, "x", date=T8700), channel_post(2, 8702, "a", date=T8700)], [channel_post(3, 8703, "b", date=T8700)]], limit=2)

    assert transport.calls == [(0, 30)]
    assert [observation.message_id for observation in observations] == [8702]


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_below_one_is_refused(limit: int) -> None:
    with pytest.raises(ValueError, match="limit must be at least 1"):
        TelegramLiveSource(FakeTransport([]), CHANNEL, limit=limit)


# -- identity: the channel's own, or unpacked from a forward (O28) ------------------------------------------


def test_a_forwarded_post_takes_the_original_identity_not_the_forwards() -> None:
    """A yesterday's post forwarded into the bot's chat today is observed as yesterday's, under the channel's own id."""
    origin_date = T8700 - 3 * DAY
    observations, _, _ = observe(
        [[forwarded_post(1, origin_message_id=5000, origin_date=origin_date, forward_date=T8700, forward_message_id=42, text="#btc_l_22 - закрыл 2/3 позы")]]
    )

    assert len(observations) == 1
    forwarded = observations[0]
    assert forwarded.message_id == 5000 and forwarded.time == utc(origin_date)
    assert forwarded.text == "#btc_l_22 - закрыл 2/3 позы"


def test_a_forwarded_post_with_a_photo_is_downloaded_like_a_direct_one() -> None:
    observations, transport, _ = observe(
        [[forwarded_post(1, origin_message_id=5001, origin_date=T8700, forward_date=T8700, forward_message_id=43, caption="#a_l_1", photo=photo_sizes("fwd-big", "fwd-unique"))]]
    )

    assert transport.files_requested == ["fwd-big"]
    assert observations[0].message_id == 5001 and observations[0].photo == "5001_fwd-unique.jpg"


@pytest.mark.parametrize(
    "forward",
    [
        forwarded_post(1, origin_message_id=5, origin_date=T8700, forward_date=T8700, forward_message_id=1, text="x", origin_chat=OTHER_CHANNEL),
        forwarded_post(1, origin_message_id=5, origin_date=T8700, forward_date=T8700, forward_message_id=1, text="x", origin_type="user"),
        forwarded_post(1, origin_message_id=5, origin_date=T8700, forward_date=T8700, forward_message_id=1, text="x", origin_type="chat"),
    ],
)
def test_a_forward_from_another_channel_or_a_user_is_skipped(forward: dict[str, Any]) -> None:
    """Only the configured channel's posts are the source's; a ``MessageOriginChat`` names no original message id and cannot be one."""
    observations, _, _ = observe([[forward]], limit=1)

    assert observations == []


def test_a_direct_post_of_the_channel_keeps_its_own_identity_even_when_the_channel_forwarded_it() -> None:
    """A post in the channel itself is the channel's post: a forward origin inside it is not unpacked."""
    raw = channel_post(1, 8702, "#btc_l_22 - closed", date=T8700)
    message = raw["channel_post"]
    assert isinstance(message, dict)
    message["forward_origin"] = {"type": "channel", "date": T8700 - DAY, "chat": {"id": CHANNEL, "type": "channel"}, "message_id": 1111}

    observations, _, _ = observe([[raw]], limit=1)

    assert [(observation.message_id, observation.time) for observation in observations] == [(8702, utc(T8700))]


def test_a_post_of_another_chat_is_skipped_silently() -> None:
    observations, _, _ = observe(
        [[foreign_post(1, 8702, "#btc_l_22 - закрыл", date=T8700), {"update_id": 2, "message": {"message_id": 9, "date": T8700, "chat": {"id": BOT_CHAT, "type": "private"}, "text": "hi bot"}}]],
        limit=2,
    )

    assert observations == []


def test_a_service_message_and_an_update_of_another_type_are_skipped() -> None:
    pinned: dict[str, object] = {"update_id": 1, "channel_post": {"message_id": 8702, "date": T8700, "chat": {"id": CHANNEL, "type": "channel"}, "new_chat_title": "Traders team"}}
    boosted: dict[str, object] = {"update_id": 2, "channel_post": {"message_id": 8703, "date": T8700, "chat": {"id": CHANNEL, "type": "channel"}, "chat_boost": {"boost_id": 1}}}
    member: dict[str, object] = {"update_id": 3, "my_chat_member": {"chat": {"id": CHANNEL}, "from": {"id": 1}}}

    # the client drops the my_chat_member update before the source sees it, so two updates reach the source
    observations, transport, _ = observe([[pinned, boosted, member]], limit=2)

    assert observations == []
    assert transport.calls == [(0, 30)]


def test_an_update_of_a_type_the_source_does_not_poll_for_parses_to_nothing() -> None:
    assert parse_update({"update_id": 1, "callback_query": {"id": "q"}}) is None
    assert parse_update({"message": {"message_id": 1}}) is None  # no update_id
    assert parse_update("not an object") is None


# -- edits, replies, deletes ------------------------------------------------------------------------------


def test_an_edited_post_is_observed_again_with_the_edit_marker_and_the_edit_time() -> None:
    observations, _, _ = observe(
        [
            [
                channel_post(1, 8700, "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25", date=T8700),
                edited_channel_post(2, 8700, "📌 1000PEPE / USDT - 1D\n\nОтложка на 2 СП\n\n#1000pepe_l_25", date=T8700, edit_date=T8700 + 600),
            ]
        ],
        limit=2,
    )

    assert [(observation.message_id, observation.edited, observation.time) for observation in observations] == [
        (8700, False, utc(T8700)),
        (8700, True, utc(T8700 + 600)),
    ]
    assert observations[1].text is not None and "на 2 СП" in observations[1].text


def test_an_edited_post_without_an_edit_date_keeps_its_original_time() -> None:
    raw = channel_post(1, 8700, "x", date=T8700)
    raw["edited_message"] = raw.pop("channel_post")
    raw["edited_message"]["chat"]["id"] = CHANNEL

    observations, _, _ = observe([[raw]], limit=1)

    assert observations[0].edited is True and observations[0].time == utc(T8700)


def test_a_reply_to_the_channels_own_message_carries_its_id() -> None:
    observations, _, _ = observe([[channel_post(1, 8702, "#btc_l_22 - по 97000$ закрыл 2/3 позы", date=T8700), channel_post(2, 8703, "БУ на 86230 имеется ввиду", date=T8700 + 60, reply_to=8702)]], limit=2)

    assert observations[1].reply_to == 8702


def test_a_reply_into_another_chat_is_not_a_relationship_of_the_channel() -> None:
    """A forward in the bot's chat that happens to reply to the owner's own message there: no reply of the channel's."""
    raw = forwarded_post(1, origin_message_id=5000, origin_date=T8700, forward_date=T8700, forward_message_id=42, text="x")
    raw["message"]["reply_to_message"] = {"message_id": 41, "date": T8700, "chat": {"id": BOT_CHAT, "type": "private"}, "text": "the owner's own note"}

    observations, _, _ = observe([[raw]], limit=1)

    assert observations[0].reply_to is None


def test_a_reply_to_a_forward_of_the_channels_post_resolves_to_the_original_id() -> None:
    """A relayed reply: the replied message is itself a forward of the channel's post, so the reply names that post."""
    raw = forwarded_post(1, origin_message_id=5001, origin_date=T8700 + 60, forward_date=T8700 + 61, forward_message_id=43, text="БУ на 86230 имеется ввиду")
    raw["message"]["reply_to_message"] = {
        "message_id": 42,
        "date": T8700,
        "chat": {"id": BOT_CHAT, "type": "private"},
        "forward_origin": {"type": "channel", "date": T8700, "chat": {"id": CHANNEL, "type": "channel"}, "message_id": 5000},
    }

    observations, _, _ = observe([[raw]], limit=1)

    assert observations[0].reply_to == 5000


def test_a_deletion_a_relay_reports_is_a_deleted_observation_with_no_content() -> None:
    """Long polling never delivers one; a relay can, and the source yields the tombstone at the relay's time."""
    observations, _, _ = observe([[deletion(1, 8702, date=T8700 + 90)]], limit=1)

    assert observations == [SourceObservation(source="telegram", message_id=8702, time=utc(T8700 + 90), deleted=True)]


def test_a_deletion_in_another_chat_is_skipped() -> None:
    observations, _, _ = observe([[deletion(1, 8702, date=T8700, chat_id=OTHER_CHANNEL)]], limit=1)

    assert observations == []


def test_an_edit_of_a_post_the_source_never_yielded_keeps_the_posts_own_time() -> None:
    """A restarted process sees only the edit of a 📌 posted an hour earlier: nothing was seen before, so the sighting is at the post's time, not the edit's."""
    observations, _, _ = observe([[edited_channel_post(1, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700 - 3600, edit_date=T8700)]], limit=1)

    assert observations[0].edited is True and observations[0].time == utc(T8700 - 3600)


def test_an_edit_of_a_post_the_backlog_confirmed_is_a_first_sighting_at_the_posts_own_time() -> None:
    """What a fresh start confirmed was never seen: its edit is the first sighting, at the post's time."""
    observations, _, _ = observe(
        [[channel_post(1, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700 - 3600)], [], [edited_channel_post(2, 8700, "📌 x\\n\\nОтложка на 2 СП\\n\\n#1000pepe_l_25", date=T8700 - 3600, edit_date=T8700)]],
        limit=1,
        from_backlog=False,
    )

    assert [(observation.message_id, observation.edited, observation.time) for observation in observations] == [(8700, True, utc(T8700 - 3600))]


def test_the_same_edit_of_an_unseen_post_delivered_twice_reads_the_same_both_times() -> None:
    """A revision is one observation whichever delivery carries it: the first sighting's edit reads at the post's time again when re-delivered, while a later edit of the post reads at its own edit time."""
    first = edited_channel_post(1, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700 - 3600, edit_date=T8700)
    later = edited_channel_post(2, 8700, "📌 x\\n\\nОтложка на 2 СП\\n\\n#1000pepe_l_25", date=T8700 - 3600, edit_date=T8700 + 60)

    observations, _, _ = observe([[first], [first], [later]])

    assert [(observation.edited, observation.time) for observation in observations] == [(True, utc(T8700 - 3600)), (True, utc(T8700 - 3600)), (True, utc(T8700 + 60))]


def test_a_forward_of_a_post_carries_the_posts_own_id_whichever_way_it_arrives() -> None:
    """A direct post and a forward of it are the same message to the source: the same id, so the flow reads them as one."""
    text = "📌 1000PEPE / USDT - 1D\\n\\nОтложка\\n\\n#1000pepe_l_25"
    observations, _, _ = observe(
        [
            [channel_post(1, 8700, text, date=T8700)],
            [forwarded_post(2, origin_message_id=8700, origin_date=T8700, forward_date=T8700 + 5, forward_message_id=42, text=text)],
        ],
        limit=2,
    )

    assert [(observation.message_id, observation.time) for observation in observations] == [(8700, utc(T8700)), (8700, utc(T8700))]


# -- where a run starts: the backlog and the offset -----------------------------------------------------------


def test_a_fresh_start_confirms_the_backlog_and_yields_only_what_arrives_after_it() -> None:
    """Without ``from_backlog`` the first quick poll confirms what the Bot API queued from before; nothing old is emitted as new."""
    observations, transport, source = observe(
        [[channel_post(1, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700 - DAY)], [], [channel_post(2, 8701, "yesterday's, queued since", date=T8700)]],
        limit=1,
        from_backlog=False,
    )

    assert [observation.message_id for observation in observations] == [8701]
    assert transport.calls == [(0, 0), (2, 0), (2, 30)]  # a quick poll for the backlog, a quick poll that finds none left, then the long poll from past it
    assert source.offset == 3


def test_the_backlog_is_confirmed_in_quick_polls_until_none_is_left_and_does_not_count_toward_the_limit() -> None:
    observations, transport, _ = observe(
        [
            [channel_post(1, 1, "old", date=T8700)],
            [channel_post(2, 2, "older still", date=T8700)],
            [],
            [channel_post(3, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700)],
        ],
        limit=1,
        from_backlog=False,
    )

    assert [observation.message_id for observation in observations] == [8700]
    assert transport.calls == [(0, 0), (2, 0), (3, 0), (3, 30)]


def test_a_transport_that_returns_nothing_past_the_offset_while_confirming_is_an_error() -> None:
    with pytest.raises(SourceReadError, match="no update past the offset"):
        observe([[channel_post(1, 1, "old", date=T8700)], [channel_post(1, 1, "old", date=T8700)]], limit=1, from_backlog=False)


def test_from_backlog_yields_what_is_queued_from_the_beginning() -> None:
    observations, transport, source = observe([[channel_post(1, 8700, "📌 x\\n\\n#1000pepe_l_25", date=T8700 - DAY)]], from_backlog=True)

    assert [observation.message_id for observation in observations] == [8700]
    assert transport.calls == [(0, 30)]
    assert source.offset == 2


# -- the state file -------------------------------------------------------------------------------------------


def test_a_state_file_holds_the_offset_after_the_consumer_finished_with_each_update(tmp_path: Path) -> None:
    state = tmp_path / "analyst-offset"

    def source() -> TelegramLiveSource:
        return TelegramLiveSource(
            FakeTransport([[channel_post(1, 8700, "a", date=T8700), channel_post(2, 8701, "b", date=T8700)]]),
            CHANNEL,
            limit=2,
            state_file=state,
            from_backlog=True,
        )

    run = source()
    polls = run.observe()
    assert next(polls).message_id == 8700
    assert not state.exists()  # the consumer has the observation, but has not finished with it: nothing is confirmed yet
    assert next(polls).message_id == 8701
    assert state.read_text(encoding="utf-8") == "2\n"  # resumed past the first: it is finished with, and confirmed
    with pytest.raises(StopIteration):
        next(polls)
    assert state.read_text(encoding="utf-8") == "3\n"
    assert run.offset == 3


def test_a_restart_with_the_state_file_resumes_from_the_offset_without_a_confirmation_or_a_replay(tmp_path: Path) -> None:
    state = tmp_path / "analyst-offset"
    state.write_text("2\n", encoding="utf-8")

    observations, transport, _ = observe([[channel_post(2, 8701, "what was not finished", date=T8700)]], state_file=state, from_backlog=False)

    assert [observation.message_id for observation in observations] == [8701]
    assert transport.calls == [(2, 30)]  # no quick poll: the saved offset already stands past what was confirmed
    assert state.read_text(encoding="utf-8") == "3\n"


def test_from_backlog_ignores_a_saved_offset_and_polls_from_the_beginning(tmp_path: Path) -> None:
    state = tmp_path / "analyst-offset"
    state.write_text("50\n", encoding="utf-8")

    _, transport, _ = observe([[channel_post(1, 8700, "a", date=T8700)]], state_file=state, from_backlog=True)

    assert transport.calls == [(0, 30)]
    assert state.read_text(encoding="utf-8") == "2\n"


def test_without_a_state_file_nothing_is_written(tmp_path: Path) -> None:
    observe([[channel_post(1, 8700, "a", date=T8700)]], photo_dir=tmp_path)

    assert [path.name for path in tmp_path.iterdir()] == []  # only the photo would be, and the post has none


@pytest.mark.parametrize("content", ["", "abc\n", "12 34\n", "-5\n", "1.5\n", "¹²\n"])
def test_a_state_file_that_holds_no_offset_is_refused_by_name(tmp_path: Path, content: str) -> None:
    state = tmp_path / "analyst-offset"
    state.write_text(content, encoding="utf-8")

    with pytest.raises(SourceUnavailableError, match="does not hold an update offset") as exc_info:
        TelegramLiveSource(FakeTransport([]), CHANNEL, state_file=state)

    assert str(state) in str(exc_info.value)


def test_a_state_file_in_a_missing_directory_is_refused_before_anything_is_polled(tmp_path: Path) -> None:
    transport = FakeTransport([])

    with pytest.raises(SourceUnavailableError, match="does not exist"):
        TelegramLiveSource(transport, CHANNEL, state_file=tmp_path / "missing" / "analyst-offset")

    assert transport.calls == []


# -- media -------------------------------------------------------------------------------------------------


def test_a_photo_post_is_downloaded_through_get_file_into_the_run_scoped_directory(tmp_path: Path) -> None:
    observations, transport, _ = observe(
        [[channel_post(1, 8700, None, date=T8700, caption="📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25", photo=photo_sizes("big", "unique"))]],
        photo_dir=tmp_path,
    )
    try:
        post = observations[0]
        assert transport.files_requested == ["big"]  # the largest size, not the thumbnail
        assert post.media == "photo" and post.photo == "8700_unique.jpg"
        assert post.text == "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"  # the caption is the text
        assert (tmp_path / "8700_unique.jpg").read_bytes() == PHOTO_BYTES
    finally:
        pass  # a given directory is the caller's: close() leaves it


def test_a_given_photo_directory_survives_close_and_an_own_one_is_removed() -> None:
    own = TelegramLiveSource(FakeTransport([]), CHANNEL)
    own_dir = own.photo_dir
    assert own_dir.exists()
    own.close()
    assert not own_dir.exists()

    given = Path("/nonexistent-but-never-touched")
    borrowed = TelegramLiveSource(FakeTransport([]), CHANNEL, photo_dir=given)
    borrowed.close()  # nothing is removed that the source did not create


def test_a_message_delivered_again_does_not_download_its_photo_again(tmp_path: Path) -> None:
    """A post delivered again — the same update, an edit, a forward — carrying the same photo, known by its ``file_unique_id``: it carries the photo downloaded the first time. One ``getFile``, not one per delivery."""
    caption = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    observations, transport, _ = observe(
        [
            [channel_post(1, 8700, None, date=T8700, caption=caption, photo=photo_sizes("direct", "unique"))],
            [channel_post(1, 8700, None, date=T8700, caption=caption, photo=photo_sizes("direct", "unique"))],
            [edited_channel_post(2, 8700, None, date=T8700, edit_date=T8700 + 5, caption=caption.replace("Отложка", "Отложка на 2 СП"), photo=photo_sizes("direct", "unique"))],
            [forwarded_post(3, origin_message_id=8700, origin_date=T8700, forward_date=T8700 + 10, forward_message_id=42, caption=caption, photo=photo_sizes("forwarded", "unique"))],
        ],
        photo_dir=tmp_path,
    )

    assert transport.files_requested == ["direct"]  # the first delivery alone downloads: the forward's own file_id is never asked for — the identity is the same
    assert [observation.photo for observation in observations] == ["8700_unique.jpg"] * 4
    assert [observation.media for observation in observations] == ["photo"] * 4
    assert (tmp_path / "8700_unique.jpg").read_bytes() == PHOTO_BYTES


def test_an_edit_that_carries_another_photo_downloads_it_beside_the_original(tmp_path: Path) -> None:
    """The chart replaced on edit: the edit's photo is another file, known by its ``file_unique_id``, so it is downloaded under its own name and the original's file stays."""
    caption = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    observations, transport, _ = observe(
        [
            [channel_post(1, 8700, None, date=T8700, caption=caption, photo=photo_sizes("chart", "chart-1"))],
            [edited_channel_post(2, 8700, None, date=T8700, edit_date=T8700 + 5, caption=caption.replace("Отложка", "Отложка на 2 СП"), photo=photo_sizes("chart-2", "chart-2"))],
        ],
        files={"chart": b"the first chart", "chart-2": b"the replaced chart"},
        photo_dir=tmp_path,
    )

    assert transport.files_requested == ["chart", "chart-2"]  # what the message now carries is downloaded: the edit's own file_id is asked for
    assert [observation.photo for observation in observations] == ["8700_chart-1.jpg", "8700_chart-2.jpg"]
    assert [observation.media for observation in observations] == ["photo", "photo"]
    assert (tmp_path / "8700_chart-1.jpg").read_bytes() == b"the first chart"
    assert (tmp_path / "8700_chart-2.jpg").read_bytes() == b"the replaced chart"


def test_an_edit_that_adds_a_photo_to_a_text_post_downloads_it(tmp_path: Path) -> None:
    """A text post edited to carry a chart: there was no photo to reuse, so the chart is downloaded and the revision reads as a photo."""
    observations, transport, _ = observe(
        [
            [channel_post(1, 8700, "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25", date=T8700)],
            [edited_channel_post(2, 8700, None, date=T8700, edit_date=T8700 + 5, caption="📌 1000PEPE / USDT - 1D\n\nОтложка на 2 СП\n\n#1000pepe_l_25", photo=photo_sizes("chart", "chart-1"))],
        ],
        photo_dir=tmp_path,
    )

    assert transport.files_requested == ["chart"]
    assert [(observation.photo, observation.media) for observation in observations] == [(None, "none"), ("8700_chart-1.jpg", "photo")]
    assert (tmp_path / "8700_chart-1.jpg").read_bytes() == PHOTO_BYTES


def test_a_voice_message_is_observed_as_voice_with_no_text() -> None:
    observations, _, _ = observe([[channel_post(1, 8787, None, date=T8700, voice=True)]], limit=1)

    assert observations[0].media == "voice" and observations[0].text is None and observations[0].photo is None


def test_a_post_with_text_entities_reads_them_as_plain_text() -> None:
    """The Bot API keeps entities as metadata beside plain text: a hashtag already reads ``#tag`` and a line break is ``\\n``."""
    raw = channel_post(1, 8702, "#btc_l_22 - closed\n\nline two", date=T8700)
    raw["channel_post"]["entities"] = [{"type": "hashtag", "offset": 0, "length": 9}, {"type": "bold", "offset": 12, "length": 6}]

    observations, _, _ = observe([[raw]], limit=1)

    assert observations[0].text == "#btc_l_22 - closed\n\nline two"
    assert "<br>" not in (observations[0].text or "")


def test_blank_text_is_no_text() -> None:
    observations, _, _ = observe([[channel_post(1, 8702, "   \n ", date=T8700)]], limit=1)

    assert observations[0].text is None


# -- the same shape as the export reader -------------------------------------------------------------------


def test_the_live_source_yields_the_same_observations_as_the_export_reader_for_the_same_messages(tmp_path: Path) -> None:
    """8700 (photo), 8702 (reply) and 8787 (voice) as the fixture export holds them, posted live: one observation shape."""
    fixture = Path(__file__).parent / "fixtures" / "telegram_export"
    from_export = {observation.message_id: observation for observation in ExportObservationSource(fixture).observe()}
    wanted = [8700, 8702, 8787]
    assert all(message_id in from_export for message_id in wanted)

    batches: list[list[dict[str, Any] | Update]] = []
    for update_id, message_id in enumerate(wanted, start=1):
        exported = from_export[message_id]
        date = int(exported.time.timestamp())
        if exported.media == "voice":
            batches.append([channel_post(update_id, message_id, None, date=date, voice=True)])
        else:
            batches.append(
                [
                    channel_post(
                        update_id,
                        message_id,
                        exported.text,
                        date=date,
                        photo=photo_sizes(f"photo-{message_id}", f"unique-{message_id}") if exported.photo else None,
                        reply_to=exported.reply_to,
                    )
                ]
            )
    live, transport, source = observe(batches, photo_dir=tmp_path, limit=len(wanted))

    assert [observation.message_id for observation in live] == wanted
    for observed, message_id in zip(live, wanted, strict=True):
        exported = from_export[message_id]
        assert observed.source == "telegram" and exported.source == "export"
        assert observed.time == exported.time  # the same instant: the Bot API's UTC, the export's +06:00
        assert observed.text == exported.text
        assert observed.reply_to == exported.reply_to
        assert observed.media == exported.media
        assert observed.edited is False and observed.deleted is False and observed.joined is False
        if exported.photo is not None:
            assert observed.photo is not None and (tmp_path / observed.photo).read_bytes() == PHOTO_BYTES
        else:
            assert observed.photo is None
    assert transport.files_requested == ["photo-8700"]
    source.close()
