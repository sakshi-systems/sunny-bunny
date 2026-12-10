"""``analyst run --live``: the channel read as it posts through the composed engine — the export's result
lines as they come, the observations beside them on request, the summary with its ``live`` block, and the
exit codes; a real SIGTERM ending a process of its own cleanly (Phase 7).

No network: the composition is handed a scripted client in place of the real one.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from mozart_support import EXPORT, ROOT
from telegram_support import (
    REAL_CHAT,
    T0,
    TEST_CHAT,
    TOKEN,
    FakeTelegramClient,
    TelegramMedia,
    origin,
    post,
)

from analyst.adapters.cli.main import main
from analyst.adapters.output.json import json_line
from analyst.adapters.telegram.export import ExportReader
from analyst.adapters.telegram.live import TelegramClientError
from analyst.app import composition
from analyst.app.live import UNREAD_CHART, WARNING_LOG
from analyst.config import AnalystSettings
from analyst.domain.signals.results import Result

PROBES = (8704, 8713, 8920)
"""The smoke's three messages: an announce from the market, a take, a retraction."""
ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
WARNINGS = (f"important: message 8713 (2026-01-19T09:54:18Z): {WARNING_LOG}",)
"""The warning log of the three probes alone in a session (RES-8, O44): the take's tag was never announced in
front of the engine, so it is an unborn-deal record — a warning — and the loop logs its message as the record is
handed over: one line on stderr. The retraction 8920 is the channel's own correction of a wrong tag, not a
revision of an edit: its record carries no importance (O39 is asked of edits alone)."""


def warnings() -> str:
    """The session's log on stderr when nothing else is logged: the warning line."""
    return "".join(f"{line}\n" for line in WARNINGS)


@pytest.fixture(autouse=True)
def live_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """What a live run needs in the environment — the test channel and a token of the right shape — and
    nothing else of the settings. The stop signals are softened for the test's sake: a stray one must not
    stop the test run (the scripted client ends a session by sending SIGINT to its own process)."""
    for name in tuple(os.environ):
        if name.startswith("ANALYST_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(TEST_CHAT))
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)
    before = {number: signal.getsignal(number) for number in (signal.SIGINT, signal.SIGTERM)}
    for number in before:
        signal.signal(number, lambda number, frame: None)
    yield
    for number, handler in before.items():
        signal.signal(number, handler)


def probes() -> list[Any]:
    return [observation for observation in ExportReader(EXPORT).observations() if observation.id in PROBES]


def probes_as_forwards(**options: Any) -> FakeTelegramClient:
    """The three probes forwarded from the real channel into the test channel, their photos' bytes held
    under their references."""
    forwarded_at = T0 + timedelta(days=200)
    return FakeTelegramClient(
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
            for index, probe in enumerate(probes())
        ),
        photos={reference.path: (EXPORT / reference.path).read_bytes() for probe in probes() for reference in probe.photos if reference.path is not None},
        **options,
    )


def scripted(monkeypatch: pytest.MonkeyPatch, fake: FakeTelegramClient) -> FakeTelegramClient:
    """Put the scripted client where the composition builds the real one."""

    def factory(token: str) -> FakeTelegramClient:
        return fake

    monkeypatch.setattr(composition, "BotApiTelegramClient", factory)
    return fake


def run_live_command(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, list[str], str]:
    code = main(["run", *arguments])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err


def load(lines: Sequence[str]) -> list[dict[str, Any]]:
    return [json.loads(line) for line in lines]


def export_lines(charts: str = "off", ids: tuple[int, ...] = PROBES) -> list[str]:
    """The export path's results for the same messages, as JSON lines with the source named as the live
    one's — the one difference between a live result and its export twin."""
    export = composition.compose(AnalystSettings(export_path=EXPORT, charts=charts))  # type: ignore[arg-type]
    assert export.source is not None
    selected = [observation for observation in export.source.observations() if observation.id in ids]
    results: list[Result] = export.run(selected)
    return [
        json_line(result).replace('"export:', '"telegram:').replace('"source":"export"', '"source":"telegram"')
        for result in results
    ]


# ---- settings and arguments ---------------------------------------------------------------------------------------


def test_live_without_the_token_exits_2_naming_it(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANALYST_TELEGRAM_BOT_TOKEN")

    code, lines, err = run_live_command(capsys, "--live")

    assert (code, lines) == (2, []) and "analyst run: error" in err and "ANALYST_TELEGRAM_BOT_TOKEN" in err


def test_live_without_the_channel_exits_2_naming_it_and_never_shows_the_token(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANALYST_CHANNEL_ID")

    code, lines, err = run_live_command(capsys, "--live")

    assert (code, lines) == (2, []) and "ANALYST_CHANNEL_ID" in err
    assert TOKEN not in err and TOKEN[-12:] not in err, "the values the settings were given are not quoted back"


def test_live_takes_the_channel_by_its_username_too(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "@Mozart_Analyst_Test")
    scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))

    code, _, err = run_live_command(capsys, "--live", "--charts", "off", "--summary")

    assert code == 0 and json.loads(err.strip().splitlines()[-1])["live"]["channel"] == "@Mozart_Analyst_Test"


def test_live_refuses_the_export_selections_and_the_export(capsys: pytest.CaptureFixture[str]) -> None:
    """``--id``, ``--since``, ``--until``, ``--no-context`` and ``--export`` read a saved export; ``--live``
    reads the channel. Nothing is printed on a refusal."""
    for arguments, expected in (
        (("--id", "8700"), "--live reads the channel"),
        (("--since", "2026-04-17"), "--live reads the channel"),
        (("--until", "2026-04-18"), "--live reads the channel"),
        (("--no-context",), "--live reads the channel"),
        (("--export", str(EXPORT)), "one of the two"),
    ):
        code, lines, err = run_live_command(capsys, "--live", "--charts", "off", *arguments)
        assert (code, lines) == (2, []) and expected in err, arguments


def test_observations_belong_to_a_live_run(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_live_command(capsys, "--export", str(EXPORT), "--charts", "off", "--observations")

    assert (code, lines) == (2, []) and "--observations prints what a --live run reads" in err


def test_an_export_read_in_a_telegram_environment_is_told_to_go_live(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """``ANALYST_SOURCE_MODE=telegram`` set and no ``--live`` passed: the export command does not quietly
    sit in a poll — it says which of the two was meant."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_EXPORT_PATH", str(EXPORT))

    code, lines, err = run_live_command(capsys, "--id", "8700")

    assert (code, lines) == (2, []) and "pass --live" in err


def test_live_with_an_out_whose_directory_is_missing_exits_2(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))
    out = tmp_path / "nowhere" / "results.jsonl"

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--out", str(out))

    assert (code, lines) == (2, []) and "--out" in err and "is not a directory" in err
    assert fake.calls == [], "told before anything is read: the channel was never polled"


# ---- the stream and the summary -----------------------------------------------------------------------------------


def test_live_prints_each_result_as_the_export_would_for_the_same_messages(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The three probes forwarded into the test channel, alone in a session: the result lines are the
    export's for the same three messages read alone, the source named ``telegram``, and the summary is one
    JSON object on stderr with a ``live`` block naming the channel and what stopped the loop."""
    fake = scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--summary")

    assert code == 0 and lines == export_lines()
    records = load(lines)
    assert all(record["source"] == "telegram" for record in records)
    assert sorted({record["message_id"] for record in records}) == list(PROBES), "each forward is read under its origin's id"
    assert err.startswith(warnings()), "the unborn record is logged as it is handed over; the summary follows"
    (summary_line,) = err.strip().splitlines()[len(WARNINGS):]
    summary = json.loads(summary_line)
    assert (summary["observations"], summary["context_observations"], summary["results"]) == (3, 0, len(records))
    assert summary["charts"] is None and summary["deletes"] == 0 and summary["important"] == 2, "the warning log is counted in the summary too (RES-8): 8713's unborn record and the unborn record 8920's retraction carries"
    assert summary["live"] == {"channel": TEST_CHAT, "stopped_by": "SIGINT", "ignored_updates": 0, "duplicate_updates": 0, "charts_unread": []}
    assert list(summary)[-1] == "live" and fake.closed is True
    assert TOKEN not in err and TOKEN not in "".join(lines)


def test_live_without_summary_prints_results_only(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off")

    assert (code, err) == (0, warnings()) and lines == export_lines(), "results alone on stdout; the warning log is the only thing on stderr"


def test_live_observations_print_each_observation_before_its_results(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """``--observations``: each observation as it is read, in the form of ``analyst observations``, before
    its results — the evidence of the seam. A forward shows its origin's id and time, and the forward flag."""
    scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--observations")

    assert code == 0 and err == warnings()
    records = load(lines)
    observations = [record for record in records if "kind" in record and "message_id" not in record]
    results = [record for record in records if "message_id" in record]
    assert [observation["id"] for observation in observations] == list(PROBES)
    assert all(observation["source"] == "telegram" and observation["forwarded"] is True and observation["kind"] == "message" for observation in observations)
    assert (observations[0]["sent_at"], observations[0]["text"]) == ("2026-01-14T18:55:03Z", ANNOUNCE)
    assert observations[0]["media"] == [{"kind": "photo", "path": "photos/photo_5761@15-01-2026_00-55-03.jpg"}]
    assert (observations[1]["reply_to"], observations[2]["reply_to"]) == (8707, 8915)
    assert observations[2]["text"] == "извиняюсь, это #vet_l_5, а не #neo_l_3"
    assert results == [json.loads(line) for line in export_lines()], "the results are the export's, after their observations"
    kinds = ["observation" if "kind" in record and "message_id" not in record else "result" for record in records]
    assert kinds.index("result") > kinds.index("observation") and kinds.count("observation") == 3


def test_live_out_takes_the_results_and_the_summary_goes_to_stdout(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))
    out = tmp_path / "results.jsonl"

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--out", str(out), "--summary")

    assert (code, err) == (0, warnings()) and len(lines) == 1, "the log is always on stderr, whatever stream takes the results"
    summary = json.loads(lines[0])
    assert summary["live"]["stopped_by"] == "SIGINT" and (summary["observations"], summary["results"]) == (3, summary["results"])
    written = out.read_text(encoding="utf-8")
    assert written.splitlines() == export_lines() and written.endswith("\n")


def test_live_with_charts_on_reads_each_photo_through_the_client(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Charts on — the default: the prices the text leaves to the chart are read off the photo the client
    fetched, with the real OCR, and are the export's for the same message (the probe 8704: entry, take and
    stop as its chart draws them)."""
    fake = scripted(monkeypatch, probes_as_forwards(stop_when_dry=True))

    code, lines, err = run_live_command(capsys, "--live", "--summary")

    assert code == 0 and lines == export_lines(charts="on")
    summary = json.loads(err.strip().splitlines()[-1])
    assert summary["charts"] is not None and summary["charts"]["images"] == 2 and summary["charts"]["per_image_seconds"] > 0
    assert len(fake.fetched) == 2, "8704's and 8713's photos, fetched by their file references"


def test_live_logs_a_message_whose_chart_could_not_be_read_as_important(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A photo the network fails to deliver — the scripted client's failure outlasts its retries — costs
    the chart, not the message (the setter's decision on the Phase 7 review's open point 2): the session
    reads on, the result lines are what the export gives for the same messages with the levels left to
    the chart unresolved, one ``important:`` line on stderr names the message as its results are printed,
    and the summary's ``live`` block lists it under ``charts_unread``."""

    probes_client = probes_as_forwards(stop_when_dry=True)

    class Gone(FakeTelegramClient):
        def photo(self, file_id: str) -> bytes | None:
            self.fetched.append(file_id)
            raise TelegramClientError("NetworkError: connection reset", transient=True)

    scripted(monkeypatch, Gone(*probes_client.batches, stop_when_dry=True))

    code, lines, err = run_live_command(capsys, "--live", "--summary")

    assert code == 0 and lines == export_lines(), "read from the text alone, the three probes give the text-only records"
    *logged, summary_line = err.strip().splitlines()
    assert [line.split(": ", 2)[:2] for line in logged] == [
        ["important", "message 8704 (2026-01-14T18:55:03Z)"],
        ["important", "message 8713 (2026-01-19T09:54:18Z)"],
        ["important", "message 8713 (2026-01-19T09:54:18Z)"],
    ]
    assert [line.endswith(f": {UNREAD_CHART}") for line in logged] == [True, True, False], "8704's and 8713's photos are the two the client could not deliver; each is logged once its results are printed"
    assert logged[2] in WARNINGS, "and the unborn record is logged besides — the warning log (O44)"
    summary = json.loads(summary_line)
    assert summary["live"]["charts_unread"] == [8704, 8713] and summary["charts"] is not None and summary["charts"]["images"] == 2


def test_live_ends_with_exit_2_and_the_cause_when_the_bot_api_refuses_the_token(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A final error of the client — the token refused — ends the loop and the command: exit 2, the cause
    on stderr, the token redacted by the client and absent from everything printed."""

    class Refusing(FakeTelegramClient):
        def updates(self, offset: int | None, timeout: float) -> tuple[Any, ...]:
            raise TelegramClientError("InvalidToken: The token `[token]` was rejected by the server.")

    fake = scripted(monkeypatch, Refusing())

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--summary")

    assert (code, lines) == (2, []) and "analyst run: error" in err and "InvalidToken" in err and "[token]" in err
    assert TOKEN not in err and fake.closed is True


def test_a_post_in_another_chat_is_passed_over_and_counted(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeTelegramClient(
        (
            post(1, update_id=10, at=T0, text=ANNOUNCE, chat_id=-999, username="another_channel"),
            post(8704, update_id=11, at=T0, text=ANNOUNCE),
        ),
        stop_when_dry=True,
    )
    scripted(monkeypatch, fake)

    code, lines, err = run_live_command(capsys, "--live", "--charts", "off", "--summary")

    assert code == 0 and sorted({record["message_id"] for record in load(lines)}) == [8704]
    live = json.loads(err.strip())["live"]
    assert (live["ignored_updates"], live["duplicate_updates"], live["stopped_by"]) == (1, 0, "SIGINT")


# ---- a real signal, in a process of its own ------------------------------------------------------------------------

CHILD = """
import sys
from datetime import timedelta
sys.path.insert(0, "tests")
import analyst.app.composition as composition
from telegram_support import REAL_CHAT, T0, FakeTelegramClient, origin, post
from analyst.adapters.cli.main import main

fake = FakeTelegramClient(
    (post(500, update_id=100, at=T0 + timedelta(days=200), text="📌 ZEN / USDT - 1D\\n\\nС текущих\\n\\n#zen_l_1", forward=origin(REAL_CHAT, 8704, T0)),),
    block_when_idle=True,
)
close = fake.close
def closed():
    close()
    open(sys.argv[1], "w").write("closed")
fake.close = closed
composition.BotApiTelegramClient = lambda token: fake
sys.exit(main(["run", "--live", "--charts", "off", "--out", sys.argv[2], "--summary"]))
"""


def test_a_real_sigterm_ends_a_live_process_where_it_waits(tmp_path: Path) -> None:
    """The command as an operator runs it, in a process of its own: it writes its results as they come,
    sits in its poll, and a SIGTERM ends it — exit 0, the client closed, the summary on stderr saying what
    stopped it. The scripted client stands in for the real one; nothing touches the network."""
    marker, out = tmp_path / "closed", tmp_path / "results.jsonl"
    environment = {name: value for name, value in os.environ.items() if not name.startswith("ANALYST_")}
    environment.update({"ANALYST_CHANNEL_ID": str(TEST_CHAT), "ANALYST_TELEGRAM_BOT_TOKEN": TOKEN})
    process = subprocess.Popen(
        [sys.executable, "-c", CHILD, str(marker), str(out)],
        cwd=ROOT,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline and not (out.exists() and out.read_bytes().count(b"\n") >= 1):
            assert process.poll() is None, "the process ended before its first result"
            time.sleep(0.2)
        assert out.exists() and out.read_bytes().count(b"\n") == 1, "its one result was written as it came"
        assert process.poll() is None and not marker.exists(), "it then sits in its poll, nothing closed"
        time.sleep(0.5)
        process.send_signal(signal.SIGTERM)
        stdout, stderr = process.communicate(timeout=60)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()

    assert process.returncode == 0, (process.returncode, stdout, stderr[-800:])
    assert stderr == "" and marker.read_text() == "closed", "with --out the summary is the one line on stdout; the loop said nothing else"
    (written,) = out.read_text(encoding="utf-8").splitlines()
    record = json.loads(written)
    assert (record["message_id"], record["source"], record["action"]) == (8704, "telegram", "entry_market")
    (line, *rest) = stdout.splitlines()
    assert rest == []
    summary = json.loads(line)
    assert summary["live"] == {"channel": TEST_CHAT, "stopped_by": "SIGTERM", "ignored_updates": 0, "duplicate_updates": 0, "charts_unread": []}
    assert (summary["observations"], summary["results"]) == (1, 1) and TOKEN not in stdout
