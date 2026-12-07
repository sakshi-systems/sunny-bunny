"""Price tags of a chart image: flat filled boxes found by shape, and their text.

A tag is a flat, filled, text-carrying box. The finder names no colour: it judges
only the shape and the flatness of pixels, and measures each box's fill colour as
the median of its flat fill pixels. The text of a box is read by one OCR engine
that the caller builds once and passes on.

An image is an RGB array of height by width by 3.
"""

from dataclasses import dataclass
from typing import cast

import cv2
import numpy as np
from numpy.typing import NDArray
from rapidocr import RapidOCR
from rapidocr.utils.output import RapidOCROutput

from analyst.domain.signals import Colour, parse_price

# Pixel priors tied to the screenshot scale of the first channel's charts.
_BLUR_SIZE = 5
_FLAT_GRADIENT = 200.0
_CANDIDATE_MIN_WIDTH = 20
_CANDIDATE_MIN_HEIGHT = 7
_MAX_WIDTH_SHARE = 0.2
_MAX_CANDIDATE_HEIGHT_SHARE = 0.4
_BOX_MIN_WIDTH = 28
_BOX_MIN_HEIGHT = 11
_MIN_ASPECT = 1.0
_MAX_ASPECT = 9.0
_MIN_FILLED_SHARE = 0.85
_MIN_FLAT_SHARE = 0.4
_BACKGROUND_CELL = 32
_BACKGROUND_MIN_DIFFERENCE = 40
_TEXT_DISTANCE = 120.0
_MIN_TEXT_SHARE = 0.03
_MAX_TEXT_SHARE = 0.6

# Reading: scales tried in order, and the white margin around the resized crop.
_SCALES = (3, 4, 2, 5)
_PAD = 12
_CONTRAST_GAIN = 1.6

# The median blur and the opening inset a found box by about this many pixels on
# every side of the box the chart draws.
BOX_INSET = 1


@dataclass(frozen=True, slots=True)
class Box:
    """A found price-tag box: its rectangle in pixels and the median colour of its fill."""

    left: int
    top: int
    width: int
    height: int
    colour: Colour


def new_engine() -> RapidOCR:
    """Build the OCR engine with the library's default detection and recognition."""
    return RapidOCR(params={"Global.log_level": "error"})


def _background_centre(image: NDArray[np.uint8]) -> NDArray[np.int64]:
    """The centre of the most common 32-level colour cell of the image."""
    cells: NDArray[np.int64] = (image // _BACKGROUND_CELL).reshape(-1, 3).astype(np.int64)
    keys: NDArray[np.int64] = (cells[:, 0] * 8 + cells[:, 1]) * 8 + cells[:, 2]
    modal = int(np.bincount(keys).argmax())
    cell = np.array([modal // 64, (modal // 8) % 8, modal % 8], dtype=np.int64)
    return cell * _BACKGROUND_CELL + _BACKGROUND_CELL // 2


def _flat_mask(image: NDArray[np.uint8]) -> NDArray[np.uint8]:
    """Pixels whose blurred neighbourhood has a small gradient in every channel."""
    blurred = cv2.medianBlur(image, _BLUR_SIZE)
    gx = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = np.hypot(gx, gy)
    flat: NDArray[np.uint8] = (magnitude.max(axis=2) < _FLAT_GRADIENT).astype(np.uint8)
    return flat


def _distance_from(
    pixels: NDArray[np.uint8], colour: NDArray[np.float64]
) -> NDArray[np.float64]:
    """The RGB Euclidean distance of each pixel from a colour."""
    difference: NDArray[np.float64] = pixels.astype(np.float64) - colour
    distance: NDArray[np.float64] = np.sqrt((difference**2).sum(axis=-1))
    return distance


def find_boxes(image: NDArray[np.uint8]) -> tuple[Box, ...]:
    """Find the flat filled text-carrying boxes of an image, in `(top, left)` order."""
    height, width = int(image.shape[0]), int(image.shape[1])
    flat = _flat_mask(image)
    background = _background_centre(image)
    count, raw_labels, raw_stats, _ = cv2.connectedComponentsWithStats(
        flat, connectivity=4
    )
    labels = np.asarray(raw_labels, dtype=np.int32)
    stats = np.asarray(raw_stats, dtype=np.int32)
    rectangle = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    found: list[Box] = []
    for index in range(1, count):
        comp_width = int(stats[index, cv2.CC_STAT_WIDTH])
        comp_height = int(stats[index, cv2.CC_STAT_HEIGHT])
        if (
            comp_width < _CANDIDATE_MIN_WIDTH
            or comp_height < _CANDIDATE_MIN_HEIGHT
            or comp_width > _MAX_WIDTH_SHARE * width
            or comp_height > _MAX_CANDIDATE_HEIGHT_SHARE * height
        ):
            continue
        comp: NDArray[np.uint8] = (labels == index).astype(np.uint8)
        filled: NDArray[np.uint8] = np.zeros_like(comp)
        contours, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(filled, contours, -1, 1, thickness=-1)
        opened = np.asarray(
            cv2.morphologyEx(filled, cv2.MORPH_OPEN, rectangle), dtype=np.uint8
        )
        sub_count, raw_sub_labels, raw_sub_stats, _ = (
            cv2.connectedComponentsWithStats(opened, connectivity=4)
        )
        sub_labels = np.asarray(raw_sub_labels, dtype=np.int32)
        sub_stats = np.asarray(raw_sub_stats, dtype=np.int32)
        for sub in range(1, sub_count):
            box = _judge(
                image, comp, sub_labels == sub, sub_stats[sub], background, width
            )
            if box is not None:
                found.append(box)
    found.sort(key=lambda box: (box.top, box.left))
    return tuple(found)


def _judge(
    image: NDArray[np.uint8],
    comp: NDArray[np.uint8],
    mask: NDArray[np.bool_],
    rect: NDArray[np.int32],
    background: NDArray[np.int64],
    image_width: int,
) -> Box | None:
    left = int(rect[cv2.CC_STAT_LEFT])
    top = int(rect[cv2.CC_STAT_TOP])
    width = int(rect[cv2.CC_STAT_WIDTH])
    height = int(rect[cv2.CC_STAT_HEIGHT])
    area = width * height
    if width < _BOX_MIN_WIDTH or height < _BOX_MIN_HEIGHT:
        return None
    if not _MIN_ASPECT <= width / height <= _MAX_ASPECT:
        return None
    if width > _MAX_WIDTH_SHARE * image_width:
        return None
    if int(rect[cv2.CC_STAT_AREA]) / area < _MIN_FILLED_SHARE:
        return None
    inside: NDArray[np.bool_] = mask & (comp == 1)
    if int(inside.sum()) / area < _MIN_FLAT_SHARE:
        return None
    # The flat share above is positive, so the box holds at least one fill pixel.
    fill: NDArray[np.uint8] = image[inside]
    medians = np.median(fill, axis=0)
    colour = Colour(
        red=round(float(medians[0])),
        green=round(float(medians[1])),
        blue=round(float(medians[2])),
    )
    fill_colour = np.array([colour.red, colour.green, colour.blue], dtype=np.int64)
    if int(np.abs(fill_colour - background).max()) < _BACKGROUND_MIN_DIFFERENCE:
        return None
    crop: NDArray[np.uint8] = image[top : top + height, left : left + width]
    distance = _distance_from(crop, fill_colour.astype(np.float64))
    text_share = float((distance > _TEXT_DISTANCE).sum()) / area
    if not _MIN_TEXT_SHARE <= text_share <= _MAX_TEXT_SHARE:
        return None
    return Box(left=left, top=top, width=width, height=height, colour=colour)


def _grey_crop(image: NDArray[np.uint8], box: Box) -> NDArray[np.uint8]:
    """The box's rectangle as dark text on white, whatever the tag's polarity."""
    crop: NDArray[np.uint8] = image[
        box.top : box.top + box.height, box.left : box.left + box.width
    ]
    colour = np.array(
        [box.colour.red, box.colour.green, box.colour.blue], dtype=np.float64
    )
    distance = _distance_from(crop, colour)
    scaled = np.clip(distance / max(float(distance.max()), 1.0) * _CONTRAST_GAIN, 0, 1)
    grey: NDArray[np.uint8] = (255 - 255 * scaled).astype(np.uint8)
    return grey


def _run(engine: RapidOCR, rgb: NDArray[np.uint8]) -> RapidOCROutput:
    """The engine's output on an image, narrowed once to the type that carries its lines."""
    return cast(RapidOCROutput, engine(rgb))


def _first_line(engine: RapidOCR, rgb: NDArray[np.uint8]) -> str | None:
    """The first line the engine reads, or `None` when it reads none."""
    texts = _run(engine, rgb).txts
    if texts is None or len(texts) == 0:
        return None
    return texts[0]


def read_lines(
    engine: RapidOCR, rgb: NDArray[np.uint8]
) -> tuple[tuple[str, float], ...]:
    """Every line the engine reads, in its order, with the mean y of the line's text polygon."""
    output = _run(engine, rgb)
    texts = output.txts
    polygons = output.boxes
    if texts is None or len(texts) == 0 or polygons is None or len(polygons) == 0:
        return ()
    corners = np.asarray(polygons, dtype=np.float64)
    heights = corners[:, :, 1].mean(axis=1)
    return tuple(
        (text, float(height)) for text, height in zip(texts, heights, strict=True)
    )


def read_tag_text(engine: RapidOCR, image: NDArray[np.uint8], box: Box) -> str:
    """Read a box's first OCR line.

    The scales are tried in order and the first line that parses as a price wins;
    otherwise the first line any scale read is returned, and `""` when none read one.
    A text that does not parse is returned as read: confirming it is the reader's work.
    """
    grey = _grey_crop(image, box)
    fallback: str | None = None
    for scale in _SCALES:
        resized = cv2.resize(
            grey, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC
        )
        padded = cv2.copyMakeBorder(
            resized, _PAD, _PAD, _PAD, _PAD, cv2.BORDER_CONSTANT, value=255
        )
        rgb = np.asarray(cv2.cvtColor(padded, cv2.COLOR_GRAY2RGB), dtype=np.uint8)
        line = _first_line(engine, rgb)
        if line is None:
            continue
        if parse_price(line) is not None:
            return line
        if fallback is None:
            fallback = line
    return fallback if fallback is not None else ""
