"""Read a chart photo into evidence: the price tags that stand on a price axis."""

import io
from pathlib import Path

import numpy as np
from PIL import Image

from analyst.domain.channel import Photo
from analyst.domain.signals import ChartEvidence, PriceTag

from .axis import (
    Column,
    Fit,
    Tick,
    confirm,
    fit_ticks,
    group_columns,
    read_ticks,
    stack_allowances,
)
from .tags import find_boxes, new_engine, read_tag_text

_MIN_TICKS = 3


class RapidOcrChartReader:
    """Reads a photo under a root into `ChartEvidence`, with one OCR engine built once."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._engine = new_engine()

    def read(self, photo: Photo) -> ChartEvidence | None:
        """Read the photo's chart, or `None` when Pillow cannot decode the file.

        A file that does not exist raises `FileNotFoundError`. An image with no price
        axis gives `ChartEvidence(())`.
        """
        path = self._root / photo.path
        if not path.is_file():
            raise FileNotFoundError(path)
        # Access errors on the file propagate; only Pillow's decoding is caught below.
        data = path.read_bytes()
        try:
            with Image.open(io.BytesIO(data)) as opened:
                rgb = np.asarray(opened.convert("RGB"), dtype=np.uint8)
        except OSError:
            return None
        boxes = find_boxes(rgb)
        axes: list[tuple[Column, tuple[Tick, ...]]] = []
        for column in group_columns(boxes):
            ticks = read_ticks(self._engine, rgb, column, boxes)
            if len(ticks) >= _MIN_TICKS:
                axes.append((column, ticks))
        tags: list[PriceTag] = []
        for index, (column, ticks) in enumerate(axes):
            texts = {box: read_tag_text(self._engine, rgb, box) for box in column.boxes}
            fit: Fit | None = fit_ticks(ticks)
            allowances = stack_allowances(column.boxes)
            for box in column.boxes:
                text = texts[box]
                y = box.top + box.height / 2
                tags.append(
                    PriceTag(
                        colour=box.colour,
                        text=text,
                        y=y,
                        axis=index,
                        confirmed=confirm(text, y, fit, allowances[box]),
                    )
                )
        tags.sort(key=lambda tag: (tag.axis, tag.y))
        return ChartEvidence(tuple(tags))
