"""The image ports: text in an image and chart evidence from a chart (architecture, "What varies").

Two provider-neutral contracts sit here, beside the source and the profile ports:

- ``ImageTextProtocol`` — text boxes with a confidence, read from an image or from a region of one.
  The provider (a local OCR engine, a scripted fake) is the adapter's; nothing of it — no numpy
  array, no OpenCV matrix, no vendor result — crosses this boundary: bytes in, text boxes out.
- ``SignalExtractionProtocol`` — the chart-evidence port: ``extract(image) -> ChartEvidence``. The
  channel's chart carries the prices the text leaves to it (O8: all price information is on the
  chart); a provider reads the colored level labels off the price axis and hands back levels with
  their color, the text as drawn, a confidence and a box — never an interpreted fact. The profile
  decides which roles the text asks of the chart and how to arbitrate the candidates (O18, O24);
  the engine never sees a pixel (FACT-1: it reads facts and nothing else).

The evidence carries its own markers — a vocabulary of the extraction, not of the result stream.
The contract's marker vocabulary (§6.3) is closed; the profile translates evidence into it: a
doubted level into ``chart_doubt`` (UNC-5), several candidates into ``candidates_not_picked`` or
``level_count_never_pick`` (UNC-3, UNC-4), an unread one into ``level_unresolved_chart`` (UNC-1).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol

from analyst.domain.channel.observations import MediaReference
from analyst.domain.signals.vocabulary import LevelColor

Box = tuple[int, int, int, int]
"""A rectangle in image pixels: ``(x0, y0, x1, y1)``, origin top-left, exclusive of ``x1``/``y1``."""

EvidenceMarker = Literal[
    "level_unresolved_chart",
    "chart_candidates_unpicked",
    "chart_doubt",
    "chart_doubt_count",
    "panel_mapping_by_order",
    "price_from_text_overrides_chart",
    "axis_check_failed",
    "line_unconfirmed",
    "low_confidence",
    "label_unread",
    "current_price_excluded",
    "image_unreadable",
    "no_axis",
]
"""The extraction's own markers, from the chart to the fact:

| Marker | Raised when |
|---|---|
| ``level_unresolved_chart`` | A requested role has no candidate on the chart (UNC-1). |
| ``chart_candidates_unpicked`` | Several candidates for one level and the text does not choose: none is picked (UNC-3). |
| ``chart_doubt`` | The extraction doubts a line it read — a low OCR confidence or a failed axis check (UNC-5). |
| ``chart_doubt_count`` | The note that folds a fact's doubts: ``chart_doubt_count: N`` (O20). |
| ``panel_mapping_by_order`` | Several panels were mapped to the enumerated instruments in text order (UNC-7). |
| ``price_from_text_overrides_chart`` | The text states a price and the chart's candidate of that role disagrees: the text's stands. |
| ``axis_check_failed`` | A level's price is not monotonic with its y between the neighbouring axis ticks. |
| ``line_unconfirmed`` | No horizontal run of the label's color confirms the box at its y. |
| ``low_confidence`` | The label's OCR confidence is under the threshold. |
| ``label_unread`` | The colored box yielded no text, or text that is not a price. |
| ``current_price_excluded`` | The two-line box with the countdown is the current price, not a level. |
| ``image_unreadable`` | The image could not be loaded or decoded. |
| ``no_axis`` | No colored level label was found on any axis. |
"""

CHART_DOUBT_COUNT = "chart_doubt_count"
"""O20's fold: doubts are folded per result into one note carrying the count of doubted facts."""


@dataclass(frozen=True)
class TextBox:
    """One line of text read in an image: the text as read, the provider's confidence in ``[0, 1]``
    and the box it occupies in image pixels (top-left origin)."""

    text: str
    confidence: float
    box: Box


class ImageTextProtocol(Protocol):
    """Text in an image: every text line the provider reads, in the image's coordinates.

    ``image`` is the encoded image (JPEG, PNG); ``region`` restricts the reading to a rectangle of
    it, with the boxes still in the whole image's coordinates. A provider runs locally — no network,
    no paid API, no system binary (N1) — and returns an empty tuple for an image it cannot decode.
    """

    def read_text(self, image: bytes, *, region: Box | None = None) -> tuple[TextBox, ...]: ...


@dataclass(frozen=True)
class ChartLevel:
    """One colored level label read off a price axis: the channel's color (purple entry, green take,
    red stop, blue or yellow zone), the price as the label shows it — ``None`` when the text was not
    a price — the label's text verbatim, the OCR confidence, the label's box, the panel it belongs
    to, the y the level's line runs at (the box's vertical center), whether a horizontal run of the
    same color confirmed the line, and the doubt the extraction holds about it, if any."""

    color: LevelColor
    text: str
    price: Decimal | None
    confidence: float
    box: Box
    panel: int
    y: int
    confirmed: bool
    doubt: str | None = None


@dataclass(frozen=True)
class AxisTick:
    """One white tick label of a price axis: the price, the text, the confidence, the y of its
    center and its box."""

    price: Decimal
    text: str
    confidence: float
    y: float
    box: Box


@dataclass(frozen=True)
class ChartPanel:
    """One chart of the image: the axis strip its labels sit in and the chart area the level lines
    run across, both in image pixels; the current price the two-line marker shows, when it does."""

    index: int
    axis: Box
    chart: Box
    current_price: Decimal | None = None


@dataclass(frozen=True)
class ChartEvidence:
    """What a chart shows: its level labels by color and panel, the axis scale, the panels and the
    extraction's markers. One image may hold several panels side by side (8833: BTC, ETH, XRP),
    each with its own axis; a single-panel image has one panel of index 0. Nothing here is
    interpreted: the profile decides which color is asked for and what a candidate count means."""

    size: tuple[int, int]
    panels: tuple[ChartPanel, ...]
    levels: tuple[ChartLevel, ...]
    ticks: tuple[AxisTick, ...]
    markers: tuple[EvidenceMarker, ...] = ()

    def of_color(self, color: LevelColor, *, panel: int | None = None) -> tuple[ChartLevel, ...]:
        """The levels of ``color``, top to bottom, in every panel or in one."""
        return tuple(level for level in self.levels if level.color == color and (panel is None or level.panel == panel))


class SignalExtractionProtocol(Protocol):
    """The chart-evidence port: ``extract(image)`` reads the chart an observation references.

    ``image`` is the observation's media reference (OBS-6): the provider resolves it — a path
    relative to the export it was composed with, a file a live adapter fetched — and returns what
    the chart shows. A reference it cannot resolve yields empty evidence marked ``image_unreadable``;
    the provider never raises on a bad image and never interprets a level's role.
    """

    def extract(self, image: MediaReference) -> ChartEvidence: ...


__all__ = [
    "Box",
    "CHART_DOUBT_COUNT",
    "ChartEvidence",
    "ChartLevel",
    "ChartPanel",
    "EvidenceMarker",
    "ImageTextProtocol",
    "SignalExtractionProtocol",
    "TextBox",
    "AxisTick",
]
