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
from tests.settings_support import SETTINGS_VARIABLES

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"
EXPORT_ORDER = [8700, 8701, 8702, 8703, 8704, 8787, 8801, 8828, 8999, 8906, 8940, 9175, 9278]

Run = Callable[..., tuple[int, str, str]]


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in SETTINGS_VARIABLES:
            monkeypatch.delenv(name)


@pytest.fixture
def run(capsys: pytest.CaptureFixture[str]) -> Run:
    """Runs ``analyst observations --export <fixture>`` with extra arguments; returns status, stdout, stderr."""

    def invoke(*arguments: object) -> tuple[int, str, str]:
        status = main(["observations", "--export", str(FIXTURE_EXPORT), *(str(argument) for argument in arguments)])
        captured = capsys.readouterr()
        return status, captured.out, captured.err

    return invoke


@pytest.fixture
def run_command(capsys: pytest.CaptureFixture[str]) -> Run:
    """Runs ``analyst run --export <fixture>`` with extra arguments; returns status, stdout, stderr."""

    def invoke(*arguments: object) -> tuple[int, str, str]:
        status = main(["run", "--export", str(FIXTURE_EXPORT), *(str(argument) for argument in arguments)])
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


def test_telegram_source_mode_reads_no_saved_export(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the live settings in the environment, a command over a saved export says the two do not mix."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "123456:live-token")

    status = main(["observations", "--export", str(FIXTURE_EXPORT)])
    captured = capsys.readouterr()

    assert status == 1
    assert captured.out == ""
    assert "reads no saved export" in captured.err
    assert "live-token" not in captured.err


@pytest.mark.parametrize(
    "environment",
    [
        {"ANALYST_SOURCE_MODE": "telegram"},
        {"ANALYST_SOURCE_MODE": "telegram", "ANALYST_CHANNEL_ID": "-100123"},
        {"ANALYST_SOURCE_MODE": "telegram", "ANALYST_CHANNEL_ID": "-100123", "ANALYST_TELEGRAM_BOT_TOKEN": "  "},
        {"ANALYST_SOURCE_MODE": "nope"},
        {"ANALYST_CHANNEL_ID": "abc"},
        {"ANALYST_TELEGRAM_API_BASE": "api.telegram.org"},
    ],
)
def test_an_environment_the_settings_reject_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    environment: dict[str, str],
) -> None:
    """Invalid settings values are reported as ``analyst: error: …`` with exit 2, never as a pydantic traceback, and a rejected token is never printed."""
    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    status = main(["observations", "--export", str(FIXTURE_EXPORT)])
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out == ""
    assert captured.err.startswith("analyst: error: invalid settings: ")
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


# -- analyst run --------------------------------------------------------------------------------------


def flow_results() -> list[dict[str, Any]]:
    """The flow's results over the fixture, as the CLI must print them."""
    from analyst.app import run_export

    return [result.to_dict() for results in run_export(AnalystSettings(), FIXTURE_EXPORT).results() for result in results]


def test_run_prints_one_result_per_line_as_to_dict_gives_it(run_command: Run) -> None:
    status, output, error = run_command()
    lines = output.splitlines()

    assert status == 0
    assert error == ""
    assert len(lines) == 15
    assert [json.loads(line) for line in lines] == flow_results()
    assert lines == [json.dumps(record, ensure_ascii=False) for record in flow_results()]
    first = json.loads(lines[0])
    assert first["kind"] == "entry" and first["wire"] == {"support": "supported", "notes": []}
    assert first["flags"] == ["U-LEVEL-ON-CHART"] and first["after"]["status"] == "announced"  # type: ignore[index]


def test_run_json_prints_one_array_holding_the_same_records_as_the_lines(run_command: Run) -> None:
    status, output, error = run_command("--json")

    assert status == 0
    assert error == ""
    assert output.startswith("[\n") and output.endswith("]\n")
    parsed: list[dict[str, Any]] = json.loads(output)
    assert parsed == records(run_command()[1]) == flow_results()


def test_run_from_and_to_restrict_what_is_printed_not_what_is_applied(run_command: Run) -> None:
    status, output, _ = run_command("--from", 8703)
    ranged = records(output)

    assert status == 0
    assert [record["source"]["message_id"] for record in ranged] == [mid for mid, count in RESULTS_PER_MESSAGE if mid >= 8703 for _ in range(count)]  # type: ignore[operator]
    # the exit at 8702 is before the range; the correction at 8703 still reports the remainder it left
    assert ranged[0]["kind"] == "correction" and ranged[0]["after"]["remaining"] == "0.3333"  # type: ignore[index]
    everything = records(run_command()[1])
    assert ranged == [record for record in everything if record["source"]["message_id"] >= 8703]  # type: ignore[operator]

    status, output, _ = run_command("--to", 8702)
    assert status == 0
    assert [record["source"]["message_id"] for record in records(output)] == [8700, 8701, 8702, 8702, 8702]  # type: ignore[operator]


RESULTS_PER_MESSAGE = [(8700, 1), (8701, 1), (8702, 3), (8703, 1), (8704, 1), (8787, 1), (8801, 1), (8828, 1), (8999, 1), (8906, 1), (8940, 1), (9175, 1), (9278, 1)]
"""How many results each fixture message yields, in export order."""
SUMMARY = [
    "open deals: 3",
    "  btc_l_22 long BTC remaining 0.3333 of 1",
    "  zen_l_1 long ZEN remaining 1 of 1",
    "  ldo_l_5 long LDO remaining 1 of 1",
    "announced pendings: 1",
    "  1000pepe_l_25 long 1000PEPE remaining 1 of 1",
    "closed deals: 1",
    "withdrawn: 0",
    "results: 15",
    "  by kind: no_signal 5, exit 3, entry 2, entry_resend 2, correction 1, stop_change 1, take_change 1",
    "  by flag: U-NEVER-ANNOUNCED 6, U-LEVEL-ON-CHART 4, U-BULK-NO-TARGETS 1, U-BULK-SCOPE-IMPLIED 1",
    "  by wire note: W-LEDGER-ONLY 6, W-CANCEL 2, W-CORRECTION 1, W-TAKE-CHANGE 1",
    "  by wire support: uncarryable 7, supported 5, partial 3",
]


def test_run_summary_appends_the_ledger_summary_after_the_results(run_command: Run) -> None:
    status, output, _ = run_command("--summary")
    lines = output.splitlines()

    assert status == 0
    assert lines[:15] == run_command()[1].splitlines()
    assert lines[15:] == SUMMARY


def test_run_quiet_prints_no_results_and_only_the_summary_when_asked(run_command: Run) -> None:
    status, output, error = run_command("--quiet")
    assert (status, output, error) == (0, "", "")

    status, output, _ = run_command("--quiet", "--summary")
    assert status == 0
    assert output.splitlines() == SUMMARY


def test_run_photos_reads_the_charts_the_export_has_on_disk(run_command: Run) -> None:
    """The fixture's photos are not on disk: ``--photos`` says so per chart instead of reading a price."""
    status, output, _ = run_command("--photos")
    first = records(output)[0]

    assert status == 0
    assert first["flags"] == ["U-LEVEL-ON-CHART", "U-CHART-UNREAD"]  # type: ignore[comparison-overlap]
    assert first["levels"] == [{"price": None, "source": "chart"}]  # type: ignore[index]
    assert records(run_command()[1])[0]["flags"] == ["U-LEVEL-ON-CHART"]  # type: ignore[comparison-overlap, index]


@pytest.mark.parametrize(
    "arguments",
    [
        ("run",),
        ("run", "--export", str(FIXTURE_EXPORT), "--from", "8702", "--to", "8701"),
        ("run", "--export", str(FIXTURE_EXPORT), "--from", "abc"),
        ("run", "--export", str(FIXTURE_EXPORT), "--to", "12.5"),
        ("run", "--export", str(FIXTURE_EXPORT), "--unknown"),
        ("run", "--export", str(FIXTURE_EXPORT), "--limit", "3"),
    ],
)
def test_run_usage_errors_exit_with_status_2(capsys: pytest.CaptureFixture[str], arguments: tuple[str, ...]) -> None:
    status = main(list(arguments))
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_run_with_an_unreadable_export_exits_with_status_1(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    status = main(["run", "--export", str(tmp_path / "missing")])
    captured = capsys.readouterr()

    assert status == 1
    assert captured.out == ""
    assert "cannot read export directory" in captured.err


@pytest.mark.parametrize("command", ["observations", "run"])
def test_run_and_observations_treat_an_environment_the_settings_reject_as_a_usage_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    command: str,
) -> None:
    monkeypatch.setenv("ANALYST_OCR_ENGINE", "nope")

    status = main([command, "--export", str(FIXTURE_EXPORT)])
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out == ""
    assert captured.err.startswith("analyst: error: invalid settings: ocr_engine: ")
    assert "Traceback" not in captured.err


def test_run_help_names_every_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["run", "--help"])

    assert exc_info.value.code == 0
    helped = capsys.readouterr().out
    for flag in ("--export", "--from", "--to", "--photos", "--json", "--summary", "--quiet"):
        assert flag in helped
