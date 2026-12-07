"""The application flow over the fixture export: results per observation, in order, on the export's ledger.

The fixture export (``tests/fixtures/telegram_export``, thirteen messages) is the only export
these tests read. ``run_export`` is exercised as the CLI uses it: iterate ``results()`` once,
read ``snapshot()`` after. The range filters what is yielded and never what the engine applies,
which the correction at 8703 proves: it reports the remainder the exit at 8702 left, although
8702 lies before the range. Chart photos are read only when asked for; the photo tests stand
the axis crop in for the fixture's first photo, as the composition tests do.
"""

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from analyst.app import run_export
from analyst.config import AnalystSettings
from analyst.domain.signals import EntryResult, Result
from analyst.ports import SourceReadError, SourceUnavailableError
from tests.settings_support import (
    clear_settings_environment as _clear_settings_environment,
)
from tests.settings_support import live_environment

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"
AXIS_CROPS = Path(__file__).parent / "fixtures" / "chart_axis"
FIRST_PHOTO = "photo_5759@05-01-2026_20-21-32.jpg"
RESULTS_PER_MESSAGE = [(8700, 1), (8701, 1), (8702, 3), (8703, 1), (8704, 1), (8787, 1), (8801, 1), (8828, 1), (8999, 1), (8906, 1), (8940, 1), (9175, 1), (9278, 1)]
"""How many results each fixture message yields, in export order: three for 8702, one for the others."""
KINDS = [
    "entry",
    "entry_resend",
    "exit",
    "take_change",
    "stop_change",
    "correction",
    "entry",
    "no_signal",
    "no_signal",
    "no_signal",
    "no_signal",
    "entry_resend",
    "exit",
    "exit",
    "no_signal",
]


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_settings_environment(monkeypatch)


def flatten(per_observation: Iterator[list[Result]]) -> list[Result]:
    return [result for results in per_observation for result in results]


def ids(results: list[Result]) -> list[int]:
    return [result.source.message_id for result in results]


def test_run_export_yields_the_results_of_each_observation_in_export_order() -> None:
    per_observation = list(run_export(AnalystSettings(), FIXTURE_EXPORT).results())

    assert [ids(results) for results in per_observation] == [[mid] * count for mid, count in RESULTS_PER_MESSAGE]
    assert [result.kind for results in per_observation for result in results] == KINDS


def test_without_photos_chart_levels_stay_null_with_their_flags() -> None:
    first = flatten(run_export(AnalystSettings(), FIXTURE_EXPORT).results())[0]

    assert isinstance(first, EntryResult) and first.deal_id == "1000pepe_l_25"
    assert [(level.price, level.source) for level in first.levels] == [(None, "chart")]
    assert first.flags == ("U-LEVEL-ON-CHART",)
    assert first.source.photo == f"photos/{FIRST_PHOTO}"


def test_the_from_filter_yields_fewer_results_but_leaves_the_ledger_as_the_whole_export_builds_it() -> None:
    whole = run_export(AnalystSettings(), FIXTURE_EXPORT)
    every = flatten(whole.results())

    ranged = run_export(AnalystSettings(), FIXTURE_EXPORT, from_id=8703)
    yielded = flatten(ranged.results())

    assert ids(yielded) == [mid for mid, count in RESULTS_PER_MESSAGE if mid >= 8703 for _ in range(count)]
    assert yielded == [result for result in every if result.source.message_id >= 8703]
    correction = yielded[0]
    assert correction.kind == "correction" and correction.deal_id == "btc_l_22"
    # the exit at 8702 lies before the range and still left its remainder: the ledger is not restarted at --from
    assert correction.state_after is not None and correction.state_after.remaining == "0.3333"
    assert ranged.snapshot() == whole.snapshot()


def test_the_to_filter_bounds_the_yielded_ids_inclusively() -> None:
    up_to = flatten(run_export(AnalystSettings(), FIXTURE_EXPORT, to_id=8702).results())
    assert ids(up_to) == [8700, 8701, 8702, 8702, 8702]

    between = flatten(run_export(AnalystSettings(), FIXTURE_EXPORT, from_id=8787, to_id=8828).results())
    assert ids(between) == [8787, 8801, 8828]


def test_the_snapshot_is_empty_before_the_run_and_the_export_after_it() -> None:
    run = run_export(AnalystSettings(), FIXTURE_EXPORT)
    before = run.snapshot()
    assert before.open == () and before.announced == () and before.closed == () and before.withdrawn == 0

    flatten(run.results())
    after = run.snapshot()
    assert [(deal.deal_id, deal.remaining, deal.accumulated_size) for deal in after.open] == [
        ("btc_l_22", "0.3333", "1"),
        ("zen_l_1", "1", "1"),
        ("ldo_l_5", "1", "1"),
    ]
    assert [deal.deal_id for deal in after.announced] == ["1000pepe_l_25"]
    assert [deal.deal_id for deal in after.closed] == ["link_l_11"] and after.withdrawn == 0


def test_a_run_is_iterated_once() -> None:
    run = run_export(AnalystSettings(), FIXTURE_EXPORT)
    flatten(run.results())

    with pytest.raises(RuntimeError, match="iterated once"):
        flatten(run.results())


def test_an_unreadable_export_fails_at_the_first_observation(tmp_path: Path) -> None:
    run = run_export(AnalystSettings(), tmp_path / "missing")

    with pytest.raises(SourceReadError, match="cannot read export directory"):
        flatten(run.results())


def test_the_telegram_source_mode_reads_no_saved_export(monkeypatch: pytest.MonkeyPatch) -> None:
    """``run_export`` is the saved-export path: with the live settings in the environment it refuses, before polling anything."""
    live_environment(monkeypatch)

    with pytest.raises(SourceUnavailableError, match="reads no saved export"):
        run_export(AnalystSettings(), FIXTURE_EXPORT)


def test_with_photos_the_chart_reader_prices_the_first_message(tmp_path: Path) -> None:
    export = _export_with_first_photo(tmp_path)

    first = flatten(run_export(AnalystSettings(), export, photos=True).results())[0]

    assert isinstance(first, EntryResult)
    assert [(level.price, level.source) for level in first.levels] == [("0.006244", "chart")]
    assert [(take.price, take.source) for take in first.takes] == [("0.008815", "chart")]
    assert first.stop is not None and (first.stop.price, first.stop.kind) == ("0.003720", "candle_close")
    assert first.flags == ("U-LEVEL-ON-CHART",)


def test_with_photos_and_the_ocr_engine_off_the_reader_stays_off(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ANALYST_OCR_ENGINE", "none")
    export = _export_with_first_photo(tmp_path)

    first = flatten(run_export(AnalystSettings(), export, photos=True).results())[0]

    assert isinstance(first, EntryResult)
    assert [(level.price, level.source) for level in first.levels] == [(None, "chart")]


def _export_with_first_photo(tmp_path: Path) -> Path:
    """The fixture export with its first photo on disk: the hand-labelled axis crop saved under the export's name."""
    from PIL import Image

    for page in FIXTURE_EXPORT.glob("*.html"):
        shutil.copy(page, tmp_path / page.name)
    (tmp_path / "photos").mkdir()
    with Image.open(AXIS_CROPS / "photo_5759_axis.png") as crop:
        crop.convert("RGB").save(tmp_path / "photos" / FIRST_PHOTO, quality=95)
    return tmp_path
