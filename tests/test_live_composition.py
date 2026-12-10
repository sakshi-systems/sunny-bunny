"""What the composition selects for a live run (Phase 7), and the composition test the brief names: the
export and the live sources feed the same pipeline type, and a fake live source driving the engine yields
the same results as the export reader for equivalent observations — the whole export, charts off and
charts on over the replayed OCR, and the smoke's three probes.

No network: the client is scripted, and the OCR is a replay of recorded readings.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from datetime import timedelta
from typing import Any, Literal

import pytest
from mozart_support import EMPTY, EXPORT, ROOT, message
from pydantic import SecretStr
from telegram_support import (
    REAL_CHAT,
    T0,
    TEST_CHAT,
    TOKEN,
    FakeTelegramClient,
    ScriptExhausted,
    TelegramMedia,
    origin,
    post,
)

from analyst.adapters.ocr.chart import ChartExtractor
from analyst.adapters.ocr.rapidocr import FakeImageText
from analyst.adapters.output.json import json_line
from analyst.adapters.telegram.export import ExportReader
from analyst.adapters.telegram.live import (
    ALLOWED_UPDATES,
    LivePhotos,
    LiveTelegramSource,
    TelegramClientError,
)
from analyst.app import composition
from analyst.app.composition import CompositionError, compose
from analyst.app.pipeline import SignalPipeline
from analyst.config import AnalystSettings
from analyst.domain.channel import (
    FORWARD_ORIGIN_HIDDEN,
    MediaReference,
    SourceObservation,
)
from analyst.domain.signals.results import NoSignal, Result, SignalResult
from analyst.ports import SourceObservationProtocol
from analyst.profiles.mozart import MozartProfile

REPLAY = ROOT / "tests" / "fixtures" / "ocr" / "export_readings.json.gz"
ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
PROBES = (8704, 8713, 8920)
"""The three messages of the live smoke: an announce from the market, a take, a retraction."""


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.startswith("ANALYST_"):
            monkeypatch.delenv(name)


def live_settings(**overrides: Any) -> AnalystSettings:
    settings = AnalystSettings(source_mode="telegram", channel_id=TEST_CHAT, telegram_bot_token=SecretStr(TOKEN), charts="off")
    return settings if not overrides else settings.model_copy(update=overrides)


def actions(results: Sequence[Result]) -> list[str]:
    return [result.action if isinstance(result, SignalResult) else result.kind for result in results]


def drain(source: SourceObservationProtocol) -> list[SourceObservation]:
    """Everything a live source over a scripted client supplies, until the script runs dry."""
    observations: list[SourceObservation] = []
    try:
        for observation in source.observations():
            observations.append(observation)
    except ScriptExhausted:
        pass
    return observations


def lines(results: Sequence[Result], source: str) -> list[str]:
    """Results as the output adapter projects them, the source named as the export's: the source name is
    the one difference between a live result and its export twin — in the event id and the reference."""
    return [json_line(result).replace(f'"{source}:', '"export:').replace(f'"source":"{source}"', '"source":"export"') for result in results]


class Scripted:
    """``ImageTextProtocol`` over one scripted reading: the extractor runs for real, the models never load."""

    def __init__(self) -> None:
        self.calls = 0

    def read_text(self, image: bytes, *, region: tuple[int, int, int, int] | None = None) -> tuple[Any, ...]:
        self.calls += 1
        return ()


# ---- what compose selects -----------------------------------------------------------------------------------------


def test_compose_in_telegram_mode_selects_the_live_source_the_profile_and_the_chart_extractor_over_the_client() -> None:
    """Telegram mode composes the live source over the client, the first channel's profile, and the chart
    extractor — resolving a photo through the client, where the export resolves it under its directory."""
    fake = FakeTelegramClient()
    pipeline = compose(live_settings(charts="on"), telegram_client=fake, image_text=Scripted())

    assert pipeline.source is not None and callable(pipeline.source.observations)
    assert isinstance(pipeline.profile, MozartProfile)
    assert pipeline.charts is not None and isinstance(pipeline.charts.provider, ChartExtractor)
    assert pipeline.charts.images == 0 and pipeline.state is None
    # A reference the client cannot give is unreadable evidence, never an exception (the provider's contract).
    evidence = pipeline.charts.extract(MediaReference(kind="photo", path="no-such-file"))
    assert evidence.markers == ("image_unreadable",) and fake.fetched == ["no-such-file"]
    assert pipeline.charts.images == 1


class Refusing(FakeTelegramClient):
    """A client whose every photo fetch ends with the failure it was given."""

    def __init__(self, failure: TelegramClientError, *batches: Any) -> None:
        super().__init__(*batches)
        self.failure = failure

    def photo(self, file_id: str) -> bytes | None:
        self.fetched.append(file_id)
        raise self.failure


REFUSED = TelegramClientError("Forbidden: the file is not available")
GONE = TelegramClientError("NetworkError: connection reset", transient=True)
ANNOUNCE_WITH_PHOTO = post(8704, update_id=10, at=T0, text=ANNOUNCE, media=(TelegramMedia("photo", "file-a"),))
TAKE = post(8705, update_id=11, at=T0 + timedelta(minutes=1), text="#zen_l_1 - закрыл половину", reply_to=8704)


def test_a_photo_the_bot_api_refuses_for_good_leaves_its_chart_unread_and_the_session_reads_on() -> None:
    """A final error on one photo is that photo's: the chart stays unread — the levels unresolved with
    their marker, said on the result — and the next message is read and acted on as if nothing happened.
    One photo is no reason to end a session. The read is counted unread, and the cause is kept on the
    loader."""
    fake = Refusing(REFUSED, (ANNOUNCE_WITH_PHOTO, TAKE))
    live = compose(live_settings(charts="on"), telegram_client=fake, image_text=Scripted())
    assert live.source is not None

    results = live.run(drain(live.source))

    assert actions(results) == ["entry_market", "take"] and fake.fetched == ["file-a"]
    (entry, take) = results
    assert isinstance(entry, SignalResult) and isinstance(take, SignalResult)
    assert all(level.price is None for level in entry.levels) and "level_unresolved_chart" in entry.markers
    assert take.deal == entry.deal == "zen_l_1"
    assert live.charts is not None and (live.charts.images, live.charts.unread) == (1, 1)
    loader = live.charts.provider._loader  # type: ignore[attr-defined]  # noqa: SLF001 — the composition's own loader
    assert isinstance(loader, LivePhotos) and loader.undelivered == [("file-a", str(REFUSED))]


def test_a_photo_the_network_fails_to_deliver_is_read_from_its_text_and_the_chart_kept_unread() -> None:
    """The setter's decision on the Phase 7 review's open point 2: a failure of the photo fetch that
    outlasts the client's bounded retries — the network gone — is not a lost message. The observation is
    still interpreted from its text: the deal is born from the announce's words and the next message
    acts on it, the chart's levels stay unresolved with their marker as with charts off, and the read
    is counted unread — which is what the live loop logs as important (``app.live``). The retries stay
    the client's own and are not repeated here."""
    fake = Refusing(GONE, (ANNOUNCE_WITH_PHOTO, TAKE))
    live = compose(live_settings(charts="on"), telegram_client=fake, image_text=Scripted())
    assert live.source is not None

    results = live.run(drain(live.source))

    assert actions(results) == ["entry_market", "take"] and fake.fetched == ["file-a"]
    (entry, take) = results
    assert isinstance(entry, SignalResult) and isinstance(take, SignalResult)
    assert take.deal == entry.deal == "zen_l_1", "the announce's text births the deal; nothing is unborn"
    assert all(level.price is None for level in entry.levels) and "level_unresolved_chart" in entry.markers
    assert "not read" not in " ".join(entry.notes) and "message_not_processed" not in entry.markers
    assert live.charts is not None and (live.charts.images, live.charts.unread) == (1, 1)
    loader = live.charts.provider._loader  # type: ignore[attr-defined]  # noqa: SLF001 — the composition's own loader
    assert isinstance(loader, LivePhotos) and loader.undelivered == [("file-a", str(GONE))]


def test_the_live_loader_hands_over_the_bytes_or_nothing_and_never_raises() -> None:
    """``LivePhotos`` alone: a reference that is no photo or names no file asks the client for nothing; a
    delivered photo is its bytes; a failed fetch is nothing with the cause kept, transient or final."""
    delivered = b"jpeg-bytes"
    fake = FakeTelegramClient(photos={"file-ok": delivered})

    class Refusing(FakeTelegramClient):
        def photo(self, file_id: str) -> bytes | None:
            self.fetched.append(file_id)
            raise GONE

    refusing = Refusing()
    loader = LivePhotos(refusing)
    assert loader(MediaReference(kind="photo", path=None)) is None and refusing.fetched == [], "no file named: the client is asked for nothing"
    assert loader(MediaReference(kind="photo", path="file-a")) is None and loader.undelivered == [("file-a", str(GONE))]
    assert LivePhotos(fake)(MediaReference(kind="photo", path="file-ok")) == delivered


def test_compose_in_telegram_mode_with_charts_off_builds_no_provider() -> None:
    """``ANALYST_CHARTS=off`` in a live run, as in an export one: no chart provider, every level the text
    leaves to the chart unresolved with its marker (O8, UNC-1)."""
    pipeline = compose(live_settings(charts="off"), telegram_client=FakeTelegramClient())

    assert pipeline.charts is None
    (announce, *rest) = pipeline.profile.interpret(message(ANNOUNCE, source="telegram"), EMPTY)
    assert rest == [] and all(level.price is None for level in announce.levels) and "level_unresolved_chart" in announce.markers  # type: ignore[attr-defined]


def test_the_real_client_is_built_in_telegram_mode_and_nowhere_else(monkeypatch: pytest.MonkeyPatch) -> None:
    """``BotApiTelegramClient`` is constructed by the composition in telegram mode — from the token, the
    one read of it — and in no other case: not for the export, not when a client is handed in."""
    built: list[str] = []

    class Spy:
        def __init__(self, token: str, **options: Any) -> None:
            built.append(token)
            raise RuntimeError("a stub stands in for the real client: it is never built in a test")

    monkeypatch.setattr(composition, "BotApiTelegramClient", Spy)

    compose(AnalystSettings(export_path=EXPORT, charts="off"), image_text=Scripted())
    assert built == [], "the export composition never builds the live client"

    with pytest.raises(RuntimeError, match="stub"):
        compose(live_settings(), image_text=Scripted())
    assert built == [TOKEN], "telegram mode builds the real client, and hands it the token alone"

    compose(live_settings(), telegram_client=FakeTelegramClient())
    assert built == [TOKEN], "a client handed in is the one used: the real one is not built beside it"


def test_a_copy_that_skipped_the_validator_is_refused() -> None:
    """``model_copy`` runs no validator: settings put in telegram mode that way hold neither the channel
    nor the token, and the composition says so instead of building a client with nothing."""
    with pytest.raises(CompositionError) as raised:
        compose(AnalystSettings().model_copy(update={"source_mode": "telegram"}))

    assert "ANALYST_TELEGRAM_BOT_TOKEN" in str(raised.value) and "ANALYST_CHANNEL_ID" in str(raised.value)


def test_the_real_client_is_what_the_live_composition_builds() -> None:
    """With no client handed in, the composition builds ``BotApiTelegramClient`` — the real client over
    the Bot API — and nothing else does: a fresh process composes live and reports what its source reads
    through. Constructing and closing the real client opens no connection."""
    program = """
import json
from analyst.adapters.telegram.live import BotApiTelegramClient
from analyst.app.composition import compose
from analyst.config import AnalystSettings
pipeline = compose(AnalystSettings(source_mode="telegram", channel_id=-100123, telegram_bot_token="1:abc", charts="off"))
source = pipeline.source
client = source._client
client.close()
print(json.dumps([type(source).__name__, isinstance(client, BotApiTelegramClient)]))
"""
    completed = subprocess.run([sys.executable, "-c", program], cwd=ROOT, capture_output=True, text=True, check=False, timeout=180)

    assert completed.returncode == 0, completed.stderr[-2000:]
    assert json.loads(completed.stdout.strip().splitlines()[-1]) == ["LiveTelegramSource", True]


def test_the_export_and_the_live_sources_feed_the_same_pipeline_type() -> None:
    """Both adapters implement the intake port and feed one pipeline type: the same profile class, the
    same fold, whichever source the composition selected (architecture: a source choice is resolved once)."""
    export = compose(AnalystSettings(export_path=EXPORT, charts="off"))
    live = compose(live_settings(), telegram_client=FakeTelegramClient())

    assert type(export) is type(live) is SignalPipeline
    assert type(export.profile) is type(live.profile) is MozartProfile
    assert export.source is not None and live.source is not None
    assert callable(export.source.observations) and callable(live.source.observations)
    from_live = export.live().step(message(ANNOUNCE, source="telegram"))
    from_export = export.live().step(message(ANNOUNCE))
    assert actions(from_live) == actions(from_export) == ["entry_market"]
    assert (from_live[0].event_id, from_export[0].event_id) == ("telegram:1#0", "export:1#0")


# ---- the composition test: a fake live source yields what the export reader yields ---------------------------------


def as_delivered(observation: SourceObservation, **options: Any) -> Any:
    """An export observation as the Bot API would deliver it to the test channel: a channel post with the
    same id, time, text, reply link and media — a photo as a file reference under its export path, whose
    bytes the scripted client holds. ``options`` place it otherwise: ``at`` a later delivery, ``forward``
    from its origin."""
    options.setdefault("at", observation.sent_at)
    return post(
        observation.id,
        text=observation.text,
        media=tuple(TelegramMedia(reference.kind, reference.path) for reference in observation.media),
        reply_to=observation.reply_to,
        **options,
    )


def scripted_delivery(observations: Sequence[SourceObservation]) -> FakeTelegramClient:
    return FakeTelegramClient(
        tuple(as_delivered(observation) for observation in observations),
        photos={
            reference.path: (EXPORT / reference.path).read_bytes()
            for observation in observations
            for reference in observation.photos
            if reference.path is not None and (EXPORT / reference.path).is_file()
        },
    )


@pytest.mark.parametrize("charts", ["off", "on"])
def test_a_fake_live_source_yields_the_same_results_as_the_export_reader_for_equivalent_observations(charts: Literal["on", "off"]) -> None:
    """The whole export, message for message, through the live source and the saved-export reader into the
    same composed pipeline: the same results, line for line — the source name aside. Charts on read
    every chart: from the bytes the client hands over on one side, from the export's file on the other,
    over the same replayed OCR. 794 results with charts off (the pinned text-alone reading) and 793 with
    them on: the two readings of the export differ by one result, and each is the same on both sides."""
    replay = None if charts == "off" else FakeImageText.from_json(REPLAY, EXPORT)
    export = compose(AnalystSettings(export_path=EXPORT, charts=charts), image_text=replay)
    fake = scripted_delivery(list(ExportReader(EXPORT).observations()))
    live = compose(live_settings(charts=charts), telegram_client=fake, image_text=replay)
    assert export.source is not None and isinstance(live.source, LiveTelegramSource)

    from_export = export.run(export.source.observations())
    observations = drain(live.source)
    from_live = live.run(observations)

    assert [observation.id for observation in observations] == [observation.id for observation in ExportReader(EXPORT).observations()] and len(observations) == 576
    assert all(observation.source == "telegram" for observation in observations)
    assert live.source.ignored_updates == 0 and live.source.duplicate_updates == 0, "every message of the channel was offered, and none twice"
    assert fake.offsets[-1] == observations[-1].id + 1, "the last batch was confirmed once every post in it had been offered"
    assert len(from_export) == len(from_live) == (794 if charts == "off" else 793)
    assert lines(from_live, "telegram") == lines(from_export, "export")
    assert all(result.source.source == "telegram" for result in from_live)
    if charts == "on":
        assert live.charts is not None and export.charts is not None
        assert live.charts.images == export.charts.images > 400, "every chart read on both sides — here from what the client fetched"
        assert len(fake.fetched) == live.charts.images


def test_the_live_fold_one_observation_at_a_time_is_the_export_run_for_the_three_probes() -> None:
    """The smoke's three probes — 8704 the announce, 8713 the take, 8920 the retraction — forwarded from
    the real channel into the test channel and alone in a session: through the live fold, observation by
    observation with the engine kept, the results are the export's for the same three messages read
    alone (O32: the take's and the retraction's deals were never announced in front of the engine)."""
    export = compose(AnalystSettings(export_path=EXPORT, charts="off"))
    probes = [observation for observation in ExportReader(EXPORT).observations() if observation.id in PROBES]
    assert [probe.id for probe in probes] == list(PROBES)
    forwarded_at = T0 + timedelta(days=200)
    fake = FakeTelegramClient(
        tuple(
            post(
                500 + index,
                update_id=100 + index,
                at=forwarded_at,
                text=probe.text,
                media=tuple(TelegramMedia(reference.kind, reference.path) for reference in probe.media),
                reply_to=probe.reply_to,
                forward=origin(REAL_CHAT, probe.id, probe.sent_at),
            )
            for index, probe in enumerate(probes)
        )
    )
    live = compose(live_settings(), telegram_client=fake)
    assert isinstance(live.source, LiveTelegramSource)

    observations = drain(live.source)
    fold = live.live()
    results: list[Result] = []
    for observation in observations:
        results.extend(fold.step(observation))

    expected = export.run(probes)
    assert [(observation.id, observation.observed_at) for observation in observations] == [(probe.id, probe.sent_at) for probe in probes], "each forward is unpacked to its origin's id and time (O28)"
    assert lines(results, "telegram") == lines(expected, "export")
    assert len(results) == len(expected) and actions(results) == actions(expected)
    assert fold.state.observations == 3


def test_an_announce_forwarded_after_its_take_is_led_from_its_arrival_and_the_take_was_only_logged() -> None:
    """O32 on a session: the engine leads a deal only from the announce it received. A take that arrives
    before its deal's announce — 8746 under ``pippin_l_1`` — is logged as unborn and nothing is acted on;
    the announce forwarded afterwards, 8745, is processed when it arrives, at its own original time, and
    leads the deal from then on. A delivery never reorders what was already logged: posts of one batch
    are read in original order, batches in the order they come."""
    stream = list(ExportReader(EXPORT).observations())
    announce = next(observation for observation in stream if observation.id == 8745)
    take = next(observation for observation in stream if observation.id == 8746)
    assert take.reply_to == announce.id and announce.sent_at < take.sent_at
    fake = FakeTelegramClient(
        (as_delivered(take),),
        (as_delivered(announce, at=take.sent_at + timedelta(seconds=5), forward=origin(REAL_CHAT, announce.id, announce.sent_at)),),
    )
    live = compose(live_settings(), telegram_client=fake)
    assert isinstance(live.source, LiveTelegramSource)

    results = live.run(drain(live.source))

    assert [(result.source.message_id, result.action if isinstance(result, SignalResult) else result.kind) for result in results] == [
        (8746, "unborn_deal"),
        (8746, "unborn_deal"),
        (8745, "entry_market"),
    ]
    assert [result.source.observed_at for result in results] == [take.sent_at, take.sent_at, announce.sent_at]


# ---- what the engine makes of the live observations ----------------------------------------------------------------


def test_a_forward_whose_origin_is_withheld_says_so_on_its_result() -> None:
    """The marker of a withheld origin rides from the observation to the result: the entry is emitted at
    the forward's own time and the record says why it is not the original's."""
    fake = FakeTelegramClient(post(500, update_id=10, at=T0 + timedelta(days=1), text=ANNOUNCE, forward=origin(None, None, T0)))
    live = compose(live_settings(), telegram_client=fake)
    assert isinstance(live.source, LiveTelegramSource)

    (entry, *rest) = live.run(drain(live.source))

    assert rest == [] and isinstance(entry, SignalResult)
    assert entry.action == "entry_market" and FORWARD_ORIGIN_HIDDEN in entry.markers
    assert entry.source.message_id == 500 and entry.source.observed_at == T0 + timedelta(days=1)


def test_a_voice_post_is_the_voice_no_signal_and_a_post_in_another_chat_never_reaches_the_engine() -> None:
    fake = FakeTelegramClient(
        (
            post(8787, update_id=10, at=T0, media=(TelegramMedia("voice", "voice-file"),)),
            post(1, update_id=11, at=T0, text=ANNOUNCE, chat_id=-999, username="another_channel"),
            post(8704, update_id=12, at=T0, text=ANNOUNCE),
        )
    )
    live = compose(live_settings(), telegram_client=fake)
    assert isinstance(live.source, LiveTelegramSource)

    results = live.run(drain(live.source))

    assert actions(results) == ["entry_market", "voice_not_signal"], "original order: the voice post is the later one, wherever the script listed it"
    assert all(isinstance(result, NoSignal) or result.source.message_id == 8704 for result in results)
    assert live.source.ignored_updates == 1 and fake.offsets[-1] == 13


def test_no_deletion_is_reported_here_and_none_is_simulated() -> None:
    """The Bot API reports no deletions and this adapter invents none (O29 is exercised through the export
    and the synthetic observation path, never here): it asks for no deletion update, and the word it would
    put on a tombstone appears nowhere in it."""
    source = (ROOT / "src" / "analyst" / "adapters" / "telegram" / "live.py").read_text(encoding="utf-8")

    assert '"delete"' not in source and "deleted" not in ALLOWED_UPDATES
    assert all(kind not in ALLOWED_UPDATES for kind in ("deleted_messages", "deleted_chat_messages"))
