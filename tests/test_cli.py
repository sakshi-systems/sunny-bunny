import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from analyst.adapters.cli import main
from analyst.adapters.cli.main import describe_validation_error
from analyst.config import AnalystSettings

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"
EXPORT_ORDER = [8700, 8701, 8702, 8703, 8704, 8787, 8801, 8828, 8999, 8906, 8940, 9175, 9278]

Run = Callable[..., tuple[int, str, str]]


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID"}:
            monkeypatch.delenv(name)


@pytest.fixture
def run(capsys: pytest.CaptureFixture[str]) -> Run:
    """Runs ``analyst observations --export <fixture>`` with extra arguments; returns status, stdout, stderr."""

    def invoke(*arguments: object) -> tuple[int, str, str]:
        status = main(["observations", "--export", str(FIXTURE_EXPORT), *(str(argument) for argument in arguments)])
        captured = capsys.readouterr()
        return status, captured.out, captured.err

    return invoke


def records(output: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in output.splitlines()]


def test_prints_one_json_object_per_observation_in_source_order(run: Run) -> None:
    status, output, error = run()
    lines = output.splitlines()
    parsed = records(output)

    assert status == 0
    assert error == ""
    assert len(lines) == len(EXPORT_ORDER)
    assert [record["message_id"] for record in parsed] == EXPORT_ORDER
    assert parsed[0] == {
        "source": "export",
        "message_id": 8700,
        "time": "2026-01-05T20:21:32+06:00",
        "text": "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25",
        "photo": "photos/photo_5759@05-01-2026_20-21-32.jpg",
        "reply_to": None,
        "joined": False,
        "edited": False,
        "deleted": False,
        "media": "photo",
    }
    assert list(parsed[0]) == [
        "source",
        "message_id",
        "time",
        "text",
        "photo",
        "reply_to",
        "joined",
        "edited",
        "deleted",
        "media",
    ]
    assert "Отложка" in lines[0]


@pytest.mark.parametrize(
    ("arguments", "expected_ids"),
    [
        (("--from", 8702, "--to", 8787), [8702, 8703, 8704, 8787]),
        (("--from", 8702, "--to", 8702), [8702]),
        (("--from", 9278), [9278]),
        (("--to", 8700), [8700]),
        (("--from", 8700, "--to", 9278), EXPORT_ORDER),
        (("--from", 1, "--to", 2), []),
    ],
)
def test_from_and_to_restrict_the_id_range_inclusively(run: Run, arguments: tuple[object, ...], expected_ids: list[int]) -> None:
    status, output, error = run(*arguments)

    assert status == 0
    assert error == ""
    assert [record["message_id"] for record in records(output)] == expected_ids


@pytest.mark.parametrize(
    ("arguments", "expected_ids"),
    [
        (("--limit", 3), EXPORT_ORDER[:3]),
        (("--from", 8702, "--limit", 2), [8702, 8703]),
        (("--limit", 100), EXPORT_ORDER),
    ],
)
def test_limit_caps_the_number_of_observations(run: Run, arguments: tuple[object, ...], expected_ids: list[int]) -> None:
    status, output, _ = run(*arguments)

    assert status == 0
    assert [record["message_id"] for record in records(output)] == expected_ids


def test_json_prints_one_array_holding_the_same_records_as_the_lines(run: Run) -> None:
    status, output, error = run("--json")
    lines = output.splitlines()

    assert status == 0
    assert error == ""
    assert lines[0] == "["
    assert lines[-1] == "]"
    parsed: list[dict[str, Any]] = json.loads(output)
    assert [record["message_id"] for record in parsed] == EXPORT_ORDER
    assert parsed == records(run()[1])


@pytest.mark.parametrize(
    "arguments",
    [
        (),
        ("observations",),
        ("observations", "--export", str(FIXTURE_EXPORT), "--limit", "0"),
        ("observations", "--export", str(FIXTURE_EXPORT), "--limit", "-1"),
        ("observations", "--export", str(FIXTURE_EXPORT), "--limit", "many"),
        ("observations", "--export", str(FIXTURE_EXPORT), "--from", "8702", "--to", "8701"),
        ("observations", "--export", str(FIXTURE_EXPORT), "--from", "8700", "--to", "abc"),
        ("observations", "--export", str(FIXTURE_EXPORT), "--unknown"),
        ("signals", "--export", str(FIXTURE_EXPORT)),
    ],
)
def test_usage_errors_exit_with_status_2(capsys: pytest.CaptureFixture[str], arguments: tuple[str, ...]) -> None:
    status = main(list(arguments))
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_an_unreadable_export_exits_with_status_1_and_a_message(
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    status = main(["observations", "--export", str(tmp_path / "missing")])
    captured = capsys.readouterr()

    assert status == 1
    assert captured.out == ""
    assert "cannot read export directory" in captured.err


def test_an_export_without_pages_exits_with_status_1(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    status = main(["observations", "--export", str(tmp_path)])
    captured = capsys.readouterr()

    assert status == 1
    assert "no Telegram export pages" in captured.err


def test_a_malformed_export_exits_with_status_1(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    (tmp_path / "messages.html").write_text(
        '<div class="message default clearfix" id="message8700"><div class="body"></div></div>', encoding="utf-8"
    )

    status = main(["observations", "--export", str(tmp_path)])
    captured = capsys.readouterr()

    assert status == 1
    assert "message8700: message block has no date title" in captured.err


def test_telegram_source_mode_reports_the_unavailable_source(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")

    status = main(["observations", "--export", str(FIXTURE_EXPORT)])
    captured = capsys.readouterr()

    assert status == 1
    assert captured.out == ""
    assert "source_mode 'telegram' is not available yet" in captured.err


@pytest.mark.parametrize(
    ("environment", "expected_in_error"),
    [
        ({"ANALYST_SOURCE_MODE": "telegram"}, "ANALYST_CHANNEL_ID is required"),
        ({"ANALYST_SOURCE_MODE": "nope"}, "source_mode"),
        ({"ANALYST_CHANNEL_ID": "abc"}, "channel_id"),
    ],
)
def test_an_environment_the_settings_reject_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    environment: dict[str, str],
    expected_in_error: str,
) -> None:
    """Invalid settings values are reported as ``analyst: error: …`` with exit 2, never as a pydantic traceback."""
    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    status = main(["observations", "--export", str(FIXTURE_EXPORT)])
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out == ""
    assert captured.err.startswith("analyst: error: invalid settings: ")
    assert expected_in_error in captured.err
    assert "Traceback" not in captured.err


def test_describe_validation_error_names_each_offending_variable() -> None:
    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings(source_mode="nope")  # type: ignore[arg-type]

    described = describe_validation_error(exc_info.value)
    assert described.startswith("source_mode: ")
    assert "Input should be" in described


def test_help_exits_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["observations", "--help"])

    assert exc_info.value.code == 0
    assert "--export" in capsys.readouterr().out
