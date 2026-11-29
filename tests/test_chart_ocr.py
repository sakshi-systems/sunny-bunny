"""OCR chart-reader tests (spec 010, Part A).

Real-photo tests are gated on the two sample photos living on this
host (skipif — portable elsewhere); the classification and parse
rules run on constructed boxes over synthetic pixel arrays (the pure
pipeline, no OCR) plus PIL-drawn synthetic charts with a system
truetype font. Floats are parsed by the same literal the reader uses,
so plain ``==`` pins the values.
"""

from __future__ import annotations

import colorsys
import re
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray
from PIL import Image, ImageDraw, ImageFont

from analyst.adapters.chart_ocr import (
    OcrBox,
    RapidOcrChartReader,
    classify_boxes,
    dominant_color,
    hue_bucket,
    parse_price_text,
)
from analyst.domain.channel.chart import ChartColor, ChartLine, ChartReading

# The note's ~/inbox corpus export (spec: the two sample chart photos).
_CORPUS = Path("/home/hermes4/inbox/corpus/ChatExport_2026-11-02_sample")
_PHOTO_8700 = _CORPUS / "photos" / "photo_5759@05-01-2026_20-21-32.jpg"
_PHOTO_8779 = _CORPUS / "photos" / "photo_5825@31-01-2026_23-06-07.jpg"

requires_8700 = pytest.mark.skipif(
    not _PHOTO_8700.exists(), reason="sample photo 8700 not on this host"
)
requires_8779 = pytest.mark.skipif(
    not _PHOTO_8779.exists(), reason="sample photo 8779 not on this host"
)

_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_FONT = next((Path(p) for p in _FONT_CANDIDATES if Path(p).exists()), None)
requires_font = pytest.mark.skipif(_FONT is None, reason="no system truetype font")


@pytest.fixture(scope="module")
def reader() -> RapidOcrChartReader:
    return RapidOcrChartReader()


# --- Pure rules: the price parse -------------------------------------------


def test_parse_digit_group_forms() -> None:
    assert parse_price_text("1,000.00") == 1000.0
    assert parse_price_text("1,000") == 1000.0
    assert parse_price_text("1.000.000") == 1000000.0
    assert parse_price_text("1,000,000.5") == 1000000.5


def test_parse_last_separator_is_decimal() -> None:
    assert parse_price_text("960-00") == 960.0
    assert parse_price_text("0.008815") == 0.008815
    assert parse_price_text("950.80") == 950.8
    assert parse_price_text("12,5") == 12.5


def test_parse_failures_stay_none() -> None:
    assert parse_price_text("") is None
    assert parse_price_text("   ") is None
    assert parse_price_text("abc") is None
    assert parse_price_text("inf") is None
    assert parse_price_text("06:54:4") is None
    assert parse_price_text("09:39:12") is None


# --- Pure rules: hue buckets -----------------------------------------------


def test_hue_buckets() -> None:
    assert hue_bucket(0.0) is ChartColor.RED
    assert hue_bucket(8.0) is ChartColor.RED
    assert hue_bucket(345.0) is ChartColor.RED
    assert hue_bucket(70.0) is ChartColor.GREEN
    assert hue_bucket(120.0) is ChartColor.GREEN
    assert hue_bucket(169.9) is ChartColor.GREEN
    assert hue_bucket(170.0) is ChartColor.CYAN
    assert hue_bucket(187.0) is ChartColor.CYAN
    assert hue_bucket(199.9) is ChartColor.CYAN
    assert hue_bucket(255.0) is ChartColor.PURPLE
    assert hue_bucket(300.0) is ChartColor.PURPLE
    assert hue_bucket(329.9) is ChartColor.PURPLE


def test_non_signal_hues_bucket_to_none() -> None:
    assert hue_bucket(15.0) is None  # orange
    assert hue_bucket(60.0) is None
    assert hue_bucket(210.0) is None  # blue
    assert hue_bucket(340.0) is None


# --- Pure rules: the pipeline on synthetic pixel arrays --------------------


def _arrays(
    width: int, height: int
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    return (
        np.zeros((height, width), dtype=np.float64),
        np.zeros((height, width), dtype=np.float64),
        np.zeros((height, width), dtype=np.float64),
    )


_SIGNAL_RGB: dict[ChartColor, tuple[int, int, int]] = {
    ChartColor.PURPLE: (255, 0, 255),
    ChartColor.GREEN: (0, 255, 0),
    ChartColor.RED: (255, 17, 0),
    ChartColor.CYAN: (0, 190, 218),
}
_SALMON = (223, 88, 84)


def _paint(
    arrays: tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]],
    box: OcrBox,
    rgb: tuple[int, int, int],
) -> None:
    """Fill a box's rect with a measured chart color, HSV channels."""
    hue, sat, val = arrays
    h, s, v = colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    hue[box.y0 : box.y1, box.x0 : box.x1] = h * 360.0
    sat[box.y0 : box.y1, box.x0 : box.x1] = s
    val[box.y0 : box.y1, box.x0 : box.x1] = v


def _box(x0: int, y0: int, x1: int, y1: int, text: str, score: float = 1.0) -> OcrBox:
    return OcrBox(x0=x0, y0=y0, x1=x1, y1=y1, text=text, score=score)


_W, _H = 300, 200


def test_pipeline_reads_one_purple_line() -> None:
    arrays = _arrays(_W, _H)
    box = _box(250, 40, 290, 80, "123.45")
    _paint(arrays, box, _SIGNAL_RGB[ChartColor.PURPLE])
    reading = classify_boxes([box], _W, *arrays)
    assert reading.lines == (
        ChartLine(color=ChartColor.PURPLE, price=123.45, price_text="123.45", note=None),
    )
    assert reading.notes == ()


def test_pipeline_orders_lines_by_color_then_y() -> None:
    arrays = _arrays(_W, _H)
    boxes = [
        _box(250, 150, 290, 190, "706.70"),  # cyan, lower
        _box(250, 100, 290, 140, "715.10"),
        _box(250, 10, 290, 50, "950.80"),
        _box(250, 60, 290, 95, "0.5"),
    ]
    _paint(arrays, boxes[0], _SIGNAL_RGB[ChartColor.CYAN])
    _paint(arrays, boxes[1], _SIGNAL_RGB[ChartColor.RED])
    _paint(arrays, boxes[2], _SIGNAL_RGB[ChartColor.PURPLE])
    _paint(arrays, boxes[3], _SIGNAL_RGB[ChartColor.GREEN])
    reading = classify_boxes(boxes, _W, *arrays)
    assert [line.color for line in reading.lines] == [
        ChartColor.PURPLE,
        ChartColor.GREEN,
        ChartColor.RED,
        ChartColor.CYAN,
    ]


def test_pipeline_drops_plain_axis_text_and_left_canvas() -> None:
    arrays = _arrays(_W, _H)
    plain = _box(250, 40, 290, 80, "0.009000")  # in the strip, no color at all
    left = _box(10, 40, 50, 80, "950.80")  # colored, but mid-canvas
    _paint(arrays, left, _SIGNAL_RGB[ChartColor.PURPLE])
    reading = classify_boxes([plain, left], _W, *arrays)
    assert reading.lines == ()
    assert reading.notes == ()


def test_pipeline_notes_when_no_boxes_in_strip() -> None:
    arrays = _arrays(_W, _H)
    left = _box(10, 40, 50, 80, "950.80")
    _paint(arrays, left, _SIGNAL_RGB[ChartColor.PURPLE])
    reading = classify_boxes([left], _W, *arrays)
    assert reading.lines == ()
    assert reading.notes == ("no OCR boxes in the right price-axis strip",)


def test_pipeline_rejects_salmon_current_price() -> None:
    arrays = _arrays(_W, _H)
    salmon = _box(250, 40, 290, 80, "0.006747")
    _paint(arrays, salmon, _SALMON)
    reading = classify_boxes([salmon], _W, *arrays)
    assert reading.lines == ()


def test_pipeline_keeps_saturated_stop_red() -> None:
    arrays = _arrays(_W, _H)
    stop = _box(250, 40, 290, 80, "0.003720")
    _paint(arrays, stop, _SIGNAL_RGB[ChartColor.RED])
    reading = classify_boxes([stop], _W, *arrays)
    assert [line.color for line in reading.lines] == [ChartColor.RED]
    assert reading.lines[0].price == 0.003720


def test_pipeline_drops_red_box_with_timer_in_band() -> None:
    arrays = _arrays(_W, _H)
    price = _box(250, 40, 290, 80, "760.00")
    timer = _box(250, 82, 290, 120, "09:39:12")  # 2 px below the price box
    _paint(arrays, price, _SIGNAL_RGB[ChartColor.RED])
    _paint(arrays, timer, _SIGNAL_RGB[ChartColor.RED])
    reading = classify_boxes([price, timer], _W, *arrays)
    assert reading.lines == ()


def test_pipeline_color_fraction_guard_drops_thin_slices() -> None:
    arrays = _arrays(_W, _H)
    box = _box(250, 40, 290, 80, "0.009000")
    _paint(arrays, _box(250, 40, 290, 44, "leak"), _SIGNAL_RGB[ChartColor.GREEN])  # 4 px of 40
    reading = classify_boxes([box], _W, *arrays)
    assert reading.lines == ()


def test_pipeline_merges_ghost_double_read_into_one_band() -> None:
    arrays = _arrays(_W, _H)
    ghost = _box(250, 40, 290, 60, "960-00", score=0.79)
    head = _box(250, 55, 290, 90, "950.80", score=1.0)
    for box in (ghost, head):
        _paint(arrays, box, _SIGNAL_RGB[ChartColor.PURPLE])
    reading = classify_boxes([ghost, head], _W, *arrays)
    assert len(reading.lines) == 1
    line = reading.lines[0]
    assert line.price == 950.8
    assert line.price_text == "950.80"
    assert line.note == "960-00"  # the ghost rides the note verbatim


def test_pipeline_unparsable_price_keeps_note_verbatim() -> None:
    arrays = _arrays(_W, _H)
    box = _box(250, 40, 290, 80, "AB.CD")
    _paint(arrays, box, _SIGNAL_RGB[ChartColor.PURPLE])
    reading = classify_boxes([box], _W, *arrays)
    assert len(reading.lines) == 1
    line = reading.lines[0]
    assert line.price is None
    assert line.price_text == "AB.CD"
    assert line.note == "AB.CD"


def test_dominant_color_measures_the_winning_bucket() -> None:
    arrays = _arrays(_W, _H)
    box = _box(250, 40, 290, 80, "950.80")
    _paint(arrays, box, _SIGNAL_RGB[ChartColor.PURPLE])
    dom = dominant_color(*arrays, box)
    assert dom.color is ChartColor.PURPLE
    assert dom.saturation == pytest.approx(1.0)
    assert dom.fraction == pytest.approx(1.0)


def test_dominant_color_of_plain_region_is_none() -> None:
    arrays = _arrays(_W, _H)
    dom = dominant_color(*arrays, _box(250, 40, 290, 80, "0.009500"))
    assert dom.color is None


# --- Synthetic charts through the real engine ------------------------------


def _draw_chart(path: Path, label: str, rgb: tuple[int, int, int]) -> None:
    """Black canvas, one colored signal line ending in a colored label box."""
    image = Image.new("RGB", (480, 200), (8, 8, 8))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(_FONT), 24)
    x0, y0, x1, y1 = 360, 80, 460, 130
    draw.rectangle((0, 100, 400, 105), fill=rgb)  # the line runs into the label
    draw.rectangle((x0, y0, x1, y1), fill=rgb)
    draw.text((x0 + 10, y0 + 12), label, font=font, fill=(255, 255, 255))
    image.save(path)


@requires_font
def test_synthetic_purple_line_price_is_read(tmp_path: Path) -> None:
    chart = tmp_path / "purple.png"
    _draw_chart(chart, "123.45", _SIGNAL_RGB[ChartColor.PURPLE])
    reading = RapidOcrChartReader().read_chart(chart)
    assert [(line.color, line.price) for line in reading.lines] == [
        (ChartColor.PURPLE, 123.45)
    ]
    assert reading.notes == ()


@requires_font
def test_synthetic_comma_group_price_parses(tmp_path: Path) -> None:
    chart = tmp_path / "comma.png"
    _draw_chart(chart, "1,000.00", _SIGNAL_RGB[ChartColor.GREEN])
    reading = RapidOcrChartReader().read_chart(chart)
    assert [(line.color, line.price) for line in reading.lines] == [
        (ChartColor.GREEN, 1000.0)
    ]


@requires_font
def test_synthetic_salmon_box_with_timer_is_rejected(tmp_path: Path) -> None:
    image = Image.new("RGB", (480, 260), (8, 8, 8))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(_FONT), 24)
    for y, label in ((80, "500.00"), (140, "12:34:56")):
        draw.rectangle((0, y + 20, 400, y + 25), fill=_SALMON)
        draw.rectangle((360, y, 460, y + 50), fill=_SALMON)
        draw.text((370, y + 12), label, font=font, fill=(255, 255, 255))
    chart = tmp_path / "salmon.png"
    image.save(chart)
    reading = RapidOcrChartReader().read_chart(chart)
    assert reading.lines == ()


@requires_font
def test_synthetic_plain_white_axis_text_is_dropped(tmp_path: Path) -> None:
    image = Image.new("RGB", (480, 200), (8, 8, 8))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(_FONT), 24)
    draw.text((370, 92), "0.009000", font=font, fill=(255, 255, 255))
    chart = tmp_path / "plain.png"
    image.save(chart)
    reading = RapidOcrChartReader().read_chart(chart)
    assert reading.lines == ()


@requires_font
def test_synthetic_unreadable_price_text_gets_note(tmp_path: Path) -> None:
    chart = tmp_path / "unreadable.png"
    _draw_chart(chart, "AB.CD", _SIGNAL_RGB[ChartColor.PURPLE])
    reading = RapidOcrChartReader().read_chart(chart)
    assert len(reading.lines) == 1
    line = reading.lines[0]
    assert line.color is ChartColor.PURPLE
    assert line.price is None
    assert line.price_text is not None
    assert line.note == line.price_text  # the verbatim read rides the note


def test_unreadable_image_answers_a_note_not_an_error(tmp_path: Path) -> None:
    junk = tmp_path / "junk.png"
    junk.write_bytes(b"not an image at all")
    reading = RapidOcrChartReader().read_chart(junk)
    assert reading.lines == ()
    assert len(reading.notes) == 1
    assert reading.notes[0].startswith("unreadable image: ")


# --- Real-photo tests (the spec's sample charts) ----------------------------


@requires_8700
def test_8700_reads_exactly_the_three_signal_lines(
    reader: RapidOcrChartReader,
) -> None:
    reading = reader.read_chart(_PHOTO_8700)
    assert [(line.color, line.price, line.price_text) for line in reading.lines] == [
        (ChartColor.PURPLE, 0.006244, "0.006244"),
        (ChartColor.GREEN, 0.008815, "0.008815"),
        (ChartColor.RED, 0.003720, "0.003720"),
    ]
    assert reading.notes == ()
    blob = _blob(reading)
    assert "0.006747" not in blob  # the salmon current-price line
    assert "0.009000" not in blob  # a plain axis price
    assert "09:39:12" not in blob  # the timer


@requires_8779
def test_8779_reads_exactly_the_four_signal_lines(
    reader: RapidOcrChartReader,
) -> None:
    reading = reader.read_chart(_PHOTO_8779)
    assert [(line.color, line.price) for line in reading.lines] == [
        (ChartColor.PURPLE, 950.8),
        (ChartColor.RED, 715.1),
        (ChartColor.CYAN, 706.7),
        (ChartColor.CYAN, 510.8),
    ]
    assert reading.notes == ()
    blob = _blob(reading)
    assert "793.85" not in blob  # the current-price cluster
    assert re.search(r"\d{1,2}:\d{2}:\d{2}", blob) is None  # no timer text anywhere


@requires_8700
def test_reader_is_deterministic(reader: RapidOcrChartReader) -> None:
    assert reader.read_chart(_PHOTO_8700) == reader.read_chart(_PHOTO_8700)
    assert reader.read_chart(_PHOTO_8779) == reader.read_chart(_PHOTO_8779)


def _blob(reading: ChartReading) -> str:
    parts: list[str] = []
    for line in reading.lines:
        if line.price_text is not None:
            parts.append(line.price_text)
        if line.note is not None:
            parts.append(line.note)
    return " ".join(parts)
