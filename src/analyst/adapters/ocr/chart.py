"""Chart evidence from the channel's screenshots: the colored level labels read off the price axis.

The channel's charts are dark-background terminal screenshots. Each level is a horizontal line whose
price sits in a solid label box on the right price axis, colored by role: purple (magenta) marks an
entry, green a take, red a stop, cyan (blue) and yellow the add zones; white tick labels form the
axis scale; the current price is a two-line box — the price and an ``HH:MM:SS`` countdown — in the
tick's color, which is no role at all (a red current-price box is not a stop). Label boxes of
different colors can touch (a red stop directly above a blue zone) — the terminal moves a label that
would overlap another, so a label's box is not always at its line's y — and one image can hold several
panels side by side, each with its own axis.

The extraction, in order:

1. Axis strips: the columns of white text that span most of the image's height are the tick labels;
   grouped, they are the strips the axes occupy — one for a single chart, several for a composite.
2. Colored boxes: inside the strips, the pixels of each hue class — red, yellow, green, blue, purple —
   that are saturated and bright enough, opened vertically so the thin level lines fall away and
   closed horizontally so a box's margins rejoin; the components of label size and fill are the
   candidates. Segmenting by hue class, not with one saturation mask, is what keeps two touching
   boxes apart.
3. Text: the image-text provider reads every text line of the image; a line belongs to a colored box
   when its center is in it and most of its height lies within it. A box holding a countdown is the
   current-price marker and never a level; a box holding a price is a level of its color; a box with
   light pixels but no text is an unread level (doubted, unpriced); a box with no light pixel in it
   is a drawing, not a label. The tick labels are the white numeric lines of a strip that lie in no
   box; a strip with fewer than two of them is no axis, and its boxes are drawings.
4. Lines: the rows near the labels of one color with the longest runs of that color across the panel's
   chart area are its level lines; each label claims the line nearest to it, so a label the terminal
   displaced still finds its own and a label without a line does not take its neighbour's. The line's
   y — else the box's center — is the level's y. The chart area of a panel runs from the previous
   strip to its labels.
5. Doubt: a low OCR confidence, or a price that is not monotonic with its y between the neighbouring
   ticks, or — on a confirmed line — one that departs from where the scale puts that y, marks the level
   doubted (``chart_doubt``); a level read plainly whose line was not found is not doubted, only
   marked ``line_unconfirmed``.

Nothing here interprets a level: the evidence says which color sits at which price, with which
confidence and doubt, and the profile decides what the text asked of the chart (FACT-10, O8, O18, O24).
"""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import cast

import cv2
import numpy as np
import numpy.typing as npt

from analyst.adapters.ocr.rapidocr import RapidOcrEngine
from analyst.domain.channel.observations import MediaReference
from analyst.domain.signals.vocabulary import LevelColor
from analyst.ports.extraction import (
    AxisTick,
    Box,
    ChartEvidence,
    ChartLevel,
    ChartPanel,
    EvidenceMarker,
    ImageTextProtocol,
)

COUNTDOWN = re.compile(r"\d{1,2}:\d{2}|\d+d|\d+h")
"""The current-price marker's second line: a bar-close countdown — ``09:39:12``, its seconds cut off at
the image's edge as ``09:39``, or ``3d 14h`` on a daily chart. A price never carries a colon or a letter."""

PRICE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+,\d{1,4}|\d+)(?:\.\d+)?$")
"""A price as the axis writes it: digits with ``.`` decimals and ``,`` thousands (``84,090.0``,
``0.006244``, ``96.079``), or a decimal comma in a phone locale (``4700,3``); nothing else is a price —
a time, a letter or a sign is not."""

# The hue classes on OpenCV's hue scale (0–179 ≙ 0–358°); red wraps around zero. The stop's red and
# the current price's red are one class — the countdown tells them apart, not the color.
HUES: dict[LevelColor, tuple[tuple[int, int], ...]] = {
    "red": ((0, 6), (172, 179)),
    "yellow": ((20, 36),),
    "green": ((45, 78),),
    "blue": ((82, 128),),
    "purple": ((136, 168),),
}
MIN_SATURATION = 110
MIN_VALUE = 110
"""A label's pixels are saturated and bright; a semi-transparent band or a dim candle is not."""

BOX_HEIGHT = (12, 200)
BOX_WIDTH = (30, 200)
MIN_FILL = 0.45
"""A label box is a filled rectangle with text holes; a numeral, a candle or a band is not. Boxes of one
color that touch — two takes, or a take and the current-price marker in the tick's green — merge into one
tall component, which is then cut again at its text lines."""

MIN_LIGHT_PIXELS = 20
"""Text in a box shows as light pixels (gray over 170); a drawing has none."""

STRIP_GAP = 10
STRIP_MIN_WIDTH = 25
STRIP_MARGIN_LEFT = 30
STRIP_MARGIN_RIGHT = 10
STRIP_MIN_SPAN = 0.4
"""The axis strips: columns of white text spanning at least this share of the image's height — the
tick labels — grouped with gaps of up to ``STRIP_GAP`` pixels; a strip is at least ``STRIP_MIN_WIDTH``
wide, and a label box may start up to ``STRIP_MARGIN_LEFT`` left of its tick text (the box is wider
than the right-aligned text) and end ``STRIP_MARGIN_RIGHT`` past it."""

MIN_CONFIDENCE = 0.9
"""Under this OCR confidence a level is doubted (low confidence) and a tick is dropped."""

MIN_TICKS = 2
"""An axis strip shows at least this many tick labels; colored boxes with no scale beside them are drawings."""

MONOTONIC_TOLERANCE = 0.3
"""The monotonic check: a price may overshoot its neighbouring ticks by this share of their step."""

POSITION_TOLERANCE = 0.25
"""The position check: a price may depart from the scale's price at its y by this share of a step."""

MIN_LINE_RUN = 40
MIN_LINE_SHARE = 0.2
LINE_MAX_GAP = 2
LINE_WINDOW = 24
LINE_THICKNESS = 4
"""A line is confirmed by a run of the label's color — at least this many pixels and this share of the
panel's chart width, allowing gaps of up to two pixels (JPEG, a candle drawn over it); the dotted
current-price line, a dot every three or four pixels, never runs that long. The row is looked for
from a box's height plus ``LINE_WINDOW`` above it to as much below."""

LINE_SATURATION = 60
LINE_VALUE = 60
"""The level lines are drawn thin and dim through the chart — a cyan line reads (87, 93, 115) in HSV —
so a looser mask than the label boxes' finds them; only a horizontal line runs far in one row."""

BGR = npt.NDArray[np.uint8]
Mask = npt.NDArray[np.uint8]
Readings = tuple[tuple[str, float, Box], ...]
"""The provider's text lines as the extractor consumes them: text, confidence, box."""

PhotoLoader = Callable[[MediaReference], bytes | None]
"""How the extractor resolves a media reference to its bytes outside the saved export: the composition
hands the live adapter's photo fetch; a reference it cannot resolve is ``None``, never an exception. A
failed fetch resolves to nothing as well — a file the Bot API refuses for good, or one the network did
not deliver within the client's retries — so the chart stays unread (``image_unreadable``) and the live
loop logs the message as important; nothing of a fetch reaches the profile as an error."""


def parse_price(text: str) -> Decimal | None:
    """The price a label shows, as the label shows it: spaces stripped, thousand separators removed,
    the decimals kept as written (``0.003720`` stays ``0.003720``). A comma that does not group
    thousands is a decimal comma. ``None`` when the text is not a price."""
    cleaned = re.sub(r"\s+", "", text)
    if not PRICE.match(cleaned):
        return None
    if "," in cleaned and "." in cleaned:
        if any(len(group) != 3 for group in cleaned.split(".")[0].split(",")[1:]):
            return None  # a comma that is neither a thousands group nor the decimal sign
        cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        groups = cleaned.split(",")
        cleaned = cleaned.replace(",", "") if all(len(group) == 3 for group in groups[1:]) else cleaned.replace(",", ".")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def hue_masks(bgr: BGR, *, saturation: int = MIN_SATURATION, value: int = MIN_VALUE) -> dict[LevelColor, Mask]:
    """One mask per hue class: the pixels of that hue at least this saturated and this bright."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hue = cast(npt.NDArray[np.int32], hsv[..., 0])
    sat = cast(npt.NDArray[np.int32], hsv[..., 1])
    val = cast(npt.NDArray[np.int32], hsv[..., 2])
    strong = (sat >= saturation) & (val >= value)
    masks: dict[LevelColor, Mask] = {}
    for color, ranges in HUES.items():
        selected = np.zeros(hue.shape, dtype=bool)
        for low, high in ranges:
            selected |= (hue >= low) & (hue <= high)
        masks[color] = (selected & strong).astype(np.uint8)
    return masks


def axis_strips(bgr: BGR) -> list[Box]:
    """The strips the price axes occupy: the columns of tick-label text that span most of the image's
    height, widened for the label boxes, full height, left to right. The text is white on the dark
    theme and dark on the light one (the brightness of the axis background decides), unsaturated in
    both. A border or a legend line is not an axis: a border is text-colored across, a legend's text
    spans a dozen rows."""
    height = int(bgr.shape[0])
    width = int(bgr.shape[1])
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat = cast(npt.NDArray[np.int32], hsv[..., 1])
    val = cast(npt.NDArray[np.int32], hsv[..., 2])
    background = int(np.median(val[:, int(width * 0.9) :]))
    if background < 128:
        white = (sat <= 60) & (val >= 170)
    else:
        white = (sat <= 60) & (val <= background - 90)
    border_columns = white.mean(axis=0) >= 0.3
    white = white[white.mean(axis=1) < 0.3]
    if not white.size:
        return []
    counts = white.sum(axis=0)
    counts[border_columns] = 0
    spans = np.array([int(column_idx.max() - column_idx.min()) if (column_idx := np.flatnonzero(column)).size else 0 for column in white.T])
    spans[border_columns] = 0
    tick_columns = (counts >= max(10, int(0.03 * white.shape[0]))) & (spans >= STRIP_MIN_SPAN * white.shape[0])
    strips: list[Box] = []
    start: int | None = None
    last = 0
    gap = 0
    for x, value in enumerate(tick_columns):
        if value:
            if start is None:
                start = x
            last = x
            gap = 0
        elif start is not None:
            gap += 1
            if gap > STRIP_GAP:
                if last - start + 1 >= STRIP_MIN_WIDTH:
                    strips.append((max(0, start - STRIP_MARGIN_LEFT), 0, last + 1 + STRIP_MARGIN_RIGHT, height))
                start = None
    if start is not None and last - start + 1 >= STRIP_MIN_WIDTH:
        strips.append((max(0, start - STRIP_MARGIN_LEFT), 0, last + 1 + STRIP_MARGIN_RIGHT, height))
    return strips


def colored_boxes(mask: Mask, region: Mask) -> list[Box]:
    """The label-shaped components of one hue class's mask inside the axis strips: the thin lines fall
    away under a vertical opening, the box's margins rejoin under a horizontal closing, and what is
    left of label size and fill is a candidate box."""
    masked = cv2.bitwise_and(mask, region)
    opened = cv2.morphologyEx(masked, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 5)))
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1)))
    count, _labels, stats, _centroids = cv2.connectedComponentsWithStats(closed)
    boxes: list[Box] = []
    for index in range(1, count):
        x, y, width, height, area = (int(value) for value in stats[index][:5])
        if not BOX_HEIGHT[0] <= height <= BOX_HEIGHT[1] or not BOX_WIDTH[0] <= width <= BOX_WIDTH[1]:
            continue
        if area < MIN_FILL * width * height:
            continue
        boxes.append((x, y, x + width, y + height))
    return boxes


def longest_run(columns: npt.NDArray[np.bool_], *, max_gap: int = LINE_MAX_GAP) -> int:
    """The longest stretch of ``True`` columns, bridges of up to ``max_gap`` ``False`` columns counted in."""
    best = 0
    run = 0
    gap = 0
    for value in columns:
        if value:
            run += 1 + gap
            gap = 0
            best = max(best, run)
        elif run:
            gap += 1
            if gap > max_gap:
                run = 0
                gap = 0
    return int(best)


def _thin(runs: dict[int, int], y: int, threshold: float) -> bool:
    """Whether the long run on row ``y`` is a line and not a region of the chart — a channel band or a
    wide zone read level off: a line is a row or two thick, a region has long runs on the rows around
    it too."""
    return sum(1 for row in range(y - LINE_THICKNESS, y + LINE_THICKNESS + 1) if runs.get(row, 0) >= threshold) <= LINE_THICKNESS


def assign_lines(mask: Mask, chart: Box, labels: list[Label]) -> dict[int, tuple[int, int] | None]:
    """The level lines of the labels of one color in one panel: each label its own line, or none.

    The candidate rows — those with a run of the color long enough to be a line and thin enough to be
    one — are collected over the labels' windows and merged into clusters a few rows apart. A label
    claims the cluster nearest to its own center, the closest pairs first, each cluster going to one
    label: a label the terminal displaced from its line still finds it, and a label without a line
    does not take its neighbour's."""
    x0, _, x1, _ = chart
    if x1 - x0 <= 0 or not labels:
        return {index: None for index in range(len(labels))}
    threshold = max(MIN_LINE_RUN, MIN_LINE_SHARE * (x1 - x0))
    windows = [range(max(0, label.box[1] - (label.box[3] - label.box[1]) - LINE_WINDOW), min(mask.shape[0], label.box[3] + (label.box[3] - label.box[1]) + LINE_WINDOW)) for label in labels]
    rows = list(range(max(0, min(window.start for window in windows) - LINE_THICKNESS), min(mask.shape[0], max(window.stop for window in windows) + LINE_THICKNESS)))
    runs = {row: longest_run(cast(npt.NDArray[np.bool_], mask[row, x0:x1].astype(bool))) for row in rows}
    clusters: list[tuple[int, int]] = []
    for y in sorted({row for window in windows for row in window}):
        run = runs[y]
        if run < threshold or not _thin(runs, y, threshold):
            continue
        if clusters and y - clusters[-1][0] <= 3:
            if run > clusters[-1][1]:
                clusters[-1] = (y, run)
            continue
        clusters.append((y, run))
    pairs = sorted((abs(y - label.center_y), index, cluster) for index, label in enumerate(labels) for cluster, (y, _) in enumerate(clusters) if y in windows[index])
    claimed: set[int] = set()
    taken: set[int] = set()
    lines: dict[int, tuple[int, int] | None] = {index: None for index in range(len(labels))}
    for _, index, cluster in pairs:
        if index in claimed or cluster in taken:
            continue
        claimed.add(index)
        taken.add(cluster)
        lines[index] = clusters[cluster]
    return lines


class Label:
    """A colored label — one line of a box, or a box's two lines when one is the countdown — with its
    text; ``region`` is the whole colored component it was cut from, ``current`` the price the
    countdown box shows (``None`` for a level)."""

    def __init__(self, color: LevelColor, box: Box, region: Box) -> None:
        self.color: LevelColor = color
        self.box: Box = box
        self.region: Box = region
        self.lines: list[tuple[str, float, Box]] = []
        self.current: Decimal | None = None

    @property
    def center_y(self) -> int:
        return (self.box[1] + self.box[3]) // 2


class _Strip:
    """One axis strip under construction: its extent, the label boxes placed in it, its tick labels
    and — once it proves an axis — the chart area its level lines run across."""

    def __init__(self, extent: Box) -> None:
        self.extent: Box = extent
        self.labels: list[Label] = []
        self.ticks: list[AxisTick] = []
        self.chart: Box = (0, 0, extent[0], extent[3])


class ChartExtractor:
    """``SignalExtractionProtocol`` over an image-text provider: reads the colored level labels, the
    axis scale and the panels of the chart an observation references. ``root`` is the directory the
    media reference's path is relative to — the export's for the saved export; ``loader`` resolves a
    reference the composition's source gives differently — the live adapter's photo, fetched from the
    Bot API — to its bytes, and stands over ``root`` where both are given. The extractor never raises on
    a bad image: unreadable bytes, a missing file or a chart without an axis yield empty evidence with
    the marker that says why."""

    def __init__(
        self, text: ImageTextProtocol | None = None, *, root: Path | None = None, loader: PhotoLoader | None = None
    ) -> None:
        self._text: ImageTextProtocol = RapidOcrEngine() if text is None else text
        self._root = root
        self._loader = loader

    def extract(self, image: MediaReference) -> ChartEvidence:
        data = self._bytes(image)
        bgr = None if data is None else cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if data is None or bgr is None:
            return ChartEvidence(size=(0, 0), panels=(), levels=(), ticks=(), markers=("image_unreadable",))
        bgr = cast(BGR, bgr)
        height, width = (int(value) for value in bgr.shape[:2])
        texts: Readings = tuple((box.text, box.confidence, box.box) for box in self._text.read_text(data))
        strips = [_Strip(extent) for extent in axis_strips(bgr)]
        labels = self._read_labels(bgr, strips, texts)
        for label in labels:
            center_x = (label.region[0] + label.region[2]) / 2
            next(strip for strip in strips if strip.extent[0] <= center_x <= strip.extent[2]).labels.append(label)
        axes: list[_Strip] = []
        for strip in strips:
            self._read_ticks(strip, texts, labels)
            if len(strip.ticks) < MIN_TICKS:
                continue  # colored boxes with no scale beside them are drawings, not an axis
            left = min((label.box[0] for label in strip.labels), default=strip.extent[0] + STRIP_MARGIN_LEFT)
            chart_left = axes[-1].extent[2] + 1 if axes else 0
            strip.chart = (chart_left, 0, max(chart_left + 1, left), height)
            axes.append(strip)
        loose = hue_masks(bgr, saturation=LINE_SATURATION, value=LINE_VALUE)
        levels: list[ChartLevel] = []
        ticks: list[AxisTick] = []
        panels: list[ChartPanel] = []
        for strip in axes:
            panel_index = len(panels)
            panels.append(
                ChartPanel(
                    index=panel_index,
                    axis=strip.extent,
                    chart=strip.chart,
                    current_price=next((label.current for label in strip.labels if label.current is not None), None),
                )
            )
            ticks.extend(strip.ticks)
            levels_of: dict[LevelColor, list[Label]] = {}
            for label in strip.labels:
                if label.current is None:
                    levels_of.setdefault(label.color, []).append(label)
            for color, group in levels_of.items():
                lines = assign_lines(loose[color], strip.chart, group)
                for position, label in enumerate(group):
                    line = lines[position]
                    y = line[0] if line is not None else label.center_y
                    for text, confidence, box in label.lines:
                        price = parse_price(text)
                        levels.append(
                            ChartLevel(
                                color=color,
                                text=text,
                                price=price,
                                confidence=confidence,
                                box=box,
                                panel=panel_index,
                                y=y,
                                confirmed=line is not None,
                                doubt=self._doubt(price, confidence, y, strip.ticks, text, line is not None),
                            )
                        )
        markers: list[EvidenceMarker] = []
        if not panels:
            markers.append("no_axis")
        if any(label.current is not None for label in labels):
            markers.append("current_price_excluded")
        markers.extend(marker for marker in doubt_markers(levels) if marker not in markers)
        return ChartEvidence(
            size=(width, height),
            panels=tuple(panels),
            levels=tuple(levels),
            ticks=tuple(sorted(ticks, key=lambda tick: (tick.box[0], tick.y))),
            markers=tuple(markers),
        )

    # ---- loading --------------------------------------------------------------------------------------

    def _bytes(self, image: MediaReference) -> bytes | None:
        """The image's bytes: through the composed loader when there is one, else the reference's path
        under the composed root; ``None`` when the source names no file or the file cannot be read."""
        if image.path is None:
            return None
        if self._loader is not None:
            return self._loader(image)
        path = Path(image.path)
        if self._root is not None and not path.is_absolute():
            path = self._root / path
        try:
            return path.read_bytes()
        except OSError:
            return None

    # ---- labels and ticks ------------------------------------------------------------------------------

    @staticmethod
    def _read_labels(bgr: BGR, strips: list[_Strip], texts: Readings) -> list[Label]:
        """The colored boxes of the axis strips cut into labels at their text lines: a line sits in a box
        when its center is in it and most of its height lies within it; each priced line is a label of
        its own, and a countdown line joins the priced line above it — that label is the current-price
        marker and never a level. A box with no text is an unread level when light pixels sit in it, and
        a drawing otherwise."""
        height, width = (int(value) for value in bgr.shape[:2])
        region = np.zeros((height, width), dtype=np.uint8)
        for strip in strips:
            region[:, strip.extent[0] : strip.extent[2]] = 255
        gray = cast(npt.NDArray[np.uint8], cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY))
        labels: list[Label] = []
        for color, mask in hue_masks(bgr).items():
            for box in colored_boxes(mask, region):
                inside = [(text, confidence, text_box) for text, confidence, text_box in texts if _inside(text_box, box)]
                if not inside:
                    x0, y0, x1, y1 = box
                    if int((gray[y0:y1, x0:x1] > 170).sum()) >= MIN_LIGHT_PIXELS:
                        unread = Label(color, box, box)
                        unread.lines.append(("", 0.0, box))
                        labels.append(unread)
                    continue
                current: Label | None = None
                for text, confidence, text_box in sorted(inside, key=lambda line: line[2][1]):
                    if COUNTDOWN.search(text):
                        if current is not None:
                            # The countdown belongs to the priced line right above it: together they are
                            # the current-price marker, in the tick's color — never a level.
                            current.lines.append((text, confidence, text_box))
                            current.box = (current.box[0], min(current.box[1], text_box[1] - 3), current.box[2], max(current.box[3], text_box[3] + 3))
                            current.current = parse_price(current.lines[0][0]) or Decimal(0)
                        continue
                    label = Label(color, (box[0], text_box[1] - 3, box[2], text_box[3] + 3), box)
                    label.lines.append((text, confidence, text_box))
                    labels.append(label)
                    current = label
        return labels

    @staticmethod
    def _read_ticks(strip: _Strip, texts: Readings, labels: list[Label]) -> None:
        """The tick labels of one axis: a price, read with confidence, in the strip and in no label box."""
        for text, confidence, box in texts:
            x = (box[0] + box[2]) / 2
            if confidence < MIN_CONFIDENCE or not strip.extent[0] + STRIP_MARGIN_LEFT <= x <= strip.extent[2]:
                continue
            if any(_overlaps(box, label.region) for label in labels):
                continue
            price = parse_price(text)
            if price is None:
                continue
            strip.ticks.append(AxisTick(price=price, text=text, confidence=confidence, y=(box[1] + box[3]) / 2, box=box))
        strip.ticks = monotonic_ticks(sorted(strip.ticks, key=lambda tick: tick.y))

    # ---- doubt --------------------------------------------------------------------------------------------

    @staticmethod
    def _doubt(price: Decimal | None, confidence: float, y: int, ticks: list[AxisTick], text: str, confirmed: bool) -> str | None:
        """Why the extraction doubts a level, or ``None``: an unread label, a low confidence, a price
        that is not monotonic with its y between the neighbouring ticks, or — on a confirmed line, whose
        y is the line's and not a displaced label's — one that departs from the scale's price at that y."""
        if price is None:
            return "label_unread" if not text else f"label_unread: {text!r} is not a price"
        if confidence < MIN_CONFIDENCE:
            return f"low_confidence: {confidence:.2f}"
        step = _step(ticks)
        value = float(price)
        above = [tick for tick in ticks if tick.y < y - 4]
        below = [tick for tick in ticks if tick.y > y + 4]
        if step and above and value > float(above[-1].price) + MONOTONIC_TOLERANCE * step:
            return f"axis_check_failed: {price} sits below the tick {above[-1].price} on the axis and above it in price"
        if step and below and value < float(below[0].price) - MONOTONIC_TOLERANCE * step:
            return f"axis_check_failed: {price} sits above the tick {below[0].price} on the axis and below it in price"
        expected = _price_at(y, ticks) if confirmed else None
        if expected is not None and step and abs(value - expected) > POSITION_TOLERANCE * step:
            return f"axis_check_failed: {price} reads, the scale puts this y at about {expected:.6g}"
        return None


def _step(ticks: list[AxisTick]) -> float:
    """The axis's tick step in price: the median of the consecutive differences."""
    differences = [abs(float(later.price) - float(earlier.price)) for earlier, later in zip(ticks, ticks[1:], strict=False)]
    return float(np.median(differences)) if differences else 0.0


def _fit(ticks: list[AxisTick]) -> tuple[float, float]:
    ys = np.array([tick.y for tick in ticks], dtype=np.float64)
    prices = np.array([float(tick.price) for tick in ticks], dtype=np.float64)
    slope, intercept = np.polyfit(ys, prices, 1)
    return float(slope), float(intercept)


def _price_at(y: int, ticks: list[AxisTick]) -> float | None:
    """The price the axis scale puts at ``y``: a least-squares line through the ticks — the worst
    fitting one dropped, twice over, when it strays by more than a third of a step — evaluated at
    ``y``. ``None`` with fewer than three ticks or outside their span, where nothing is interpolated."""
    kept = list(ticks)
    step = _step(kept)
    for _ in range(2):
        if len(kept) < 3:
            return None
        slope, intercept = _fit(kept)
        residuals = [abs(float(tick.price) - (intercept + slope * tick.y)) for tick in kept]
        worst = int(np.argmax(residuals))
        if residuals[worst] <= 0.3 * step:
            break
        kept.pop(worst)
    if len(kept) < 3 or not kept[0].y <= y <= kept[-1].y:
        return None
    slope, intercept = _fit(kept)
    return intercept + slope * y


def monotonic_ticks(ticks: list[AxisTick]) -> list[AxisTick]:
    """The ticks that agree with the axis: down the image, the prices fall. A label misread — ``1.900``
    cut to ``900`` — falls out of that order and is dropped; what remains is the longest chain of ticks
    whose prices strictly decrease with their y (patience sorting on the negated prices)."""
    values = [-tick.price for tick in ticks]
    tails: list[Decimal] = []
    lengths = [0] * len(ticks)
    previous = [-1] * len(ticks)
    owners: list[int] = []
    for index, value in enumerate(values):
        position = bisect_left(tails, value)
        if position == len(tails):
            tails.append(value)
            owners.append(index)
        else:
            tails[position] = value
            owners[position] = index
        lengths[index] = position + 1
        previous[index] = owners[position - 1] if position else -1
    if not ticks:
        return []
    best = max(range(len(ticks)), key=lambda index: lengths[index])
    chain: list[AxisTick] = []
    while best != -1:
        chain.append(ticks[best])
        best = previous[best]
    return chain[::-1]


def doubt_markers(levels: list[ChartLevel]) -> tuple[EvidenceMarker, ...]:
    """The evidence-level markers the levels imply: ``chart_doubt`` for a doubted level — an unread
    label, a low confidence or a failed axis check (UNC-5) — and ``line_unconfirmed`` for a level read
    plainly whose line was not found on the chart, which is no doubt about the price."""
    doubts = [level.doubt for level in levels if level.doubt is not None]
    found: list[EvidenceMarker] = []
    if any(doubt.startswith("axis_check_failed") for doubt in doubts):
        found.append("axis_check_failed")
    if any(doubt.startswith("label_unread") for doubt in doubts):
        found.append("label_unread")
    if any(doubt.startswith("low_confidence") for doubt in doubts):
        found.append("low_confidence")
    if any(not level.confirmed for level in levels):
        found.append("line_unconfirmed")
    if doubts:
        found.append("chart_doubt")
    return tuple(found)


def _inside(text: Box, label: Box, *, margin: int = 3) -> bool:
    """A text line sits in a label box: its center in the box — within the box's rows, not a margin
    above or below them — and most of its height within them; a tick label peeking out from behind a
    box is not the box's text."""
    x = (text[0] + text[2]) / 2
    y = (text[1] + text[3]) / 2
    if not (label[0] - margin <= x <= label[2] + margin and label[1] <= y <= label[3]):
        return False
    overlap = min(text[3], label[3]) - max(text[1], label[1])
    return overlap >= 0.75 * (text[3] - text[1])


def _overlaps(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


__all__ = ["ChartExtractor", "HUES", "MIN_CONFIDENCE", "assign_lines", "axis_strips", "colored_boxes", "longest_run", "parse_price"]
