"""Synthetic Bybit-like charts for the axis tests: plain pixel rectangles, no font, no engine.

A synthetic chart is a dark image with a price-axis column on the right. A label box is a
solid rectangle of a level colour carrying one or two "text" lines: short bars of black on a
bright box and of white on a dark one, as Bybit draws them. The builders here are test
scaffolding only; nothing in the product depends on them.
"""

from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from analyst.adapters.ocr.axis import RGBImage

DARK = (8, 8, 10)
MAGENTA = (243, 5, 253)
GREEN = (12, 250, 2)
RED = (250, 24, 12)
SALMON = (239, 85, 83)
CYAN = (2, 186, 211)
YELLOW = (251, 234, 62)
LIGHT_GREEN = (77, 173, 73)
GREY = (180, 180, 180)


class Label(NamedTuple):
    """One label box to draw: its background colour, its top-left corner, its size and its text lines."""

    color: tuple[int, int, int]
    x: int
    y: int
    width: int
    height: int
    lines: int = 1


def chart(width: int, height: int, labels: list[Label], *, axis_from: int | None = None) -> RGBImage:
    """A dark chart image with the given label boxes; ``axis_from`` is where the axis column starts (for the background)."""
    image = np.empty((height, width, 3), dtype=np.uint8)
    image[:, :] = DARK
    if axis_from is not None:
        image[:, axis_from:] = (2, 2, 3)
    for label in labels:
        _draw_label(image, label)
    return image


def _draw_label(image: RGBImage, label: Label) -> None:
    x, y, w, h = label.x, label.y, label.width, label.height
    image[y : y + h, x : x + w] = label.color
    # text colour: black on a bright box, white on a dark one, as Bybit draws them
    bright = sum(label.color) / 3 > 140
    ink = (10, 10, 10) if bright else (245, 245, 245)
    line_height = max(3, (h - 6) // (label.lines + 1))
    for line in range(label.lines):
        top = y + 3 + line * (line_height + 2)
        for glyph in range(5):
            gx = x + 6 + glyph * max(4, (w - 12) // 6)
            image[top : top + line_height, gx : gx + max(2, (w - 12) // 12)] = ink


def candle(image: RGBImage, x: int, y: int, width: int, height: int, color: tuple[int, int, int] = RED) -> None:
    """A candle body in the chart area: a solid rectangle with no text."""
    image[y : y + height, x : x + width] = color


def to_rgb(array: NDArray[np.uint8]) -> RGBImage:
    return np.ascontiguousarray(array, dtype=np.uint8)
