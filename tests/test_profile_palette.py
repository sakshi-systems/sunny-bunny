import colorsys
from decimal import Decimal
from pathlib import Path
from typing import Literal

import pytest

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import MessageObservation
from analyst.domain.signals import ChartEvidence, Colour, Outcome, parse_price
from analyst.ports import ChannelProfileProtocol
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.profiles.traders_team.palette import ColourClass, colour_class

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)

Coordinate = Literal["hue", "saturation", "value"]


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


def coordinates(colour: tuple[int, int, int]) -> dict[Coordinate, float]:
    hue, saturation, value = colorsys.rgb_to_hsv(
        colour[0] / 255, colour[1] / 255, colour[2] / 255
    )
    return {"hue": hue * 360, "saturation": saturation, "value": value}


@pytest.mark.parametrize(
    ("rgb", "expected"),
    [
        ((242, 2, 251), "purple"),
        ((13, 252, 4), "green"),
        ((251, 18, 3), "red"),
        ((3, 187, 211), "cyan"),
        ((253, 235, 62), "yellow"),
    ],
)
def test_class_centres_map_to_their_class(
    rgb: tuple[int, int, int], expected: ColourClass
) -> None:
    assert colour_class(Colour(*rgb)) == expected


@pytest.mark.parametrize(
    "rgb",
    [
        (223, 102, 101),  # the current-price salmon
        (105, 168, 79),  # the current-price muted green
        (150, 254, 130),  # the pale green
        (255, 255, 255),
        (0, 0, 0),
    ],
)
def test_colours_outside_the_five_classes_map_to_none(rgb: tuple[int, int, int]) -> None:
    assert colour_class(Colour(*rgb)) is None


# Each row: class, coordinate, bound, whether the bound is a minimum, the colour on
# the bound (inside) and the nearest colour just beyond it (outside). The other two
# coordinates stay well inside their ranges.
BOUNDS: list[
    tuple[
        ColourClass,
        Coordinate,
        float,
        bool,
        tuple[int, int, int],
        tuple[int, int, int],
    ]
] = [
    ("purple", "hue", 285, True, (192, 0, 255), (191, 0, 255)),
    ("purple", "hue", 330, False, (255, 0, 128), (255, 0, 127)),
    ("purple", "saturation", 0.8, True, (255, 51, 255), (255, 52, 255)),
    ("purple", "value", 0.85, True, (217, 0, 217), (216, 0, 216)),
    ("green", "hue", 90, True, (127, 255, 0), (128, 255, 0)),
    ("green", "hue", 150, False, (0, 255, 127), (0, 255, 128)),
    ("green", "saturation", 0.8, True, (51, 255, 51), (52, 255, 52)),
    ("green", "value", 0.85, True, (0, 217, 0), (0, 216, 0)),
    ("red", "hue", 12, False, (255, 51, 0), (255, 52, 0)),
    ("red", "hue", 350, True, (255, 0, 42), (255, 0, 43)),
    ("red", "saturation", 0.8, True, (255, 51, 51), (255, 52, 52)),
    ("red", "value", 0.85, True, (217, 0, 0), (216, 0, 0)),
    ("cyan", "hue", 175, True, (0, 255, 234), (0, 255, 233)),
    ("cyan", "hue", 205, False, (0, 149, 255), (0, 148, 255)),
    ("cyan", "saturation", 0.8, True, (51, 255, 255), (52, 255, 255)),
    ("cyan", "value", 0.5, True, (0, 128, 128), (0, 127, 127)),
    ("yellow", "hue", 50, True, (255, 213, 0), (255, 212, 0)),
    ("yellow", "hue", 65, False, (234, 255, 0), (233, 255, 0)),
    ("yellow", "saturation", 0.6, True, (255, 255, 102), (255, 255, 103)),
    ("yellow", "value", 0.9, True, (230, 230, 0), (229, 229, 0)),
]


def on_inside(value: float, bound: float, is_minimum: bool) -> bool:
    return value >= bound if is_minimum else value <= bound


@pytest.mark.parametrize(
    ("name", "coordinate", "bound", "is_minimum", "inside", "outside"),
    BOUNDS,
    ids=[f"{row[0]}-{row[1]}-{row[2]}" for row in BOUNDS],
)
def test_each_bound_is_inclusive(
    name: ColourClass,
    coordinate: Coordinate,
    bound: float,
    is_minimum: bool,
    inside: tuple[int, int, int],
    outside: tuple[int, int, int],
) -> None:
    # Float rounding decides which side a colour computes to, so the computed
    # coordinate is checked before the class.
    assert on_inside(coordinates(inside)[coordinate], bound, is_minimum)
    assert not on_inside(coordinates(outside)[coordinate], bound, is_minimum)
    assert colour_class(Colour(*inside)) == name
    assert colour_class(Colour(*outside)) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("77,690.0", Decimal("77690.0")),
        (".5", Decimal("0.5")),
        ("0.5644", Decimal("0.5644")),
        ("2,045.00", Decimal("2045.00")),
    ],
)
def test_parse_price_reads_a_price(text: str, expected: Decimal) -> None:
    # O8 — Prices: a tag's price is read from the chart text, commas being thousands separators
    result = parse_price(text)
    assert result == expected
    assert str(result) == str(expected)


@pytest.mark.parametrize("text", ["40 000", "12:34", "", "1.2.3", "8.2a"])
def test_parse_price_refuses_text_that_is_not_a_price(text: str) -> None:
    # O8 — Prices: text that is not wholly a price is no price
    assert parse_price(text) is None


@pytest.mark.parametrize(("message_id", "yields_facts"), [(8700, True), (8806, False)])
def test_interpret_is_unchanged_without_evidence(
    sample: dict[int, MessageObservation], message_id: int, yields_facts: bool
) -> None:
    # O8 — Prices: an evidence that settles nothing leaves the reading of the text as it is
    obs = sample[message_id]
    profile: ChannelProfileProtocol = TradersTeamProfile()
    plain = TradersTeamProfile().interpret(obs)
    if yields_facts:
        assert isinstance(plain, tuple)
        assert plain
    else:
        assert isinstance(plain, Outcome)
    assert TradersTeamProfile().interpret(obs, ChartEvidence(())) == plain
    assert TradersTeamProfile().interpret(obs, None) == plain
    assert profile.interpret(obs) == plain
    assert profile.interpret(obs, ChartEvidence(())) == plain
