"""Real OCR provider for the chart-evidence seam (010).

RapidOCR (rapidocr-onnxruntime) reads the full image once; the signal
lines are then found by color, not by OCR alone: every OCR text box
in the right price-axis strip is classified by the dominant saturated
color of its own bounding rect, and only the four signal buckets
survive (purple entry, green take, red stop, cyan extra-buy). The
colors, scores and decoy discriminators are measured in the OCR stack
spike (hermes/NOTES-ocr-spike.md); the one gate added on top of the
spike's letter — the colored-pixel fraction — is that spike's own
named pad-bleed fix, with the margins quoted below.

Typing: rapidocr_onnxruntime ships no stubs, so this module alone
carries a file-scoped ``# pyright: reportMissingTypeStubs=false``
directive above the import — pyproject stays fully strict everywhere
else — and the untyped engine surface is converted to typed
``OcrBox`` records at the first boundary. opencv-python arrives
transitively with rapidocr and is never imported here.

Measured gates (the 8700/8779 sample charts, photo_5759/photo_5825):

- Strip: box center x >= 0.8 * image width — the right price axis;
  the dotted pivot labels R1-R4/S1-S4 sit mid-canvas and drop out.
- Saturated pixel: sat > 0.45 and val > 0.25. Hue buckets (degrees):
  red <= 8 or >= 345 with mean saturation >= 0.9, green 70-170,
  cyan 170-200, purple 255-330; anything else is not a signal line.
  The red saturation gate is the salmon discriminator: the
  current-price cluster reads red-hued but dull (mean saturation
  0.60-0.65, e.g. (223,88,84)); the stop red stays >= 0.92
  ((255,17,0)). The spec's decoy belt — a red box below 0.85 or a
  timer text in the same y-band — rides on top verbatim (the 0.85
  clause is unreachable under the 0.9 classification gate; kept for
  the letter, the timer clause stays live). O24(b): timer-shaped
  texts — the colon family, a digit-colon-digit substring, which no
  price label ever carries — are decoys in EVERY bucket, rejected
  before the color measurement (measured sites 8763/8792/9111
  own-line + the 8776 band-ghost, 216 boxes corpus-wide); one family
  regex feeds both that universal rejection and the belt's timer
  list; the axis-text clause is held by the colored-fraction gate
  with the corpus census as proof (exactly one unparsable non-timer
  candidate corpus-wide, «209.9K», which stays flagged); what slips
  past both is flagged chart_doubt, never a price.
- Colored fraction: the winning bucket must hold >= 0.5 of the box
  rect's pixels. A plain white axis label whose rect grazes a
  neighbour's signal line reads that line's color on a slice of its
  area (measured: leak slices 0.17-0.35, true label boxes 0.77-0.91;
  0.5 sits in the gap). Without it the plain label «0.009000» would
  join the green band and outscore the true «0.008815» (0.9988 vs
  0.9978) — a plain-axis price as a candidate.

Band merge (same bucket, y-ranges overlapping or within 3 px), the
ghost note (other band texts with score >= 0.7 ride the line's note
verbatim) and the conservative price parse follow the spec's letter;
a parse failure keeps price None with the verbatim text in the note —
never a guess.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence, cast

import numpy as np
from numpy.typing import NDArray
from PIL import Image

# rapidocr_onnxruntime ships no type stubs; the isolation is THIS file
# only — pyproject keeps strict mode untouched (module docstring).
# pyright: reportMissingTypeStubs=false
from rapidocr_onnxruntime import RapidOCR

from analyst.domain.channel.chart import ChartColor, ChartLine, ChartReading

_engine_cache: Any | None = None

_STRIP_FRACTION = 0.8
_SAT_MIN = 0.45
_VAL_MIN = 0.25
_RED_SAT_MIN = 0.9
_MIN_COLOR_FRACTION = 0.5
_DECOY_SAT_MAX = 0.85
_BAND_GAP_PX = 3
_GHOST_SCORE_MIN = 0.7
_TIMER_RE = re.compile(r"\d:\d")
_GROUP_PRICE_RE = re.compile(r"^(\d{1,3})((?:[,.\-]\d{3})+)(\.\d{1,4})?$")


def _engine() -> Any:
    """Build the RapidOCR engine once per process; every reader shares it."""
    global _engine_cache
    if _engine_cache is None:
        _engine_cache = RapidOCR()
    return _engine_cache


def hue_bucket(hue_deg: float) -> ChartColor | None:
    """Map one hue (degrees) onto a signal bucket; ``None`` = not a line."""
    if hue_deg <= 8.0 or hue_deg >= 345.0:
        return ChartColor.RED
    if 70.0 <= hue_deg < 170.0:
        return ChartColor.GREEN
    if 170.0 <= hue_deg < 200.0:
        return ChartColor.CYAN
    if 255.0 <= hue_deg < 330.0:
        return ChartColor.PURPLE
    return None


@dataclass(frozen=True)
class OcrBox:
    """One OCR text box: bounding rect (``x1``/``y1`` exclusive), text, score."""

    x0: int
    y0: int
    x1: int
    y1: int
    text: str
    score: float

    @property
    def center_x(self) -> float:
        """Center x of the bounding rect — the strip membership test."""
        return (self.x0 + self.x1) / 2.0


@dataclass(frozen=True)
class RegionColor:
    """Dominant saturated color measured inside one OCR box region.

    Attributes:
        color: The winning hue bucket; ``None`` when no saturated pixel
            falls into any bucket.
        saturation: Mean saturation of the winning bucket's pixels.
        fraction: The winning bucket's share of the rect's pixels.
    """

    color: ChartColor | None
    saturation: float
    fraction: float


def dominant_color(
    hue: NDArray[np.float64],
    sat: NDArray[np.float64],
    val: NDArray[np.float64],
    box: OcrBox,
) -> RegionColor:
    """Measure one box region: bucket counts and the winner's saturation.

    ``hue``/``sat``/``val`` are full-image arrays (hue in degrees,
    saturation and value in 0..1); the box's own bounding rect is
    sampled WITHOUT padding — a padded sample bleeds the neighbour
    line's color into a plain label's region (the spike's pitfall).
    """
    h = hue[box.y0 : box.y1, box.x0 : box.x1]
    s = sat[box.y0 : box.y1, box.x0 : box.x1]
    v = val[box.y0 : box.y1, box.x0 : box.x1]
    total = int(h.size)
    if total == 0:
        return RegionColor(None, 0.0, 0.0)
    mask = (s > _SAT_MIN) & (v > _VAL_MIN)
    if not mask.any():
        return RegionColor(None, 0.0, 0.0)
    hh = h[mask]
    ss = s[mask]
    masks: dict[ChartColor, NDArray[np.bool_]] = {
        ChartColor.RED: (hh <= 8.0) | (hh >= 345.0),
        ChartColor.GREEN: (hh >= 70.0) & (hh < 170.0),
        ChartColor.CYAN: (hh >= 170.0) & (hh < 200.0),
        ChartColor.PURPLE: (hh >= 255.0) & (hh < 330.0),
    }
    counts = {color: int(bucket.sum()) for color, bucket in masks.items()}
    color = max(counts, key=lambda candidate: counts[candidate])
    if counts[color] == 0:
        return RegionColor(None, 0.0, 0.0)
    return RegionColor(color, float(ss[masks[color]].mean()), counts[color] / total)


def parse_price_text(text: str) -> float | None:
    """Parse a price label conservatively; ``None`` = unreadable, never a guess.

    Digit-group forms («1,000.00») strip the group separators and keep
    the decimals; otherwise the LAST of ``.``/``,`/``-`` between digits
    is the decimal separator («960-00» -> 960.0, «0.008815» stays).
    Any other shape, an empty text or a non-finite result stays
    unparsed.
    """
    stripped = text.strip()
    if not stripped:
        return None
    m = _GROUP_PRICE_RE.match(stripped)
    if m:
        groups = m.group(2)
        for sep in ".,-":
            groups = groups.replace(sep, "")
        return _finite(m.group(1) + groups + (m.group(3) or ""))
    seps = [
        i
        for i, ch in enumerate(stripped)
        if ch in ".,-" and 0 < i < len(stripped) - 1 and stripped[i - 1].isdigit() and stripped[i + 1].isdigit()
    ]
    if not seps:
        return _finite(stripped)
    last = seps[-1]
    head = stripped[:last]
    for sep in ".,-":
        head = head.replace(sep, "")
    return _finite(head + "." + stripped[last + 1 :])


def _finite(candidate: str) -> float | None:
    try:
        value = float(candidate)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def classify_boxes(
    boxes: Sequence[OcrBox],
    width: int,
    hue: NDArray[np.float64],
    sat: NDArray[np.float64],
    val: NDArray[np.float64],
) -> ChartReading:
    """The pure pipeline: OCR boxes plus pixel arrays into a reading.

    Everything except the OCR engine call itself — strip filter, color
    classification, decoy rejection, band merge, price parse. The same
    inputs answer the same reading, so the rules test without OCR.
    Lines are ordered by color (purple, green, red, cyan) and, within
    a color, by the band's y position.
    """
    strip = [box for box in boxes if box.center_x >= _STRIP_FRACTION * width]
    if not strip:
        return ChartReading((), ("no OCR boxes in the right price-axis strip",))
    timers = [box for box in strip if _TIMER_RE.search(box.text)]
    candidates: list[tuple[OcrBox, ChartColor]] = []
    for box in strip:
        if _TIMER_RE.search(box.text):
            continue  # timer-shaped text: a decoy in EVERY bucket (O24(b))
        dom = dominant_color(hue, sat, val, box)
        if dom.color is None or dom.fraction < _MIN_COLOR_FRACTION:
            continue  # plain axis text, non-signal hue or a pad-bleed leak
        if dom.color is ChartColor.RED and dom.saturation < _RED_SAT_MIN:
            continue  # the salmon current-price cluster
        if dom.color is ChartColor.RED and _is_decoy(box, dom, timers):
            continue  # the current-price/timer stack
        candidates.append((box, dom.color))
    by_color: dict[ChartColor, list[OcrBox]] = {}
    for box, color in candidates:
        by_color.setdefault(color, []).append(box)
    lines: list[ChartLine] = []
    for color in (ChartColor.PURPLE, ChartColor.GREEN, ChartColor.RED, ChartColor.CYAN):
        for band in _bands(by_color.get(color, [])):
            lines.append(_band_line(color, band))
    return ChartReading(tuple(lines), ())


def _is_decoy(box: OcrBox, dom: RegionColor, timers: Sequence[OcrBox]) -> bool:
    """The red-bucket decoy belt: current price or timer stack.

    A red box is the current price/timer when its measured saturation
    fell under the decoy bound (unreachable under the 0.9
    classification gate — kept for the letter) or a timer text sits in
    its y-band, the same overlap-or-3-px rule the band merge uses (the
    box's own text counts: a red box carrying a timer is the timer).
    """
    if dom.saturation < _DECOY_SAT_MAX:
        return True
    return any(
        timer.y0 <= box.y1 + _BAND_GAP_PX and box.y0 <= timer.y1 + _BAND_GAP_PX
        for timer in timers
    )


def _bands(boxes: Sequence[OcrBox]) -> list[list[OcrBox]]:
    """Group same-color boxes into y-bands (ranges overlap or <= 3 px gap)."""
    ordered = sorted(boxes, key=lambda box: (box.y0, box.y1, box.text))
    bands: list[list[OcrBox]] = []
    ymax: list[int] = []
    for box in ordered:
        if bands and box.y0 <= ymax[-1] + _BAND_GAP_PX:
            bands[-1].append(box)
            ymax[-1] = max(ymax[-1], box.y1)
        else:
            bands.append([box])
            ymax.append(box.y1)
    return bands


def _band_line(color: ChartColor, band: Sequence[OcrBox]) -> ChartLine:
    """One line per band: the highest-score text wins, the rest ride the note."""
    ordered = sorted(band, key=lambda box: (-box.score, box.y0, box.text))
    head = ordered[0]
    ghosts = [box.text for box in ordered[1:] if box.score >= _GHOST_SCORE_MIN]
    price = parse_price_text(head.text)
    parts = ghosts if price is not None else [*ghosts, head.text]
    note = "; ".join(parts) if parts else None
    return ChartLine(color=color, price=price, price_text=head.text, note=note)


def _quad_point(point: Any) -> tuple[float, float] | None:
    """One [x, y] of an OCR quad as floats; ``None`` on a hostile shape."""
    try:
        x, y = point
    except (TypeError, ValueError):
        return None
    if isinstance(x, bool) or isinstance(y, bool):
        return None
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return None
    return (float(x), float(y))


def _parse_boxes(result: Any) -> list[OcrBox]:
    """Typed view of RapidOCR's [quad, text, score] rows.

    A malformed row is an absent box — never an exception out of the
    reader.
    """
    boxes: list[OcrBox] = []
    if not isinstance(result, (list, tuple)):
        return boxes
    for row in cast("list[Any]", result):
        try:
            quad, text, score = row
        except (TypeError, ValueError):
            continue
        if not isinstance(text, str):
            continue
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            continue
        try:
            points = [_quad_point(point) for point in quad]
        except TypeError:
            continue
        points = [point for point in points if point is not None]
        if not points:
            continue
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        boxes.append(
            OcrBox(
                x0=int(min(xs)),
                y0=int(min(ys)),
                x1=int(max(xs)) + 1,
                y1=int(max(ys)) + 1,
                text=text,
                score=float(score),
            )
        )
    return boxes


class RapidOcrChartReader:
    """The concrete ChartReader: full-image RapidOCR plus color classification.

    The engine is built once (a module-level lazy singleton shared by
    every reader); the reader itself stays stateless — the same image
    path answers the same reading, and an unreadable image answers a
    reading with a note, never an error.
    """

    def __init__(self) -> None:
        self._engine: Any = _engine()

    def read_chart(self, image_path: Path) -> ChartReading:
        try:
            with Image.open(image_path) as image:
                width = image.width
                hsv = np.asarray(image.convert("HSV"), dtype=np.uint8)
        except Exception as exc:
            return ChartReading((), (f"unreadable image: {type(exc).__name__}",))
        hue = hsv[..., 0].astype(np.float64) * (360.0 / 256.0)
        sat = hsv[..., 1].astype(np.float64) / 255.0
        val = hsv[..., 2].astype(np.float64) / 255.0
        try:
            result, _elapsed = self._engine(str(image_path))
        except Exception as exc:
            return ChartReading((), (f"ocr failed: {type(exc).__name__}",))
        return classify_boxes(_parse_boxes(result), width, hue, sat, val)
