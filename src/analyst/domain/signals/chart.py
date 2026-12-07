"""Chart evidence: what a chart reader reads from a screenshot's price axis.

A :class:`ChartReading` is the chart's own statement, before any message reads it: the coloured
label boxes the axis shows, in the order the chart draws them (top to bottom), each with its
price or ``None``. It knows nothing of deals, messages or the plural rule; the profile applies
those. The type lives in the domain because the profile consumes it through the extraction port,
so it depends on no image library: the reader may, the domain may not.

A reader never invents a price. A label whose text it could not settle is a level with
``price=None`` and ``doubt=True``; a chart with nothing readable carries ``unread_reason``.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from analyst.domain.format import parse_decimal

ChartRole = Literal["entry", "take", "stop", "add_on"]
"""What a coloured box means in the first channel's chart grammar."""

ChartColor = Literal["magenta", "green", "red", "cyan", "yellow"]
"""The label colours: magenta entries, green takes, red stops, cyan and yellow add-on levels."""

ROLE_OF_COLOR: Mapping[ChartColor, ChartRole] = {
    "magenta": "entry",
    "green": "take",
    "red": "stop",
    "cyan": "add_on",
    "yellow": "add_on",
}
"""The role each colour has in the first channel's grammar; a reading's levels are consistent with it."""

__all__ = ["ChartColor", "ChartLevel", "ChartReading", "ChartRole", "ROLE_OF_COLOR"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ChartLevel:
    """One coloured label box: its role, its colour, its price when read, and whether the reader doubts it.

    ``price`` is the label's decimal string (``"71560.0"``, ``"0.006244"``) with the thousands
    separators removed, or ``None``. ``doubt`` marks a label the reader saw but could not settle:
    both of its passes must agree on the digits, and a label that fails or disagrees is carried
    unread rather than guessed. The reader never sets a price on a doubted level.
    """

    role: ChartRole
    color: ChartColor
    price: str | None
    doubt: bool = False

    def __post_init__(self) -> None:
        if ROLE_OF_COLOR[self.color] != self.role:
            raise ValueError(f"chart level: a {self.color} label is a {ROLE_OF_COLOR[self.color]}, not a {self.role}")
        if self.price is not None:
            parse_decimal(self.price)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChartReading:
    """The levels a reader found on one chart.

    ``levels`` are in chart order (top to bottom). ``chart_doubt_count`` is the number of
    levels the reader doubts (O20); ``unread_reason`` says why nothing could be read when the
    reading is empty — ``"image_unreadable"``, ``"no_level_labels"``, ``"multi_panel"`` (a
    composite of several charts, none of them the image's one axis) — and is ``None`` otherwise.
    """

    levels: tuple[ChartLevel, ...] = ()
    chart_doubt_count: int = 0
    unread_reason: str | None = None

    def __post_init__(self) -> None:
        if self.unread_reason is not None and self.levels:
            raise ValueError("chart reading: an unread chart carries no levels")
        if self.chart_doubt_count != sum(1 for level in self.levels if level.doubt):
            raise ValueError("chart reading: chart_doubt_count must count the doubted levels")

    def of(self, *colors: ChartColor) -> tuple[ChartLevel, ...]:
        """The levels of these colours, in chart order."""
        return tuple(level for level in self.levels if level.color in colors)

    def with_role(self, role: ChartRole) -> tuple[ChartLevel, ...]:
        """The levels of this role, in chart order."""
        return tuple(level for level in self.levels if level.role == role)

    def __str__(self) -> str:
        if self.unread_reason is not None:
            return f"unread ({self.unread_reason})"
        return ", ".join(f"{level.color}:{level.price or '?'}" for level in self.levels) or "empty"
