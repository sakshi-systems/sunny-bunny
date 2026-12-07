from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal

from analyst.domain.channel import BulkReference
from analyst.domain.signals import Uncertainty

from ..gaps import CHART_NOT_SETTLED, DEAL_NOT_NAMED
from ..table import Elements, Row, with_gap


def _add_on(slots: Mapping[str, str]) -> Elements:
    # The ticker slot names no deal of its own: the deal is the tag's.
    return Elements(
        action_class="add-on",
        execution_kind=None,
        levels=(),
        size=None,
        stop=None,
        gaps=(Uncertainty("levels", CHART_NOT_SETTLED),),
    )


def _pending_change(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="pending change",
        execution_kind="limit",
        levels=(),
        size=None,
        stop=None,
        gaps=(Uncertainty("levels", CHART_NOT_SETTLED),),
    )


def _pending_change_with_size(slots: Mapping[str, str]) -> Elements:
    return replace(_pending_change(slots), size=Decimal(slots["N"]))


def _pending_cancel(slots: Mapping[str, str]) -> Elements:
    # The text names no level, so the fact states none and lists no levels gap.
    return Elements(
        action_class="pending cancel",
        execution_kind="limit",
        levels=(),
        size=None,
        stop=None,
        gaps=(),
    )


def _deal_not_named(elements: Elements, slots: Mapping[str, str]) -> Elements:
    return with_gap(elements, Uncertainty("deal", DEAL_NOT_NAMED))


_ALL_REMAINING_PENDINGS = BulkReference("all remaining pendings", (), None)


def _all_remaining_pendings(slots: Mapping[str, str]) -> BulkReference:
    return _ALL_REMAINING_PENDINGS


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
    Row("снял отложку", role="action", reference="tag", build=_pending_cancel),
    Row("снял эту отложку", role="action", reference="tag", build=_pending_cancel),
    Row(
        "А вот эти ⟨N⟩ лимитки снял:",
        role="action",
        reference="listed tags",
        build=_pending_cancel,
    ),
    Row(
        "ВСЕ оставшиеся отложки пока что снял",
        role="action",
        reference="bulk",
        build=_pending_cancel,
        bulk=_all_remaining_pendings,
    ),
    Row(
        "Снял все оставшимся отложки",
        role="action",
        reference="bulk",
        build=_pending_cancel,
        bulk=_all_remaining_pendings,
    ),
    Row("Кроме товарки", role="qualifier", reference="none", effect=_deal_not_named),
)
