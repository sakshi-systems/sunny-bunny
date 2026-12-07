from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Literal

from analyst.domain.channel import BulkReference
from analyst.domain.signals import Level, ShareBase, Uncertainty

from ..gaps import EXECUTION_KIND_NOT_STATED
from ..table import Elements, Row, price, tickers, without_gap


def _final_exit(base: ShareBase, kind: Literal["market", "not stated"]) -> Elements:
    # The exit closes the whole of its base: one level, no price, no size, no stop.
    gaps = (
        ()
        if kind == "market"
        else (Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),)
    )
    return Elements(
        action_class="final exit",
        execution_kind=kind,
        levels=(Level(role="exit", price=None, share=Fraction(1), share_base=base),),
        size=None,
        stop=None,
        gaps=gaps,
    )


def _position_at_market(slots: Mapping[str, str]) -> Elements:
    return _final_exit("position", "market")


def _position_not_stated(slots: Mapping[str, str]) -> Elements:
    return _final_exit("position", "not stated")


def _remainder_not_stated(slots: Mapping[str, str]) -> Elements:
    return _final_exit("remainder", "not stated")


def _remainder_at_market(slots: Mapping[str, str]) -> Elements:
    return _final_exit("remainder", "market")


def _bulk_exit(slots: Mapping[str, str]) -> Elements:
    # The engine rejects levels on a bulk exit, so the fact states none.
    return Elements(
        action_class="bulk exit",
        execution_kind="not stated",
        levels=(),
        size=None,
        stop=None,
        gaps=(Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),),
    )


def _longs_except_listed(slots: Mapping[str, str]) -> BulkReference:
    # The side is the one «лонгов» names: a direction left None would select both.
    return BulkReference("tickers by exception", tickers(slots), "long")


def _longs_except_one(slots: Mapping[str, str]) -> BulkReference:
    # The engine compares tickers by spelling, so the ticker is uppercase.
    return BulkReference("tickers by exception", (slots["TICKER"].upper(),), "long")


def _market_on_final_exit(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class != "final exit":
        return elements
    return without_gap(replace(elements, execution_kind="market"), "execution kind")


def _at_current_price_of_exit(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class != "final exit":
        return elements
    stated = price(slots)
    market = _market_on_final_exit(elements, slots)
    return replace(
        market,
        levels=tuple(
            replace(level, price=stated) if level.role == "exit" else level
            for level in market.levels
        ),
    )


def _names_the_deal(elements: Elements, slots: Mapping[str, str]) -> Elements:
    return elements


# The order is the docs table's order, the final tie-break between two wordings.
EXIT_ROWS: tuple[Row, ...] = (
    Row("вышел в ноль", role="action", reference="tag", build=_position_at_market),
    Row("вышел около ноля", role="action", reference="tag", build=_position_at_market),
    Row(
        "откупился, но вышел около ноля",
        role="action",
        reference="tag",
        build=_position_at_market,
    ),
    Row(
        "здесь вышел в ноль на отскоке",
        role="action",
        reference="tag",
        build=_position_at_market,
    ),
    Row("закрыл около ноля", role="action", reference="tag", build=_position_at_market),
    Row("здесь вышел", role="action", reference="tag", build=_position_not_stated),
    Row(
        "аналогично, закрылся в микро-профит",
        role="action",
        reference="tag",
        build=_position_not_stated,
    ),
    Row(
        "закрыл в микро-профит",
        role="action",
        reference="tag",
        build=_position_not_stated,
    ),
    Row("около ноля", role="qualifier", reference="none", effect=_market_on_final_exit),
    Row(
        "считаю что в ноль",
        role="qualifier",
        reference="none",
        effect=_market_on_final_exit,
    ),
    Row(
        "Учитывая профит сверху в общем закрыл около ноля",
        role="qualifier",
        reference="none",
        effect=_market_on_final_exit,
    ),
    Row(
        "по текущей цене (~⟨price⟩)",
        role="qualifier",
        reference="none",
        effect=_at_current_price_of_exit,
    ),
    Row("этого лонга", role="qualifier", reference="none", effect=_names_the_deal),
    Row(
        "остаток закрыл в небольшой минус",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "вторую половину закрыл в ноль",
        role="action",
        reference="tag",
        build=_remainder_at_market,
    ),
    Row(
        "закрыл оставшуюся ⟨N⟩/⟨M⟩ лонга от ⟨price⟩",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row("закрыл остаток", role="action", reference="tag", build=_remainder_not_stated),
    Row(
        "закрыл остаток по текущим",
        role="action",
        reference="tag",
        build=_remainder_at_market,
    ),
    Row(
        "закрыл остаток в текущий профит",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "закрыл в оставшийся профит",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "закрыл все в остаточный профит",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "закрыл финальный тейк",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "закрыл последний тейк",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row(
        "прошил финальный тейк",
        role="action",
        reference="tag",
        build=_remainder_not_stated,
    ),
    Row("закрыл его руками", role="action", reference="tag", build=_remainder_at_market),
    Row(
        "Вот эти ⟨N⟩ позы закрыл около ноля и в микро-убыток в случае с ⟨TICKER⟩",
        role="action",
        reference="listed tags",
        build=_position_at_market,
    ),
    Row(
        "Закрыл все эти оставшиеся лонги в общий убыток",
        role="action",
        reference="listed tags",
        build=_remainder_not_stated,
    ),
    Row(
        "Закрыл эти лонги",
        role="action",
        reference="listed tags",
        build=_remainder_not_stated,
    ),
    Row(
        "Закрыл все оставшиеся лонги, КРОМЕ:",
        role="action",
        reference="bulk",
        build=_bulk_exit,
        bulk=_longs_except_listed,
        # The tickers after the wording are part of its match, else «и» is unaccounted.
        trailing=" ⟨TICKERS⟩",
    ),
    Row(
        "из последних лонгов оставил только ⟨TICKER⟩",
        role="action",
        reference="bulk",
        build=_bulk_exit,
        bulk=_longs_except_one,
    ),
)
