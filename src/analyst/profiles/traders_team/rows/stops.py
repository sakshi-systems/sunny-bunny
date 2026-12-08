from collections.abc import Mapping
from fractions import Fraction

from analyst.domain.channel import FactStop
from analyst.domain.signals import Level

from ..table import Elements, Row, price


def _stop_move_to_breakeven(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="stop move to breakeven",
        execution_kind=None,
        levels=(),
        size=None,
        stop=FactStop(kind="breakeven", level=None),
        gaps=(),
    )


def _stop_move_to_breakeven_at_price(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="stop move to breakeven",
        execution_kind=None,
        levels=(),
        size=None,
        stop=FactStop(kind="breakeven", level=price(slots)),
        gaps=(),
    )


def _breakeven_stop_set(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="stop set",
        execution_kind=None,
        levels=(),
        size=None,
        stop=FactStop(kind="breakeven", level=price(slots)),
        gaps=(),
    )


def _breakeven_suppression(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="breakeven suppression",
        execution_kind=None,
        levels=(),
        size=None,
        stop=None,
        gaps=(),
    )


def _stop_out_of_remainder(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="stop-out",
        execution_kind=None,
        levels=(Level(role="exit", price=None, share=Fraction(1), share_base="remainder"),),
        size=None,
        stop=FactStop(kind="breakeven", level=None),
        gaps=(),
    )


# The order is the docs table's order, the final tie-break between two wordings.
STOP_ROWS: tuple[Row, ...] = (
    Row("Стоп в БУ", role="action", reference="tag", build=_stop_move_to_breakeven),
    Row(
        "Стоп в БУ, на ⟨price⟩",
        role="action",
        reference="tag",
        build=_stop_move_to_breakeven_at_price,
    ),
    Row(
        "БУ на ⟨price⟩ имеется ввиду",
        role="action",
        reference="reply",
        build=_breakeven_stop_set,
    ),
    Row(
        "Без БУ",
        role="action",
        reference="tag",
        build=_breakeven_suppression,
        aliases=(("Стоп в БУ пока что НЕ", ()),),
    ),
    Row("Без БУ пока что", role="action", reference="tag", build=_breakeven_suppression),
    Row("Без БУ пока", role="action", reference="tag", build=_breakeven_suppression),
    Row("Пока что без БУ", role="action", reference="tag", build=_breakeven_suppression),
    Row(
        "оставшаяся треть вылетела в БУ",
        role="action",
        reference="tag",
        build=_stop_out_of_remainder,
    ),
    Row(
        "эта также спустя долгое время наконец-то вышла в ноль",
        role="action",
        reference="tag",
        build=_stop_out_of_remainder,
    ),
)
