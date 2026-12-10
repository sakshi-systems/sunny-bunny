"""The live loop of the application (Phase 7): results as they come, the engine kept across observations,
the fold the export runs, a stop signal taken where the loop waits, and a clean end however the loop ends.

The source's own reading of Bot API updates is ``test_telegram_live_source.py``; what the composition
selects for a live run is ``test_live_composition.py``.
"""

from __future__ import annotations

import asyncio
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from datetime import timedelta
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
from fact_builder import signals
from mozart_support import EXPORT, T0, corpus, message
from pydantic import SecretStr
from telegram_support import (
    TEST_CHAT,
    FakeTelegramClient,
    ScriptExhausted,
    StubTransport,
    client,
    me,
    post,
    stop_after,
)

from analyst.adapters.telegram.export import ExportReader
from analyst.adapters.telegram.live import TelegramClient
from analyst.app.composition import compose
from analyst.app.live import (
    UNREAD_CHART,
    WARNING_LOG,
    LiveError,
    LiveInterrupted,
    LiveState,
    run_live,
)
from analyst.app.pipeline import LiveFold, SignalPipeline
from analyst.config import AnalystSettings
from analyst.domain.channel import MediaReference, SourceObservation
from analyst.domain.signals.results import NoSignal, Result, SignalResult
from analyst.ports import ChannelProfileProtocol, InterpretationContext

ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
TAKE = "#zen_l_1 - закрыл половину"
LATER = T0 + timedelta(days=20)


def live_pipeline(telegram_client: TelegramClient, **settings: Any) -> SignalPipeline:
    return compose(
        AnalystSettings(source_mode="telegram", channel_id=TEST_CHAT, telegram_bot_token=SecretStr("1:abc"), charts="off", **settings),
        telegram_client=telegram_client,
    )


def actions(results: Sequence[Result]) -> list[str]:
    return [result.action if isinstance(result, SignalResult) else result.kind for result in results]


class Stream:
    """A source over a fixed stream of observations, each pulled when the loop asks for it — the pulls are
    logged beside what the loop hands back, to see that nothing is held until the end."""

    def __init__(self, observations: Sequence[SourceObservation], log: list[str] | None = None, *, delay: float = 0.0) -> None:
        self.observations_to_pull = list(observations)
        self.log: list[str] = [] if log is None else log
        self.delay = delay
        self.closed = False

    def observations(self) -> Iterator[SourceObservation]:
        for observation in self.observations_to_pull:
            if self.delay:
                time.sleep(self.delay)
            self.log.append(f"pull {observation.id}")
            yield observation

    def close(self) -> None:
        self.closed = True
        self.log.append("closed")


class Slow:
    """A profile that takes its time over a marked observation — a chart being read."""

    def __init__(self, inner: ChannelProfileProtocol, slow_over: int, seconds: float) -> None:
        self.inner = inner
        self.slow_over = slow_over
        self.seconds = seconds
        self.folds: list[int] = []

    def interpret(self, observation: SourceObservation, context: InterpretationContext) -> Any:
        self.folds.append(observation.id)
        if observation.id == self.slow_over:
            time.sleep(self.seconds)
        return self.inner.interpret(observation, context)


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.startswith("ANALYST_"):
            monkeypatch.delenv(name)


@pytest.fixture
def soft_signals():
    """A stop signal that arrives outside a live loop — a test's own mistake — must not kill the test run."""
    before = {number: signal.getsignal(number) for number in (signal.SIGINT, signal.SIGTERM)}
    for number in before:
        signal.signal(number, lambda number, frame: None)
    yield
    for number, handler in before.items():
        signal.signal(number, handler)


# ---- results as they come, the engine kept ------------------------------------------------------------------------


def test_results_are_handed_over_as_they_come_nothing_is_held_until_the_end() -> None:
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    observations = [
        message(ANNOUNCE, message_id=8704, minutes=0, source="telegram"),
        message(TAKE, message_id=8713, minutes=10, source="telegram"),
    ]
    log: list[str] = []
    results: list[Result] = []
    stream = Stream(observations, log)

    def on_result(result: Result) -> None:
        results.append(result)
        log.append(f"result {result.action if isinstance(result, SignalResult) else result.kind}")

    state = run_live(SignalPipeline(profile, source=stream), on_result=on_result)

    assert log == ["pull 8704", "result entry_market", "pull 8713", "result take", "closed"], "each result follows its own observation, before the next one is pulled"
    assert actions(results) == ["entry_market", "take"], "the take lands on the position the announce opened: the engine was kept across the two"
    assert all(result.source.source == "telegram" for result in results)
    assert state.stopped_by is None and stream.closed is True
    assert state.run.observations == 2 and state.run.deals["zen_l_1"].status == "open", "a close of half leaves the other half open"


def test_each_observation_is_shown_before_its_results() -> None:
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    stream = Stream([message(ANNOUNCE, message_id=8704, source="telegram")])
    seen: list[str] = []
    run_live(
        SignalPipeline(profile, source=stream),
        on_result=lambda result: seen.append(result.action if isinstance(result, SignalResult) else result.kind),
        on_observation=lambda observation: seen.append(f"observation {observation.id}"),
    )

    assert seen == ["observation 8704", "entry_market"]


class NoText:
    """An image-text provider that is never asked: the photo's bytes are missing before any reading."""

    def read_text(self, image: bytes, *, region: tuple[int, int, int, int] | None = None) -> tuple[Any, ...]:
        raise AssertionError("no bytes, no reading")


def test_a_message_whose_chart_could_not_be_read_is_logged_as_important_and_still_read_from_its_text() -> None:
    """The setter's decision on the Phase 7 review's open point 2, at the loop: a photo the provider cannot
    read does not lose its message. The observation is folded from its text — the deal is born, the result
    printed with its levels unresolved — and once its results are handed over the loop logs it as
    important: ``on_important`` with the observation and ``UNREAD_CHART``, the id kept in the state. A
    message whose chart was read, or a loop with no chart provider, logs nothing."""
    pipeline = compose(AnalystSettings(export_path=EXPORT, charts="on"), image_text=NoText())
    missing = message(ANNOUNCE, message_id=8704, source="telegram").model_copy(update={"media": (MediaReference(kind="photo", path="photos/no-such-photo.jpg"),)})
    log: list[str] = []

    def on_result(result: Result) -> None:
        log.append(f"result {result.action if isinstance(result, SignalResult) else result.kind}")

    state = run_live(
        SignalPipeline(pipeline.profile, source=Stream([missing, message(TAKE, message_id=8713, minutes=10, source="telegram")]), reads=pipeline.charts),
        on_result=on_result,
        on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"),
    )

    assert log == ["result entry_market", f"important 8704: {UNREAD_CHART}", "result take"], "logged once its own results are handed over, before the next observation is pulled"
    assert state.important == (8704,) and state.run.deals["zen_l_1"].status == "open", "the take landed on the position the announce's text opened"
    quiet = run_live(
        SignalPipeline(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile, source=Stream([message(ANNOUNCE, message_id=8704, source="telegram")])),
        on_result=lambda result: None,
        on_important=lambda observation, reason: log.append("logged"),
    )
    assert quiet.important == () and log[-1] == "result take", "no chart provider, nothing unread, nothing logged"


def test_a_fresh_fold_would_not_have_led_the_deal() -> None:
    """What the kept engine buys: the same take read alone, from a fresh engine, finds no position — the
    announce it belongs to was never received (O32)."""
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    (alone, *rest) = SignalPipeline(profile).run([message(TAKE, message_id=8713, source="telegram")])

    assert rest == [] and isinstance(alone, NoSignal) and alone.kind == "unborn_deal"


def test_a_start_leads_no_deal_whose_announce_it_did_not_receive(soft_signals: None) -> None:
    """O32, as a live session meets it: a take arriving before any announce is logged, not acted on; the
    announce that arrives after it is the deal's first message, and what follows acts on it. The script
    run dry, the fake sends the stop signal an operator would."""
    fake = FakeTelegramClient(
        (post(8713, update_id=10, at=T0, text=TAKE),),
        (post(8704, update_id=11, at=LATER, text=ANNOUNCE),),
        (post(8714, update_id=12, at=LATER + timedelta(minutes=1), text=TAKE),),
        stop_when_dry=True,
    )
    results: list[Result] = []

    state = run_live(live_pipeline(fake), on_result=results.append)

    assert state.stopped_by == "SIGINT" and fake.closed is True
    assert actions(results) == ["unborn_deal", "entry_market", "take"]
    assert state.run.observations == 3 and state.run.deals["zen_l_1"].status == "open"


def test_an_edit_acts_on_the_corrected_text_alone_and_is_logged_as_a_warning_o39(soft_signals: None) -> None:
    """«по исправленной. и ворнинг лог» (O39): the results of an edit are a retraction of its own message — the
    same message id as the original, at the edit's own observed time — carrying the corrected reading, and the
    record is logged as important. The deal was never announced here: the earlier revision's unborn record
    stands in the stream (RES-10), the revision replays the corrected text as an unborn record too — a warning
    itself (O44) — and nothing is acted on. Each record the engine logs as important makes the loop log its
    message once its results are handed over."""
    edit_at = T0 + timedelta(minutes=5)
    fake = FakeTelegramClient(
        (post(8702, update_id=10, at=T0, text="#btc_l_22 - закрыл 2/3 позы"), post(8702, update_id=11, at=T0, text="#btc_l_22 - закрыл 1/2 позы", edited_at=edit_at)),
        stop_when_dry=True,
    )
    results: list[Result] = []
    log: list[str] = []

    state = run_live(live_pipeline(fake), on_result=results.append, on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"))

    assert state.stopped_by == "SIGINT"
    assert actions(results) == ["unborn_deal", "retraction"], "the corrected text is not folded as a second close: it revises the first"
    first, revision = results
    assert isinstance(first, NoSignal) and isinstance(revision, SignalResult)
    assert first.source.message_id == revision.source.message_id == 8702
    assert [result.source.observed_at for result in results] == [T0, edit_at]
    assert revision.event_id == first.event_id == "telegram:8702#0", "the revision's id is the original's: same source, message and fact (RES-1)"
    assert first.importance == "important" and revision.importance == "important", "the unborn record and the revision are both the warning log (RES-8)"
    assert revision.deal is None and revision.retraction is not None
    assert (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8702, "btc_l_22"), "the revision withdraws its own message and names the one tag its earlier reading named"
    (replacement,) = revision.retraction.replacement_results
    assert isinstance(replacement, NoSignal) and replacement.kind == "unborn_deal" and replacement.event_id == "telegram:8702#0.1" and replacement.source.observed_at == edit_at
    assert state.run.deals == {}, "nothing is done under a tag never announced"
    assert log == [f"important 8702: {WARNING_LOG}", f"important 8702: {WARNING_LOG}"] and state.warned == (8702, 8702) and state.important == ()


def test_an_edit_of_an_action_message_leaves_the_state_the_corrected_text_alone_produces_o39(soft_signals: None) -> None:
    """O39 as a live session meets it: a take of a third is folded, then the message is edited to say a half.
    The ledger's end state equals acting once on the corrected text — the state the same session reaches
    where only the corrected text ever arrives — never the two revisions' closes piled on each other; the
    revision's record is a retraction of its own message, logged as important, carrying the corrected take."""
    edit_at = LATER + timedelta(minutes=5)
    corrected = "#zen_l_1 - закрыл 1/2 позы"
    fake = FakeTelegramClient(
        (post(8704, update_id=10, at=T0, text=ANNOUNCE),),
        (post(8702, update_id=11, at=LATER, text="#zen_l_1 - закрыл 1/3 позы"),),
        (post(8702, update_id=12, at=LATER, text=corrected, edited_at=edit_at),),
        stop_when_dry=True,
    )
    results: list[Result] = []
    log: list[str] = []

    state = run_live(live_pipeline(fake), on_result=results.append, on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"))

    assert actions(results) == ["entry_market", "take", "retraction"], "the corrected text is not folded as a second close: it revises the first"
    first, revision = results[1], results[2]
    assert isinstance(first, SignalResult) and isinstance(revision, SignalResult)
    assert (first.source.message_id, revision.source.message_id) == (8702, 8702)
    assert (first.source.observed_at, revision.source.observed_at) == (LATER, edit_at)
    assert revision.event_id == first.event_id == "telegram:8702#0"
    assert revision.importance == "important" and revision.deal == "zen_l_1"
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8702, "zen_l_1")
    (replacement,) = signals(revision.retraction.replacement_results)
    assert replacement.action == "take" and replacement.event_id == "telegram:8702#0.1" and replacement.source.observed_at == edit_at
    assert replacement.share is not None and replacement.share.of_original == Fraction(1, 2), "the corrected close, at its own time"
    assert state.run.deals["zen_l_1"].remaining == Fraction(1, 2), "acting once on the corrected text: a half is left, not a third of a third"

    alone = FakeTelegramClient((post(8704, update_id=10, at=T0, text=ANNOUNCE),), (post(8702, update_id=11, at=edit_at, text=corrected),), stop_when_dry=True)
    control = run_live(live_pipeline(alone), on_result=lambda result: None)
    assert ledger_shape(state) == ledger_shape(control), "the end state is the state the corrected text alone produces"
    assert log == [f"important 8702: {WARNING_LOG}"] and state.warned == (8702,) and state.important == ()


def test_a_revision_the_loop_meets_first_is_read_as_the_message_itself_o39(soft_signals: None) -> None:
    """OBS-2 at the loop — review finding 2 of MUSA-15: a revision the engine meets first (a live start after the
    original post; here the client delivers the edit alone) is read as the message itself. The corrected text's
    results are emitted as a message's are — no retraction record — and nothing is logged: the engine applied no
    earlier revision, so nothing was withdrawn and nobody acted on the earlier text. A further edit of the same
    message is met, and is a revision."""
    edit_at = T0 + timedelta(minutes=5)
    fake = FakeTelegramClient((post(8704, update_id=10, at=T0, text=ANNOUNCE, edited_at=edit_at),), stop_when_dry=True)
    results: list[Result] = []
    log: list[str] = []
    state = run_live(live_pipeline(fake), on_result=results.append, on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"))
    assert actions(results) == ["entry_market"], "the corrected text acts as the message's, and no retraction is emitted"
    (record,) = results
    assert isinstance(record, SignalResult) and record.event_id == "telegram:8704#0" and record.importance is None and record.source.observed_at == edit_at
    assert state.warned == () and log == [] and state.run.deals["zen_l_1"].status == "open"

    later = edit_at + timedelta(minutes=5)
    fake = FakeTelegramClient(
        (post(8704, update_id=10, at=T0, text=ANNOUNCE),),
        (post(8702, update_id=11, at=edit_at, text=TAKE, edited_at=edit_at),),
        (post(8702, update_id=12, at=later, text="#zen_l_1 - закрыл 1/3 позы", edited_at=later),),
        stop_when_dry=True,
    )
    results = []
    log = []
    state = run_live(live_pipeline(fake), on_result=results.append, on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"))
    assert actions(results) == ["entry_market", "take", "retraction"], "the first edit was the message itself; the second revises it"
    assert state.warned == (8702,) and log == [f"important 8702: {WARNING_LOG}"]
    assert state.run.deals["zen_l_1"].remaining == Fraction(2, 3), "a half taken by the first edit, revised to a third"


def test_an_edit_of_a_correction_message_is_that_correction_and_ends_in_the_state_it_alone_produces_o39(soft_signals: None) -> None:
    """Review finding 1 of MUSA-15 at the loop: an edited message whose corrected text is itself a correction
    (FACT-8) does not end the session — the correction is the revision. What the earlier revision did is
    withdrawn, the corrected message's announce is re-issued under the right tag, one record is emitted and
    logged as important, and the ledger's end state is the one the correction posted alone produces."""
    edit_at = LATER + timedelta(minutes=5)
    correction = "извиняюсь, это #zen_l_2, а не #zen_l_1"
    fake = FakeTelegramClient(
        (post(8704, update_id=10, at=T0, text=ANNOUNCE),),
        (post(8705, update_id=11, at=LATER, text="#zen_l_1 - закрыл 1/3 позы", reply_to=8704),),
        (post(8705, update_id=12, at=LATER, text=correction, reply_to=8704, edited_at=edit_at),),
        stop_when_dry=True,
    )
    results: list[Result] = []
    log: list[str] = []

    state = run_live(live_pipeline(fake), on_result=results.append, on_important=lambda observation, reason: log.append(f"important {observation.id}: {reason}"))

    assert actions(results) == ["entry_market", "take", "retraction"], "the earlier revision's close is not left standing: the correction revises it"
    first, revision = results[1], results[2]
    assert isinstance(first, SignalResult) and isinstance(revision, SignalResult)
    assert (first.source.message_id, revision.source.message_id) == (8705, 8705) and (first.source.observed_at, revision.source.observed_at) == (LATER, edit_at)
    assert revision.importance == "important" and revision.deal == "zen_l_2" and revision.event_id == first.event_id == "telegram:8705#0"
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8704, "zen_l_1"), "the correction names the message and the tag it withdraws"
    (replacement,) = signals(revision.retraction.replacement_results)
    assert replacement.action == "entry_market" and replacement.deal == "zen_l_2" and replacement.event_id == "telegram:8705#0.1"
    assert "zen_l_1" not in state.run.deals and state.run.deals["zen_l_2"].status == "open" and state.run.deals["zen_l_2"].remaining == 1

    alone = FakeTelegramClient((post(8704, update_id=10, at=T0, text=ANNOUNCE),), (post(8705, update_id=11, at=edit_at, text=correction, reply_to=8704),), stop_when_dry=True)
    control = run_live(live_pipeline(alone), on_result=lambda result: None)
    assert ledger_shape(state) == ledger_shape(control), "acting once on the corrected text"
    assert log == [f"important 8705: {WARNING_LOG}"] and state.warned == (8705,) and state.important == ()


def test_the_export_s_own_correction_edited_is_the_revision_or_a_plain_correction_by_what_the_engine_met_o39() -> None:
    """The reviewer's repro of MUSA-15's finding 1, end to end: the export up to 8920, then that message edited
    into the correction it holds. The loop does not end on an exception. Met first — the session began after the
    original post — the edit is the message itself: the correction acts as any correction does and is not
    logged. Met after an earlier revision the engine applied, the correction is the revision: one record, logged
    as important. Both end in the ledger the correction posted alone produces."""
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    before = [observation for observation in ExportReader(EXPORT).observations() if observation.id < 8920]
    original = corpus()[8920]
    edit_at = original.observed_at + timedelta(hours=1)
    edit = original.model_copy(update={"kind": "edit", "edited": True, "edited_at": edit_at, "observed_at": edit_at})

    results: list[Result] = []
    met_first = run_live(SignalPipeline(profile, source=Stream([*before, edit])), on_result=results.append)
    last = results[-1]
    assert isinstance(last, SignalResult) and last.action == "retraction" and last.importance is None and last.deal == "vet_l_5"
    assert last.retraction is not None and last.retraction.withdraws_message_id == 8915 and last.source.observed_at == edit_at
    assert 8920 not in met_first.warned and met_first.stopped_by is None

    first_revision = original.model_copy(update={"kind": "message", "edited": False, "edited_at": None, "text": "#neo_l_3 - закрыл половину"})
    results = []
    revised = run_live(SignalPipeline(profile, source=Stream([*before, first_revision, edit])), on_result=results.append)
    assert actions(results)[-2:] == ["take", "retraction"] and 8920 in revised.warned
    (revision, *rest) = [result for result in results if isinstance(result, SignalResult) and result.action == "retraction" and result.source.message_id == 8920]
    assert rest == [] and revision.importance == "important" and revision.deal == "vet_l_5"
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (8915, "neo_l_3")

    control = run_live(SignalPipeline(profile, source=Stream([*before, original])), on_result=lambda result: None)
    assert ledger_shape(revised) == ledger_shape(control) and ledger_shape(met_first) == ledger_shape(control), "both end as the correction posted alone does"


def ledger_shape(state: LiveState) -> dict[str, tuple[object, ...]]:
    """The ledger as the O39 test compares it: every deal's life, size, entries, takes and stop."""
    return {
        tag: (
            deal.status, deal.allocated, deal.remaining,
            tuple((entry.state, entry.level.price) for entry in deal.entries),
            tuple((take.level.price, take.state, take.filled) for take in deal.takes),
            deal.stop,
        )
        for tag, deal in state.run.deals.items()
    }


# ---- the fold the export runs -------------------------------------------------------------------------------------


def test_the_live_fold_is_the_export_fold_observation_by_observation() -> None:
    """The same observations, one at a time with the engine kept, yield exactly what ``run`` folds in one
    go — the whole export, charts off: 793 results, equal one for one, and equal with a window's context
    carried."""
    pipeline = compose(AnalystSettings(export_path=EXPORT, charts="off"))
    assert pipeline.source is not None
    observations = list(pipeline.source.observations())

    whole = pipeline.run(observations)
    fold = pipeline.live()
    stepped: list[Result] = []
    for observation in observations:
        stepped.extend(fold.step(observation))

    assert [result.event_id for result in stepped] == [result.event_id for result in whole] and len(stepped) == 793
    assert stepped == whole
    assert fold.state.observations == 576 and fold.state.context_observations == 0
    assert pipeline.state is not None
    assert {tag: deal.status for tag, deal in fold.state.deals.items()} == {tag: deal.status for tag, deal in pipeline.state.deals.items()}

    window = [observation.model_copy(update={"context_only": True}) for observation in observations[:213]] + observations[213:242]
    assert len(window) == 242 and sum(observation.context_only for observation in window) == 213
    run_window = pipeline.run(window)
    fold = pipeline.live()
    stepped: list[Result] = []
    for observation in window:
        stepped.extend(fold.step(observation))

    assert stepped == run_window and len(stepped) == 40 and fold.state.context_observations == 213


def test_the_state_of_a_live_fold_is_a_copy_of_the_ledger() -> None:
    """The ledger a live fold reports is a copy: what the caller does with it does not reach the fold."""
    fold = LiveFold(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile)
    fold.step(message(ANNOUNCE, message_id=1))
    first = fold.state
    assert first.deals["zen_l_1"].status == "open"

    first.deals["zen_l_1"].status = "closed"
    first.deals["gone"] = first.deals["zen_l_1"]
    fold.step(message(TAKE, message_id=2, minutes=1))

    again = fold.state
    assert again.deals["zen_l_1"].status == "open" and "gone" not in again.deals
    assert again.observations == 2 and again is not first


def test_a_context_observation_is_carried_into_the_ledger_and_says_nothing() -> None:
    fold = LiveFold(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile)
    context = message(ANNOUNCE, message_id=1).model_copy(update={"context_only": True})

    assert fold.step(context) == []
    (take, *rest) = fold.step(message(TAKE, message_id=2, minutes=1))

    assert rest == [] and isinstance(take, SignalResult) and take.action == "take"
    assert fold.state.context_observations == 1 and fold.state.observations == 2


# ---- stopping -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGTERM], ids=["SIGINT", "SIGTERM"])
def test_a_stop_signal_ends_the_loop_where_it_waits_and_everything_is_closed_and_restored(
    soft_signals: None, number: int
) -> None:
    """SIGINT and SIGTERM stop a loop that sits in an idle poll: the observation in flight is complete,
    the source is closed, the handlers the process had are back, and the loop reports what stopped it."""
    fake = FakeTelegramClient((post(8704, update_id=10, at=T0, text=ANNOUNCE),), block_when_idle=True)
    results: list[Result] = []
    timer = stop_after(0.4, number)
    before = {other: signal.getsignal(other) for other in (signal.SIGINT, signal.SIGTERM)}
    timer.start()
    try:
        started = time.perf_counter()
        state = run_live(live_pipeline(fake), on_result=results.append)
    finally:
        timer.cancel()
    assert time.perf_counter() - started < 5, "the signal is taken at once, not when the long poll times out"

    assert state.stopped_by == signal.Signals(number).name and actions(results) == ["entry_market"]
    assert state.run.observations == 1 and fake.closed is True and fake.calls == [(None, 25.0), (11, 25.0)]
    assert {other: signal.getsignal(other) for other in before} == before


def test_a_signal_during_a_fold_is_honored_once_the_observation_is_complete(soft_signals: None) -> None:
    """A signal that lands while an observation is being folded does not cut it: its results are all
    handed over, the next observation is not started, and the loop then stops."""
    profile = Slow(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile, slow_over=8704, seconds=0.8)
    stream = Stream([message(ANNOUNCE, message_id=8704, source="telegram"), message(TAKE, message_id=8713, minutes=1, source="telegram")])
    results: list[Result] = []
    timer = stop_after(0.3, signal.SIGTERM)
    timer.start()
    try:
        state = run_live(SignalPipeline(profile, source=stream), on_result=results.append)
    finally:
        timer.cancel()

    assert state.stopped_by == "SIGTERM" and actions(results) == ["entry_market"]
    assert profile.folds == [8704], "the take after the slow announce was never folded"
    assert state.run.observations == 1 and stream.closed is True and stream.log[-1] == "closed"


def test_a_signal_the_parent_process_had_ignored_stays_ignored(soft_signals: None) -> None:
    """A process started with the stop signals ignored — a background job of a non-interactive shell —
    keeps them ignored: a signal the stream sends itself in mid-flow changes nothing and the loop runs to
    the source's end."""
    stream = Signalling(
        [message(ANNOUNCE, message_id=1, source="telegram"), message(TAKE, message_id=2, minutes=1, source="telegram")], signal.SIGINT
    )
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    before = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        results: list[Result] = []
        state = run_live(SignalPipeline(profile, source=stream), on_result=results.append)
        ignored = signal.getsignal(signal.SIGINT) is signal.SIG_IGN
    finally:
        signal.signal(signal.SIGINT, before)

    assert ignored and state.stopped_by is None and actions(results) == ["entry_market", "take"]
    assert stream.sent == [signal.SIGINT]


class Signalling(Stream):
    """A stream that sends a signal to its own process before it hands over the second observation."""

    def __init__(self, observations: Sequence[SourceObservation], number: int) -> None:
        super().__init__(observations)
        self.number = number
        self.sent: list[int] = []

    def observations(self) -> Iterator[SourceObservation]:
        for index, observation in enumerate(self.observations_to_pull):
            if index == 1:
                signal.raise_signal(self.number)
                self.sent.append(self.number)
            yield observation


def test_a_signal_the_loop_sends_itself_while_it_waits_is_taken_at_once(soft_signals: None) -> None:
    """A stop signal that arrives while the loop waits for the next observation is taken there and then:
    the observation being pulled is not handed over and nothing after it is folded."""
    stream = Signalling([message(ANNOUNCE, message_id=1, source="telegram"), message(TAKE, message_id=2, minutes=1, source="telegram")], signal.SIGTERM)
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile
    results: list[Result] = []

    state = run_live(SignalPipeline(profile, source=stream), on_result=results.append)

    assert state.stopped_by == "SIGTERM" and actions(results) == ["entry_market"]
    assert state.run.observations == 1 and stream.closed is True


def test_a_real_stop_signal_ends_the_long_poll_the_real_client_is_blocked_in(soft_signals: None) -> None:
    """The stop path as the command runs it, over the real client: the main thread sits in a long poll the
    server is holding — a wait on the client's own thread — and a SIGTERM takes it at once; the poll is
    cancelled and the Bot API session shut down. No network: the transport holds the request in place of
    a server."""

    class Holding(StubTransport):
        def __init__(self) -> None:
            super().__init__()
            self.held = threading.Event()
            self.released = False

        async def post(self, url: str, request_data: Any, **timeouts: Any) -> Any:
            if url.endswith("getUpdates"):
                self.calls.append(("getUpdates", dict(request_data.parameters)))
                self.held.set()
                try:
                    await asyncio.Event().wait()  # the server holds the connection open
                finally:
                    self.released = True
            return await super().post(url, request_data, **timeouts)

    transport = Holding()
    transport.queue("getMe", me())
    real = client(transport)
    pipeline = live_pipeline(real)
    results: list[Result] = []

    def insist() -> None:
        transport.held.wait(timeout=60)  # only once the poll is in flight
        os.kill(os.getpid(), signal.SIGTERM)

    threading.Thread(target=insist, daemon=True).start()

    state = run_live(pipeline, on_result=results.append)

    assert state.stopped_by == "SIGTERM" and results == [] and state.run.observations == 0
    assert len(transport.asked("getUpdates")) == 1 and transport.held.is_set()
    assert transport.released is True, "the poll the interrupted caller left in flight is cancelled, not outliving the loop"
    assert transport.shut_down == 2 and real.closed is True, "the session shut down — each of the bot's two request objects"


def test_a_custom_handler_the_process_had_is_put_back(soft_signals: None) -> None:
    calls: list[int] = []

    def custom(number: int, frame: object) -> None:
        calls.append(number)

    signal.signal(signal.SIGTERM, custom)
    try:
        stream = Stream([message(ANNOUNCE, message_id=1, source="telegram")])
        state = run_live(SignalPipeline(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile, source=stream), on_result=lambda result: None)
        assert state.stopped_by is None
        assert signal.getsignal(signal.SIGTERM) is custom
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)

    assert calls == []


# ---- however the loop ends ----------------------------------------------------------------------------------------


def test_a_pipeline_without_a_source_cannot_run_live() -> None:
    with pytest.raises(LiveError, match="no source"):
        run_live(SignalPipeline(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile), on_result=lambda result: None)


def test_the_source_is_closed_when_its_stream_fails() -> None:
    """A final error of the client ends the loop and still closes the source; the cause reaches the caller."""

    class Failing(Stream):
        def observations(self) -> Iterator[SourceObservation]:
            yield self.observations_to_pull[0]
            raise RuntimeError("the network is gone")

    stream = Failing([message(ANNOUNCE, message_id=1, source="telegram")])
    results: list[Result] = []
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile

    with pytest.raises(RuntimeError, match="network is gone"):
        run_live(SignalPipeline(profile, source=stream), on_result=results.append)

    assert actions(results) == ["entry_market"] and stream.closed is True


def test_a_dry_script_ends_the_loop_with_its_error_and_the_client_closed() -> None:
    """The scripted client's own end of stream: an error raised where a real one raises its last."""
    fake = FakeTelegramClient((post(8704, update_id=10, at=T0, text=ANNOUNCE),))
    results: list[Result] = []

    with pytest.raises(ScriptExhausted):
        run_live(live_pipeline(fake), on_result=results.append)

    assert actions(results) == ["entry_market"] and fake.closed is True


def test_the_interrupt_is_not_an_exception_a_guard_on_the_way_can_swallow() -> None:
    """``LiveInterrupted`` derives from ``BaseException``: the profile's own guard against throwing is an
    ``except Exception``, and a stop request raised through it must come out the other side."""
    profile = compose(AnalystSettings(export_path=EXPORT, charts="off")).profile

    with pytest.raises(LiveInterrupted):
        profile.interpret(_explode(), InterpretationContext.empty())
    assert isinstance(LiveInterrupted(signal.SIGINT), BaseException) and not isinstance(LiveInterrupted(signal.SIGINT), Exception)


def _explode() -> SourceObservation:
    class Text(str):
        def strip(self, chars: str | None = None) -> str:
            raise LiveInterrupted(signal.SIGINT)

    return message("text", message_id=1).model_copy(update={"text": Text("text")})


def test_a_second_signal_while_one_is_kept_insists() -> None:
    """In a process of its own: a signal during a slow fold is kept, and a second one while the first is
    kept hands the process to the default action instead of waiting for the fold."""
    program = """
import signal, sys, time
from analyst.app.composition import compose
from analyst.app.live import run_live
from analyst.app.pipeline import SignalPipeline
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from datetime import datetime, timezone

class Slow:
    def __init__(self, inner): self.inner = inner
    def interpret(self, observation, context):
        time.sleep(4)
        return self.inner.interpret(observation, context)

class Once:
    def observations(self):
        yield SourceObservation(source="telegram", id=1, sent_at=datetime(2026, 1, 1, tzinfo=timezone.utc), observed_at=datetime(2026, 1, 1, tzinfo=timezone.utc), text="a post")

profile = compose(AnalystSettings(export_path=%r, charts="off")).profile
state = run_live(SignalPipeline(Slow(profile), source=Once()), on_result=lambda result: None)
print("finished", state.stopped_by)
""" % str(EXPORT)
    process = subprocess.Popen([sys.executable, "-c", program], cwd=Path(__file__).resolve().parents[1], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(1.5)
        process.send_signal(signal.SIGINT)
        time.sleep(1.0)
        assert process.poll() is None, "the first signal is kept while the observation is folded"
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=20)
    finally:
        if process.poll() is None:
            process.kill()
    assert process.returncode not in (0, None) and "finished" not in out, (process.returncode, out, err[-500:])


def test_an_empty_source_ends_at_once_with_an_empty_ledger() -> None:
    stream = Stream([])
    state = run_live(SignalPipeline(compose(AnalystSettings(export_path=EXPORT, charts="off")).profile, source=stream), on_result=lambda result: None)

    assert isinstance(state, LiveState) and state.stopped_by is None
    assert state.run.observations == 0 and state.run.deals == {} and state.run.delete_log == ()
