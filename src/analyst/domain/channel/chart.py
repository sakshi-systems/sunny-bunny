"""Chart-evidence port: the provider-agnostic image seam (009).

The channel's signal prices live on the chart image (O8: «вся
информация про цены - на чарте» — the image is the price authority,
text decimals are secondary evidence). This module is the PORT: the
domain records a reader fills and the ``ChartReader`` protocol itself.
Nothing here decodes images — the real OCR provider (color-line
detection + price-label OCR) is a later task on this same seam; a
fixture-driven reader exercises the enrichment rules meanwhile.

The reader answers CANDIDATES only: lines it believes are the channel's
signal levels — bold horizontal lines ending in a colored label box on
the price axis. The decoys (faint dotted pivot lines R1–R4/S1–S4/P, the
dotted current-price line with its countdown, curved indicator bands,
shaded channels) are the provider's to reject before answering. A price
it could not read stays ``None`` with the doubt carried verbatim in the
line's ``note``; image-level doubt rides the reading's ``notes``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Protocol


class ChartColor(StrEnum):
    """The channel's four signal-line colors (CHANNEL-RULES).

    The extra-buy zone's blue-block convention reads as CYAN.
    """

    PURPLE = "purple"  # entry
    GREEN = "green"  # take-profit
    RED = "red"  # stop-loss
    CYAN = "cyan"  # extra-buy (голубой блок)


@dataclass(frozen=True)
class ChartLine:
    """One candidate signal line found on the chart image.

    Attributes:
        color: The line's signal color.
        price: The price parsed from the label box; ``None`` when the
            price text was unreadable — the doubt rides ``note``.
        price_text: The price text as the provider read it, verbatim
            («0.008815», «1,000.00»); ``None`` when unreadable.
        note: Provider uncertainty about THIS line, verbatim.
    """

    color: ChartColor
    price: float | None
    price_text: str | None
    note: str | None


@dataclass(frozen=True)
class ChartReading:
    """One image's answer: candidate lines + image-level uncertainty.

    Attributes:
        lines: CANDIDATES only — the provider excludes decoys.
        notes: Image-level uncertainty, verbatim (e.g. a blurry shot).
    """

    lines: tuple[ChartLine, ...]
    notes: tuple[str, ...]


class ChartReader(Protocol):
    """Reads one chart image into candidate signal lines.

    Pure and stateless: the same image path answers the same reading.
    The profile calls ``read_chart`` at most once per message photo per
    ``parse_all`` call (a local memo); nothing persists between calls.
    """

    def read_chart(self, image_path: Path) -> ChartReading: ...
