# pyright: reportMissingTypeStubs=false
import os
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from analyst.adapters.cli import live_check
from analyst.adapters.telegram import history
from analyst.adapters.telegram.comparison import Seen, compare, statement
from analyst.adapters.telegram.saved_export import SavedExportReader
from analyst.domain.channel import Content, Photo
from analyst.ports import SourceFailedError

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
CHANNEL_ID = -1001234567890
SESSION = "/tmp/analyst-session"


@pytest.fixture(autouse=True)
def configured(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper().startswith("ANALYST_TELEGRAM_") or name.upper() in {
            "ANALYST_SOURCE_MODE",
            "ANALYST_CHANNEL_ID",
        }:
            monkeypatch.delenv(name)
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    monkeypatch.setenv("ANALYST_TELEGRAM_API_ID", "7")
    monkeypatch.setenv("ANALYST_TELEGRAM_API_HASH", "secret")
    monkeypatch.setenv("ANALYST_TELEGRAM_SESSION", SESSION)
    monkeypatch.setenv("ANALYST_TELEGRAM_MEDIA_ROOT", "/tmp/analyst-media")


def exported() -> tuple[Seen, ...]:
    result: list[Seen] = []
    for observation in SavedExportReader(SAMPLE, CHANNEL_ID).observations():
        size: tuple[int, int] | None = None
        media = observation.content.media
        if isinstance(media, Photo):
            with Image.open(SAMPLE / media.path) as image:
                size = image.size
        result.append(Seen(observation, size, False))
    return tuple(result)


def install(
    monkeypatch: pytest.MonkeyPatch, live: tuple[Seen, ...]
) -> list[tuple[object, ...]]:
    calls: list[tuple[object, ...]] = []

    def stub(
        api_id: int,
        api_hash: str,
        session: Path,
        channel_id: int,
        first_id: int,
        last_id: int,
    ) -> tuple[Seen, ...]:
        calls.append((api_id, api_hash, session, channel_id, first_id, last_id))
        return live

    monkeypatch.setattr(history, "fetch_history", stub)
    return calls


def test_agreeing_sides_exit_zero_with_the_statement(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    export = exported()
    calls = install(monkeypatch, export)
    assert live_check.main([str(SAMPLE)]) == 0
    expected = statement(compare(export, export))
    assert capsys.readouterr().out == "".join(line + "\n" for line in expected)
    ids = [seen.observation.message_id for seen in export]
    assert calls == [(7, "secret", Path(SESSION), CHANNEL_ID, min(ids), max(ids))]


def test_a_differing_message_is_listed_and_exits_one(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    export = exported()
    target = next(seen for seen in export if seen.observation.content.text)
    changed = replace(
        target.observation,
        content=Content("changed text", target.observation.content.media),
    )
    live = tuple(
        replace(seen, observation=changed) if seen is target else seen
        for seen in export
    )
    install(monkeypatch, live)
    assert live_check.main([str(SAMPLE)]) == 1
    assert f"Message {target.observation.message_id}: text" in capsys.readouterr().out


@pytest.mark.parametrize(
    "variable", ["ANALYST_TELEGRAM_API_HASH", "ANALYST_CHANNEL_ID"]
)
def test_a_missing_variable_exits_two_naming_it(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    variable: str,
) -> None:
    calls = install(monkeypatch, ())
    monkeypatch.delenv(variable)
    assert live_check.main([str(SAMPLE)]) == 2
    captured = capsys.readouterr()
    assert variable in captured.err
    assert captured.out == ""
    assert calls == []


def test_a_failed_fetch_exits_one_with_empty_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def failing(*args: object) -> tuple[Seen, ...]:
        raise SourceFailedError("the history could not be fetched")

    monkeypatch.setattr(history, "fetch_history", failing)
    assert live_check.main([str(SAMPLE)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "the history could not be fetched" in captured.err
