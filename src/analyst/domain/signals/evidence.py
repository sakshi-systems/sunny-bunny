"""What a chart read hands to the profile: price tags with their colours and text.

The evidence carries no deal, photo identity or provider name; it states only what
was found on the chart. The class of a tag's colour and the price of its text are the
profile's reading, so neither is stored here.
"""

import re
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Colour:
    """The median RGB of a tag's fill pixels, each channel 0 to 255."""

    red: int
    green: int
    blue: int


@dataclass(frozen=True, slots=True)
class PriceTag:
    """One price tag found on a chart.

    `text` is the tag's first OCR line as read, `y` the pixel row of the tag's centre
    counted from the top of the image, `axis` the zero-based index of the price axis
    the tag stands on counted from the left, and `confirmed` whether the text parses
    and the axis's fit confirms the tag.
    """

    colour: Colour
    text: str
    y: float
    axis: int
    confirmed: bool


@dataclass(frozen=True, slots=True)
class ChartEvidence:
    """The tags of one chart read, ordered by `(axis, y)`; no tag found is `ChartEvidence(())`."""

    tags: tuple[PriceTag, ...]


# Digits and commas then at most one dot with digits after it, or a dot with digits.
# A dot with no digit after it («5.») is not a price.
_PRICE = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")


def parse_price(text: str) -> Decimal | None:
    """Read tag text as a price, or `None` when the whole text is not one.

    Commas are thousands separators and are removed, so «1,2» reads as 12.
    """
    if _PRICE.fullmatch(text) is None:
        return None
    return Decimal(text.replace(",", ""))
