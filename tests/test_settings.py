import os

import pytest
from pydantic import ValidationError

from analyst.config import AnalystSettings


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID", "ANALYST_OCR_ENGINE", "ANALYST_OCR_MODEL_PATH"}:
            monkeypatch.delenv(name)


@pytest.mark.parametrize(
    ("engine", "model", "expected_engine", "expected_model"),
    [
        (None, None, "rapidocr", None),
        ("rapidocr", None, "rapidocr", None),
        ("none", None, "none", None),
        ("none", "/models/rec.onnx", "none", "/models/rec.onnx"),
        ("rapidocr", "models/rec.onnx", "rapidocr", "models/rec.onnx"),
        ("rapidocr", "", "rapidocr", None),
    ],
)
def test_chart_reader_selection(
    monkeypatch: pytest.MonkeyPatch,
    engine: str | None,
    model: str | None,
    expected_engine: str,
    expected_model: str | None,
) -> None:
    """The OCR engine and model path are optional settings with working defaults and no credentials."""
    if engine is not None:
        monkeypatch.setenv("ANALYST_OCR_ENGINE", engine)
    if model is not None:
        monkeypatch.setenv("ANALYST_OCR_MODEL_PATH", model)

    settings = AnalystSettings()

    assert settings.ocr_engine == expected_engine
    assert settings.ocr_model_path == expected_model


@pytest.mark.parametrize("engine", ["tesseract", "cloud", "RAPIDOCR", ""])
def test_an_unknown_ocr_engine_is_rejected(monkeypatch: pytest.MonkeyPatch, engine: str) -> None:
    monkeypatch.setenv("ANALYST_OCR_ENGINE", engine)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["loc"] == ("ocr_engine",) and error["type"] == "literal_error" for error in exc_info.value.errors())


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "expected_mode", "expected_channel"),
    [
        (None, None, "export", None),
        ("export", None, "export", None),
        ("export", "-100123", "export", -100123),
        ("telegram", "123", "telegram", 123),
        ("telegram", "+123", "telegram", 123),
        ("telegram", "-100123", "telegram", -100123),
        ("telegram", "0", "telegram", 0),
    ],
)
def test_source_and_channel_selection(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str | None,
    channel_value: str | None,
    expected_mode: str,
    expected_channel: int | None,
) -> None:
    if source_mode is not None:
        monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)

    settings = AnalystSettings()

    assert settings.source_mode == expected_mode
    assert settings.channel_id == expected_channel


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "error_location", "error_type"),
    [
        ("unsupported", None, ("source_mode",), "literal_error"),
        ("", None, ("source_mode",), "literal_error"),
        ("telegram", None, (), "value_error"),
        ("telegram", "not-an-integer", ("channel_id",), "int_parsing"),
        ("telegram", "1.5", ("channel_id",), "int_parsing"),
        ("telegram", "", ("channel_id",), "int_parsing"),
        ("export", "not-an-integer", ("channel_id",), "int_parsing"),
        ("export", "", ("channel_id",), "int_parsing"),
    ],
)
def test_invalid_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
    channel_value: str | None,
    error_location: tuple[str, ...],
    error_type: str,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(
        error["loc"] == error_location and error["type"] == error_type
        for error in exc_info.value.errors()
    )


def test_environment_is_read_at_each_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    live_settings = AnalystSettings()

    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    monkeypatch.delenv("ANALYST_CHANNEL_ID")
    export_settings = AnalystSettings()

    assert live_settings.source_mode == "telegram"
    assert live_settings.channel_id == -100123
    assert export_settings.source_mode == "export"
    assert export_settings.channel_id is None
