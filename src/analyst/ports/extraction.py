"""Typed extraction port: the chart-evidence boundary a chart reader adapter implements.

The architecture's OCR-and-extraction axis has two faces: reading an image, and interpreting
uncertain text. This port is the first face for the one image kind the product knows today, the
channel's chart screenshot. A provider locates the price axis, classifies its coloured label
boxes and reads their digits offline; the domain type it returns (:class:`ChartReading`) carries
what was found and what was doubted, never a guessed price. The second face — what the levels
mean for a deal — is the profile's, over the same fact contract as text: raw reader output never
reaches a result directly.

The hint is the message's own chart context (the colour its text names, the entry kind, a
deferred take), for providers that need it; the colour-segmentation provider reads every label
the axis shows and uses it as advisory context only.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from analyst.domain.signals.chart import ChartReading
from analyst.domain.vocabulary import EntryKind, Zone

__all__ = ["ChartHint", "ChartReaderProtocol"]


@dataclass(frozen=True, slots=True)
class ChartHint:
    """What the message says about its chart, as far as its text settles it.

    ``zones`` is the colour the text names for the entry (``по голубым линиям`` → ``cyan``);
    ``entry_kind`` the entry the text announces; ``take_deferred`` whether the text defers the
    take. Each is the profile's reading of the wording, not a decision about the levels.
    """

    zones: Zone | None = None
    entry_kind: EntryKind | None = None
    take_deferred: bool = False


@runtime_checkable
class ChartReaderProtocol(Protocol):
    """Reads one chart image into the levels its axis shows.

    ``read`` is called once per photo, offline, and returns a reading whether or not anything
    was read: a chart without a readable axis yields an empty reading with ``unread_reason``
    set, never an exception for content reasons (an unreadable file is reported the same way).
    The protocol is structural, so the concrete reader satisfies it without composition
    importing it for the type's sake.
    """

    def read(self, image_path: Path, hint: ChartHint) -> ChartReading: ...
