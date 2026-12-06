"""Exact arithmetic on the contract's decimal strings and fractions.

Prices and sizes travel as decimal strings and shares as ``"2/3"``-style fraction strings; inside
the domain every quantity is a :class:`fractions.Fraction`, so no exit percentage, remainder or
size split is ever rounded before it is serialised. Serialisation uses the representative cases'
formats: a fraction is written in lowest terms (``"3/2"``, ``"1"``), a quantity as a decimal
rounded half up to four places with trailing zeros dropped (``"0.6667"``, ``"0.255"``, ``"1.5"``).
"""

from decimal import ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction

DECIMAL_PLACES = 4


def parse_fraction(text: str) -> Fraction:
    """``"2/3"``, ``"17/100"``, ``"1"`` or ``"1.5"`` as an exact fraction; rejects the non-positive."""
    try:
        value = Fraction(text.strip())
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"not a fraction: {text!r}") from exc
    if value <= 0:
        raise ValueError(f"fraction must be positive: {text!r}")
    return value


def parse_decimal(text: str) -> Fraction:
    """A decimal string (``"0.006244"``, ``"1.5"``) as an exact fraction; rejects the non-positive."""
    try:
        value = Fraction(Decimal(text.strip()))
    except (ValueError, ArithmeticError) as exc:
        raise ValueError(f"not a decimal: {text!r}") from exc
    if value <= 0:
        raise ValueError(f"decimal must be positive: {text!r}")
    return value


def format_fraction(value: Fraction) -> str:
    """``Fraction(3, 2)`` as ``"3/2"`` and ``Fraction(1)`` as ``"1"``."""
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def format_decimal(value: Fraction, places: int = DECIMAL_PLACES) -> str:
    """A fraction as a decimal string rounded half up to ``places``, trailing zeros dropped.

    ``2/3`` is ``"0.6667"``, ``51/200`` is ``"0.255"``, ``3/2`` is ``"1.5"`` and zero is ``"0"``.
    """
    quantum = Decimal(1).scaleb(-places)
    with localcontext() as context:
        context.prec = 60
        context.rounding = ROUND_HALF_UP
        rounded = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(quantum)
    text = format(rounded.normalize(), "f")
    return "0" if text in {"-0", "-"} else text
