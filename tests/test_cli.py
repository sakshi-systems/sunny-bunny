"""The ``analyst observations`` CLI: JSON lines, counts, windows, defaults and exit codes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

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


def test_the_installed_console_script_prints_utf8_whatever_the_locale() -> None:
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
