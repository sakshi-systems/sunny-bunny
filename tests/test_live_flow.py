"""``run_live`` over a fake transport: the channel's posts as they arrive, through the same profile and engine as an export.

The posts reuse the representative messages' text (8700's 📌, 8702's exit, 8703's reply), so the
live path is checked on wording the export path is checked on. Nothing here reaches Telegram:
the fake hands over canned Bot API updates and ``getFile`` bytes, and the chart reader is off
(``ocr_engine="none"``) unless a test says otherwise. The scripted updates are read as what is
to be processed (``from_backlog``); the last tests cover a fresh start and the state file.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pytest
from pydantic import SecretStr

from analyst.adapters.telegram.live import TelegramTransportError
from analyst.app import LiveRun, run_live
from analyst.app.composition import select_chart_reader
from analyst.config import AnalystSettings
from analyst.domain.signals import (
    CorrectionResult,
    EntryResult,
    ExitResult,
    NoSignalResult,
    Result,
)
from analyst.domain.signals.chart import ChartReading
from analyst.ports import SourceUnavailableError
from analyst.ports.extraction import ChartHint, ChartReaderProtocol
from analyst.ports.transport import Update
from tests.engine_support import dicts
from tests.profile_messages import MESSAGES
from tests.settings_support import CHANNEL, TOKEN
from tests.settings_support import (
    clear_settings_environment as _clear_settings_environment,
)
from tests.telegram_updates import (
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
PIN_8700 = MESSAGES[8700].text or ""
EXIT_8702 = MESSAGES[8702].text or ""
REPLY_8703 = MESSAGES[8703].text or ""
ACTIVATED_8701 = "#1000pepe_l_25 - активировал вручную прямо у ТВХ, по 0.006244$"
"""The channel's own activation wording (8755's), so the pending becomes a position without a chart."""
DAY = 86_400


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_settings_environment(monkeypatch)


def settings(*, ocr: str = "none") -> AnalystSettings:
    """The live settings: ``telegram``, the test channel, the fake token, and the chart reader off unless asked for."""
    return AnalystSettings(source_mode="telegram", channel_id=CHANNEL, telegram_bot_token=SecretStr(TOKEN), ocr_engine=ocr)  # type: ignore[arg-type]


def live(
    batches: list[list[dict[str, Any] | Update]],
    *,
    limit: int | None = None,
    photos: bool = False,
    ocr: str = "none",
    on_exhausted: BaseException | None = None,
    from_backlog: bool = True,
    state_file: Path | None = None,
) -> tuple[LiveRun, FakeTransport]:
    """Composes a live run over a fake holding the canned batches.

    The limit defaults to the number of canned updates, so the read ends with them; with an
    ``on_exhausted`` exception the exhaustion ends the run instead, so no limit is set. The
    scripted updates are what is to be processed, so the backlog is not confirmed first unless
    the test says so.
    """
    if limit is None and on_exhausted is None:
        limit = sum(len(batch) for batch in batches)
    transport = FakeTransport(batches, on_exhausted=on_exhausted)
    return run_live(settings(ocr=ocr), transport=transport, photos=photos, limit=limit, from_backlog=from_backlog, state_file=state_file), transport


def follow(run: LiveRun) -> list[list[Result]]:
    return list(run.results())


def kinds(per_post: list[list[Result]]) -> list[str]:
    return [result.kind for results in per_post for result in results]


def live_photo_dirs() -> set[Path]:
    """The run-scoped photo directories that exist under the temp directory."""
    return set(Path(tempfile.gettempdir()).glob("analyst-live-*"))


# -- composition -----------------------------------------------------------------------------------------


def test_run_live_needs_the_telegram_source_mode() -> None:
    with pytest.raises(SourceUnavailableError, match="needs source_mode 'telegram'"):
        run_live(AnalystSettings(), transport=FakeTransport([]))


def test_run_live_composes_the_live_source_the_profile_and_the_engine_over_the_transport() -> None:
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700, photo=photo_sizes())]])

    per_post = follow(run)

    assert kinds(per_post) == ["entry"]
    entry = next(iter(per_post[0]))
    assert isinstance(entry, EntryResult) and entry.deal_id == "1000pepe_l_25"
    assert entry.source.message_id == 8700 and entry.source.time is not None
    assert "U-LEVEL-ON-CHART" in entry.flags  # no chart reading: the levels stay on the chart, unread with their flag
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]


def test_a_live_run_is_iterated_once() -> None:
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)]])
    follow(run)

    with pytest.raises(RuntimeError, match="iterated once"):
        list(run.results())


def test_a_post_of_another_chat_yields_nothing_but_counts_toward_the_limit() -> None:
    run, transport = live([[foreign_post(1, 1, "#btc_l_22 - закрыл", date=T8700), channel_post(2, 8700, PIN_8700, date=T8700)]])

    per_post = follow(run)

    assert kinds(per_post) == ["entry"]
    assert transport.calls == [(0, 30)]  # the limit of two updates was reached by the second update of the first batch


def test_a_voice_message_is_no_signal_and_a_textless_post_is_no_signal() -> None:
    run, _ = live([[channel_post(1, 8787, None, date=T8700, voice=True), channel_post(2, 8801, None, date=T8700)]])

    per_post = follow(run)

    reasons = [(result.kind, result.reason) for results in per_post for result in results if isinstance(result, NoSignalResult)]
    assert reasons == [("no_signal", "voice_message"), ("no_signal", "no_text")]


# -- edits: an amendment, never a second signal -----------------------------------------------------------


def test_an_edited_announcement_amends_the_deal_and_never_enters_twice() -> None:
    """8700 posted, then edited to «Отложка на 2 СП»: one entry went out for the first version; the edit is one correction, and the ledger holds the edited size."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [edited_channel_post(2, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)],
        ]
    )

    per_post = follow(run)

    assert kinds(per_post) == ["entry", "correction"]
    correction = next(iter(per_post[1]))
    assert isinstance(correction, CorrectionResult)
    assert correction.amends == 8700 and correction.deal_id == "1000pepe_l_25"
    assert correction.retargets is None and correction.stop is None
    # the result's source keeps the message's original time, not the edit's (O26)
    assert correction.source.message_id == 8700
    assert correction.source.time is not None and int(correction.source.time.timestamp()) == T8700
    assert correction.state_after is not None and correction.state_after.accumulated_size == "2"
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"


def test_an_edited_exit_is_one_correction_and_never_exits_twice() -> None:
    """An exit edited from two thirds to a half: the earlier exit went out once, the edit is one correction, the remainder is the half."""
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [channel_post(2, 8701, ACTIVATED_8701, date=T8700 + 60)],
            [channel_post(3, 8702, "#1000pepe_l_25 - закрыл 2/3 позы", date=T8700 + 120)],
            [edited_channel_post(4, 8702, "#1000pepe_l_25 - закрыл 1/2 позы", date=T8700 + 120, edit_date=T8700 + 300)],
        ]
    )

    per_post = follow(run)

    assert kinds(per_post) == ["entry", "entry", "exit", "correction"]
    correction = next(iter(per_post[3]))
    assert isinstance(correction, CorrectionResult) and correction.amends == 8702
    assert correction.state_after is not None and correction.state_after.remaining == "0.5"
    assert [deal.remaining for deal in run.snapshot().open] == ["0.5"]


def test_an_edit_of_a_message_from_before_the_run_is_applied_as_it_stands() -> None:
    """A restarted process sees only the edit of a 📌 posted earlier: nothing to amend, the edited text announces the deal at the post's own time."""
    run, _ = live([[edited_channel_post(1, 8700, PIN_8700, date=T8700 - 3600, edit_date=T8700)]])

    per_post = follow(run)

    assert kinds(per_post) == ["entry"]
    entry = next(iter(per_post[0]))
    assert isinstance(entry, EntryResult)
    assert entry.source.time is not None and int(entry.source.time.timestamp()) == T8700 - 3600  # the post's time: nothing was seen before, so the edit is its first sighting


def test_an_edited_message_the_engine_applied_as_a_no_signal_is_a_correction_without_a_deal() -> None:
    run, _ = live([[channel_post(1, 8801, "good luck everyone", date=T8700)], [edited_channel_post(2, 8801, "good luck, hold tight", date=T8700, edit_date=T8700 + 5)]])

    per_post = follow(run)

    assert kinds(per_post) == ["no_signal", "correction"]
    correction = next(iter(per_post[1]))
    assert isinstance(correction, CorrectionResult) and correction.deal_id is None and correction.amends == 8801


# -- replies, restarts, deletes ---------------------------------------------------------------------------


def test_a_reply_to_a_post_the_run_received_resolves_against_the_growing_window() -> None:
    """8702 then 8703 as the export holds them: the reply finds its target because the run saw it, and the stop is amended to 86230."""
    run, _ = live([[channel_post(1, 8702, EXIT_8702, date=T8700), channel_post(2, 8703, REPLY_8703, date=T8700 + 60, reply_to=8702)]])

    per_post = follow(run)

    # as over the export: 8702 is an exit, a take change and a stop change; its reply is the correction that prices the stop
    assert [kinds([post]) for post in per_post] == [["exit", "take_change", "stop_change"], ["correction"]]
    correction = next(iter(per_post[1]))
    assert isinstance(correction, CorrectionResult) and correction.amends == 8702
    assert correction.stop is not None and correction.stop.price == "86230"
    # btc_l_22 was never announced in this process: the restart finds the deal as never announced (U-NEVER-ANNOUNCED)
    exit_result = per_post[0][0]
    assert isinstance(exit_result, ExitResult) and "U-NEVER-ANNOUNCED" in exit_result.flags


def test_a_reply_to_a_message_from_before_the_run_is_unresolved_not_guessed() -> None:
    """A restart in the middle: the reply's target was never received, so the profile marks it unresolved instead of amending anything."""
    run, _ = live([[channel_post(1, 8703, REPLY_8703, date=T8700, reply_to=8702)]])

    per_post = follow(run)

    assert kinds(per_post) == ["unprocessed"]
    unresolved = per_post[0][0]
    assert getattr(unresolved, "reason", None) == "target_not_in_window"
    assert unresolved.source.message_id == 8703


def test_a_deleted_message_is_a_no_signal_naming_it_and_leaves_the_ledger_as_it_was() -> None:
    """A relay reports 8702 deleted: no exit, no retraction — the result says why, and carries the message id."""
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [channel_post(2, 8701, ACTIVATED_8701, date=T8700 + 60), deletion(3, 8701, date=T8700 + 90)]])

    per_post = follow(run)

    assert kinds(per_post) == ["entry", "entry", "no_signal"]
    deleted = next(iter(per_post[2]))
    assert isinstance(deleted, NoSignalResult)
    assert deleted.reason == "message_deleted" and deleted.deal_id is None
    assert deleted.source.message_id == 8701
    assert [deal.deal_id for deal in run.snapshot().open] == ["1000pepe_l_25"]


# -- re-delivery: one message -----------------------------------------------------------------------------


def forward_of(message_id: int, origin_date: int, update_id: int, text: str, *, forward_message_id: int = 42) -> dict[str, Any]:
    """The channel's post ``message_id`` forwarded into the bot's chat: the owner's production path (O28)."""
    return forwarded_post(
        update_id,
        origin_message_id=message_id,
        origin_date=origin_date,
        forward_date=origin_date + 600,
        forward_message_id=forward_message_id,
        text=text,
    )


def assert_duplicate_delivery(post: list[Result], message_id: int) -> None:
    """One ``no_signal`` naming the re-delivered message, bound to no deal, carried by nothing on the wire."""
    (skipped,) = post
    assert isinstance(skipped, NoSignalResult)
    assert skipped.reason == "duplicate_delivery" and skipped.deal_id is None and skipped.side is None
    assert skipped.source.message_id == message_id and skipped.flags == ()
    assert skipped.wire.support == "uncarryable" and skipped.wire.notes == ("W-LEDGER-ONLY",)
    assert skipped.state_after is None


def test_the_same_post_forwarded_twice_is_one_entry_and_one_visible_skip() -> None:
    """The owner forwards the 📌 twice: one entry, one no_signal naming the duplicate, one deal in the ledger."""
    run, _ = live([[forward_of(8700, T8700, 1, PIN_8700)], [forward_of(8700, T8700, 2, PIN_8700, forward_message_id=43)]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"]]
    assert_duplicate_delivery(per_post[1], 8700)
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]


def test_a_direct_post_and_a_forward_of_it_are_one_message_whichever_comes_first() -> None:
    """The bot administrates the channel and the owner forwards to it as well: the post arrives both ways and enters once."""
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [forward_of(8700, T8700, 2, PIN_8700)]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"]]
    assert_duplicate_delivery(per_post[1], 8700)
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]

    run, _ = live([[forward_of(8700, T8700, 1, PIN_8700)], [channel_post(2, 8700, PIN_8700, date=T8700)]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"]]
    assert_duplicate_delivery(per_post[1], 8700)


def test_the_same_update_delivered_twice_is_one_message() -> None:
    """The Bot API's at-least-once delivery hands the same update over again: the second time is reported, not applied."""
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [channel_post(1, 8700, PIN_8700, date=T8700)]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"]]
    assert_duplicate_delivery(per_post[1], 8700)
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]


def test_the_stale_original_forwarded_after_its_edit_was_applied_yields_no_third_result() -> None:
    """📌 entered, its edit corrected it to «Отложка на 2 СП», then the pre-edit 📌 is forwarded: not a third result re-asserting the stale text."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [edited_channel_post(2, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)],
            [forward_of(8700, T8700, 3, PIN_8700, forward_message_id=44)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["correction"], ["no_signal"]]
    assert_duplicate_delivery(per_post[2], 8700)
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"  # the edited size stands


def test_a_redelivered_partial_exit_does_not_exit_again() -> None:
    """📌 → activated → «закрыл треть позы» → the same «закрыл треть позы» forwarded: the remainder goes 1 → 0.6667 and stays there."""
    exit_third = "#1000pepe_l_25 - закрыл треть позы"
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [channel_post(2, 8701, ACTIVATED_8701, date=T8700 + 60)],
            [channel_post(3, 8702, exit_third, date=T8700 + 120)],
            [forward_of(8702, T8700 + 120, 4, exit_third, forward_message_id=45)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["entry"], ["exit"], ["no_signal"]]
    assert isinstance(per_post[2][0], ExitResult) and per_post[2][0].state_after is not None
    assert per_post[2][0].state_after.remaining == "0.6667"
    assert_duplicate_delivery(per_post[3], 8702)
    assert [deal.remaining for deal in run.snapshot().open] == ["0.6667"]


def test_a_relayed_deletion_delivered_twice_is_reported_once_and_then_as_a_duplicate() -> None:
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [deletion(2, 8701, date=T8700 + 90)], [deletion(3, 8701, date=T8700 + 90)]])

    per_post = follow(run)

    reasons = [result.reason for post in per_post for result in post if isinstance(result, NoSignalResult)]
    assert reasons == ["message_deleted", "duplicate_delivery"]
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]


def test_an_edit_after_a_deletion_report_amends_the_deal_as_any_edit_does() -> None:
    """A relay reports 📌 deleted, then the channel edits it to «Отложка на 2 СП»: the report is informational — it leaves the ledger as the entry did — and the edit is the correction of the deal, not a skip."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [deletion(2, 8700, date=T8700 + 90)], [edited_channel_post(3, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)]])

    results = run.results()
    assert kinds([next(results)]) == ["entry"]
    after_entry = run.snapshot()

    (report,) = next(results)
    assert isinstance(report, NoSignalResult) and report.reason == "message_deleted" and report.source.message_id == 8700
    assert run.snapshot() == after_entry  # the deletion never touches the ledger

    (correction,) = next(results)
    assert isinstance(correction, CorrectionResult) and correction.amends == 8700 and correction.deal_id == "1000pepe_l_25"
    assert correction.state_after is not None and correction.state_after.accumulated_size == "2"
    without, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [edited_channel_post(2, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)]])
    follow(without)
    assert run.snapshot() == without.snapshot()  # what the post and its edit alone leave: the report changed nothing between them


def test_a_deletion_reported_twice_then_an_edit_is_one_report_one_skip_and_the_correction() -> None:
    """The relay reports the deletion twice, then the channel edits the message: one ``message_deleted``, one duplicate of the report, and the edit still goes through as the correction."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [deletion(2, 8700, date=T8700 + 90)],
            [deletion(3, 8700, date=T8700 + 90)],
            [edited_channel_post(4, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"], ["no_signal"], ["correction"]]
    reasons = [result.reason for post in per_post for result in post if isinstance(result, NoSignalResult)]
    assert reasons == ["message_deleted", "duplicate_delivery"]
    correction = next(iter(per_post[3]))
    assert isinstance(correction, CorrectionResult) and correction.amends == 8700
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"


# -- a re-delivered edit: one revision --------------------------------------------------------------------


def test_the_same_edit_delivered_three_times_is_one_correction_then_two_visible_skips() -> None:
    """📌 entered, its edit corrected it to «Отложка на 2 СП», and the same edit is handed over twice more: one correction, then one skip per re-delivery — never a second identical correction, and the dedupe does not spend itself on the first match."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    edit = edited_channel_post(2, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [edit], [edit], [edit]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["correction"], ["no_signal"], ["no_signal"]]
    assert isinstance(per_post[1][0], CorrectionResult)
    for skip in per_post[2:]:
        assert_duplicate_delivery(skip, 8700)
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"  # the edit applied once

    once, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)], [edit]])
    follow(once)
    assert run.snapshot() == once.snapshot()  # the ledger is what the edit alone leaves: the re-deliveries touched nothing


def test_an_edit_of_the_same_second_with_new_text_is_another_revision_and_goes_through() -> None:
    """Two edits within one second, «на 2 СП» then «на 3 СП»: the text tells the revisions apart, so a second correction goes out and the ledger holds 3."""
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [edited_channel_post(2, 8700, PIN_8700.replace("Отложка", "Отложка на 2 СП"), date=T8700, edit_date=T8700 + 600)],
            [edited_channel_post(3, 8700, PIN_8700.replace("Отложка", "Отложка на 3 СП"), date=T8700, edit_date=T8700 + 600)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["correction"], ["correction"]]
    assert all(isinstance(post[0], CorrectionResult) and post[0].amends == 8700 for post in per_post[1:])
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "3"


def test_the_same_text_at_a_later_edit_time_is_another_revision() -> None:
    """«на 2 СП», then «на 3 СП», then back to «на 2 СП» a minute later: the edit time tells the third from the first, so it goes through and the ledger holds 2."""
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [edited_channel_post(2, 8700, PIN_8700.replace("Отложка", "Отложка на 2 СП"), date=T8700, edit_date=T8700 + 600)],
            [edited_channel_post(3, 8700, PIN_8700.replace("Отложка", "Отложка на 3 СП"), date=T8700, edit_date=T8700 + 900)],
            [edited_channel_post(4, 8700, PIN_8700.replace("Отложка", "Отложка на 2 СП"), date=T8700, edit_date=T8700 + 1200)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["correction"], ["correction"], ["correction"]]
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"


def test_a_forward_of_an_edited_post_is_a_duplicate_of_the_original() -> None:
    """📌 entered and was edited to «Отложка на 2 СП»; the owner then forwards the post, which carries the edited text: the forward resolves to the original id and reads as its duplicate, not as a third result."""
    edited_pin = PIN_8700.replace("Отложка", "Отложка на 2 СП")
    run, _ = live(
        [
            [channel_post(1, 8700, PIN_8700, date=T8700)],
            [edited_channel_post(2, 8700, edited_pin, date=T8700, edit_date=T8700 + 600)],
            [forward_of(8700, T8700, 3, edited_pin, forward_message_id=46)],
        ]
    )

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["correction"], ["no_signal"]]
    assert_duplicate_delivery(per_post[2], 8700)
    announced = run.snapshot().announced
    assert [deal.deal_id for deal in announced] == ["1000pepe_l_25"] and announced[0].accumulated_size == "2"


def test_a_redelivered_edit_of_a_message_from_before_the_run_is_one_sighting_then_a_duplicate() -> None:
    """A restarted process sees only the edit of an old 📌, and the same edit arrives twice: the first sighting is applied as it stands, the second is its duplicate — the edit reads at the post's time whichever delivery carries it."""
    edit = edited_channel_post(1, 8700, PIN_8700, date=T8700 - 3600, edit_date=T8700)
    run, _ = live([[edit], [edit]])

    per_post = follow(run)

    assert [kinds([post]) for post in per_post] == [["entry"], ["no_signal"]]
    entry = per_post[0][0]
    assert isinstance(entry, EntryResult)
    assert entry.source.time is not None and int(entry.source.time.timestamp()) == T8700 - 3600
    assert_duplicate_delivery(per_post[1], 8700)
    assert [deal.deal_id for deal in run.snapshot().announced] == ["1000pepe_l_25"]


# -- where a run starts ----------------------------------------------------------------------------------


def test_a_fresh_start_confirms_the_backlog_and_emits_nothing_old() -> None:
    """``run_live`` without ``from_backlog``: yesterday's 📌, queued by the Bot API, is confirmed and never emitted; what arrives after it is."""
    transport = FakeTransport([[channel_post(1, 8700, PIN_8700, date=T8700 - DAY)], [], [channel_post(2, 8701, ACTIVATED_8701, date=T8700)]])
    run = run_live(settings(), transport=transport, photos=False, limit=1)

    per_post = follow(run)

    assert kinds(per_post) == ["entry"] and per_post[0][0].source.message_id == 8701
    assert transport.calls == [(0, 0), (2, 0), (2, 30)]
    assert run.snapshot().announced == ()  # the backlog's 📌 never reached the engine: 8701's activation met a never-announced deal


def test_run_live_with_from_backlog_yields_what_is_queued() -> None:
    transport = FakeTransport([[channel_post(1, 8700, PIN_8700, date=T8700 - DAY)]])
    run = run_live(settings(), transport=transport, photos=False, limit=1, from_backlog=True)

    per_post = follow(run)

    assert kinds(per_post) == ["entry"] and per_post[0][0].source.message_id == 8700
    assert transport.calls == [(0, 30)]


def test_run_live_with_a_state_file_resumes_where_the_last_run_stopped(tmp_path: Path) -> None:
    state = tmp_path / "analyst-offset"

    first = run_live(settings(), transport=FakeTransport([[channel_post(1, 8700, PIN_8700, date=T8700)], [channel_post(2, 8701, ACTIVATED_8701, date=T8700 + 60)]]), photos=False, limit=1, from_backlog=True, state_file=state)
    assert kinds(follow(first)) == ["entry"]
    assert state.read_text(encoding="utf-8") == "2\n"

    # the second run resumes from the saved offset: the Bot API hands over what was not finished, and nothing before it
    transport = FakeTransport([[channel_post(2, 8701, ACTIVATED_8701, date=T8700 + 60)]])
    second = run_live(settings(), transport=transport, photos=False, limit=1, state_file=state)
    per_post = follow(second)

    assert kinds(per_post) == ["entry"] and transport.calls == [(2, 30)]
    assert state.read_text(encoding="utf-8") == "3\n"  # the offset alone, nothing of the results
    assert sorted(path.name for path in tmp_path.iterdir()) == ["analyst-offset"]


def test_a_state_file_that_is_not_one_is_a_usage_error_before_anything_is_polled(tmp_path: Path) -> None:
    state = tmp_path / "analyst-offset"
    state.write_text("not an offset\n", encoding="utf-8")
    transport = FakeTransport([])

    with pytest.raises(SourceUnavailableError, match="does not hold an update offset"):
        run_live(settings(), transport=transport, photos=False, state_file=state)

    assert transport.calls == []


# -- photos -------------------------------------------------------------------------------------------------


def test_a_photo_is_read_by_the_chart_reader_when_one_is_configured() -> None:
    """With the chart reader on, the downloaded photo goes through it; garbage bytes read as an unread chart, said so."""
    run, transport = live([[channel_post(1, 8700, PIN_8700, date=T8700, photo=photo_sizes("p", "u"))]], photos=True, ocr="rapidocr")

    per_post = follow(run)

    assert transport.files_requested == ["p"]
    entry = next(iter(per_post[0]))
    assert isinstance(entry, EntryResult)
    assert "U-LEVEL-ON-CHART" in entry.flags and "U-CHART-UNREAD" in entry.flags


def test_the_run_removes_its_photo_directory_after_the_last_result() -> None:
    before = live_photo_dirs()
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700, photo=photo_sizes())]])
    (created,) = live_photo_dirs() - before

    per_post = follow(run)

    entry = per_post[0][0]
    assert isinstance(entry, EntryResult) and entry.source.photo == "8700_AQADdXcxG3Y8gQ.jpg"  # the name under the run's directory, carried on the result's source
    assert not created.exists()
    assert live_photo_dirs() == before


def test_an_edited_chart_is_downloaded_and_the_chart_reader_reads_the_new_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """The chart replaced on edit: the edit carries another photo — another ``file_unique_id`` — so it is downloaded under its own name, and the reader is handed that file for the correction, never the original's."""
    read: list[Path] = []

    def recording(config: AnalystSettings) -> ChartReaderProtocol | None:
        selected = select_chart_reader(config)
        assert selected is not None
        inner: ChartReaderProtocol = selected  # bound non-optional: the narrowing does not reach into the class below

        class Recording:
            def read(self, image_path: Path, hint: ChartHint) -> ChartReading:
                read.append(image_path)
                assert image_path.read_bytes() == PHOTO_BYTES  # the reader is handed a file that is still under the run's directory
                return inner.read(image_path, hint)

        return Recording()

    monkeypatch.setattr("analyst.app.flow.select_chart_reader", recording)
    caption = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    run, transport = live(
        [
            [channel_post(1, 8700, None, date=T8700, caption=caption, photo=photo_sizes("chart", "chart-1"))],
            [edited_channel_post(2, 8700, None, date=T8700, edit_date=T8700 + 600, caption=caption.replace("Отложка", "Отложка на 2 СП"), photo=photo_sizes("chart-2", "chart-2"))],
        ],
        photos=True,
        ocr="rapidocr",
    )

    per_post = follow(run)

    assert transport.files_requested == ["chart", "chart-2"]  # the replaced chart's own file_id is asked for: what the message now carries
    entry, correction = per_post[0][0], per_post[1][0]
    assert isinstance(entry, EntryResult) and entry.source.photo == "8700_chart-1.jpg"
    assert isinstance(correction, CorrectionResult) and correction.source.photo == "8700_chart-2.jpg"
    assert [path.name for path in read] == ["8700_chart-1.jpg", "8700_chart-2.jpg"]  # the correction was read from the new file
    assert len({path.parent for path in read}) == 1  # both under the one run-scoped directory


# -- failures and interrupts -------------------------------------------------------------------------------


def test_a_transport_failure_ends_the_run_with_its_error_and_still_removes_the_photo_directory() -> None:
    before = live_photo_dirs()
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700, photo=photo_sizes())]], on_exhausted=TelegramTransportError("getUpdates: HTTP 401: Unauthorized"))
    (created,) = live_photo_dirs() - before
    collected: list[list[Result]] = []

    with pytest.raises(TelegramTransportError, match="getUpdates: HTTP 401: Unauthorized"):
        for results in run.results():
            collected.append(results)

    assert kinds(collected) == ["entry"]  # the first post's results went out before the failing poll
    assert not created.exists()
    assert live_photo_dirs() == before


def test_an_interrupt_propagates_and_the_photo_directory_is_removed() -> None:
    before = live_photo_dirs()
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700, photo=photo_sizes())]], on_exhausted=KeyboardInterrupt())
    (created,) = live_photo_dirs() - before
    collected: list[list[Result]] = []

    with pytest.raises(KeyboardInterrupt):
        for results in run.results():
            collected.append(results)

    assert kinds(collected) == ["entry"]  # the interrupt is raised on the next poll, after the first post's results
    assert not created.exists()
    assert live_photo_dirs() == before


def test_the_results_are_the_shared_result_form() -> None:
    run, _ = live([[channel_post(1, 8700, PIN_8700, date=T8700)]])

    per_post = follow(run)

    first = dicts([result for results in per_post for result in results])[0]
    assert first["deal"] == "1000pepe_l_25" and first["kind"] == "entry"
    assert first["source"]["message_id"] == 8700  # type: ignore[index]
