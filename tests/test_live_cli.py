"""``analyst live`` against the fake transport: what it prints, how it ends, and what it never prints.

The CLI builds the Bot API client from the environment; these tests replace ``run_live`` as the
command sees it with the same function over a :class:`~tests.telegram_updates.FakeTransport`,
so nothing opens a socket. The fake answers the fresh start's confirmation poll with an empty
backlog and hands the scripted updates to the long polls. The token in the environment is the
tests' fake one, and every captured stream is checked not to contain it — a malformed one too.
"""

from __future__ import annotations

import importlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from analyst.adapters.cli import main
from analyst.adapters.telegram.live import TelegramTransportError
from analyst.config import AnalystSettings
from tests.profile_messages import MESSAGES
from tests.settings_support import CHANNEL, MALFORMED_TOKENS, TOKEN, live_environment
from tests.settings_support import (
    clear_settings_environment as _clear_settings_environment,
)
from tests.telegram_updates import (
    BOT_CHAT,
    FakeTransport,
    Update,
    channel_post,
    edited_channel_post,
    foreign_post,
    unix,
)

cli = importlib.import_module("analyst.adapters.cli.main")
"""The command module itself: the package's ``main`` attribute is the function, which shadows the module."""

T8700 = unix(2026, 1, 5, 20, 21, 32)
PIN = MESSAGES[8700].text or ""
EXIT = MESSAGES[8702].text or ""
REPLY = MESSAGES[8703].text or ""
LIVE_KWARGS = {"limit": None, "from_backlog": False, "state_file": None}
"""What ``analyst live`` asks ``run_live`` for by default: every limit, no backlog, no state file."""


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_settings_environment(monkeypatch)


@dataclass
class Feed:
    """What the fake transport hands the command, and what the command asked ``run_live`` for.

    Without a ``--limit`` the run never ends by itself, so an exhausted feed is interrupted, as
    the owner's Ctrl-C interrupts a real run; a test that wants another ending sets it.
    """

    batches: list[list[Update | dict[str, Any]]] = field(default_factory=list[list[Update | dict[str, Any]]])
    on_exhausted: BaseException | None = KeyboardInterrupt()
    kwargs: dict[str, Any] = field(default_factory=dict[str, Any])
    transport: FakeTransport | None = None


@pytest.fixture
def fed(monkeypatch: pytest.MonkeyPatch) -> Feed:
    """Replaces the command's ``run_live`` with the real one over a fake transport the test scripts."""
    feed = Feed()
    real = cli.run_live

    def run_live(settings: AnalystSettings, **kwargs: Any) -> Any:
        feed.kwargs = kwargs
        feed.transport = FakeTransport(feed.batches, on_exhausted=feed.on_exhausted, empty_backlog=True)
        return real(settings, transport=feed.transport, **kwargs)

    monkeypatch.setattr(cli, "run_live", run_live)
    return feed


@pytest.fixture
def live_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """The live environment with the chart reader off, so no OCR model loads."""
    live_environment(monkeypatch)
    monkeypatch.setenv("ANALYST_OCR_ENGINE", "none")


def scenario() -> list[list[Update | dict[str, Any]]]:
    """Three posts of the channel and one of another chat: an entry, an exit and its reply's correction."""
    return [
        [channel_post(1, 8700, PIN, date=T8700), foreign_post(2, 1, "other channel", date=T8700)],
        [channel_post(3, 8702, EXIT, date=T8700 + 60)],
        [channel_post(4, 8703, REPLY, date=T8700 + 120, reply_to=8702)],
    ]


def lines(captured: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in captured.splitlines()]


def test_live_prints_each_posts_results_as_they_arrive(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = scenario()

    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 0
    assert fed.kwargs == LIVE_KWARGS
    assert fed.transport is not None and fed.transport.calls == [(0, 0), (0, 30), (3, 30), (4, 30), (5, 30)]  # the fresh start's confirmation poll, then one poll per batch with the offset advancing; the last is the one the interrupt ends
    records = lines(captured.out)
    assert [record["kind"] for record in records] == ["entry", "exit", "take_change", "stop_change", "correction"]
    assert records[0]["deal"] == "1000pepe_l_25" and records[0]["source"]["message_id"] == 8700
    assert records[-1]["amends"] == 8702
    assert captured.err == f"analyst: live: polling the Bot API for channel {CHANNEL}; Ctrl-C to stop\n"
    assert TOKEN not in captured.out + captured.err


def test_live_limit_stops_after_n_updates_and_passes_the_limit_to_the_run(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = scenario()

    status = main(["live", "--limit", "3"])

    captured = capsys.readouterr()
    assert status == 0
    assert fed.kwargs == {**LIVE_KWARGS, "limit": 3}
    assert fed.transport is not None and fed.on_exhausted is not None and fed.transport.calls == [(0, 0), (0, 30), (3, 30)]  # two of the first batch and one of the second
    assert [record["kind"] for record in lines(captured.out)] == ["entry", "exit", "take_change", "stop_change"]


def test_live_from_backlog_is_passed_to_the_run_and_skips_the_confirmation_poll(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    """``--from-backlog``: nothing is confirmed first, so what the Bot API queued from before is yielded."""
    fed.batches = [[channel_post(1, 8700, PIN, date=T8700 - 86_400)]]

    status = main(["live", "--from-backlog", "--limit", "1"])

    captured = capsys.readouterr()
    assert status == 0
    assert fed.kwargs == {**LIVE_KWARGS, "from_backlog": True, "limit": 1}
    assert fed.transport is not None and fed.transport.calls == [(0, 30)]
    assert [record["kind"] for record in lines(captured.out)] == ["entry"]


def test_live_state_file_is_passed_to_the_run_and_holds_the_offset_after_it(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
    tmp_path: Path,
) -> None:
    """``--state-file PATH``: the source keeps the offset there as the run goes — the offset alone, never a result."""
    state = tmp_path / "analyst-offset"
    fed.batches = scenario()

    status = main(["live", "--state-file", str(state), "--limit", "3"])

    captured = capsys.readouterr()
    assert status == 0 and TOKEN not in captured.out + captured.err
    assert fed.kwargs == {**LIVE_KWARGS, "state_file": state, "limit": 3}
    assert state.read_text(encoding="utf-8") == "4\n"  # past the third update
    assert [path.name for path in tmp_path.iterdir()] == ["analyst-offset"]


def test_a_state_file_in_a_missing_directory_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
    tmp_path: Path,
) -> None:
    state = tmp_path / "missing" / "analyst-offset"

    status = main(["live", "--state-file", str(state)])

    captured = capsys.readouterr()
    assert status == 2
    assert captured.err == f"analyst: error: the directory of the state file {tmp_path / 'missing'} does not exist\n"
    assert fed.transport is not None and fed.transport.calls == []  # refused before anything was polled


def test_live_json_prints_one_array_at_exit(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = scenario()

    status = main(["live", "--json"])

    captured = capsys.readouterr()
    assert status == 0
    records = json.loads(captured.out)
    assert [record["kind"] for record in records] == ["entry", "exit", "take_change", "stop_change", "correction"]
    assert captured.out.startswith("[\n") and TOKEN not in captured.out


def test_live_summary_appends_the_ledger_summary_and_quiet_prints_it_alone(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = scenario()
    main(["live", "--summary"])
    with_results = capsys.readouterr()

    fed.batches = scenario()
    fed.kwargs = {}
    status = main(["live", "--summary", "--quiet"])
    quiet = capsys.readouterr()

    assert status == 0
    results_text = with_results.out[: with_results.out.index("open deals: ")]
    assert len(lines(results_text)) == 5
    assert "results: 5\n  by kind: correction 1, entry 1, exit 1, stop_change 1, take_change 1\n" in with_results.out
    assert with_results.out.endswith("  by wire support: supported 3, partial 1, uncarryable 1\n")
    assert "by flag: U-NEVER-ANNOUNCED 4, U-LEVEL-ON-CHART 1\n" in with_results.out  # btc_l_22's four results ride its never-announced flag; the 📌's levels stay on the chart
    assert "open deals: 1\n  btc_l_22 long BTC remaining 0.3333 of 1\n" in with_results.out  # btc_l_22 is open after its partial exit
    summary_text = with_results.out[with_results.out.index("open deals: ") :]
    assert quiet.out == summary_text and quiet.err == ""  # quiet: no lines, no status line, the summary only


def test_live_quiet_prints_nothing(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = scenario()

    status = main(["live", "--quiet"])

    captured = capsys.readouterr()
    assert status == 0
    assert captured.out == "" and captured.err == ""


def test_an_edited_post_prints_one_correction_and_no_second_entry(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = [[channel_post(1, 8700, PIN, date=T8700), edited_channel_post(2, 8700, PIN.replace("Отложка", "Отложка на 2 СП"), date=T8700, edit_date=T8700 + 1)]]

    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 0
    records = lines(captured.out)
    assert [record["kind"] for record in records] == ["entry", "correction"]
    assert records[1]["amends"] == 8700 and records[1]["after"]["accumulated_size"] == "2"


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["live", "--limit", "0"], "--limit must be at least 1"),
        (["live", "--limit", "-3"], "--limit must be at least 1"),
        (["live", "--limit", "two"], "invalid int value"),
        (["live", "--nope"], "unrecognized arguments"),
        (["live", "--export", "."], "unrecognized arguments"),
    ],
)
def test_a_wrong_command_line_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
    argv: list[str],
    expected: str,
) -> None:
    status = main(argv)

    captured = capsys.readouterr()
    assert status == 2
    assert captured.out == "" and expected in captured.err
    assert fed.kwargs == {}  # nothing was composed


def test_a_missing_token_is_a_settings_error_that_never_prints_the_rejected_value(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    fed: Feed,
) -> None:
    live_environment(monkeypatch, token="   ")

    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 2
    assert captured.err.startswith("analyst: error: invalid settings: ")
    assert "ANALYST_TELEGRAM_BOT_TOKEN is required when ANALYST_SOURCE_MODE is telegram" in captured.err
    assert fed.kwargs == {}


@pytest.mark.parametrize("token", MALFORMED_TOKENS, ids=["CR", "LF", "space"])
def test_a_malformed_token_is_a_settings_error_naming_the_variable_and_never_the_token(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    fed: Feed,
    token: str,
) -> None:
    """A CR, an LF or an inner space in the token: the environment is refused before anything is polled, and stderr names the variable alone (B1)."""
    live_environment(monkeypatch, token=token)

    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 2
    assert captured.out == ""
    assert captured.err == (
        "analyst: error: invalid settings: telegram_bot_token: "
        "Value error, ANALYST_TELEGRAM_BOT_TOKEN must be a Bot API token: the bot's numeric id, a colon, then letters, digits, - or _\n"
    )
    secret = token.split(":", 1)[1]
    assert token not in captured.err and secret not in captured.err and secret.strip() not in captured.err
    assert token.split(":", 1)[0] not in captured.err  # not even the id before the colon
    assert fed.kwargs == {} and fed.transport is None  # nothing was composed: the environment was refused first


def test_the_export_mode_is_a_usage_error_for_live(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    fed: Feed,
) -> None:
    """The default environment (``export``) is not the live one: the command says what it needs, and composes nothing."""
    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 2
    assert captured.err == "analyst: error: live receipt needs source_mode 'telegram': set ANALYST_SOURCE_MODE=telegram with ANALYST_CHANNEL_ID and ANALYST_TELEGRAM_BOT_TOKEN\n"
    assert fed.transport is not None and fed.transport.calls == []  # the composition refused before anything was polled


def test_a_transport_failure_exits_one_after_printing_what_arrived(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = [[channel_post(1, 8700, PIN, date=T8700)]]
    fed.on_exhausted = TelegramTransportError("getUpdates: HTTP 401: Unauthorized")

    status = main(["live", "--summary"])

    captured = capsys.readouterr()
    assert status == 1
    assert [record["kind"] for record in lines(captured.out)] == ["entry"]
    assert "open deals" not in captured.out  # a failed run prints no summary
    assert captured.err.endswith("analyst: error: getUpdates: HTTP 401: Unauthorized\n")
    assert TOKEN not in captured.out + captured.err


def test_an_interrupt_ends_the_run_cleanly_with_its_summary(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = [[channel_post(1, 8700, PIN, date=T8700)]]

    status = main(["live", "--summary"])

    captured = capsys.readouterr()
    results_text, _, summary_text = captured.out.partition("open deals: ")
    assert status == 0
    assert [record["kind"] for record in lines(results_text)] == ["entry"]
    assert summary_text.startswith("0\n") and "announced pendings: 1" in captured.out


def test_an_interrupt_with_json_still_prints_the_array_of_what_arrived(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    fed.batches = [[channel_post(1, 8700, PIN, date=T8700)]]

    status = main(["live", "--json"])

    captured = capsys.readouterr()
    assert status == 0
    assert [record["kind"] for record in json.loads(captured.out)] == ["entry"]


def test_live_help_names_its_flags(
    capsys: pytest.CaptureFixture[str],
    live_env: None,
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["live", "--help"])
    out = capsys.readouterr().out

    assert exc_info.value.code == 0
    for flag in ("--limit N", "--from-backlog", "--state-file PATH", "--json", "--summary", "--quiet"):
        assert flag in out
    assert "ANALYST_TELEGRAM_BOT_TOKEN" in out and "ANALYST_CHANNEL_ID" in out
    assert "never results" in out  # what the state file holds: the offset alone


def test_the_top_level_help_names_live(
    capsys: pytest.CaptureFixture[str],
    live_env: None,
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    out = capsys.readouterr().out

    assert exc_info.value.code == 0
    assert "live" in out and "Bot API" in out


def test_a_message_to_the_bot_that_is_not_a_forward_is_never_printed(
    capsys: pytest.CaptureFixture[str],
    fed: Feed,
    live_env: None,
) -> None:
    """The owner typing to the bot is no post of the channel: nothing is yielded for it, and it counts as one update."""
    fed.batches = [[{"update_id": 1, "message": {"message_id": 9, "date": T8700, "chat": {"id": BOT_CHAT, "type": "private"}, "text": "hi bot"}}, channel_post(2, 8700, PIN, date=T8700)]]

    status = main(["live"])

    captured = capsys.readouterr()
    assert status == 0
    records = lines(captured.out)
    assert [record["kind"] for record in records] == ["entry"]
    assert "hi bot" not in captured.out
