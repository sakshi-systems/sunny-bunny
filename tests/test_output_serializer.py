import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from typing import Any

from analyst.adapters.output import serialize, wire_support
from analyst.domain.signals import Level, Outcome, Result, Stop, Uncertainty

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))

RESULT_KEYS = [
    "type",
    "message_id",
    "time",
    "source",
    "deal",
    "deals",
    "action_class",
    "levels",
    "execution_kind",
    "stop",
    "size",
    "uncertainty",
    "wire_support",
    "redundant_close",
]
OUTCOME_KEYS = [
    "type",
    "message_id",
    "time",
    "source",
    "kind",
    "reason_category",
    "deals",
]


def _level(role: Any = "entry", price: str | None = "100") -> Level:
    return Level(
        role=role,
        price=None if price is None else Decimal(price),
        share=None,
        share_base=None,
    )


def _result(**overrides: Any) -> Result:
    base = Result(
        deal="1000pepe_l_25",
        deals=("1000pepe_l_25",),
        action_class="market entry",
        source="channel",
        message_id=8768,
        time=TIME,
        levels=(_level(),),
        execution_kind="market",
        stop=None,
        size=None,
        uncertainty=(),
        redundant_close=False,
    )
    return replace(base, **overrides)


def _outcome(**overrides: Any) -> Outcome:
    base = Outcome(
        kind="no signal",
        reason="commentary",
        source="channel",
        message_id=9001,
        time=TIME,
    )
    return replace(base, **overrides)


def _stop(kind: Any) -> Stop:
    return Stop(kind=kind, timeframe=None, level=None)


def _parsed(entry: Result | Outcome) -> dict[str, Any]:
    return json.loads(serialize(entry))


def test_size_override_boundary() -> None:
    assert wire_support(_result(size=Decimal("1"))) == ()
    assert wire_support(_result(size=Decimal("1.5"))) == ("size override",)
    assert wire_support(_result(size=None)) == ()


def test_breakeven_suppression_only_by_action_class() -> None:
    assert wire_support(_result(action_class="breakeven suppression")) == (
        "breakeven suppression",
    )
    moved = _result(
        action_class="stop move to breakeven",
        stop=_stop("breakeven"),
    )
    assert wire_support(moved) == ()


def test_candle_close_stop() -> None:
    assert wire_support(_result(stop=_stop("triggered"))) == ("candle-close stop",)


def test_deal_without_a_stop() -> None:
    assert wire_support(_result(stop=_stop("none"))) == ("deal without a stop",)


def test_limit_orders_rule() -> None:
    assert wire_support(_result(execution_kind="limit")) == ("limit orders",)
    assert wire_support(_result(execution_kind="market")) == ()
    cancel = _result(action_class="pending cancel", execution_kind=None)
    assert wire_support(cancel) == ("limit orders",)


def test_single_price_slot_boundary() -> None:
    one = _result(execution_kind="limit", levels=(_level("entry"),))
    two = _result(execution_kind="limit", levels=(_level("entry"), _level("entry")))
    placed = _result(
        execution_kind="limit", levels=(_level("entry"), _level("placed entry"))
    )
    market = _result(execution_kind="market", levels=(_level("entry"), _level("entry")))
    assert wire_support(one) == ("limit orders",)
    assert wire_support(two) == ("limit orders", "single price slot")
    assert wire_support(placed) == ("limit orders", "single price slot")
    assert wire_support(market) == ()


def test_several_marks_come_back_in_fixed_order() -> None:
    result = _result(
        size=Decimal("2"),
        execution_kind="limit",
        stop=_stop("triggered"),
        levels=(_level("entry"), _level("entry")),
    )
    assert wire_support(result) == (
        "size override",
        "candle-close stop",
        "limit orders",
        "single price slot",
    )
    both = _result(action_class="breakeven suppression", stop=_stop("none"))
    assert wire_support(both) == ("breakeven suppression", "deal without a stop")


def test_plain_market_entry_has_no_marks() -> None:
    assert wire_support(_result()) == ()
    assert _parsed(_result())["wire_support"] == []


def test_decimal_keeps_trailing_zero() -> None:
    line = _parsed(_result(levels=(_level(price="0.13070"),)))
    assert line["levels"][0]["price"] == "0.13070"


def test_decimal_prints_without_exponent() -> None:
    line = _parsed(_result(size=Decimal("1E+1"), levels=(_level(price="1E+1"),)))
    assert line["size"] == "10"
    assert line["levels"][0]["price"] == "10"
    assert "E" not in serialize(_result(size=Decimal("1E+1")))


def test_share_prints_as_exact_fraction() -> None:
    levels = (
        Level("take", Decimal("1.5"), Fraction(1, 3), "position"),
        Level("take", Decimal("2"), Fraction(1), "remainder"),
    )
    line = _parsed(_result(levels=levels))
    assert [item["share"] for item in line["levels"]] == ["1/3", "1"]
    assert [item["share_base"] for item in line["levels"]] == [
        "position",
        "remainder",
    ]


def test_absent_values_print_null() -> None:
    line = _parsed(_result(levels=(_level(price=None),), stop=_stop("none")))
    assert line["levels"][0] == {
        "role": "entry",
        "price": None,
        "share": None,
        "share_base": None,
    }
    assert line["stop"] == {"kind": "none", "timeframe": None, "level": None}
    assert line["size"] is None


def test_stop_and_uncertainty_print_their_text() -> None:
    result = _result(
        stop=Stop("triggered", "1h", Decimal("0.5000")),
        uncertainty=(Uncertainty("size", "no size stated"),),
    )
    line = _parsed(result)
    assert line["stop"] == {"kind": "triggered", "timeframe": "1h", "level": "0.5000"}
    assert line["uncertainty"] == [{"element": "size", "reason": "no size stated"}]


def test_time_keeps_original_offset() -> None:
    assert _parsed(_result())["time"] == "2026-01-05T20:21:32+06:00"
    assert _parsed(_outcome())["time"] == "2026-01-05T20:21:32+06:00"


def test_bulk_result_has_null_deal_and_lists_tags() -> None:
    line = _parsed(_result(deal=None, deals=("a_l_1", "b_s_2")))
    assert line["deal"] is None
    assert line["deals"] == ["a_l_1", "b_s_2"]


def test_outcome_prints_reason_category_and_deals() -> None:
    line = _parsed(_outcome(reason="unresolved deal", deals=("a_l_1", "b_s_2")))
    assert line["type"] == "outcome"
    assert line["kind"] == "no signal"
    assert line["reason_category"] == "unresolved deal"
    assert line["deals"] == ["a_l_1", "b_s_2"]
    assert _parsed(_outcome())["deals"] == []


def test_line_has_no_newline_and_keeps_key_order() -> None:
    result_line = serialize(_result())
    outcome_line = serialize(_outcome())
    assert "\n" not in result_line
    assert "\n" not in outcome_line
    assert list(json.loads(result_line)) == RESULT_KEYS
    assert list(json.loads(outcome_line)) == OUTCOME_KEYS


def test_no_json_number_where_a_decimal_is_expected() -> None:
    def refuse(text: str) -> float:
        raise AssertionError(f"decimal printed as a JSON number: {text}")

    result = _result(
        size=Decimal("1.50"),
        levels=(Level("entry", Decimal("706.70"), Fraction(1, 2), "size"),),
        stop=Stop("triggered", "1h", Decimal("0.13070")),
    )
    parsed = json.loads(serialize(result), parse_float=refuse)
    assert parsed["size"] == "1.50"
    assert parsed["levels"][0]["price"] == "706.70"
    assert parsed["levels"][0]["share"] == "1/2"
    assert parsed["stop"]["level"] == "0.13070"
