"""Chart extraction for the first channel's screenshots: the OCR-and-extraction provider.

``axis`` locates the price axis's coloured label boxes by colour, ``engine`` recognises their
text offline (RapidOCR on ONNX runtime), ``text`` parses a reading into a price, and ``reader``
composes them into the :class:`~analyst.ports.extraction.ChartReaderProtocol`. Image libraries
(numpy, Pillow, OpenNX runtime through RapidOCR) stay in this package: the reading it returns is
a domain type the profile consumes through the port.
"""

from analyst.adapters.ocr.reader import BybitChartReader as BybitChartReader

__all__ = ["BybitChartReader"]
