"""The live Telegram source over a fake client (Phase 7): what becomes of a channel post, a reply, a photo,
an edit and a forward; which chat is read; the order of a batch; and a redelivery that yields no duplicate.

The real client's own mapping is ``test_telegram_client.py``; what the observations do to the engine is
``test_live_composition.py``.
"""

from __future__ import annotations

from datetime import UTC, timedelta

import pytest
from telegram_support import (
    DEFAULT_POLL_SECONDS,
    REAL_CHAT,
    T0,
    TEST_CHAT,
    FakeTelegramClient,
    ScriptExhausted,
    TelegramMedia,
    later,
    origin,
    post,
)

from analyst.adapters.telegram import live
from analyst.adapters.telegram.live import (
    FORWARD_ORIGIN_HIDDEN,
    ForwardOrigin,
    LivePhotos,
    LiveTelegramSource,
)
from analyst.domain.channel import MediaReference, SourceObservation
from analyst.ports import SourceObservationProtocol

PHOTO = "AgACAgIAAxkBAAIB-file-photo"
VOICE = "AwACAgIAAxkBAAIB-file-voice"
ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"


def read(source: LiveTelegramSource, count: int | None = None) -> list[SourceObservation]:
    """The observations of a source over a fake whose script runs dry — all of them — or the first
    ``count``; the dry script ends the read."""
    observations: list[SourceObservation] = []
    try:
        for observation in source.observations():
            observations.append(observation)
            if count is not None and len(observations) >= count:
                break
    except ScriptExhausted:
        pass
    return observations


# ---- what a post becomes ------------------------------------------------------------------------------------------


def test_a_plain_post_is_a_message_observation() -> None:
    """A channel post is a ``message`` observation: source ``telegram``, the message id, its send time in
    UTC from the message date, its text — nothing interpreted (OBS-1)."""
    fake = FakeTelegramClient(post(8704, text=ANNOUNCE, at=T0 + timedelta(hours=5)))
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == []
    assert observation == SourceObservation(source="telegram", id=8704, sent_at=T0 + timedelta(hours=5), observed_at=T0 + timedelta(hours=5), text=ANNOUNCE)
    assert observation.kind == "message" and observation.reply_to is None and observation.media == ()
    assert observation.forwarded is False and observation.edited is False and observation.joined is False
    assert observation.context_only is False and observation.markers == ()
    assert observation.sent_at.tzinfo == UTC


def test_a_reply_carries_the_replied_to_id() -> None:
    fake = FakeTelegramClient(post(8713, text="#xmr_l_2 - закрыл 75% позы", reply_to=8707, at=later(10)))
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == [] and observation.id == 8713 and observation.reply_to == 8707


def test_a_photo_post_carries_the_photo_as_a_file_reference() -> None:
    """A photo is a media reference carrying the Bot API's ``file_id`` — a reference, not a read level
    (OBS-6); the composition's chart provider resolves it through the client when a chart is read."""
    fake = FakeTelegramClient(
        post(8704, text=ANNOUNCE, media=(TelegramMedia("photo", PHOTO),),),
        photos={PHOTO: b"\xff\xd8jpeg"},
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == [] and observation.media == (MediaReference(kind="photo", path=PHOTO),)
    assert observation.photos == (MediaReference(kind="photo", path=PHOTO),) and observation.voice is False
    assert fake.fetched == [], "the reference is carried; nothing is fetched until a chart is read"
    assert LivePhotos(fake)(observation.photos[0]) == b"\xff\xd8jpeg" and fake.fetched == [PHOTO]


@pytest.mark.parametrize(
    "reference",
    [MediaReference(kind="photo"), MediaReference(kind="voice", path=VOICE), MediaReference(kind="poll")],
)
def test_a_reference_that_is_no_photo_file_resolves_to_nothing_without_asking_the_client(reference: MediaReference) -> None:
    fake = FakeTelegramClient()

    assert LivePhotos(fake)(reference) is None and fake.fetched == []


def test_an_edited_post_is_an_edit_under_the_same_id_observed_at_the_edit_time() -> None:
    """An edited post is an ``edit`` observation: the same message id, observed at the edit time, with the
    revised text — the earlier revision stays in the stream and nothing is rewritten (OBS-2)."""
    edit_at = later(30)
    fake = FakeTelegramClient(
        (post(8700, text="📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"), post(8700, text="#1000pepe_l_25 - снял отложку", edited_at=edit_at))
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    original, edit, *rest = read(source)

    assert rest == []
    assert original.kind == "message" and original.edited is False
    assert edit.kind == "edit" and edit.id == original.id and edit.sent_at == original.sent_at
    assert edit.observed_at == edit_at and edit.edited is True and edit.edited_at == edit_at
    assert edit.text == "#1000pepe_l_25 - снял отложку" and edit.markers == (), "the edit time is known: no marker"
    assert fake.offsets == [None, 8701], "one batch, confirmed on the poll after it"


def test_an_edited_post_first_seen_as_an_edit_is_still_an_edit() -> None:
    """A post edited while the session was down arrives as an edited one: it is the revision the source
    shows, at the edit time — the original is not invented."""
    fake = FakeTelegramClient(post(8700, text="revised", edited_at=later(1)))
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == [] and observation.kind == "edit" and observation.text == "revised" and observation.observed_at == later(1)


# ---- forwards (O28) -----------------------------------------------------------------------------------------------


def test_a_forwarded_post_takes_its_origin_s_identity_and_time() -> None:
    """A post forwarded from the real channel is unpacked to its origin: the origin's message id is the
    observation's id and the original date its time — a time-honest engine does not treat yesterday's
    signal as today's (O28). The forwarding post's own id and time are not the observation's."""
    forwarded_at = later(24 * 60)
    fake = FakeTelegramClient(
        post(500, update_id=90, at=forwarded_at, text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == []
    assert observation.id == 8704 and observation.sent_at == T0 and observation.observed_at == T0
    assert observation.forwarded is True and observation.kind == "message" and observation.markers == ()
    assert observation.text == ANNOUNCE


def test_an_edit_of_a_forwarded_post_stays_under_the_origin_s_id() -> None:
    edit_at = later(24 * 60 + 5)
    fake = FakeTelegramClient(
        post(500, update_id=90, at=later(24 * 60), text="revised", forward=origin(REAL_CHAT, 8704, T0), edited_at=edit_at)
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == []
    assert observation.id == 8704 and observation.sent_at == T0 and observation.kind == "edit"
    assert observation.observed_at == edit_at and observation.edited_at == edit_at and observation.forwarded is True


def test_a_reply_to_a_forwarded_post_names_the_origin_s_message() -> None:
    """The relationship survives the unpack: a reply to the forwarding post names the origin's message
    id, the id that post's own observation carries."""
    fake = FakeTelegramClient(
        (
            post(500, update_id=90, at=later(24 * 60), text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),
            post(501, update_id=91, at=later(24 * 60 + 1), text="#zen_l_1 - закрыл половину", reply_to=500, reply_origin=origin(REAL_CHAT, 8704, T0)),
            post(502, update_id=92, at=later(24 * 60 + 2), text="#zen_l_1 - стоп в БУ", reply_to=501),
        )
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    forwarded, reply, plain, *rest = read(source)

    assert rest == []
    assert [observation.id for observation in (forwarded, reply, plain)] == [8704, 501, 502]
    assert reply.reply_to == 8704, "the reply's target is the forwarded post, named as its observation is"
    assert plain.reply_to == 501, "a reply to an ordinary post keeps the channel's own id"


@pytest.mark.parametrize(
    "withheld",
    [
        origin(None, None, later(-24 * 60)),
        origin(REAL_CHAT, None, later(-24 * 60)),
        origin(None, 8704, later(-24 * 60)),
    ],
)
def test_a_post_whose_origin_is_withheld_keeps_the_forward_time_and_says_so(withheld: ForwardOrigin) -> None:
    """A hidden user, or an origin without a channel or without a message: the forward keeps its own
    identity and time and carries ``forward_origin_hidden`` — the original's is not borrowed."""
    forwarded_at = later(24 * 60)
    fake = FakeTelegramClient(post(500, update_id=90, at=forwarded_at, text=ANNOUNCE, forward=withheld))
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == []
    assert observation.id == 500 and observation.sent_at == forwarded_at and observation.observed_at == forwarded_at
    assert observation.forwarded is True and observation.markers == (FORWARD_ORIGIN_HIDDEN,)


def test_a_hidden_origin_s_edited_post_is_an_edit_that_still_says_so() -> None:
    edit_at = later(24 * 60 + 3)
    fake = FakeTelegramClient(post(500, update_id=90, at=later(24 * 60), text="revised", forward=origin(None, None, T0), edited_at=edit_at))
    source = LiveTelegramSource(fake, TEST_CHAT)

    (observation, *rest) = read(source)

    assert rest == []
    assert observation.kind == "edit" and observation.id == 500 and observation.sent_at == later(24 * 60) and observation.observed_at == edit_at
    assert observation.markers == (FORWARD_ORIGIN_HIDDEN,)


# ---- which chat is read -------------------------------------------------------------------------------------------


def test_a_post_in_another_chat_is_ignored_and_counted() -> None:
    fake = FakeTelegramClient(
        (
            post(1, update_id=10, text="📌 X / USDT - 1D\n\nС текущих\n\n#x_l_1", chat_id=-999, username="another_channel"),
            post(2, update_id=11, text="a private message to the bot", chat_id=777, username=None),
            post(8704, update_id=12, text=ANNOUNCE),
        )
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.id for observation in observations] == [8704]
    assert source.ignored_updates == 2 and source.duplicate_updates == 0
    assert fake.offsets == [None, 13], "the ignored posts are confirmed with the batch"


@pytest.mark.parametrize("channel", [TEST_CHAT, "@mozart_analyst_test", "@Mozart_Analyst_Test"])
def test_the_channel_is_selected_by_its_numeric_id_or_by_its_username(channel: int | str) -> None:
    fake = FakeTelegramClient((post(8704, text=ANNOUNCE), post(1, text="elsewhere", chat_id=-999, username="another_channel")))
    source = LiveTelegramSource(fake, channel)

    observations = read(source)

    assert [observation.id for observation in observations] == [8704] and source.ignored_updates == 1


# ---- order and redelivery -----------------------------------------------------------------------------------------


def test_each_batch_is_emitted_in_original_order_a_forward_by_its_origin_time() -> None:
    """A batch is emitted by observed time, ties by message id: a forward carries its origin's time and
    can precede the posts delivered beside it; an edit is ordered by its edit time (OBS-4)."""
    fake = FakeTelegramClient(
        (
            post(600, update_id=20, at=later(24 * 60 + 2), text="📌 Y / USDT - 1D\n\nС текущих\n\n#y_l_1"),
            post(601, update_id=21, at=later(24 * 60 + 3), text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),
            post(600, update_id=22, at=later(24 * 60 + 2), text="#y_l_1 - закрыл половину", edited_at=later(24 * 60 + 2)),
            post(602, update_id=23, at=later(24 * 60 + 1), text="#y_l_1 - стоп в БУ"),
        )
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [(observation.id, observation.kind) for observation in observations] == [
        (8704, "message"),  # yesterday's origin time, forwarded today: first
        (602, "message"),
        (600, "message"),
        (600, "edit"),  # the edit shares its instant with the original: ties by message id keep the original first
    ]
    assert [(observation.sent_at, observation.observed_at) for observation in observations[2:]] == [
        (later(24 * 60 + 2), later(24 * 60 + 2)),
        (later(24 * 60 + 2), later(24 * 60 + 2)),
    ]


def test_a_later_batch_is_never_reordered_behind_an_earlier_one() -> None:
    """What an earlier batch delivered stands: a forward arriving after later posts is emitted when it
    arrives, at its own time — nothing already delivered is revised."""
    fake = FakeTelegramClient(
        (post(700, update_id=30, at=later(24 * 60), text="📌 Y / USDT - 1D\n\nС текущих\n\n#y_l_1"),),
        (post(701, update_id=31, at=later(24 * 60 + 1), text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),),
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.id for observation in observations] == [700, 8704]


def test_a_reconnect_that_delivers_the_same_update_again_yields_no_duplicate() -> None:
    """The same update delivered twice — a reconnect — is one observation: identity is the channel, the
    message id and the observed time, and a delivery showing the same content again yields nothing."""
    first = post(8704, update_id=40, text=ANNOUNCE)
    second = post(8713, update_id=41, text="#xmr_l_2 - закрыл 75% позы", at=later(10))
    redelivered = post(8704, update_id=52, text=ANNOUNCE)  # Telegram gives a redelivery its own update id
    fake = FakeTelegramClient((first,), (redelivered, second), (first, second))
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.id for observation in observations] == [8704, 8713]
    assert source.duplicate_updates == 3 and source.ignored_updates == 0
    assert fake.offsets == [None, 41, 53, 42], "each batch is confirmed once every post in it was offered"


def test_a_second_edit_inside_the_same_second_is_another_revision_not_a_duplicate() -> None:
    """The Bot API stamps an edit to the second: two edits in one second share channel, message id and
    observed time — their content tells the revision from the redelivery."""
    same_second = later(5)
    fake = FakeTelegramClient(
        (
            post(900, update_id=60, text="#x_l_1 - закрыл треть", edited_at=same_second),
            post(900, update_id=61, text="#x_l_1 - закрыл половину", edited_at=same_second),
            post(900, update_id=62, text="#x_l_1 - закрыл половину", edited_at=same_second),
        )
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.text for observation in observations] == ["#x_l_1 - закрыл треть", "#x_l_1 - закрыл половину"]
    assert source.duplicate_updates == 1


def test_two_forwards_of_one_origin_message_are_one_observation() -> None:
    """The origin message is one message: forwarding it twice into the channel does not make a second
    source observation of it."""
    fake = FakeTelegramClient(
        (
            post(500, update_id=70, at=later(24 * 60), text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),
            post(501, update_id=71, at=later(24 * 60 + 1), text=ANNOUNCE, forward=origin(REAL_CHAT, 8704, T0)),
        )
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.id for observation in observations] == [8704] and source.duplicate_updates == 1


def test_an_interrupted_batch_stays_unconfirmed() -> None:
    """The offset confirms a batch only once every post in it was offered: a loop that stops inside a
    batch leaves it for Telegram to deliver again to the next session."""
    fake = FakeTelegramClient(
        (post(1, update_id=10, text="first"), post(2, update_id=11, text="second")),
        (post(3, update_id=12, text="third"),),
    )
    source = LiveTelegramSource(fake, TEST_CHAT)
    stream = source.observations()

    assert next(stream).id == 1 and fake.offsets == [None], "the second post of the batch is not offered yet: nothing is confirmed"
    assert next(stream).id == 2
    assert next(stream).id == 3 and fake.offsets == [None, 12]


def test_what_the_source_remembers_of_what_it_delivered_stays_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    """A long session keeps the memory of what it delivered within bounds: only the most recent
    observations are remembered, and a redelivery older than those arrives as new."""
    monkeypatch.setattr(live, "REMEMBERED_OBSERVATIONS", 3)
    first = post(1, update_id=10, text="first")
    fake = FakeTelegramClient((first,), *(post(number, update_id=10 + number, at=later(number), text="later") for number in range(2, 6)), (first,))
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [observation.id for observation in observations] == [1, 2, 3, 4, 5, 1]
    assert source.duplicate_updates == 0


def test_the_poll_holds_the_connection_for_the_default_long_poll() -> None:
    fake = FakeTelegramClient(post(1, update_id=10, text="first"))
    read(LiveTelegramSource(fake, TEST_CHAT))

    assert fake.calls == [(None, DEFAULT_POLL_SECONDS), (11, DEFAULT_POLL_SECONDS)]


def test_an_album_arrives_as_one_post_per_photo() -> None:
    """The Bot API delivers an album as a media group, one post per photo: each is its own observation,
    where the export shows one message holding several photo references (OBS-6)."""
    fake = FakeTelegramClient(
        (post(10, update_id=1, text=ANNOUNCE, media=(TelegramMedia("photo", "a"),)), post(11, update_id=2, text="", media=(TelegramMedia("photo", "b"),)))
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    observations = read(source)

    assert [(observation.id, [reference.path for reference in observation.photos]) for observation in observations] == [(10, ["a"]), (11, ["b"])]


# ---- the port and the client's life --------------------------------------------------------------------------------


def test_the_source_satisfies_the_intake_port() -> None:
    source: SourceObservationProtocol = LiveTelegramSource(FakeTelegramClient(), TEST_CHAT)

    assert callable(source.observations)


def test_close_closes_the_client_and_the_source_reads_no_further() -> None:
    fake = FakeTelegramClient(block_when_idle=True)
    source = LiveTelegramSource(fake, TEST_CHAT)

    source.close()

    assert fake.closed is True
    assert read(source) == [], "a closed fake ends its idle poll instead of blocking: nothing more is delivered"


def test_the_media_of_other_kinds_are_recorded_with_their_kind() -> None:
    fake = FakeTelegramClient(
        post(8787, media=(TelegramMedia("voice", VOICE),)),
        post(9000, media=(TelegramMedia("poll"),)),
        post(9001, media=(TelegramMedia("file", "doc"), TelegramMedia("video", "clip"))),
    )
    source = LiveTelegramSource(fake, TEST_CHAT)

    voice, poll, files, *rest = read(source)

    assert rest == []
    assert voice.voice is True and voice.photos == ()
    assert poll.media == (MediaReference(kind="poll"),)
    assert files.media == (MediaReference(kind="file", path="doc"), MediaReference(kind="video", path="clip"))
