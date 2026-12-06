"""Label text as a price: what a recogniser reads on a label box, parsed strictly.

Bybit writes an axis label as digits with ``.`` for decimals and ``,`` for thousands
(``71,560.0``, ``0.006244``, ``12.160``); a countdown is ``HH:MM:SS``. The parser accepts one
decimal number in that form and nothing else: a countdown, a letter, a second number or a
malformed grouping is not a price and yields ``None``. The reader marks a label whose two
passes do not both parse to the same number as doubted; it never repairs a reading.
"""

import re
from decimal import Decimal, InvalidOperation

from analyst.domain.format import parse_decimal

__all__ = ["countdown_in", "parse_price", "same_price"]

_PRICE = re.compile(r"(?P<whole>\d{1,3}(?:,\d{3})+|\d+)(?:\.(?P<part>\d+))?")
_COUNTDOWN = re.compile(r"\d{1,2}:\d{2}:\d{2}")


def parse_price(text: str) -> str | None:
    """The decimal string a label's text names, or ``None`` when it names none.

    Thousands separators come out (``"71,560.0"`` → ``"71560.0"``); the decimal places stay as
    written, since they are the instrument's own precision. Surrounding space is ignored;
    anything else inside the text — a second number, a currency sign, a letter — rejects it,
    and so does a number that is not a positive price the contract can carry (``"0.00"``).
    """
    match = _PRICE.fullmatch(text.strip())
    if match is None:
        return None
    whole = match.group("whole").replace(",", "")
    price = f"{whole}.{match.group('part')}" if match.group("part") is not None else whole
    try:
        parse_decimal(price)
    except ValueError:
        return None
    return price


def same_price(first: str | None, second: str | None) -> bool:
    """Whether two parsed readings name the same number (``"71560.0"`` and ``"71560"`` agree)."""
    if first is None or second is None:
        return False
    try:
        return Decimal(first) == Decimal(second)
    except InvalidOperation:
        return False


def countdown_in(text: str) -> bool:
    """Whether a text carries a ``HH:MM:SS`` countdown, with an ``O`` read for a zero tolerated."""
    return _COUNTDOWN.search(text.replace("O", "0").replace("o", "0")) is not None
