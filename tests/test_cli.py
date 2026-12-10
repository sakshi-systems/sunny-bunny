"""The ``analyst observations`` CLI: JSON lines, counts, windows, defaults and exit codes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from analyst.adapters.cli.main import main

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "reference/telegram-signals/ChatExport_2026-11-02_sample"
EXPORT_OPTION = ["--export", str(EXPORT)]
COUNTS = {"messages": 576, "photos": 470, "replies": 330, "edits": 0, "deletes": 0, "voice": 2, "window": 576, "context": 0}
KEY_ORDER = [
    "source", "id", "kind", "sent_at", "observed_at", "reply_to", "text", "media",
    "forwarded", "voice", "edited", "edited_at", "joined", "context_only", "markers",
]


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.startswith("ANALYST_"):
            monkeypatch.delenv(name)


def run_cli(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, list[str], str]:
    code = main(["observations", *arguments])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err


def parse(lines: list[str]) -> list[dict[str, object]]:
    return [json.loads(line) for line in lines]


# --- Output shape -------------------------------------------------------------------------------------------


def test_summary_prints_the_canonical_counts(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_cli(capsys, *EXPORT_OPTION, "--summary")
    assert (code, err) == (0, "")
    assert len(lines) == 1 and json.loads(lines[0]) == COUNTS


def test_every_line_is_one_json_object_with_a_stable_key_order(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_cli(capsys, *EXPORT_OPTION)
    assert code == 0 and len(lines) == 576
    records = parse(lines)
    assert all(list(record) == KEY_ORDER for record in records)
    assert all("\n" not in line for line in lines)
    assert [record["id"] for record in records] == sorted(record["id"] for record in records)  # type: ignore[operator]
    assert sum(1 for record in records if record["context_only"]) == 0
    assert all(record["sent_at"].endswith("Z") and "+" not in record["sent_at"] for record in records)  # type: ignore[union-attr]


def test_id_selection_prints_exactly_the_requested_lines(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--id", "8700", "--id", "8701")
    assert code == 0 and len(lines) == 2
    first, second = parse(lines)
    assert first == {
        "source": "export", "id": 8700, "kind": "message", "sent_at": "2026-01-05T14:21:32Z",
        "observed_at": "2026-01-05T14:21:32Z", "reply_to": None,
        "text": "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25",
        "media": [{"kind": "photo", "path": "photos/photo_5759@05-01-2026_20-21-32.jpg"}],
        "forwarded": False, "voice": False, "edited": False, "edited_at": None, "joined": False,
        "context_only": False, "markers": [],
    }
    assert second["id"] == 8701 and second["reply_to"] == 8700 and second["text"] == "#1000pepe_l_25 - поменял отложку"
    assert "📌" in lines[0]  # UTF-8, not escaped


def test_id_selection_keeps_original_order_and_ignores_unknown_ids(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--id", "8906", "--id", "1", "--id", "8700")
    assert code == 0 and [record["id"] for record in parse(lines)] == [8700, 8906]
    assert parse(lines)[1]["reply_to"] == 8898


def test_voice_message_line(capsys: pytest.CaptureFixture[str]) -> None:
    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--id", "8787")
    record = parse(lines)[0]
    assert record["voice"] is True and record["text"] == "" and record["media"] == [{"kind": "voice", "path": None}]


# --- Windows ----------------------------------------------------------------------------------------------


def test_window_read_flags_context_first(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-04-17", "--until", "2026-04-18", "--summary")
    assert code == 0
    counts = json.loads(lines[0])
    assert (counts["window"], counts["context"], counts["messages"]) == (29, 213, 242)

    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-04-17", "--until", "2026-04-18")
    records = parse(lines)
    assert len(records) == 242
    assert [r["context_only"] for r in records] == [True] * 213 + [False] * 29
    assert [r["id"] for r in records][:3] == [8700, 8701, 8702] and [r["id"] for r in records][-1] == 8952

    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-04-17", "--until", "2026-04-18", "--no-context", "--summary")
    counts = json.loads(lines[0])
    assert (counts["window"], counts["context"]) == (29, 0)


def test_window_bounds_accept_offsets_and_open_ends(capsys: pytest.CaptureFixture[str]) -> None:
    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-04-17T06:00:00+06:00", "--until", "2026-04-18T00:00:00Z", "--no-context", "--summary")
    assert json.loads(lines[0])["window"] == 29  # 2026-04-17T00:00Z is 06:00 in the export's zone
    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-10-30", "--summary")
    assert json.loads(lines[0])["window"] == 1
    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--until", "2026-01-06", "--summary")
    assert json.loads(lines[0]) == {"messages": 1, "photos": 1, "replies": 0, "edits": 0, "deletes": 0, "voice": 0, "window": 1, "context": 0}


def test_limit_truncates_the_selection(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--limit", "2")
    assert code == 0 and [record["id"] for record in parse(lines)] == [8700, 8701]
    _, lines, _ = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-04-17", "--until", "2026-04-18", "--limit", "1", "--summary")
    assert json.loads(lines[0]) == {"messages": 1, "photos": 1, "replies": 0, "edits": 0, "deletes": 0, "voice": 0, "window": 0, "context": 1}


# --- Defaults and exit codes ------------------------------------------------------------------------------


def test_export_defaults_to_the_settings_variable(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_EXPORT_PATH", str(EXPORT))
    code, lines, _ = run_cli(capsys, "--summary")
    assert code == 0 and json.loads(lines[0]) == COUNTS


def test_a_relative_export_path_resolves_from_the_working_directory(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANALYST_EXPORT_PATH", "reference/telegram-signals/ChatExport_2026-11-02_sample")
    monkeypatch.chdir(ROOT)
    code, lines, _ = run_cli(capsys, "--id", "8700")
    assert code == 0 and [record["id"] for record in parse(lines)] == [8700]


def test_without_an_export_the_cli_explains_and_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_cli(capsys, "--summary")
    assert (code, lines) == (2, [])
    assert "error" in err and "ANALYST_EXPORT_PATH" in err


def test_a_missing_or_invalid_export_exits_2_with_a_message(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, lines, err = run_cli(capsys, "--export", str(tmp_path / "nowhere"), "--summary")
    assert code == 2 and lines == [] and "not a directory" in err

    code, lines, err = run_cli(capsys, "--export", str(tmp_path), "--summary")
    assert code == 2 and "no messages*.html page" in err

    (tmp_path / "messages.html").write_text("<html><body><p>not a telegram page</p></body></html>", encoding="utf-8")
    code, lines, err = run_cli(capsys, "--export", str(tmp_path), "--summary")
    assert code == 2 and "no Telegram message block" in err


def test_usage_errors_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_cli(capsys, *EXPORT_OPTION, "--id", "8700", "--since", "2026-04-17")
    assert code == 2 and lines == [] and "cannot be combined" in err
    with pytest.raises(SystemExit) as exit_info:
        main(["observations", *EXPORT_OPTION, "--id", "abc"])
    assert exit_info.value.code == 2
    with pytest.raises(SystemExit) as exit_info:
        main(["observations", *EXPORT_OPTION, "--since", "yesterday"])
    assert exit_info.value.code == 2
    with pytest.raises(SystemExit) as exit_info:
        main(["observations", *EXPORT_OPTION, "--limit", "0"])
    assert exit_info.value.code == 2
    with pytest.raises(SystemExit):
        main([])


def test_an_inverted_window_is_one_line_and_exit_2_on_observations_too(capsys: pytest.CaptureFixture[str]) -> None:
    """``--since`` not before ``--until`` answers with one line and exit 2 on ``analyst observations``, as it
    does on ``analyst run``. Found at acceptance (Phase 8): the window reader's ``ValueError`` left this
    command with a traceback and exit 1."""
    code, lines, err = run_cli(capsys, *EXPORT_OPTION, "--since", "2026-06-01", "--until", "2026-05-01")
    assert (code, lines) == (2, [])
    assert "--since must be before --until" in err and "Traceback" not in err


def test_the_cli_main_prints_utf8_whatever_the_locale() -> None:
    environment = {name: value for name, value in os.environ.items() if name not in {"PYTHONUTF8", "PYTHONIOENCODING", "ANALYST_EXPORT_PATH"}}
    environment.update({"LC_ALL": "C", "LANG": "C"})
    completed = subprocess.run(
        [sys.executable, "-c", "import sys; from analyst.adapters.cli.main import main; sys.exit(main())", "observations", *EXPORT_OPTION, "--id", "8700"],
        capture_output=True, env=environment, cwd=ROOT, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.decode("utf-8").count("\n") == 1
    assert "📌 1000PEPE / USDT - 1D" in completed.stdout.decode("utf-8")

    completed = subprocess.run(
        [sys.executable, "-c", "import sys; from analyst.adapters.cli.main import main; sys.exit(main())", "observations", "--export", "/nonexistent"],
        capture_output=True, env=environment, cwd=ROOT, check=False,
    )
    assert completed.returncode == 2 and b"is not a directory" in completed.stderr


# --- ``analyst run``: the composed pipeline's results as JSON lines, and the summary ---------------------------------

OFF = ["--export", str(EXPORT), "--charts", "off"]
RESULT_COMMON = ["event_id", "action", "message_id", "source", "sent_at", "observed_at", "reply_to", "deal", "levels", "markers", "divergences", "uncertainties", "notes"]
RESULT_SIGNAL = RESULT_COMMON + ["extends_deal", "side", "symbol", "quote", "timeframe", "size_sp", "position_size_sp", "flags", "commodity", "take_deferred", "representative_price", "reference_price", "execution", "share", "closes_deal", "stop", "support", "wire_notes", "ledger_state", "scope"]
RESULT_NO_SIGNAL = RESULT_COMMON + ["ledger_state"]
OFF_COUNTS = {
    "observations": 576, "context_observations": 0, "results": 793,
    "by_action": {"entry_market": 106, "entry_deferred": 79, "entry_change": 98, "entry_cancel": 43, "entry_filled": 21, "add": 1, "take": 123,
                  "take_plan_change": 15, "stop_set": 50, "stop_suppress": 41, "exit": 134, "stop_out": 4, "retraction": 1},
    "by_reason": {"commentary": 54, "unhandled": 4, "voice_not_signal": 2, "duplicate_announcement": 4, "unborn_deal": 13},
    "important": 18, "unhandled_messages": 4, "deals": {"announced": 5, "open": 11, "closed": 147, "withdrawn": 21, "members": 1},
}
"""The text-alone reading of the export, pinned so a drift is seen: 793 results — 716 signals and 77 no-signals;
eighteen records logged as important (RES-8): the thirteen unborn-deal records (O44), four bulk instructions
whose targets the ledger does not hold or cannot make concrete (8712, 9277, and the two «Оставил только …» of
MUSA-14 — O33), and — since the close-out, MUSA-20 — 9175's «второй тейк», a take whose chart is unread: no take
of the plan is named, so the share is unresolved and nothing closes (O46); the ledger's deals at the end. Since
O38 one exit fewer: chr_l_5 closes at 8951, its last take taken by hand, and is no longer left for the bulk exit
of 9277."""


def run_command(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, list[str], str]:
    code = main(["run", *arguments])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err


def load(lines: list[str]) -> list[dict[str, Any]]:
    return [json.loads(line) for line in lines]


def test_run_prints_one_result_per_line_and_the_summary_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    """Charts off: every result is one JSON object per line on stdout, with the output adapter's keys; the
    summary is one JSON object on stderr, so stdout stays a stream of results and nothing else."""
    code, lines, err = run_command(capsys, *OFF, "--summary")
    assert code == 0 and len(lines) == OFF_COUNTS["results"]
    records = load(lines)
    for record in records:
        keys = list(record)
        signal = RESULT_SIGNAL if "support" in record else RESULT_NO_SIGNAL
        optional = [key for key in ("importance", "plan_change", "retraction") if key in record]
        expected = keys[:13] + (["importance"] if "importance" in record else []) + signal[13:] + [key for key in optional if key != "importance"]
        assert keys == expected, record["action"]
    messages = [record["message_id"] for record in records]
    assert messages == sorted(messages), "the results come in the observations' original order (OBS-4)"
    (summary_line,) = err.strip().splitlines()
    summary = json.loads(summary_line)
    assert (summary["observations"], summary["context_observations"], summary["results"]) == (576, 0, 793)
    assert summary["signals"]["by_action"] == OFF_COUNTS["by_action"] and summary["no_signals"]["by_reason"] == OFF_COUNTS["by_reason"]
    assert summary["signals"]["total"] == 716 and summary["no_signals"]["total"] == 77
    # The table's count and the literal say the same, so the two cannot drift apart: eighteen since MUSA-20 —
    # seventeen unborn-deal and bulk records, and 9175's unsized close as the eighteenth (O46; `OFF_COUNTS`).
    assert summary["important"] == OFF_COUNTS["important"] == 18 and summary["unhandled_messages"] == 4 and summary["deals"] == OFF_COUNTS["deals"]
    assert summary["charts"] is None and summary["deletes"] == 0
    assert set(summary["anomaly_markers"]) == {"ledger_redundant_close", "share_above_free_remaining", "never_announced_deal", "context_before_window", "ledger_no_open_position", "no_stop_in_channel"}
    assert summary["anomaly_markers"]["ledger_redundant_close"] == 13 and summary["anomaly_markers"]["context_before_window"] == 17
    assert sum(1 for record in records if record.get("importance") == "important") == 18, "the records logged as important are counted on their own line"
    (unsized,) = [record for record in records if record["action"] == "take" and record.get("importance") == "important"]
    assert unsized["message_id"] == 9175 and any("share is unresolved" in note for note in unsized["notes"]), "the one close the engine cannot size: logged as important (RES-8, O46)"
    assert sum(1 for record in records if record["action"] == "unborn_deal" and record.get("importance") == "important") == 13, "every unborn-deal record is a warning (O44)"
    assert sum(summary["support"].values()) == 716 and summary["divergences"] == {"auto_bu_will_be_applied_by_broker": 41}


def test_run_without_summary_prints_results_only(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_command(capsys, *OFF)
    assert (code, err) == (0, "") and len(lines) == 793


def test_run_out_takes_the_results_and_the_summary_goes_to_stdout(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    out = tmp_path / "results.jsonl"
    code, lines, err = run_command(capsys, *OFF, "--out", str(out), "--summary")
    assert (code, err) == (0, "") and len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["results"] == 793 and summary["charts"] is None
    written = out.read_text(encoding="utf-8").splitlines()
    assert len(written) == 793 and all(json.loads(line)["action"] for line in written)
    assert out.read_bytes().count(b"\n") == 793 and out.read_bytes().endswith(b"\n")


def test_run_with_charts_on_reads_the_chart_and_reports_the_per_image_cost(capsys: pytest.CaptureFixture[str]) -> None:
    """Charts on — the default: the two messages' charts are read through the real extractor and OCR; the
    summary carries the chart reads and their per-image cost, and the levels are the charts' (8700: 0.006244,
    0.008815, 0.00372)."""
    code, lines, err = run_command(capsys, *EXPORT_OPTION, "--id", "8700", "--id", "8701", "--summary")
    assert code == 0 and len(lines) == 2
    first, second = load(lines)
    assert first["action"] == "entry_deferred" and [(level["role"], level["price"]) for level in first["levels"]] == [("entry", 0.006244), ("take", 0.008815), ("stop", 0.00372)]
    assert first["stop"]["timeframe"] == "1D" and first["wire_notes"] == ["candle_close_stop_not_carryable"] and first["support"] == "unsupported"
    assert second["action"] == "entry_change" and second["levels"][0]["status"] == "cancelled" and "level_change_cancel_place" in second["wire_notes"]
    assert "level_unresolved_chart" not in first["markers"] and "level_unresolved_chart" not in second["markers"]
    summary = json.loads(err.strip())
    assert summary["charts"] is not None and summary["charts"]["images"] == 2 and summary["charts"]["per_image_seconds"] > 0
    assert (summary["observations"], summary["context_observations"], summary["results"]) == (2, 0, 2)


def test_run_id_selection_carries_the_earlier_observations_through_the_engine(capsys: pytest.CaptureFixture[str]) -> None:
    """``--id`` emits the selected messages' results alone; every observation before the last selected id is
    carried as context — the ledger the selected messages meet is the one a full run builds (8741 under
    btc_l_22, never born here: the unborn record, as over the export)."""
    code, lines, err = run_command(capsys, *OFF, "--id", "8741", "--summary")
    assert code == 0 and len(lines) == 1
    (record,) = load(lines)
    assert record["action"] == "unborn_deal" and record["deal"] == "btc_l_22" and record["markers"] == ["reference_price_approximate", "context_before_window"]
    summary = json.loads(err.strip())
    assert (summary["observations"], summary["context_observations"], summary["results"]) == (42, 41, 1)
    assert "context_only" not in record, "a result never says of itself that it is context: the carried observations yield no line"
    _, lines, err = run_command(capsys, *OFF, "--id", "8741", "--no-context", "--summary")
    (record,) = load(lines)
    assert record["action"] == "unborn_deal" and json.loads(err.strip())["context_observations"] == 0 and json.loads(err.strip())["observations"] == 1


def test_run_id_selection_stops_at_the_last_selected_id_and_keeps_the_original_order(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_command(capsys, *OFF, "--id", "8741", "--id", "8700", "--summary")
    assert code == 0 and [record["message_id"] for record in load(lines)] == [8700, 8741]
    assert json.loads(err.strip())["observations"] == 42, "nothing after the last selected id is read"


def test_run_window_emits_the_window_alone_with_the_context_carried(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_command(capsys, *OFF, "--since", "2026-04-17", "--until", "2026-04-18", "--summary")
    assert code == 0 and len(lines) == 40
    summary = json.loads(err.strip())
    assert (summary["observations"], summary["context_observations"], summary["results"]) == (242, 213, 40)
    assert all(record["message_id"] >= 8924 for record in load(lines)), "no result of a carried observation is emitted: the window is 8924…8952"
    _, lines, err = run_command(capsys, *OFF, "--since", "2026-04-17", "--until", "2026-04-18", "--no-context", "--summary")
    summary = json.loads(err.strip())
    assert (summary["observations"], summary["context_observations"]) == (29, 0) and len(lines) == summary["results"]


def test_run_defaults_to_the_settings_export_and_charts(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_EXPORT_PATH", str(EXPORT))
    monkeypatch.setenv("ANALYST_CHARTS", "off")
    code, lines, err = run_command(capsys, "--id", "8741", "--summary")
    assert (code, len(lines)) == (0, 1) and json.loads(err.strip())["charts"] is None
    _, lines, err = run_command(capsys, "--id", "8741", "--charts", "on", "--summary")
    assert json.loads(err.strip())["charts"] is not None, "--charts stands over ANALYST_CHARTS"


def test_run_accepts_the_advertised_chart_values_in_either_case(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """``--charts`` advertises ``ON|OFF`` and takes it as written (the acceptance review's carried item):
    ``OFF`` and ``ON`` read as the setting's values, a charts-on run under ``ON`` reads the chart, and a
    value outside the two is still a usage error with exit 2."""
    monkeypatch.setenv("ANALYST_CHARTS", "on")
    code, lines, err = run_command(capsys, *EXPORT_OPTION, "--id", "8741", "--charts", "OFF", "--summary")
    assert code == 0 and json.loads(err.strip())["charts"] is None, "OFF stands over ANALYST_CHARTS=on"
    code, lines, err = run_command(capsys, *EXPORT_OPTION, "--id", "8700", "--charts", "ON", "--summary")
    summary = json.loads(err.strip())
    assert code == 0 and summary["charts"] is not None and summary["charts"]["images"] == 1 and load(lines)[0]["levels"][0]["price"] == 0.006244
    with pytest.raises(SystemExit) as exit_info:
        main(["run", *EXPORT_OPTION, "--id", "8700", "--charts", "MAYBE"])
    assert exit_info.value.code == 2 and "ON or OFF" in capsys.readouterr().err


def test_run_without_an_export_explains_and_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_command(capsys, "--id", "8700")
    assert (code, lines) == (2, []) and "error" in err and "ANALYST_EXPORT_PATH" in err


def test_run_with_a_missing_export_exits_2_and_writes_nothing(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    out = tmp_path / "results.jsonl"
    code, lines, err = run_command(capsys, "--export", str(tmp_path / "nowhere"), "--out", str(out))
    assert code == 2 and lines == [] and "not a directory" in err and not out.exists()
    code, lines, err = run_command(capsys, "--export", str(EXPORT), "--id", "8700", "--since", "2026-01-01", "--charts", "off")
    assert code == 2 and "cannot be combined" in err


def test_run_rejects_an_invalid_settings_value_and_chart_choice(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_CHARTS", "maybe")
    code, lines, err = run_command(capsys, "--export", str(EXPORT), "--id", "8700")
    assert (code, lines) == (2, []) and "charts" in err
    monkeypatch.setenv("ANALYST_CHARTS", "on")
    monkeypatch.setenv("ANALYST_PROFILE", "other")
    code, lines, err = run_command(capsys, "--export", str(EXPORT), "--id", "8700")
    assert (code, lines) == (2, []) and "profile" in err
    with pytest.raises(SystemExit) as exit_info:
        main(["run", "--export", str(EXPORT), "--id", "8700", "--charts", "maybe"])
    assert exit_info.value.code == 2


def test_usage_errors_exit_2_with_a_message_and_write_nothing(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    """A usage error is one line on stderr and exit 2 — never a traceback, never a silent empty stream:
    a window whose since is not before until, an ``--id`` the export does not hold, an ``--out`` whose
    directory does not exist (told before anything is read), a non-positive ``--id``."""
    out = tmp_path / "nowhere" / "results.jsonl"
    code, lines, err = run_command(capsys, *OFF, "--out", str(out))
    assert (code, lines) == (2, []) and "--out" in err and "is not a directory" in err and not out.exists()
    code, lines, err = run_command(capsys, *OFF, "--since", "2026-06-01", "--until", "2026-05-01")
    assert (code, lines) == (2, []) and "--since must be before --until" in err
    code, lines, err = run_command(capsys, *OFF, "--id", "999999", "--summary")
    assert (code, lines) == (2, []) and "no message with id(s) 999999" in err, "an id the export does not hold is a usage error, not an empty stream"
    code, lines, err = run_command(capsys, *OFF, "--id", "8700", "--id", "999999")
    assert (code, lines) == (2, []) and "id(s) 999999" in err and "8700" not in err
    with pytest.raises(SystemExit) as exit_info:
        main(["run", "--export", str(EXPORT), "--id", "-5"])
    assert exit_info.value.code == 2 and "positive integer" in capsys.readouterr().err


def test_the_same_command_run_twice_gives_an_identical_output(tmp_path: Path) -> None:
    """Reproducibility (Phase 8, scope item 1), at the command's boundary: the same selection read by two
    processes gives byte-identical result files and the same summary — the measured seconds aside, the
    only field that depends on the machine. Charts are off so the pair runs in seconds; the composed run
    with charts is held to the same rule by ``tests/test_acceptance.py``."""
    program = "import sys; from analyst.adapters.cli.main import main; sys.exit(main())"
    files: list[bytes] = []
    summaries: list[dict[str, Any]] = []
    for attempt in range(2):
        out = tmp_path / f"run{attempt}.jsonl"
        completed = subprocess.run(
            [sys.executable, "-c", program, "run", *OFF, "--id", "8702", "--id", "8703", "--id", "8741", "--out", str(out), "--summary"],
            capture_output=True, cwd=ROOT, check=False,
        )
        assert completed.returncode == 0, completed.stderr
        files.append(out.read_bytes())
        summary: dict[str, Any] = json.loads(completed.stdout.decode("utf-8"))
        summary.pop("seconds")
        summaries.append(summary)
    assert files[0] and files[0] == files[1]
    assert summaries[0] == summaries[1] and summaries[0]["results"] == 5
