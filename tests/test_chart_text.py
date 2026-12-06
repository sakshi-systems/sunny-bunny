"""Label text parsed to a price: the strict grammar, the countdown, and two readings agreeing."""

import pytest

from analyst.adapters.ocr.text import countdown_in, parse_price, same_price


@pytest.mark.parametrize(
    ("text", "price"),
    [
        ("71,560.0", "71560.0"),
        ("84,090.0", "84090.0"),
        ("0.006244", "0.006244"),
        ("12.160", "12.160"),
        ("106.80", "106.80"),
        ("71560", "71560"),
        ("1,234,567.89", "1234567.89"),
        (" 0.30450 ", "0.30450"),
    ],
)
def test_a_label_with_thousands_separators_and_decimals_parses(text: str, price: str) -> None:
    assert parse_price(text) == price


@pytest.mark.parametrize(
    "text",
    [
        "09:39:12",
        "06:30:09",
        "71,56",
        "12,16.0",
        "0.00",
        "12.160$",
        "O.006244",
        "12.160 16.380",
        "",
        "  ",
        "-12.160",
        "12.160.0",
        "1e5",
    ],
)
def test_anything_but_one_decimal_price_is_rejected(text: str) -> None:
    assert parse_price(text) is None


def test_a_countdown_is_recognised_with_an_o_read_for_a_zero() -> None:
    assert countdown_in("09:39:12")
    assert countdown_in("O6:30:09")
    assert countdown_in("price 11:17:36")
    assert not countdown_in("71560.0")
    assert not countdown_in("71:56")


def test_two_readings_agree_on_the_number_not_the_text() -> None:
    assert same_price("71560.0", "71560")
    assert same_price("0.006244", "0.006244")
    assert not same_price("71560.0", "71580.0")
    assert not same_price("71560.0", None)
    assert not same_price(None, None)
