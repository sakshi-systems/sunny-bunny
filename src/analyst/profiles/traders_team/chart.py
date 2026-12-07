"""Filling a tag-referenced fact's chart elements from the chart's price tags.

`fill` gives an entry, market entry, deferred entry, add-on or pending change fact its
entry levels from the tags of the colour the text names, purple when it names none. An
entry-class fact takes, when it lists a stop gap, the triggered stop of the one red tag;
one that is not entry-only also takes the take levels of the green tags. An entry-only
fact and an add-on do not read the green tags; an add-on takes entry levels only and
never a stop, so it never reads a red tag. A pending change reads its entry and take
groups like an announcement and, once its levels settle, takes the loss-side stop; it
never lists a stop gap, so a red tag that fails the stop rule leaves the stop unstated.
A breakeven suppression takes only the one confirmed red tag as its triggered stop,
with no side test, and lists no gap. A group of tags settles only when it holds at least
one tag and every tag in it is confirmed with a price that parses; one doubtful tag of
the colour read leaves the whole group unsettled, while tags of another colour block
nothing. The levels fill only when every group the fact reads settles, and the stop
of an entry-class fact or a pending change fills only after them, on the loss side of
the entry levels. A fact keeps every gap the chart does not settle. A take-level
change that lists a gap on its levels takes the green tags as its own take prices and
reads no other colour: its green tags go in order from the entry outward onto its levels
when their number equals the number of its levels exactly, or, when the wording names
the last take, the farthest green tag goes onto its one level whatever the number of
tags; either way its shares and bases stay. A chart that stands on more than one price
axis holds several charts and settles nothing.
"""

from collections.abc import Iterable
from dataclasses import replace
from decimal import Decimal

from analyst.domain.channel import FactStop
from analyst.domain.signals import (
    ENTRY_CLASSES,
    ChartEvidence,
    Direction,
    Level,
    PriceTag,
    parse_price,
)

from .palette import ColourClass, colour_class
from .table import Elements, without_gap


def fill(
    elements: Elements, direction: Direction, evidence: ChartEvidence | None
) -> Elements:
    """The elements with the levels and stop the chart settles, the other gaps kept.

    The entry group is read from the colour the text names. An entry-only fact and an
    add-on read no take group, and an add-on is returned before any stop is read. A
    breakeven suppression is handled before the levels check, since it lists no gap. A
    take-level change takes its green tags onto its own levels in order from the entry
    outward when their number matches its levels, or the farthest one when the row names
    the last take, keeping its shares and bases and reading no other colour.
    """
    if evidence is None or not evidence.tags:
        return elements
    if len({tag.axis for tag in evidence.tags}) > 1:
        return elements
    if elements.action_class == "breakeven suppression":
        red = settled_prices(evidence.tags, "red")
        if red is None or len(red) != 1:
            return elements
        return replace(elements, stop=FactStop("triggered", red[0]))
    if elements.action_class == "take-level change":
        return _take_change_levels(elements, direction, evidence)
    add_on = elements.action_class == "add-on"
    pending_change = elements.action_class == "pending change"
    if elements.action_class not in ENTRY_CLASSES and not (add_on or pending_change):
        return elements
    if not any(gap.element == "levels" for gap in elements.gaps):
        return elements
    entries = settled_prices(evidence.tags, elements.entry_colour)
    if entries is None:
        return elements
    takes: tuple[Decimal, ...] = ()
    if not (elements.entry_only or add_on):
        green = settled_prices(evidence.tags, "green")
        if green is None:
            return elements
        takes = green
    long = direction == "long"
    entry_prices = sorted(entries, reverse=long)
    take_prices = sorted(takes, reverse=not long)
    filled = without_gap(
        replace(
            elements,
            levels=(
                *(Level("entry", price, None, None) for price in entry_prices),
                *(Level("take", price, None, None) for price in take_prices),
            ),
        ),
        "levels",
    )
    if add_on:
        return filled
    has_stop_gap = any(gap.element == "stop" for gap in filled.gaps)
    if not (pending_change or has_stop_gap):
        return filled
    stop = _triggered_stop(evidence.tags, entry_prices, long)
    if stop is None:
        return filled
    if pending_change:
        return replace(filled, stop=stop)
    return without_gap(replace(filled, stop=stop), "stop")


def _take_change_levels(
    elements: Elements, direction: Direction, evidence: ChartEvidence
) -> Elements:
    """The take-level change with its levels priced from the green tags, or unchanged.

    The change fills only when it lists a gap on its levels and the green group is
    settled. A last-take row sets the farthest tag on its one level; any other row needs
    as many tags as levels and takes them in order from the entry outward.
    """
    if not any(gap.element == "levels" for gap in elements.gaps):
        return elements
    green = settled_prices(evidence.tags, "green")
    if green is None:
        return elements
    ordered = sorted(green, reverse=direction != "long")
    if elements.last_take:
        prices = ordered[-1:]
    else:
        prices = ordered
    if len(prices) != len(elements.levels):
        return elements
    levels = tuple(
        replace(level, price=price)
        for level, price in zip(elements.levels, prices, strict=True)
    )
    return without_gap(replace(elements, levels=levels), "levels")


def settled_prices(
    tags: Iterable[PriceTag], colour: ColourClass
) -> tuple[Decimal, ...] | None:
    """The prices of the tags of one colour class, or `None` when the group is unsettled.

    A group is unsettled when it is empty or any tag in it is unconfirmed or its text
    is not a price.
    """
    prices: list[Decimal] = []
    for tag in tags:
        if colour_class(tag.colour) != colour:
            continue
        price = parse_price(tag.text)
        if not tag.confirmed or price is None:
            return None
        prices.append(price)
    return tuple(prices) if prices else None


def _triggered_stop(
    tags: Iterable[PriceTag], entry_prices: list[Decimal], long: bool
) -> FactStop | None:
    """The stop of the one confirmed red tag when it lies on the loss side of the entries."""
    prices = settled_prices(tags, "red")
    if prices is None or len(prices) != 1:
        return None
    (price,) = prices
    on_loss_side = price < min(entry_prices) if long else price > max(entry_prices)
    return FactStop("triggered", price) if on_loss_side else None
