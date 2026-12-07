from collections.abc import Callable, Mapping
from dataclasses import replace
from decimal import Decimal

from analyst.domain.signals import ENTRY_CLASSES, Uncertainty

from ..gaps import (
    ACTION_CLASS_NOT_STATED,
    CHART_NOT_SETTLED,
    EXECUTION_KIND_NOT_STATED,
)
from ..table import Elements, EntryColour, Row


def _deferred_entry(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="deferred entry",
        execution_kind="limit",
        levels=(),
        size=None,
        stop=None,
        gaps=(
            Uncertainty("levels", CHART_NOT_SETTLED),
            Uncertainty("stop", CHART_NOT_SETTLED),
        ),
    )


def _market_entry(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="market entry",
        execution_kind="market",
        levels=(),
        size=None,
        stop=None,
        gaps=(
            Uncertainty("levels", CHART_NOT_SETTLED),
            Uncertainty("stop", CHART_NOT_SETTLED),
        ),
    )


def _hedge_short(slots: Mapping[str, str]) -> Elements:
    return Elements(
        action_class="entry",
        execution_kind="not stated",
        levels=(),
        size=None,
        stop=None,
        gaps=(
            Uncertainty("action class", ACTION_CLASS_NOT_STATED),
            Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),
            Uncertainty("levels", CHART_NOT_SETTLED),
            Uncertainty("stop", CHART_NOT_SETTLED),
        ),
    )


def _hedge_short_list(slots: Mapping[str, str]) -> Elements:
    return replace(_hedge_short(slots), timeframe=slots["TF"])


def _size(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class in (*ENTRY_CLASSES, "add-on", "pending change"):
        return replace(elements, size=Decimal(slots["N"]))
    return elements


def _without_take(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class in ENTRY_CLASSES:
        return replace(elements, entry_only=True)
    return elements


def _by_colour(colour: EntryColour) -> Callable[[Elements, Mapping[str, str]], Elements]:
    def effect(elements: Elements, slots: Mapping[str, str]) -> Elements:
        if elements.action_class not in (*ENTRY_CLASSES, "add-on", "pending change"):
            return elements
        elements = replace(elements, entry_colour=colour)
        if elements.action_class == "add-on":
            return replace(elements, execution_kind="limit")
        return elements

    return effect


def _deferred_row(wording: str) -> Row:
    return Row(
        wording,
        role="action",
        reference="tag",
        requires_pin=True,
        build=_deferred_entry,
    )


# The order is the docs table's order, the final tie-break between two wordings.
ANNOUNCEMENT_ROWS: tuple[Row, ...] = (
    _deferred_row("Отложка"),
    _deferred_row("Новая отложка"),
    _deferred_row("Здесь поставил новую отложку"),
    _deferred_row("Поставил новую отложку по дневке"),
    Row(
        "С текущих",
        role="action",
        reference="tag",
        requires_pin=True,
        build=_market_entry,
    ),
    Row(
        "Хэдж-шорт",
        role="action",
        reference="tag",
        requires_pin=True,
        build=_hedge_short,
    ),
    # Its own 📌 line is its wording, so it needs no other pin.
    Row(
        "Открыл хэдж-шорты на ⟨TF⟩-ТФ:",
        role="action",
        reference="listed tags",
        build=_hedge_short_list,
    ),
    # A list line: its ticker names the tag of the list that takes the size.
    Row(
        "⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП",
        role="qualifier",
        reference="none",
        effect=_size,
    ),
    Row(
        "на ⟨N⟩ СП",
        role="qualifier",
        reference="none",
        effect=_size,
        aliases=(("на всю малину", (("N", "1"),)),),
    ),
    Row("без тейка", role="qualifier", reference="none", effect=_without_take),
    Row(
        "по голубым линиям",
        role="qualifier",
        reference="none",
        effect=_by_colour("cyan"),
    ),
    Row(
        "по желтым линиям",
        role="qualifier",
        reference="none",
        effect=_by_colour("yellow"),
    ),
)
