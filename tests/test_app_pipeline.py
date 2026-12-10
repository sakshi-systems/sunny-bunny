"""The composition root and the pipeline (roadmap Phase 6): what ``compose`` selects from the settings, the
flow's contract — results in original order, a fresh fold per run, context carried and not emitted — and the
chart reads it counts. The composition's own run over the export, case by case against the corpus, is
``test_acceptance.py``; the domain's dependency rule as it binds the application layer is checked in
``test_domain_boundaries.py``."""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from mozart_support import EXPORT, T0, message
from pydantic import ValidationError

from analyst.adapters.ocr.chart import ChartExtractor
from analyst.app.composition import CompositionError, compose
from analyst.app.pipeline import ChartReads
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from analyst.domain.signals.results import NoSignal, Result, SignalResult
from analyst.ports import (
    ChartEvidence,
    ChartPanel,
    InterpretationContext,
    SourceObservationProtocol,
)
from analyst.ports.extraction import TextBox
from analyst.profiles.mozart import MozartProfile


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.startswith("ANALYST_"):
            monkeypatch.delenv(name)


def settings(**overrides: object) -> AnalystSettings:
    return AnalystSettings(export_path=EXPORT, **overrides)  # type: ignore[arg-type]


class Scripted:
    """``ImageTextProtocol`` over one scripted reading: the extractor runs for real, the models never load."""

    def __init__(self, boxes: tuple[TextBox, ...] = ()) -> None:
        self.boxes = boxes
        self.calls = 0

    def read_text(self, image: bytes, *, region: tuple[int, int, int, int] | None = None) -> tuple[TextBox, ...]:
        self.calls += 1
        return self.boxes


class Nothing:
    """``SignalExtractionProtocol`` over empty evidence."""

    def extract(self, image: object) -> ChartEvidence:
        return ChartEvidence(size=(0, 0), panels=(ChartPanel(index=0, axis=(0, 0, 1, 1), chart=(0, 0, 1, 1)),), levels=(), ticks=())


def actions(results: list[Result]) -> list[str]:
    return [result.action if isinstance(result, SignalResult) else result.kind for result in results]


# ---- what compose selects ----------------------------------------------------------------------------------------


def test_compose_selects_the_export_reader_the_profile_and_the_chart_extractor_from_the_settings() -> None:
    pipeline = compose(settings(), image_text=Scripted())
    assert isinstance(pipeline.profile, MozartProfile)
    assert pipeline.source is not None and callable(pipeline.source.observations) and pipeline.source is not None
    assert isinstance(pipeline.charts, ChartReads) and isinstance(pipeline.charts.provider, ChartExtractor)
    assert pipeline.charts.images == 0 and pipeline.charts.per_image_seconds is None and pipeline.state is None


def test_compose_with_charts_off_composes_the_profile_without_a_provider() -> None:
    """``ANALYST_CHARTS=off``: no chart provider is built, and every level the text leaves to the chart stays
    unresolved with its marker (O8, UNC-1) — the text alone, as the text phase read it."""
    pipeline = compose(settings(charts="off"), image_text=Scripted())
    assert pipeline.charts is None
    (announce, *rest) = pipeline.profile.interpret(message("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1"), InterpretationContext.empty())
    assert rest == [] and all(level.price is None for level in announce.levels) and "level_unresolved_chart" in announce.markers  # type: ignore[attr-defined]


def test_compose_refuses_the_settings_that_name_no_composition() -> None:
    """No export to read is refused; the live composition's own refusals — a channel or a token missing —
    are ``test_live_composition.py``'s (roadmap Phase 7)."""
    with pytest.raises(CompositionError, match="ANALYST_EXPORT_PATH"):
        compose(AnalystSettings(), image_text=Scripted())


def test_compose_takes_the_image_text_provider_it_is_given() -> None:
    """The scripted provider is the one the extractor reads through: nothing is asked of any other, and an
    observation without a photo asks nothing of it either (N1: the models load at the first real read)."""
    scripted = Scripted()
    pipeline = compose(settings(), image_text=scripted)
    results = pipeline.run([message("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1")])
    assert actions(results) == ["entry_deferred"] and scripted.calls == 0, "no photo on the observation: the provider is not asked"
    assert pipeline.charts is not None and pipeline.charts.images == 0


def test_compose_reads_the_chart_of_the_observation_s_photo_through_the_provider(tmp_path: Path) -> None:
    """A photo-bearing observation: the extractor is asked once for the photo, through the given image-text
    provider, and the read is counted and timed on the pipeline — the per-image cost the CLI summary reports."""
    photo = next(path for path in (EXPORT / "photos").glob("photo_5759@*.jpg") if "_thumb" not in path.name)
    shutil.copy(photo, tmp_path / "chart.jpg")
    (tmp_path / "messages.html").write_text(
        "<html><body><div class='message default' id='message1'><div class='date details' title='05.01.2026 20:21:32 UTC+06:00'>x</div>"
        "<div class='text'>📌 X / USDT - 1D<br><br>Отложка<br><br>#x_l_1</div><a class='photo_wrap' href='chart.jpg'><img src='chart.jpg'></a></div></body></html>",
        encoding="utf-8",
    )
    scripted = Scripted()
    pipeline = compose(AnalystSettings(export_path=tmp_path), image_text=scripted)
    assert pipeline.source is not None
    results = pipeline.run(pipeline.source.observations())
    assert actions(results) == ["entry_deferred"] and scripted.calls == 1
    assert pipeline.charts is not None and pipeline.charts.images == 1 and pipeline.charts.per_image_seconds is not None


# ---- the flow ------------------------------------------------------------------------------------------------------


def test_run_returns_the_results_in_the_observations_order_and_folds_a_fresh_engine_each_time() -> None:
    pipeline = compose(settings(charts="off"))
    observations = [message("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", message_id=1), message("#x_l_1 - снял отложку", message_id=2, minutes=1)]
    first = pipeline.run(observations)
    second = pipeline.run(observations)
    assert [result.event_id for result in first] == ["export:1#0", "export:2#0"] and actions(first) == ["entry_deferred", "entry_cancel"]
    assert [(r.event_id, type(r).__name__) for r in first] == [(r.event_id, type(r).__name__) for r in second], "the same input, the same results, whatever ran before"
    assert pipeline.state is not None and (pipeline.state.observations, pipeline.state.context_observations) == (2, 0)
    assert pipeline.state.deals["x_l_1"].status == "withdrawn"


def test_context_observations_are_carried_through_the_engine_and_yield_no_results() -> None:
    """A window read's context: the earlier announce is folded — the ledger holds the deal — but its result is
    not returned; the window's results alone come back, and the state says what was carried."""
    pipeline = compose(settings(charts="off"))
    context = message("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", message_id=1).model_copy(update={"context_only": True})
    window = message("#x_l_1 - снял отложку", message_id=2, minutes=1)
    results = pipeline.run([context, window])
    (cancel,) = results
    assert isinstance(cancel, SignalResult) and cancel.event_id == "export:2#0" and cancel.action == "entry_cancel"
    assert "context_before_window" not in cancel.markers, "the deal was born from the carried announce: an ordinary cancel"
    assert pipeline.state is not None and (pipeline.state.observations, pipeline.state.context_observations) == (2, 1)
    assert pipeline.state.deals["x_l_1"].status == "withdrawn"
    (alone,) = pipeline.run([window])
    assert isinstance(alone, NoSignal) and alone.kind == "unborn_deal", "without the context the tag was never born (O32)"


def test_the_state_is_the_ledger_at_the_end_and_each_run_leaves_its_own() -> None:
    """``state`` is the ledger as the run left it — a copy, with the engine gone — and a later run replaces it."""
    pipeline = compose(settings(charts="off"))
    pipeline.run([message("📌 X / USDT - 1D\n\nС текущих\n\n#x_l_1", message_id=1)])
    first = pipeline.state
    assert first is not None and first.deals["x_l_1"].status == "open" and first.delete_log == ()
    first.deals["x_l_1"].status = "closed"
    pipeline.run([message("📌 Y / USDT - 1D\n\nС текущих\n\n#y_l_1", message_id=1)])
    second = pipeline.state
    assert second is not None and second is not first and list(second.deals) == ["y_l_1"], "a fresh fold: nothing of the earlier run survives"


def test_the_flow_knows_no_source_a_live_shaped_stream_folds_the_same_way() -> None:
    """A live-shaped stream — source ``telegram``, an edit, a delete — through the same composition: the
    flow reads the port's observations and nothing of their origin (the live adapter supplies these,
    ``test_live_composition.py``; a delete never comes from it: the Bot API reports none). The edit is a
    revision (O39): what the first revision did is withdrawn and the corrected text replays in its place,
    logged as important; the delete of the message then traces the corrected reading alone."""
    pipeline = compose(settings(charts="off"))

    class Once:
        def observations(self) -> Iterator[SourceObservation]:
            original = SourceObservation(source="telegram", id=7, sent_at=T0, observed_at=T0, text="📌 X / USDT - 1D\n\nС текущих\n\n#x_l_1")
            edit = original.model_copy(update={"kind": "edit", "observed_at": T0 + timedelta(minutes=1), "edited": True, "edited_at": T0 + timedelta(minutes=1), "text": "#x_l_1 - закрыл половину"})
            delete = SourceObservation(source="telegram", id=7, kind="delete", sent_at=T0 + timedelta(minutes=2), observed_at=T0 + timedelta(minutes=2))
            yield from (original, edit, delete)

    source: SourceObservationProtocol = Once()
    results = pipeline.run(source.observations())
    assert actions(results) == ["entry_market", "retraction", "message_deleted"] and all(result.source.source == "telegram" for result in results)
    announce, revision, logged = results
    assert isinstance(announce, SignalResult) and announce.deal == "x_l_1", "the first revision's result stands in the stream (RES-10)"
    assert isinstance(revision, SignalResult) and revision.importance == "important" and revision.source.observed_at == T0 + timedelta(minutes=1)
    assert revision.retraction is not None and (revision.retraction.withdraws_message_id, revision.retraction.withdraws_deal) == (7, "x_l_1")
    (replacement,) = revision.retraction.replacement_results
    assert isinstance(replacement, NoSignal) and replacement.kind == "unborn_deal", "the corrected text closes a deal the engine no longer saw announced: the announce is withdrawn (O32, O44)"
    assert isinstance(logged, NoSignal) and logged.kind == "message_deleted" and logged.deal is None, "nothing traces to the message any more: the announce was withdrawn with its first revision, and the corrected reading fed no deal"
    assert pipeline.state is not None and not [deal for deal in pipeline.state.deals.values() if deal.announced], "the announce is gone from the ledger"


# ---- the chart reads and the settings ------------------------------------------------------------------------------


def test_chart_reads_count_and_time_the_extracts() -> None:
    reads = ChartReads(Nothing())
    for _ in range(3):
        reads.extract(None)  # type: ignore[arg-type] — the Nothing provider reads no image
    assert reads.images == 3 and reads.seconds >= 0 and reads.per_image_seconds is not None
    assert ChartReads(Nothing()).per_image_seconds is None


@pytest.mark.parametrize("charts", ["on", "off"])
def test_the_charts_setting_selects_the_provider(monkeypatch: pytest.MonkeyPatch, charts: str) -> None:
    monkeypatch.setenv("ANALYST_CHARTS", charts)
    pipeline = compose(AnalystSettings(export_path=EXPORT), image_text=Scripted())
    assert (pipeline.charts is not None) == (charts == "on")


def test_an_invalid_charts_or_profile_value_fails_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_CHARTS", "maybe")
    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings(export_path=EXPORT)
    assert any(error["loc"] == ("charts",) and error["type"] == "literal_error" for error in exc_info.value.errors())
    monkeypatch.setenv("ANALYST_CHARTS", "on")
    monkeypatch.setenv("ANALYST_PROFILE", "other")
    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings(export_path=EXPORT)
    assert any(error["loc"] == ("profile",) and error["type"] == "literal_error" for error in exc_info.value.errors())
