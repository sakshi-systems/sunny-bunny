"""The price axis of a chart image: columns of aligned boxes, their tick labels and the fit.

Boxes that stand one above another form a column. A column is a price axis when the
strip around it reads enough price labels, the ticks, and the ticks agree on a line
from price to pixel row, linear or logarithmic. A tag is confirmed when the line puts
its price within a few pixels of where the tag is drawn, the tolerance widening for the
other boxes of a stack that touch it.

An image is an RGB array of height by width by 3.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations

import cv2
import numpy as np
from numpy.typing import NDArray
from rapidocr import RapidOCR

from analyst.domain.signals import parse_price

from .tags import BOX_INSET, Box, read_lines

# Pixel priors tied to the screenshot scale of the first channel's charts.
_COLUMN_LEFT_TOLERANCE = 8
_COLUMN_RIGHT_TOLERANCE = 40
_STRIP_LEFT_MARGIN = 6
_STRIP_RIGHT_MARGIN = 4
_BLANK_MARGIN = 2
_STRIP_SCALE = 2
_INLIER_DISTANCE = 2.0
_MAX_RESIDUAL = 2.5
_MIN_INLIERS = 3
_STACK_GAP = 3
_TOLERANCE = 4.0


@dataclass(frozen=True, slots=True)
class Column:
    """Boxes aligned one above another, with the least left edge and greatest right edge."""

    x0: int
    x1: int
    boxes: tuple[Box, ...]


@dataclass(frozen=True, slots=True)
class Tick:
    """A price label read on the axis strip and the pixel row of its centre."""

    price: Decimal
    y: float


@dataclass(frozen=True, slots=True)
class Fit:
    """A line from price to pixel row, `y = slope * g(price) + offset`.

    `g` is the natural logarithm when `log` is true and the identity otherwise.
    `inliers` and `rms` describe the set the line was last fitted on.
    """

    slope: float
    offset: float
    log: bool
    inliers: int
    rms: float

    def y_at(self, price: Decimal) -> float:
        """The pixel row the line gives for a price."""
        return self.slope * _transform(float(price), self.log) + self.offset


def _transform(price: float, log: bool) -> float:
    return math.log(price) if log else price


def group_columns(boxes: Sequence[Box]) -> tuple[Column, ...]:
    """Group boxes into columns, left to right.

    A box joins the first column whose first member's left edge is within 8 pixels of
    its own and whose first member's right edge is within 40 pixels of its own.
    """
    groups: list[list[Box]] = []
    for box in sorted(boxes, key=lambda item: item.left):
        for group in groups:
            first = group[0]
            if (
                abs(first.left - box.left) <= _COLUMN_LEFT_TOLERANCE
                and abs((first.left + first.width) - (box.left + box.width))
                <= _COLUMN_RIGHT_TOLERANCE
            ):
                group.append(box)
                break
        else:
            groups.append([box])
    return tuple(
        Column(
            x0=min(box.left for box in group),
            x1=max(box.left + box.width for box in group),
            boxes=tuple(group),
        )
        for group in groups
    )


def read_ticks(
    engine: RapidOCR,
    image: NDArray[np.uint8],
    column: Column,
    boxes: Sequence[Box],
) -> tuple[Tick, ...]:
    """Read the price labels of a column's strip, with every box of the image blanked.

    The strip runs from 6 pixels left of the column to 4 pixels right of it, over the
    full height. Each box overlapping it is blacked out over its rows plus 2 pixels
    above and below, so only the axis labels remain; the image itself is not changed.
    """
    height, width = int(image.shape[0]), int(image.shape[1])
    low = max(0, column.x0 - _STRIP_LEFT_MARGIN)
    high = min(width, column.x1 + _STRIP_RIGHT_MARGIN)
    strip = np.array(image[:, low:high])
    for box in boxes:
        if box.left < high and box.left + box.width > low:
            first = max(0, box.top - _BLANK_MARGIN)
            last = min(height, box.top + box.height + _BLANK_MARGIN)
            strip[first:last, :] = 0
    resized = cv2.resize(
        strip, None, fx=_STRIP_SCALE, fy=_STRIP_SCALE, interpolation=cv2.INTER_CUBIC
    )
    rgb = np.asarray(resized, dtype=np.uint8)
    ticks: list[Tick] = []
    for text, line_y in read_lines(engine, rgb):
        price = parse_price(text)
        if price is not None and price > 0:
            ticks.append(Tick(price=price, y=line_y / _STRIP_SCALE))
    return tuple(ticks)


def _least_squares(
    values: NDArray[np.float64], rows: NDArray[np.float64]
) -> tuple[float, float] | None:
    """The `(slope, offset)` of the least-squares line, or `None` when all values coincide."""
    mean_value = float(values.mean())
    spread = float(((values - mean_value) ** 2).sum())
    if spread == 0.0:
        return None
    mean_row = float(rows.mean())
    slope = float(((values - mean_value) * (rows - mean_row)).sum()) / spread
    return slope, mean_row - slope * mean_value


def _candidate(
    values: NDArray[np.float64], rows: NDArray[np.float64], log: bool
) -> Fit | None:
    count = len(values)
    best: NDArray[np.bool_] | None = None
    best_count = 0
    for i, j in combinations(range(count), 2):
        if values[i] == values[j]:
            continue
        slope = (rows[j] - rows[i]) / (values[j] - values[i])
        offset = rows[i] - slope * values[i]
        inside: NDArray[np.bool_] = np.abs(rows - (slope * values + offset)) <= _INLIER_DISTANCE
        inside_count = int(inside.sum())
        if inside_count > best_count:
            best, best_count = inside, inside_count
    if best is None or best_count < _MIN_INLIERS or best_count * 2 <= count:
        return None
    kept = values[best]
    kept_rows = rows[best]
    while True:
        line = _least_squares(kept, kept_rows)
        if line is None:
            return None
        slope, offset = line
        residuals: NDArray[np.float64] = np.abs(kept_rows - (slope * kept + offset))
        worst = int(residuals.argmax())
        if float(residuals[worst]) <= _MAX_RESIDUAL:
            break
        if len(kept) <= _MIN_INLIERS:
            return None
        kept = np.delete(kept, worst)
        kept_rows = np.delete(kept_rows, worst)
    rms = float(np.sqrt((residuals**2).mean()))
    return Fit(slope=slope, offset=offset, log=log, inliers=len(kept), rms=rms)


def fit_ticks(ticks: Sequence[Tick]) -> Fit | None:
    """Fit pixel row against price, linear or logarithmic, by consensus over tick pairs.

    A line through two ticks is judged by how many ticks lie within 2 pixels of it; the
    best line must hold at least 3 ticks and more than half of those read. It is then
    refitted by least squares, dropping the worst tick while any residual exceeds 2.5
    pixels, and is accepted only when every residual is within that. Of the linear and
    logarithmic candidates the one with more inliers wins, then the lower residual.
    """
    rows = np.array([tick.y for tick in ticks], dtype=np.float64)
    accepted: list[Fit] = []
    for log in (False, True):
        values = np.array(
            [_transform(float(tick.price), log) for tick in ticks], dtype=np.float64
        )
        fit = _candidate(values, rows, log)
        if fit is not None:
            accepted.append(fit)
    if not accepted:
        return None
    return min(accepted, key=lambda fit: (-fit.inliers, fit.rms))


def stack_allowances(boxes: Sequence[Box]) -> dict[Box, int]:
    """The extra tolerance of each box, in pixels, from the boxes stacked against it.

    A stack is measured on the drawn extent: each found box grown by `BOX_INSET` on
    every side, for both the gap and the summed heights. Boxes taken in order of their
    top form a stack while each one's gap to the previous box, its grown top minus the
    previous grown top plus grown height, is at most 3 pixels. A box in a stack of more
    than one is allowed the summed grown heights of the other boxes of its stack; any
    other box is allowed none.
    """
    stacks: list[list[Box]] = []
    previous: Box | None = None
    for box in sorted(boxes, key=lambda item: item.top):
        if (
            previous is not None
            and _drawn_top(box) - (_drawn_top(previous) + _drawn_height(previous))
            <= _STACK_GAP
        ):
            stacks[-1].append(box)
        else:
            stacks.append([box])
        previous = box
    allowances: dict[Box, int] = {}
    for stack in stacks:
        total = sum(_drawn_height(box) for box in stack)
        for box in stack:
            allowances[box] = total - _drawn_height(box) if len(stack) > 1 else 0
    return allowances


def _drawn_top(box: Box) -> int:
    return box.top - BOX_INSET


def _drawn_height(box: Box) -> int:
    return box.height + 2 * BOX_INSET


def confirm(text: str, y: float, fit: Fit | None, allowance: int) -> bool:
    """Whether the text prices a tag at row `y` within 4 pixels plus its allowance."""
    price = parse_price(text)
    if price is None or price <= 0 or fit is None:
        return False
    return abs(fit.y_at(price) - y) <= _TOLERANCE + allowance
