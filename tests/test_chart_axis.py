"""The price-axis locator on synthetic charts: colour classification, label boxes, timer exclusion.

The images are plain rectangles drawn by :mod:`tests.chart_support`; no OCR engine runs here.
"""

import numpy as np
import pytest

from analyst.adapters.ocr.axis import (
    classify_color,
    locate_axis,
    locate_labels,
    text_lines,
)
from tests.chart_support import (
    CYAN,
    DARK,
    GREEN,
    GREY,
    LIGHT_GREEN,
    MAGENTA,
    RED,
    SALMON,
    YELLOW,
    Label,
    candle,
    chart,
)


def test_each_label_colour_classifies_by_its_own_name() -> None:
    assert classify_color(MAGENTA) == "magenta"
    assert classify_color(GREEN) == "green"
    assert classify_color(RED) == "red"
    assert classify_color(SALMON) == "red"
    assert classify_color(CYAN) == "cyan"
    assert classify_color(YELLOW) == "yellow"


@pytest.mark.parametrize("rgb", [DARK, (0, 0, 0), (255, 255, 255), GREY, LIGHT_GREEN, (60, 90, 240), (240, 150, 0), (120, 120, 120)])
def test_nothing_else_is_a_label_colour(rgb: tuple[int, int, int]) -> None:
    """Black, white, grey, the candle timer's light green, a moving average's blue and an orange pivot are no level colour."""
    assert classify_color(rgb) is None


def test_level_boxes_are_found_with_their_colour_and_one_line() -> None:
    image = chart(
        400,
        300,
        [
            Label(MAGENTA, 290, 40, 90, 28),
            Label(GREEN, 290, 100, 90, 28),
            Label(RED, 290, 160, 90, 28),
            Label(CYAN, 290, 200, 90, 28),
            Label(YELLOW, 290, 240, 90, 28),
        ],
        axis_from=280,
    )

    labels = locate_labels(image)

    assert [(label.color, label.kind, label.lines) for label in labels] == [
        ("magenta", "level", 1),
        ("green", "level", 1),
        ("red", "level", 1),
        ("cyan", "level", 1),
        ("yellow", "level", 1),
    ]
    assert [(label.box[0], label.box[1], label.box[2], label.box[3]) for label in labels] == [
        (290, 40, 380, 68),
        (290, 100, 380, 128),
        (290, 160, 380, 188),
        (290, 200, 380, 228),
        (290, 240, 380, 268),
    ]


def test_the_two_timer_boxes_are_recognised_and_are_not_levels() -> None:
    """A red box with a countdown line is the current price, a light-green one the candle timer; neither is a level."""
    image = chart(
        400,
        300,
        [
            Label(SALMON, 290, 30, 100, 50, lines=2),
            Label(LIGHT_GREEN, 290, 110, 100, 50, lines=2),
            Label(MAGENTA, 290, 200, 90, 28),
            Label(RED, 290, 250, 90, 28),
        ],
        axis_from=280,
    )

    labels = locate_labels(image)

    assert [(label.color, label.kind) for label in labels] == [
        ("red", "current_price"),
        (None, "candle_timer"),
        ("magenta", "level"),
        ("red", "level"),
    ]
    assert [label for label in labels if label.kind == "level" and label.color == "red"] == [
        label for label in labels if label.color == "red" and label.lines == 1
    ]


def test_text_lines_counts_the_lines_on_black_and_white_text() -> None:
    one_line = chart(120, 40, [Label(GREEN, 10, 6, 100, 28)])[6:34, 10:110]
    two_lines = chart(120, 60, [Label(SALMON, 10, 5, 100, 50, lines=2)])[5:55, 10:110]
    blank = chart(120, 40, [])[0:28, 0:100]

    assert text_lines(one_line) == 1
    assert text_lines(two_lines) == 2
    assert text_lines(blank) == 0


def test_coloured_objects_of_the_chart_area_are_not_labels() -> None:
    """A wide red candle body, a green one, and a red box with text away from the axis are not on the axis."""
    image = chart(400, 300, [Label(MAGENTA, 290, 40, 90, 28)], axis_from=280)
    candle(image, x=60, y=60, width=30, height=60, color=RED)
    candle(image, x=120, y=120, width=30, height=60, color=GREEN)
    candle(image, x=240, y=200, width=30, height=60, color=RED)
    image[100:128, 20:110] = RED
    image[104:124, 30:100:12] = (245, 245, 245)

    labels = locate_labels(image)

    assert [(label.color, label.kind) for label in labels] == [("magenta", "level")]


def test_the_axis_is_found_by_alignment_so_an_axis_crop_reads_the_same() -> None:
    """Level boxes are left-aligned and sized to their text: a crop of the axis column alone reads like the full chart."""
    labels = [Label(MAGENTA, 290, 40, 90, 28), Label(RED, 290, 100, 60, 28), Label(CYAN, 290, 160, 90, 28)]
    full = chart(400, 300, labels, axis_from=280)
    crop = np.ascontiguousarray(full[28:200, 278:400])

    in_full = [(label.color, label.kind, label.lines) for label in locate_labels(full)]
    in_crop = [(label.color, label.kind, label.lines) for label in locate_labels(crop)]

    assert in_full == [("magenta", "level", 1), ("red", "level", 1), ("cyan", "level", 1)]
    assert in_crop == in_full


def test_a_chart_without_coloured_labels_has_none() -> None:
    image = chart(400, 300, [], axis_from=280)
    image[20:280:40, 330:370] = GREY

    assert locate_labels(image) == []


def test_a_composite_of_two_charts_is_found_by_its_two_axes_and_reads_no_labels() -> None:
    """Two panels side by side, each with its own axis: two label columns and two current prices make the image multi-panel, and no panel is read."""
    image = chart(
        800,
        300,
        [
            Label(MAGENTA, 290, 40, 90, 28),
            Label(GREEN, 290, 120, 90, 28),
            Label(SALMON, 290, 200, 100, 50, lines=2),
            Label(MAGENTA, 690, 60, 90, 28),
            Label(GREEN, 690, 160, 90, 28),
            Label(SALMON, 690, 240, 100, 50, lines=2),
        ],
        axis_from=680,
    )

    located = locate_axis(image)

    assert located.panels == 2
    assert located.labels == ()
    assert locate_labels(image) == []


def test_a_lone_coloured_box_away_from_the_axis_is_not_a_second_panel() -> None:
    """A drawing's tag or a volume bar elsewhere is one box, not an axis: the chart stays single-panel and reads as before."""
    image = chart(400, 300, [Label(MAGENTA, 290, 40, 90, 28), Label(GREEN, 290, 120, 90, 28), Label(SALMON, 290, 200, 100, 50, lines=2)], axis_from=280)
    image[150:178, 40:130] = RED
    image[154:174, 50:120:12] = (245, 245, 245)

    located = locate_axis(image)

    assert located.panels == 1
    assert [(label.color, label.kind) for label in located.labels] == [("magenta", "level"), ("green", "level"), ("red", "current_price")]
