import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from analyst.adapters.ocr import RapidOcrChartReader, find_boxes
from analyst.adapters.ocr.axis import stack_allowances
from analyst.domain.channel import Photo
from analyst.domain.signals import ChartEvidence, Colour

BACKGROUND = (19, 23, 34)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
LABEL_INK = (200, 200, 200)
WIDTH = 70
HEIGHT = 21
CANVAS = (640, 480)
AXIS_LEFT = 500

PURPLE = (242, 2, 251)
LIME = (13, 252, 4)
RED = (251, 18, 3)
MUTED_GREEN = (105, 168, 79)

# A drawn box is `(top, fill, text, ink)`; a tick label is `(row, text)`.
Drawn = tuple[int, tuple[int, int, int], str, tuple[int, int, int]]


@dataclass(frozen=True)
class DrawnColumn:
    x: int
    ticks: list[tuple[float, str]]
    boxes: list[Drawn]


def linear_y(price: float) -> float:
    """Row of a price on the linear axis whose ticks 100, 140, 180, 220 sit 120 rows apart."""
    return 440 - 3 * (price - 100)


def linear_price(row: float) -> float:
    return 100 + (440 - row) / 3


def log_y(price: float) -> float:
    """Row of a price on the log axis whose ticks 10, 20, 40, 80 sit 120 rows apart."""
    return 440 - 120 * math.log2(price / 10)


def top_at(row: float) -> int:
    """Top of a 21 row box whose drawn centre lies at `row`."""
    return round(row - 10.5)


def price_text(price: float) -> str:
    return f"{price:.2f}"


def linear_ticks() -> list[tuple[float, str]]:
    return [(linear_y(price), price_text(price)) for price in (100, 140, 180, 220)]


def log_ticks() -> list[tuple[float, str]]:
    return [(log_y(price), price_text(price)) for price in (10, 20, 40, 80)]


def drawn_box(price: float, fill: tuple[int, int, int], ink: tuple[int, int, int]) -> Drawn:
    """A box drawn at the row the linear axis gives `price`, carrying that price."""
    return (top_at(linear_y(price)), fill, price_text(price), ink)


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("charts")


@pytest.fixture(scope="module")
def reader(folder: Path) -> RapidOcrChartReader:
    return RapidOcrChartReader(folder)


def draw_canvas(columns: list[DrawnColumn]) -> Image.Image:
    """Draw the columns' tick labels and boxes on one canvas."""
    canvas = Image.new("RGB", CANVAS, BACKGROUND)
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    for column in columns:
        for row, text in column.ticks:
            pen.text((column.x + 5, row), text, fill=LABEL_INK, font=font, anchor="lm")
        for top, fill, text, ink in column.boxes:
            pen.rectangle(
                [column.x, top, column.x + WIDTH - 1, top + HEIGHT - 1], fill=fill
            )
            pen.text(
                (column.x + WIDTH / 2, top + HEIGHT / 2),
                text,
                fill=ink,
                font=font,
                anchor="mm",
            )
    return canvas


def save(folder: Path, name: str, columns: list[DrawnColumn]) -> Photo:
    """Draw the columns on one canvas and save it as a PNG."""
    file_name = f"{name}.png"
    draw_canvas(columns).save(folder / file_name)
    return Photo(file_name)


def centre(drawn: Drawn) -> float:
    return drawn[0] + 10.5


def test_one_linear_axis_confirms_each_tag(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: tags on a linear price axis are confirmed with their
    # exact colour and text, their centre row, axis 0 and the order of (axis, y)
    boxes = [
        drawn_box(205.70, RED, WHITE),
        drawn_box(118.40, PURPLE, WHITE),
        drawn_box(161.30, LIME, BLACK),
    ]
    photo = save(folder, "linear", [DrawnColumn(AXIS_LEFT, linear_ticks(), boxes)])
    evidence = reader.read(photo)
    assert evidence is not None
    expected = sorted(boxes, key=centre)
    assert len(evidence.tags) == 3
    for tag, drawn in zip(evidence.tags, expected, strict=True):
        assert tag.colour == Colour(*drawn[1])
        assert tag.text == drawn[2]
        assert abs(tag.y - centre(drawn)) <= 1
        assert tag.axis == 0
        assert tag.confirmed


def test_mispriced_tag_is_unconfirmed(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a tag whose text prices it far from where it is drawn
    # is unconfirmed, and the tags drawn at their prices are confirmed
    mispriced: Drawn = (top_at(linear_y(161.30)), LIME, "190.00", BLACK)
    boxes = [
        drawn_box(205.70, RED, WHITE),
        drawn_box(118.40, PURPLE, WHITE),
        mispriced,
    ]
    photo = save(folder, "mispriced", [DrawnColumn(AXIS_LEFT, linear_ticks(), boxes)])
    evidence = reader.read(photo)
    assert evidence is not None
    assert {tag.text: tag.confirmed for tag in evidence.tags} == {
        "205.70": True,
        "118.40": True,
        "190.00": False,
    }


def test_stray_box_makes_no_second_axis(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a numbered box away from the axis column, with no tick
    # labels in its strip, makes no second axis and is not in the evidence
    stray: Drawn = (200, PURPLE, "117.70", WHITE)
    boxes = [drawn_box(118.40, LIME, BLACK), drawn_box(205.70, RED, WHITE)]
    photo = save(
        folder,
        "stray",
        [
            DrawnColumn(100, [], [stray]),
            DrawnColumn(AXIS_LEFT, linear_ticks(), boxes),
        ],
    )
    evidence = reader.read(photo)
    assert evidence is not None
    assert [tag.text for tag in evidence.tags] == ["205.70", "118.40"]
    assert {tag.axis for tag in evidence.tags} == {0}


def test_two_axis_columns_are_numbered_left_to_right(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: two axis columns give axis 0 to the left one and
    # axis 1 to the right one
    left: Drawn = drawn_box(118.40, PURPLE, WHITE)
    right: Drawn = drawn_box(205.70, RED, WHITE)
    photo = save(
        folder,
        "two-axes",
        [
            DrawnColumn(AXIS_LEFT, linear_ticks(), [right]),
            DrawnColumn(250, linear_ticks(), [left]),
        ],
    )
    evidence = reader.read(photo)
    assert evidence is not None
    assert [(tag.text, tag.axis, tag.confirmed) for tag in evidence.tags] == [
        ("118.40", 0, True),
        ("205.70", 1, True),
    ]


def test_column_with_too_few_ticks_is_no_axis(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a column whose strip reads fewer than 3 ticks is no
    # axis, its boxes are dropped and it does not take an axis number
    weak = DrawnColumn(
        250, linear_ticks()[:2], [drawn_box(118.40, PURPLE, WHITE)]
    )
    real = DrawnColumn(AXIS_LEFT, linear_ticks(), [drawn_box(205.70, RED, WHITE)])
    evidence = reader.read(save(folder, "weak-and-real", [weak, real]))
    assert evidence is not None
    assert [(tag.text, tag.axis) for tag in evidence.tags] == [("205.70", 0)]
    assert reader.read(save(folder, "weak-only", [weak])) == ChartEvidence(())


def test_stacked_tag_is_allowed_its_neighbour_height(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: boxes drawn one row apart abut on their drawn extent
    # and form a stack, whose box drawn off its price by its neighbour's height is
    # confirmed, while the same displacement of a box that stands alone is not
    top_a = 360
    top_b = top_a + 22
    stacked_a: Drawn = (top_a, LIME, price_text(linear_price(top_a + 10.5)), BLACK)
    shown_b = linear_price(top_b + 10.5 + 21)
    stacked_b: Drawn = (top_b, MUTED_GREEN, price_text(shown_b), WHITE)
    top_lone = 250
    shown_lone = linear_price(top_lone + 10.5 + 21)
    lone: Drawn = (top_lone, PURPLE, price_text(shown_lone), WHITE)
    photo = save(
        folder,
        "stack",
        [DrawnColumn(AXIS_LEFT, linear_ticks(), [stacked_a, stacked_b, lone])],
    )
    evidence = reader.read(photo)
    assert evidence is not None
    assert [(tag.colour, tag.confirmed) for tag in evidence.tags] == [
        (Colour(*PURPLE), False),
        (Colour(*LIME), True),
        (Colour(*MUTED_GREEN), True),
    ]


def test_touching_boxes_form_a_stack_on_their_drawn_extent() -> None:
    # N1 — the OCR provider: two boxes drawn touching form a stack although the
    # finder returns them about 2 pixels apart, and each is allowed the drawn
    # height of the other
    boxes: list[Drawn] = [
        (100, LIME, price_text(150.00), BLACK),
        (121, MUTED_GREEN, price_text(140.00), WHITE),
    ]
    image = np.asarray(
        draw_canvas([DrawnColumn(AXIS_LEFT, [], boxes)]), dtype=np.uint8
    )
    found = find_boxes(image)
    assert len(found) == 2
    assert list(stack_allowances(found).values()) == [HEIGHT, HEIGHT]


def test_boxes_drawn_two_rows_apart_form_a_stack_on_their_drawn_extent() -> None:
    # N1 — the OCR provider: two boxes drawn 2 rows apart form a stack although the
    # finder returns them 4 pixels apart, and each is allowed the drawn height of
    # the other
    boxes: list[Drawn] = [
        (100, LIME, price_text(150.00), BLACK),
        (123, MUTED_GREEN, price_text(140.00), WHITE),
    ]
    image = np.asarray(
        draw_canvas([DrawnColumn(AXIS_LEFT, [], boxes)]), dtype=np.uint8
    )
    found = find_boxes(image)
    assert len(found) == 2
    assert list(stack_allowances(found).values()) == [HEIGHT, HEIGHT]


def test_boxes_six_pixels_apart_form_no_stack() -> None:
    # N1 — the OCR provider: two boxes drawn 6 pixels apart form no stack, and
    # each is allowed nothing
    boxes: list[Drawn] = [
        (100, LIME, price_text(150.00), BLACK),
        (127, MUTED_GREEN, price_text(140.00), WHITE),
    ]
    image = np.asarray(
        draw_canvas([DrawnColumn(AXIS_LEFT, [], boxes)]), dtype=np.uint8
    )
    found = find_boxes(image)
    assert len(found) == 2
    assert list(stack_allowances(found).values()) == [0, 0]


def test_ticks_no_line_fits_leave_every_tag_unconfirmed(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: an axis whose ticks no line fits still holds its tags,
    # and confirms none of them
    scrambled = [
        (linear_y(100), price_text(100)),
        (linear_y(140), price_text(180)),
        (linear_y(180), price_text(140)),
        (linear_y(220), price_text(220)),
    ]
    boxes = [drawn_box(118.40, PURPLE, WHITE), drawn_box(205.70, RED, WHITE)]
    photo = save(folder, "no-fit", [DrawnColumn(AXIS_LEFT, scrambled, boxes)])
    evidence = reader.read(photo)
    assert evidence is not None
    assert [tag.text for tag in evidence.tags] == ["205.70", "118.40"]
    assert not any(tag.confirmed for tag in evidence.tags)


def test_log_axis_confirms_its_tags(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a log-scaled axis is fitted on the logarithm of the
    # price and confirms its tags
    boxes: list[Drawn] = [
        (top_at(log_y(price)), fill, price_text(price), WHITE)
        for price, fill in ((14.20, PURPLE), (28.40, RED), (57.30, MUTED_GREEN))
    ]
    photo = save(folder, "log", [DrawnColumn(AXIS_LEFT, log_ticks(), boxes)])
    evidence = reader.read(photo)
    assert evidence is not None
    assert [tag.text for tag in evidence.tags] == ["57.30", "28.40", "14.20"]
    assert all(tag.confirmed for tag in evidence.tags)


def test_drawing_without_a_box_gives_empty_evidence(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a chart with tick labels and no box has no axis column
    photo = save(folder, "no-box", [DrawnColumn(AXIS_LEFT, linear_ticks(), [])])
    assert reader.read(photo) == ChartEvidence(())


def test_missing_file_raises_and_undecodable_file_gives_none(
    reader: RapidOcrChartReader, folder: Path
) -> None:
    # N1 — the OCR provider: a path that is no file is a fact of composition and
    # raises, while a file Pillow cannot decode gives None
    with pytest.raises(FileNotFoundError):
        reader.read(Photo("missing.png"))
    (folder / "noise.png").write_bytes(bytes(range(256)) * 4)
    assert reader.read(Photo("noise.png")) is None
