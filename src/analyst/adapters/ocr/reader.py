"""The chart reader: a Bybit screenshot's price axis read into a :class:`ChartReading`.

The provider is a pure-Python pipeline that runs offline on CPU: the axis locator finds the
coloured label boxes (:mod:`analyst.adapters.ocr.axis`), the two timer boxes are set aside, and
the OCR engine reads each remaining box's text (:mod:`analyst.adapters.ocr.engine`) in two passes
over two renderings of the crop. The parser (:mod:`analyst.adapters.ocr.text`) turns a reading
into a decimal string; a label whose passes do not both parse to the same number is carried as a
level with ``price=None`` and ``doubt=True``, never guessed (O20). The drawn chart lines play no
part in a price: it always comes from the label text.

Image libraries stop here. The reading is a domain type, and the engine is independent of them:
the composition hands the profile a :class:`ChartReading`, never a crop.
"""

from pathlib import Path

import numpy as np
from PIL import Image

from analyst.adapters.ocr.axis import LabelBox, RGBImage, locate_axis
from analyst.adapters.ocr.engine import OcrEngine, RapidOcrEngine
from analyst.adapters.ocr.text import countdown_in, parse_price, same_price
from analyst.domain.signals.chart import ROLE_OF_COLOR, ChartLevel, ChartReading
from analyst.ports.extraction import ChartHint

__all__ = ["BybitChartReader", "load_image"]

_UPSCALE = 3
_MIN_HEIGHT = 20


def load_image(image_path: Path) -> RGBImage:
    """The image as an RGB array; raises ``OSError`` when the file is missing or not an image."""
    with Image.open(image_path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.uint8)


class BybitChartReader:
    """Reads one chart photo into the levels its axis shows; the :class:`ChartReaderProtocol` over colour segmentation and OCR."""

    def __init__(self, engine: OcrEngine | None = None, *, model_path: Path | None = None) -> None:
        self._engine: OcrEngine = engine if engine is not None else RapidOcrEngine(model_path)
        self.last_labels: tuple[LabelBox, ...] = ()
        """The labels the last ``read`` located, timer boxes included: diagnostics for surveys, not part of the reading."""

    def read(self, image_path: Path, hint: ChartHint) -> ChartReading:
        """The reading of one chart: its level labels priced, doubted or none at all.

        The hint is advisory and is not used: this reader reads every label the axis shows, so a
        text that names one colour never hides another's boxes from the profile. A file that is
        missing or not an image is ``image_unreadable``; a chart with no level label (a light
        theme chart with only a current-price box, a screenshot of something else) is
        ``no_level_labels``; a composite of several charts, each with its own axis, is
        ``multi_panel`` and none of its panels is read: a photo that serves several deals prices
        none of them rather than one panel's numbers for every deal.
        """
        try:
            image = load_image(image_path)
        except OSError:
            return ChartReading(unread_reason="image_unreadable")
        axis = locate_axis(image)
        self.last_labels = axis.labels
        if axis.panels > 1:
            return ChartReading(unread_reason="multi_panel")
        levels = [label for label in axis.labels if label.kind == "level"]
        if not levels:
            return ChartReading(unread_reason="no_level_labels")
        crops = [label.crop(image) for label in levels]
        first = self._engine.read_lines([_fit(crop, 1) for crop in crops])
        second = self._engine.read_lines([_fit(crop, _UPSCALE) for crop in crops])
        found: list[ChartLevel] = []
        for label, text, again in zip(levels, first, second, strict=True):
            price = _price(text, again)
            color = label.color
            if color is None:
                continue
            found.append(ChartLevel(role=ROLE_OF_COLOR[color], color=color, price=price, doubt=price is None))
        doubted = sum(1 for level in found if level.doubt)
        return ChartReading(levels=tuple(found), chart_doubt_count=doubted)


def _fit(crop: RGBImage, factor: int) -> RGBImage:
    """The crop at ``factor`` times its size (LANCZOS), or as is at factor 1 when already tall enough."""
    height, width = crop.shape[:2]
    factor = max(factor, 1) if height * factor >= _MIN_HEIGHT else max(1, _MIN_HEIGHT // max(height, 1))
    if factor <= 1:
        return crop
    with Image.fromarray(crop) as image:
        return np.asarray(image.resize((width * factor, height * factor), Image.Resampling.LANCZOS), dtype=np.uint8)


def _price(text: str | None, again: str | None) -> str | None:
    """The price both passes agree on; ``None`` when either fails to parse or they disagree."""
    if text is None or again is None:
        return None
    if countdown_in(text) or countdown_in(again):
        return None
    first, second = parse_price(text), parse_price(again)
    return first if same_price(first, second) else None
