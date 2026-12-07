"""The price axis of a Bybit chart screenshot: its coloured label boxes, located by colour.

Bybit draws a level as a horizontal line across the chart with a solid label box on the
right-hand price axis; the box's background is the level's colour and its text is the price in
white. The first channel uses magenta for entries, green for takes, red for stops and cyan and
yellow for add-on levels. Two boxes on the axis are not levels: the current price, a red or
green box with a candle countdown under the price, and the candle timer, a light-green box with
the countdown. Orange ``R``/``S`` pivot labels, grey axis ticks and moving-average curves are
never box-shaped in a level colour.

The locator works on pixels alone with numpy: a per-colour mask by hue, saturation and value; a
3-pixel erosion so the 1-pixel chart lines and candle wicks fall away while boxes survive;
connected components over row runs; a rectangle test (density, size, text lines); and an
alignment test that finds the axis column among the boxes. Image size varies freely across the
corpus (phone screenshots from 326 to 1280 pixels wide), so every threshold is relative to the
image or to the component itself. Nothing here depends on an OCR engine; the box crops are
what the engine reads.

One photo may carry several charts side by side, each with its own price axis (a hand-numbered
composite). Such an image has several label columns, several current-price boxes or several
candle timers — a single chart has one of each — and is reported as multi-panel rather than read
from whichever column the alignment test would pick: one panel's numbers must never stand for
every deal of the message.
"""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from analyst.domain.signals.chart import ChartColor

__all__ = ["AxisLocation", "LabelBox", "LabelKind", "classify_color", "locate_axis", "locate_labels", "text_lines"]

RGBImage = NDArray[np.uint8]
BoolImage = NDArray[np.bool_]

LabelKind = Literal["level", "current_price", "candle_timer"]
"""What a box is: a level label, the current price with its countdown, or the candle timer."""

_MIN_WIDTH = 0.03
_MIN_HEIGHT = 0.012
_MIN_FILL = 0.45
_MIN_PIECE = 10
"""The narrowest fragment of a label that is worth re-joining with its neighbours."""
_AXIS_ZONE = 0.6
"""The rightmost part of the image an axis label may start in: the chart area ends before it."""
_ALIGN = 6
"""How far a label box's left or right edge may sit from the axis column's, in pixels."""
_COLUMN_TOLERANCE = 0.005
"""How far apart two boxes' edges may sit, as a share of the image's width, and still share a column."""
_ERODE = 3


@dataclass(frozen=True, slots=True)
class LabelBox:
    """One coloured box on the price axis.

    ``box`` is ``(x0, y0, x1, y1)`` in pixels, exclusive on the far side; ``color`` the level
    colour (``None`` for the light-green timer); ``lines`` the number of text lines the box
    carries; ``kind`` says whether it is a level or one of the two timer boxes.
    """

    box: tuple[int, int, int, int]
    color: ChartColor | None
    lines: int
    kind: LabelKind

    @property
    def height(self) -> int:
        return self.box[3] - self.box[1]

    @property
    def width(self) -> int:
        return self.box[2] - self.box[0]

    def crop(self, image: RGBImage, margin: int | None = None) -> RGBImage:
        """The box's pixels with a border of the axis around them, a sixth of the box's height by default.

        The border matters to the recogniser: a thin leading ``1`` sits close to the box's edge
        and a crop that starts on the box line loses it.
        """
        x0, y0, x1, y1 = self.box
        if margin is None:
            margin = max(2, self.height // 6)
        h, w = image.shape[:2]
        return image[max(0, y0 - margin) : min(h, y1 + margin), max(0, x0 - margin) : min(w, x1 + margin)]


@dataclass(frozen=True, slots=True)
class AxisLocation:
    """Where the price axis of one chart is: its label boxes, and how many charts the image shows.

    ``labels`` is empty when the image is a multi-panel composite (``panels`` above one): its
    panels each have an axis of their own, and none of them is *the* axis of the image.
    """

    labels: tuple[LabelBox, ...]
    panels: int = 1


def _hsv(image: RGBImage) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Hue in degrees (``-1`` where grey), saturation and value of an RGB image."""
    red, green, blue = (image[..., index].astype(np.int32) for index in range(3))
    top = np.maximum(np.maximum(red, green), blue)
    bottom = np.minimum(np.minimum(red, green), blue)
    delta = top - bottom
    spread = np.maximum(delta, 1).astype(np.float64)
    # hue in sixths of a turn: red → (G − B)/Δ, green → 2 + (B − R)/Δ, blue → 4 + (R − G)/Δ
    hue = np.where(
        top == red,
        green - blue,
        np.where(top == green, 2.0 * delta + blue - red, 4.0 * delta + red - green),
    ).astype(np.float64)
    hue = np.where(delta > 0, (hue / (6.0 * spread)) % 1.0 * 360.0, -1.0)
    saturation = np.where(top > 0, delta / np.maximum(top, 1), 0.0)
    return hue, saturation, top / 255.0


def classify_color(rgb: tuple[int, int, int]) -> ChartColor | None:
    """The level colour of a pixel, or ``None`` when it is none of them.

    The ranges are the corpus's label colours with room for JPEG noise: magenta ``(243, 5, 253)``,
    take green ``(12, 250, 2)``, stop red ``(250, 24, 12)`` and the salmon current-price box
    ``(239, 85, 83)``, cyan ``(2, 186, 211)``, yellow ``(251, 234, 62)``. The light-green candle
    timer ``(77, 173, 73)`` is a duller green than a take and classifies as no level colour.
    """
    hue, saturation, value = _hsv(np.array([[rgb]], dtype=np.uint8))
    h, s, v = float(hue[0, 0]), float(saturation[0, 0]), float(value[0, 0])
    return _classify(h, s, v)


def _classify(h: float, s: float, v: float) -> ChartColor | None:
    if s < 0.3 or v < 0.4 or h < 0:
        return None
    if 280.0 <= h <= 325.0 and s >= 0.6 and v >= 0.6:
        return "magenta"
    if (h <= 12.0 or h >= 345.0) and s >= 0.5 and v >= 0.6:
        return "red"
    if 100.0 <= h <= 145.0 and s >= 0.85 and v >= 0.8:
        return "green"
    if 175.0 <= h <= 200.0 and s >= 0.75 and v >= 0.7:
        return "cyan"
    if 45.0 <= h <= 65.0 and s >= 0.6 and v >= 0.9:
        return "yellow"
    return None


def _masks(image: RGBImage) -> list[tuple[ChartColor | None, BoolImage]]:
    """The per-colour masks of the image, the light-green timer (``None`` colour) last."""
    hue, saturation, value = _hsv(image)
    rules: list[tuple[ChartColor | None, tuple[float, float, float, float, float, float]]] = [
        ("magenta", (280.0, 325.0, 0.6, 1.01, 0.6, 1.01)),
        ("red", (345.0, 375.0, 0.5, 1.01, 0.6, 1.01)),
        ("green", (100.0, 145.0, 0.85, 1.01, 0.8, 1.01)),
        ("cyan", (175.0, 200.0, 0.75, 1.01, 0.7, 1.01)),
        ("yellow", (45.0, 65.0, 0.6, 1.01, 0.9, 1.01)),
        (None, (90.0, 150.0, 0.3, 0.85, 0.4, 0.85)),
    ]
    masks: list[tuple[ChartColor | None, BoolImage]] = []
    for color, (low, high, s_low, s_high, v_low, v_high) in rules:
        hue_ok = (hue >= low) & (hue <= high) if high <= 360.0 else (hue >= low) | (hue <= high - 360.0)
        masks.append((color, hue_ok & (saturation >= s_low) & (saturation < s_high) & (value >= v_low) & (value < v_high)))
    return masks


def _erode(mask: BoolImage, pixels: int) -> BoolImage:
    """Keeps the pixels whose ``pixels``-1 neighbours right and below are also set: lines thinner than ``pixels`` vanish."""
    out = mask.copy()
    for step in range(1, pixels):
        out[:-step, :] &= mask[step:, :]
        out[:, :-step] &= mask[:, step:]
    return out


def _components(mask: BoolImage, offset_x: int) -> list[tuple[int, int, int, int]]:
    """The bounding boxes of the 4-connected components of a mask, by row runs and union-find."""
    parent: list[int] = []
    runs: list[tuple[int, int, int]] = []

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    previous: list[tuple[int, int, int]] = []
    previous_y = -2
    for y in np.flatnonzero(mask.any(axis=1)):
        if y != previous_y + 1:
            previous = []
        previous_y = int(y)
        row = mask[y]
        edges = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        starts = np.flatnonzero(edges == 1)
        ends = np.flatnonzero(edges == -1)
        current: list[tuple[int, int, int]] = []
        for x0, x1 in zip(starts, ends, strict=True):
            index = len(parent)
            parent.append(index)
            runs.append((int(x0) + offset_x, int(y), int(x1) + offset_x))
            for px0, px1, pindex in previous:
                if px0 < int(x1) and int(x0) < px1:
                    a, b = find(index), find(pindex)
                    if a != b:
                        parent[b] = a
            current.append((int(x0), int(x1), index))
        previous = current
    groups: dict[int, list[int]] = {}
    for index in range(len(parent)):
        groups.setdefault(find(index), []).append(index)
    boxes: list[tuple[int, int, int, int]] = []
    for members in groups.values():
        xs0 = [runs[i][0] for i in members]
        ys0 = [runs[i][1] for i in members]
        xs1 = [runs[i][2] for i in members]
        boxes.append((min(xs0), min(ys0), max(xs1), max(ys0) + 1))
    return boxes


def text_lines(crop: RGBImage) -> int:
    """How many lines of text a box crop carries, from the rows that hold text pixels.

    A level label has one line (the price); the current-price and candle-timer boxes have two
    (the price and the ``HH:MM:SS`` countdown). Bybit draws the text black on a bright label
    (green, yellow) and white on a dark one (magenta, red, the light-green timer), so a text
    pixel differs strongly in luminance from the box's own colour, either way; the background
    differs not at all, and JPEG blur only softens the difference.
    """
    if crop.size == 0:
        return 0
    background = np.median(crop.reshape(-1, 3), axis=0)
    background_luma = float(background @ np.array([0.299, 0.587, 0.114]))
    luma = crop.astype(np.float64) @ np.array([0.299, 0.587, 0.114])
    text = np.abs(luma - background_luma) >= 60
    rows = np.flatnonzero(text.sum(axis=1) >= 2)
    if rows.size == 0:
        return 0
    breaks = np.flatnonzero(np.diff(rows) > 1)
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [rows.size - 1]))
    return sum(1 for start, end in zip(starts, ends, strict=True) if rows[end] - rows[start] + 1 >= 3)


def _merge(boxes: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    """Boxes that overlap become their union: a label whose text nearly fills it can survive the erosion as two pieces."""
    merged = list(boxes)
    changed = True
    while changed:
        changed = False
        for i in range(len(merged)):
            for j in range(i + 1, len(merged)):
                a, b = merged[i], merged[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    merged[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    del merged[j]
                    changed = True
                    break
            if changed:
                break
    return merged


def _candidates(image: RGBImage) -> list[LabelBox]:
    """Every solid rectangle of a label colour (or the timer green) that is box-sized and box-filled, with its text lines."""
    height, width = image.shape[:2]
    found: list[LabelBox] = []
    for color, mask in _masks(image):
        solid = _erode(mask, _ERODE)
        pieces: list[tuple[int, int, int, int]] = []
        for x0, y0, x1, y1 in _components(solid, 0):
            # the erosion keeps the top-left corners of solid squares, so only the far edges shrank
            x1, y1 = min(width, x1 + _ERODE - 1), min(height, y1 + _ERODE - 1)
            if x1 - x0 < _MIN_PIECE or y1 - y0 < max(6, _MIN_HEIGHT * height):
                continue
            pieces.append((x0, y0, x1, y1))
        for x0, y0, x1, y1 in _merge(pieces):
            if x1 - x0 < max(24, _MIN_WIDTH * width):
                continue
            if mask[y0:y1, x0:x1].sum() < _MIN_FILL * (x1 - x0) * (y1 - y0):
                continue
            lines = text_lines(image[y0:y1, x0:x1])
            found.append(LabelBox((x0, y0, x1, y1), color, lines, "level"))
    return found


def _columns(boxes: list[LabelBox], width: int) -> list[list[LabelBox]]:
    """The boxes grouped by alignment: two boxes share a column when their left or right edges agree.

    Bybit starts every label of one axis at the column's left edge, except a box that reaches
    out leftward for a long price, which ends at the column's right edge instead; so the boxes
    of one axis form one group under either relation, and the axes of two panels — set apart by
    a panel's width — form two.
    """
    tolerance = max(_ALIGN, _COLUMN_TOLERANCE * width)
    parent = list(range(len(boxes)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for i, a in enumerate(boxes):
        for j in range(i + 1, len(boxes)):
            b = boxes[j]
            if abs(a.box[0] - b.box[0]) <= tolerance or abs(a.box[2] - b.box[2]) <= tolerance:
                root_i, root_j = find(i), find(j)
                if root_i != root_j:
                    parent[root_j] = root_i
    groups: dict[int, list[LabelBox]] = {}
    for index, box in enumerate(boxes):
        groups.setdefault(find(index), []).append(box)
    return list(groups.values())


def _panels(bearing: list[LabelBox], columns: list[list[LabelBox]]) -> int:
    """How many charts the image shows: a single chart has one axis, one current price and one candle timer.

    An axis column is a group of at least two text-bearing boxes with a level colour among them;
    a lone coloured box elsewhere (a drawing's tag, a volume bar, a legend swatch) is not one.
    """
    axes = [column for column in columns if len(column) >= 2 and any(box.color is not None for box in column)]
    current_prices = [box for box in bearing if box.color == "red" and box.lines >= 2]
    timers = [box for box in bearing if box.color is None and box.lines >= 2]
    return max(len(axes), len(current_prices), len(timers), 1)


def locate_axis(image: RGBImage) -> AxisLocation:
    """The price axis of the image: its label boxes, top to bottom, or none when several charts share the image.

    The axis is found by alignment, not by position: its label boxes share their left edge
    (Bybit sizes each box to its text from the column's start) or, for a box that reaches out
    leftward, their right edge. The reference edges come from the text-bearing boxes in the
    right part of the image, where the axis lies; every text-bearing box aligned with them is a
    label, and a chart without any — or with only a drawing's tag elsewhere — has none. Level
    boxes carry their colour; a red box with two text lines is the current price, a light-green
    box with two lines the candle timer, and neither is a level. Several label columns, current
    prices or timers mean a composite of several charts, and no panel's labels are returned.
    """
    width = image.shape[1]
    bearing = [box for box in _candidates(image) if box.lines >= 1]
    columns = _columns(bearing, width)
    panels = _panels(bearing, columns)
    if panels > 1:
        return AxisLocation(labels=(), panels=panels)
    reference = [box for box in bearing if box.box[2] >= _AXIS_ZONE * width]
    if not reference:
        return AxisLocation(labels=(), panels=panels)
    left = float(np.median(sorted(box.box[0] for box in reference)))
    right = float(np.median(sorted(box.box[2] for box in reference)))
    found: list[LabelBox] = []
    for box in bearing:
        x0, x1 = box.box[0], box.box[2]
        if abs(x0 - left) > _ALIGN and abs(x1 - right) > _ALIGN:
            continue
        if box.color is None:
            if box.lines >= 2:
                found.append(LabelBox(box.box, None, box.lines, "candle_timer"))
            continue
        kind: LabelKind = "current_price" if box.color == "red" and box.lines >= 2 else "level"
        found.append(LabelBox(box.box, box.color, box.lines, kind))
    found.sort(key=lambda item: (item.box[1], item.box[0]))
    return AxisLocation(labels=tuple(found), panels=panels)


def locate_labels(image: RGBImage) -> list[LabelBox]:
    """The coloured boxes on the image's price axis, top to bottom; none for a multi-panel composite."""
    return list(locate_axis(image).labels)
