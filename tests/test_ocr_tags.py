import numpy as np
import pytest
from numpy.typing import NDArray
from PIL import Image, ImageDraw, ImageFont
from rapidocr import RapidOCR

from analyst.adapters.ocr import Box, find_boxes, new_engine, read_tag_text
from analyst.domain.signals import Colour

BACKGROUND = (19, 23, 34)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
LEFT = 500
WIDTH = 70
HEIGHT = 21

PURPLE = (242, 2, 251)
LIME = (13, 252, 4)
RED = (251, 18, 3)
MUTED_GREEN = (105, 168, 79)

Drawn = tuple[int, tuple[int, int, int], str, tuple[int, int, int]]


def draw(boxes: list[Drawn]) -> NDArray[np.uint8]:
    """A 640 by 400 canvas with each `(top, fill, text, ink)` box drawn at x = 500."""
    canvas = Image.new("RGB", (640, 400), BACKGROUND)
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    for top, fill, text, ink in boxes:
        pen.rectangle([LEFT, top, LEFT + WIDTH - 1, top + HEIGHT - 1], fill=fill)
        pen.text(
            (LEFT + WIDTH / 2, top + HEIGHT / 2), text, fill=ink, font=font, anchor="mm"
        )
    return np.asarray(canvas, dtype=np.uint8)


def assert_found(box: Box, top: int, fill: tuple[int, int, int]) -> None:
    assert box.colour == Colour(*fill)
    assert abs(box.left + box.width / 2 - (LEFT + 35)) <= 1
    assert abs(box.top + box.height / 2 - (top + 10.5)) <= 1


@pytest.fixture(scope="module")
def engine() -> RapidOCR:
    return new_engine()


def test_separate_boxes_are_found_with_colour_and_text(engine: RapidOCR) -> None:
    # N1 — the OCR provider: the in-process engine finds each flat tag by shape,
    # measures its colour exactly and reads its drawn text
    drawn: list[Drawn] = [
        (40, PURPLE, "0.5644", WHITE),
        (120, LIME, "117.70", BLACK),
        (200, RED, "82.60", WHITE),
        (280, MUTED_GREEN, "0.02200", WHITE),
    ]
    image = draw(drawn)
    boxes = find_boxes(image)
    assert len(boxes) == 4
    for box, (top, fill, text, _) in zip(boxes, drawn, strict=True):
        assert_found(box, top, fill)
        assert read_tag_text(engine, image, box) == text


def test_touching_boxes_are_both_found(engine: RapidOCR) -> None:
    # N1 — the OCR provider: two tags with no gap between them are both found
    # with their own colour and text
    drawn: list[Drawn] = [
        (100, LIME, "0.02345", BLACK),
        (121, MUTED_GREEN, "0.02200", WHITE),
    ]
    image = draw(drawn)
    boxes = find_boxes(image)
    assert len(boxes) == 2
    for box, (top, fill, text, _) in zip(boxes, drawn, strict=True):
        assert_found(box, top, fill)
        assert read_tag_text(engine, image, box) == text


def test_image_without_a_box_finds_none() -> None:
    # N1 — the OCR provider: a chart with no tag returns no box
    assert find_boxes(draw([])) == ()


def test_box_in_the_background_colour_is_not_found() -> None:
    # N1 — the OCR provider: a box in the background colour merges with the
    # background region and is not found
    assert find_boxes(draw([(120, BACKGROUND, "117.70", WHITE)])) == ()
