from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal

from analyst.domain.signals import Uncertainty

from ..gaps import LEVELS_ON_CHART
from ..table import Elements, Row


def _add_on(slots: Mapping[str, str]) -> Elements:
    # The ticker slot names no deal of its own: the deal is the tag's.
    return Elements(
        action_class="add-on",
        execution_kind=None,
        levels=(),
        size=None,
        stop=None,
        gaps=(Uncertainty("levels", LEVELS_ON_CHART),),
    )


def _pending_change(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="pending change",
        execution_kind="limit",
        levels=(),
        size=None,
        stop=None,
        gaps=(Uncertainty("levels", LEVELS_ON_CHART),),
    )


def _pending_change_with_size(slots: Mapping[str, str]) -> Elements:
    return replace(_pending_change(slots), size=Decimal(slots["N"]))


# The order is the docs table's order, the final tie-break between two wordings.
PENDING_ROWS: tuple[Row, ...] = (
    Row("добавлюсь еще", role="action", reference="tag", build=_add_on),
    Row("доберу ⟨TICKER⟩ еще", role="action", reference="tag", build=_add_on),
    Row("поменял отложку", role="action", reference="tag", build=_pending_change),
    Row("снова поменял отложку", role="action", reference="tag", build=_pending_change),
    Row(
        "поменял параметры добора и увеличил объем добора до ⟨N⟩ СП",
        role="action",
        reference="tag",
        build=_pending_change_with_size,
    ),
)
