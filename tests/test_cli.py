import ast
import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

import analyst.adapters.cli
from analyst.adapters.cli import main
from analyst.app import UnknownSourceIdentityError

LINES = ('{"a":1}', '{"b":2}', '{"c":3}')


def cli_module() -> ModuleType:
    return importlib.import_module("analyst.adapters.cli.main")


def test_prints_each_line_in_order_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    received: list[Path] = []

    def stub(export_root: Path) -> Iterator[str]:
        received.append(export_root)
        yield from LINES

    monkeypatch.setattr(cli_module(), "run_export", stub)

    assert main(["some/export"]) == 0

    captured = capsys.readouterr()
    assert received == [Path("some/export")]
    assert captured.out == "\n".join(LINES) + "\n"
    assert captured.err == ""


def test_unknown_source_identity_exits_two_naming_the_identity(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def stub(export_root: Path) -> Iterator[str]:
        raise UnknownSourceIdentityError("Some other channel")

    monkeypatch.setattr(cli_module(), "run_export", stub)

    assert main(["some/export"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Some other channel" in captured.err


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
