from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from analyst.domain.signals import Level, ShareBase, Uncertainty

from ..gaps import EXECUTION_KIND_NOT_STATED
from ..table import Elements, Row, price, without_gap


def _partial_take(share: Fraction | None, base: ShareBase) -> Elements:
    # A take that states no share gives no take level, only the class and the gap.
    levels = (
        ()
        if share is None
        else (Level(role="take", price=None, share=share, share_base=base),)
    )
    return Elements(
        action_class="partial take",
        execution_kind="not stated",
        levels=levels,
        size=None,
        stop=None,
        gaps=(Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),),
    )


def _fraction_of_position(slots: Mapping[str, str]) -> Elements:
    # A zero ⟨M⟩ states no share, so the fact carries no take level.
    denominator = int(slots["M"])
    if denominator == 0:
        return _partial_take(None, "position")
    return _partial_take(Fraction(int(slots["N"]), denominator), "position")


def _percent_of_position(slots: Mapping[str, str]) -> Elements:
    return _partial_take(Fraction(int(slots["P"]), 100), "position")


def _third_of_position(slots: Mapping[str, str]) -> Elements:
    return _partial_take(Fraction(1, 3), "position")


def _half_of_position(slots: Mapping[str, str]) -> Elements:
    return _partial_take(Fraction(1, 2), "position")


def _half_of_remainder(slots: Mapping[str, str]) -> Elements:
    return _partial_take(Fraction(1, 2), "remainder")


def _take_closed_by_hand(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="partial take",
        execution_kind="market",
        levels=(),
        size=None,
        stop=None,
        gaps=(),
    )


def _at_price(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class != "partial take":
        return elements
    stated = price(slots)
    return replace(
        elements,
        levels=tuple(
            replace(level, price=stated) if level.role == "take" else level
            for level in elements.levels
        ),
    )


def _at_current_price(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class != "partial take":
        return elements
    return without_gap(replace(elements, execution_kind="market"), "execution kind")


# The order is the docs table's order, the final tie-break between two wordings.
TAKE_ROWS: tuple[Row, ...] = (
    Row(
        "закрыл ⟨N⟩/⟨M⟩ позы",
        role="action",
        reference="tag",
        build=_fraction_of_position,
    ),
    Row("закрыл ⟨N⟩/⟨M⟩", role="action", reference="tag", build=_fraction_of_position),
    Row(
        "закрыл еще ⟨N⟩/⟨M⟩",
        role="action",
        reference="tag",
        build=_fraction_of_position,
    ),
    Row("закрыл ⟨P⟩% позы", role="action", reference="tag", build=_percent_of_position),
    Row(
        "по этой покупке на ⟨N⟩ СП закрываю ⟨P⟩% позы",
        role="action",
        reference="tag",
        build=_percent_of_position,
    ),
    Row("закрыл треть", role="action", reference="tag", build=_third_of_position),
    Row("закрыл еще треть", role="action", reference="tag", build=_third_of_position),
    Row("зафиксировал треть", role="action", reference="tag", build=_third_of_position),
    Row("закрыл половину", role="action", reference="tag", build=_half_of_position),
    Row(
        "закрыл половину остатка",
        role="action",
        reference="tag",
        build=_half_of_remainder,
    ),
    Row(
        "закрыл ещё половину остатка",
        role="action",
        reference="tag",
        build=_half_of_remainder,
    ),
    Row(
        "первый тейк закрыл вручную",
        role="action",
        reference="tag",
        build=_take_closed_by_hand,
    ),
    Row("по ⟨price⟩", role="qualifier", reference="none", effect=_at_price),
    Row("по текущим", role="qualifier", reference="none", effect=_at_current_price),
)
