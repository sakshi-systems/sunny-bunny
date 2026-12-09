"""Helpers of the chart-evidence tests: the hand-verified expectations, a cached real extraction per
photo (the OCR is the suite's cost — each photo is read once per process whatever asks for it), a
chart provider over that cache for the profile tests, and a scripted OCR replay.

The photos are test input only: the engine never reads ``reference/`` (architecture; task conventions).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from decimal import Decimal
from functools import lru_cache
from typing import Any

from mozart_support import EXPORT, ROOT

from analyst.adapters.ocr.chart import ChartExtractor, parse_price
from analyst.adapters.ocr.rapidocr import RapidOcrEngine
from analyst.domain.channel import MediaReference
from analyst.ports.extraction import ChartEvidence, ChartLevel, ChartPanel

EXPECTATIONS = ROOT / "reference" / "telegram-signals" / "expectations" / "charts.json"
SCRIPT = ROOT / "tests" / "fixtures" / "ocr" / "chart_readings.json"


def expectations() -> dict[str, Any]:
    return json.loads(EXPECTATIONS.read_text(encoding="utf-8"))


def photo(photo_id: int) -> str:
    """The export-relative path of a photo by id."""
    return next(path.relative_to(EXPORT).as_posix() for path in (EXPORT / "photos").glob(f"photo_{photo_id}@*.jpg") if "_thumb" not in path.name)


_EXTRACTOR = ChartExtractor(RapidOcrEngine(), root=EXPORT)


@lru_cache(maxsize=None)
def extract(path: str) -> ChartEvidence:
    """The real extractor's evidence of one photo, read once per process."""
    return _EXTRACTOR.extract(MediaReference(kind="photo", path=path))


class CachedCharts:
    """``SignalExtractionProtocol`` over the cached real extraction — the profile's chart provider in
    the tests; ``reads`` records what was asked."""

    def __init__(self) -> None:
        self.reads: list[str] = []

    def extract(self, image: MediaReference) -> ChartEvidence:
        self.reads.append(str(image.path))
        return extract(image.path)


def levels_of(evidence: ChartEvidence, panel: int, color: str) -> tuple[ChartLevel, ...]:
    return tuple(level for level in evidence.levels if level.panel == panel and level.color == color)


def evidence(
    levels: Sequence[tuple[str, str, int, int]],  # (color, text, panel, y)
    *,
    size: tuple[int, int] = (1280, 800),
    panels: int = 1,
    current: Sequence[tuple[int, str]] = (),
    doubts: Mapping[tuple[str, str], str] | None = None,
    confirmed: bool = True,
) -> ChartEvidence:
    """A synthetic ``ChartEvidence``: the levels as ``(color, text, panel, y)``, optionally doubted
    by ``(color, text)`` — the never-pick and count-arbitration tests' candidate lists."""
    return ChartEvidence(
        size=size,
        panels=tuple(ChartPanel(index=index, axis=(1000, 0, 1280, size[1]), chart=(0, 0, 1000, size[1]), current_price=next((Decimal(text) for p, text in current if p == index), None)) for index in range(panels)),
        levels=tuple(
            ChartLevel(
                color=color,  # type: ignore[arg-type]
                text=text,
                price=parse_price(text),
                confidence=0.99,
                box=(1040, y, 1100, y + 14),
                panel=panel,
                y=y,
                confirmed=confirmed,
                doubt=(doubts or {}).get((color, text)),
            )
            for color, text, panel, y in levels
        ),
        ticks=(),
    )
