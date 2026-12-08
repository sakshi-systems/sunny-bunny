import ast
import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

import analyst.adapters.cli
from analyst.adapters.cli import main
from analyst.app import (
    MissingRelaySettingsError,
    SourceFailedError,
    SourceModeMismatchError,
    UnknownSourceIdentityError,
)

LINES = ('{"a":1}', '{"b":2}', '{"c":3}')


def cli_module() -> ModuleType:
    return importlib.import_module("analyst.adapters.cli.main")


def test_prints_each_line_in_order_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    received: list[Path | None] = []

    def stub(export_root: Path | None) -> Iterator[str]:
        received.append(export_root)
        yield from LINES

    monkeypatch.setattr(cli_module(), "run", stub)

    assert main(["some/export"]) == 0

    captured = capsys.readouterr()
    assert received == [Path("some/export")]
    assert captured.out == "\n".join(LINES) + "\n"
    assert captured.err == ""


def test_an_absent_path_reaches_run_as_none(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    received: list[Path | None] = []

    def stub(export_root: Path | None) -> Iterator[str]:
        received.append(export_root)
        yield from LINES

    monkeypatch.setattr(cli_module(), "run", stub)

    assert main([]) == 0

    assert received == [None]
    assert capsys.readouterr().out == "\n".join(LINES) + "\n"


@pytest.mark.parametrize(
    "error",
    [
        UnknownSourceIdentityError("Some other channel"),
        SourceModeMismatchError("telegram", True),
        MissingRelaySettingsError(("ANALYST_TELEGRAM_API_ID",)),
    ],
)
def test_a_refusal_exits_two_with_its_message_on_standard_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: Exception,
) -> None:
    def stub(export_root: Path | None) -> Iterator[str]:
        raise error

    monkeypatch.setattr(cli_module(), "run", stub)

    assert main(["some/export"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"{error}\n"


def test_a_failed_relay_exits_one_after_the_lines_already_printed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def stub(export_root: Path | None) -> Iterator[str]:
        yield LINES[0]
        yield LINES[1]
        raise SourceFailedError("lost")

    monkeypatch.setattr(cli_module(), "run", stub)

    assert main([]) == 1

    captured = capsys.readouterr()
    assert captured.out == "\n".join(LINES[:2]) + "\n"
    assert "lost" in captured.err


def allowed(name: str) -> bool:
    if name == "analyst.app" or name.startswith("analyst.app."):
        return True
    return name.split(".")[0] in sys.stdlib_module_names


def test_cli_imports_only_the_app_and_the_standard_library() -> None:
    package = Path(analyst.adapters.cli.__file__).parent
    files = sorted(package.glob("*.py"))
    offending: list[str] = []
    for file in files:
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                offending.extend(
                    f"{file.name}: {alias.name}"
                    for alias in node.names
                    if not allowed(alias.name)
                )
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                module = node.module or ""
                if not allowed(module):
                    offending.append(f"{file.name}: {module}")

    assert files
    assert offending == []
