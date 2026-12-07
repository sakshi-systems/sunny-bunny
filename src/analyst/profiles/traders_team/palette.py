"""Mapping a tag's fill colour to one of the five level classes.

Hue, saturation and value come from `colorsys.rgb_to_hsv` over the channels divided
by 255, the hue taken in degrees. Every bound is inclusive. A colour that falls in no
class (the two current-price classes, white, black, the pale greens) maps to `None`.
"""

import colorsys
from typing import Literal

from analyst.domain.signals import Colour

ColourClass = Literal["purple", "green", "red", "cyan", "yellow"]

# Class, hue intervals in degrees, minimum saturation, minimum value. The hue
# intervals do not overlap, so at most one row matches a colour.
_PALETTE: tuple[
    tuple[ColourClass, tuple[tuple[float, float], ...], float, float], ...
] = (
    ("purple", ((285.0, 330.0),), 0.8, 0.85),
    ("green", ((90.0, 150.0),), 0.8, 0.85),
    ("red", ((0.0, 12.0), (350.0, 360.0)), 0.8, 0.85),
    ("cyan", ((175.0, 205.0),), 0.8, 0.5),
    ("yellow", ((50.0, 65.0),), 0.6, 0.9),
)


def colour_class(colour: Colour) -> ColourClass | None:
    """The level class of a tag colour, or `None` when it falls in no class."""
    hue, saturation, value = colorsys.rgb_to_hsv(
        colour.red / 255, colour.green / 255, colour.blue / 255
    )
    degrees = hue * 360
    for name, hues, min_saturation, min_value in _PALETTE:
        if saturation < min_saturation or value < min_value:
            continue
        if any(low <= degrees <= high for low, high in hues):
            return name
    return None
