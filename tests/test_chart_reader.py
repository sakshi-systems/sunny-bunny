"""The chart reader: its two-pass doubt logic over a scripted engine, and the real engine on axis crops.

The fixtures under ``tests/fixtures/chart_axis/`` are the axis columns of the task's ten
screenshots, cropped to the labels (lossless PNG). Their readings are the hand-read values of
the task and of the representative cases, with one correction the pixels force: on
``photo_5841`` the labels ``81,770.0`` and ``69,240.0`` are cyan and ``64,330.0`` and
``50,890.0`` yellow, where the task text and case B10 call the first pair yellow.
"""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from analyst.adapters.ocr import BybitChartReader
from analyst.adapters.ocr.axis import locate_labels
from analyst.adapters.ocr.engine import ScriptedEngine
from analyst.adapters.ocr.reader import load_image
from analyst.domain.signals.chart import ChartColor, ChartLevel, ChartReading, ChartRole
from analyst.ports.extraction import ChartHint, ChartReaderProtocol
from tests.chart_support import CYAN, GREEN, MAGENTA, RED, SALMON, Label, chart

FIXTURES = Path(__file__).parent / "fixtures" / "chart_axis"
HINT = ChartHint()
ROLE: dict[ChartColor, ChartRole] = {"magenta": "entry", "green": "take", "red": "stop", "cyan": "add_on", "yellow": "add_on"}


def save(image: np.ndarray, path: Path) -> Path:
    target = path / "chart.png"
    Image.fromarray(image).save(target)
    return target


def three_levels_chart() -> np.ndarray:
    return chart(400, 300, [Label(MAGENTA, 290, 40, 90, 28), Label(GREEN, 290, 120, 90, 28), Label(RED, 290, 220, 90, 28)], axis_from=280)


def reading(*levels: tuple[ChartColor, str | None, bool]) -> ChartReading:
    built = tuple(ChartLevel(role=ROLE[color], color=color, price=price, doubt=doubt) for color, price, doubt in levels)
    return ChartReading(levels=built, chart_doubt_count=sum(1 for level in built if level.doubt))


# -- the reader's own logic, over a scripted engine ----------------------------------------------------------------------


def test_both_passes_agreeing_give_the_price(tmp_path: Path) -> None:
    path = save(three_levels_chart(), tmp_path)
    reader = BybitChartReader(engine=ScriptedEngine("0.006244", "0.008815", "0.003720", "0.006244", "0.008815", "0.003720"))

    found = reader.read(path, HINT)

    assert found == reading(("magenta", "0.006244", False), ("green", "0.008815", False), ("red", "0.003720", False))
    assert found.chart_doubt_count == 0 and found.unread_reason is None


def test_passes_that_disagree_doubt_the_label_and_carry_no_price(tmp_path: Path) -> None:
    path = save(three_levels_chart(), tmp_path)
    reader = BybitChartReader(engine=ScriptedEngine("12.160", "16.380", "7.930", "12.180", "16.380", "7.930"))

    found = reader.read(path, HINT)

    assert found == reading(("magenta", None, True), ("green", "16.380", False), ("red", "7.930", False))
    assert found.chart_doubt_count == 1


def test_a_countdown_or_a_failed_parse_is_doubted(tmp_path: Path) -> None:
    path = save(three_levels_chart(), tmp_path)
    reader = BybitChartReader(engine=ScriptedEngine("09:39:12", None, "7.93O", "09:39:12", "16.380", "7.930"))

    found = reader.read(path, HINT)

    assert found == reading(("magenta", None, True), ("green", None, True), ("red", None, True))
    assert found.chart_doubt_count == 3


def test_a_timer_box_is_never_a_level(tmp_path: Path) -> None:
    image = chart(400, 300, [Label(SALMON, 290, 30, 100, 50, lines=2), Label(RED, 290, 200, 90, 28), Label(CYAN, 290, 250, 90, 28)], axis_from=280)
    reader = BybitChartReader(engine=ScriptedEngine("0.003720", "71560.0", "0.003720", "71560.0"))

    found = reader.read(save(image, tmp_path), HINT)

    assert [(level.color, level.price) for level in found.levels] == [("red", "0.003720"), ("cyan", "71560.0")]
    assert [label.kind for label in reader.last_labels] == ["current_price", "level", "level"]


def test_a_missing_or_unreadable_file_is_an_unread_chart(tmp_path: Path) -> None:
    reader = BybitChartReader(engine=ScriptedEngine())
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not an image")

    assert reader.read(tmp_path / "missing.png", HINT) == ChartReading(unread_reason="image_unreadable")
    assert reader.read(broken, HINT) == ChartReading(unread_reason="image_unreadable")


def test_a_chart_without_level_labels_is_unread_and_the_engine_is_not_asked(tmp_path: Path) -> None:
    engine = ScriptedEngine()

    found = BybitChartReader(engine=engine).read(save(chart(400, 300, [], axis_from=280), tmp_path), HINT)

    assert found == ChartReading(unread_reason="no_level_labels")
    assert engine.calls == []


def test_the_reader_satisfies_the_port() -> None:
    assert isinstance(BybitChartReader(engine=ScriptedEngine()), ChartReaderProtocol)


def test_levels_are_in_chart_order_with_the_role_of_their_colour(tmp_path: Path) -> None:
    reader = BybitChartReader(engine=ScriptedEngine(*["1"] * 6))

    found = reader.read(save(three_levels_chart(), tmp_path), HINT)

    assert [(level.color, level.role) for level in found.levels] == [("magenta", "entry"), ("green", "take"), ("red", "stop")]


# -- the real engine on the axis crops of the task's screenshots ----------------------------------------------------------

HAND_READ: dict[str, list[tuple[ChartColor, str]]] = {
    "photo_5759_axis.png": [("green", "0.008815"), ("magenta", "0.006244"), ("red", "0.003720")],
    "photo_5761_axis.png": [("green", "16.380"), ("magenta", "12.160"), ("red", "7.930")],
    "photo_5763_axis.png": [("green", "712.30"), ("magenta", "566.77"), ("red", "419.45")],
    "photo_5793_axis.png": [("cyan", "84090.0"), ("cyan", "71560.0")],
    "photo_5802_axis.png": [("green", "0.21390"), ("green", "0.19780"), ("magenta", "0.16770"), ("red", "0.12040")],
    "photo_5815_axis.png": [("magenta", "106.80"), ("red", "72.80")],
    "photo_5825_axis.png": [("magenta", "950.80"), ("red", "715.10"), ("cyan", "706.70"), ("cyan", "510.80")],
    "photo_5841_axis.png": [("cyan", "81770.0"), ("cyan", "69240.0"), ("yellow", "64330.0"), ("yellow", "50890.0")],
    "photo_5798_axis.png": [("green", "39.590"), ("magenta", "32.730"), ("red", "25.620")],
    "photo_5942_axis.png": [("green", "77690.0"), ("green", "75640.0"), ("cyan", "69240.0"), ("yellow", "64330.0")],
}


@pytest.fixture(scope="module")
def reader() -> BybitChartReader:
    return BybitChartReader()


@pytest.mark.parametrize("fixture", sorted(HAND_READ), ids=lambda name: name.removeprefix("photo_").removesuffix("_axis.png"))
def test_the_real_engine_reads_the_hand_read_labels(reader: BybitChartReader, fixture: str) -> None:
    found = reader.read(FIXTURES / fixture, HINT)

    assert [(level.color, level.price) for level in found.levels] == HAND_READ[fixture]
    assert found.chart_doubt_count == 0
    assert found.unread_reason is None
    assert all(level.doubt is False for level in found.levels)


def test_the_timer_boxes_of_the_fixtures_are_set_aside(reader: BybitChartReader) -> None:
    """5759 and 5793 carry a red countdown box; 5761, 5802, 5798 and 5942 a light-green one: none is among the levels."""
    timers = {}
    for fixture in ("photo_5759_axis.png", "photo_5793_axis.png", "photo_5761_axis.png", "photo_5802_axis.png", "photo_5798_axis.png", "photo_5942_axis.png"):
        reader.read(FIXTURES / fixture, HINT)
        timers[fixture] = [label.kind for label in reader.last_labels if label.kind != "level"]
    assert timers == {
        "photo_5759_axis.png": ["current_price"],
        "photo_5793_axis.png": ["current_price"],
        "photo_5761_axis.png": ["candle_timer"],
        "photo_5802_axis.png": ["candle_timer"],
        "photo_5798_axis.png": ["candle_timer"],
        "photo_5942_axis.png": ["candle_timer"],
    }


def test_the_fixture_crops_are_the_axis_columns_of_their_photos() -> None:
    """Every fixture is a tall narrow column whose labels reach its right edge: an axis crop, not a whole chart."""
    for fixture in HAND_READ:
        image = load_image(FIXTURES / fixture)
        labels = locate_labels(image)
        assert labels and image.shape[1] < image.shape[0]
        assert max(label.box[2] for label in labels) >= image.shape[1] - 4
