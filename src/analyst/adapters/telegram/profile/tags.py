"""Deal tags and the 📌 header: the channel's identity and instrument grammar.

A deal is identified by its hashtag ``#<ticker>_<l|s>_<n>``: ``_l_`` is a long, ``_s_`` a
short (O5), and single- and double-letter tickers are valid instruments (O1). The 📌 header
names the instrument, ``TICKER / QUOTE - TF`` or ``Name (TICKER) - TF``, and the timeframe;
the display name settles the asset class (a metal or oil is a commodity, a Russian name a
stock, anything else crypto). Standard library only.
"""

import re
from dataclasses import dataclass

from analyst.domain.channel.facts import Instrument
from analyst.domain.vocabulary import AssetClass, Side

__all__ = ["Tag", "Header", "asset_class_of", "read_header", "tags_in"]


@dataclass(frozen=True, slots=True)
class Tag:
    """One deal hashtag: the deal's id as the contract carries it, its ticker as written, its side."""

    deal_id: str
    ticker: str
    side: Side


@dataclass(frozen=True, slots=True)
class Header:
    """What a 📌 header settles of the instrument; ``None`` for what it does not name."""

    ticker: str | None = None
    quote: str | None = None
    display: str | None = None
    timeframe: str | None = None


_TAG = re.compile(r"(?<![\w#])#(?P<ticker>[A-Za-z0-9]+)_(?P<side>[ls])_(?P<number>\d+)(?!\d)")
_TIMEFRAME = r"(?P<timeframe>[1-9]\d?[HDWM])(?![A-Za-z])"
_HEADER_TICKER = re.compile(r"^📌\s*(?P<ticker>[A-Za-z0-9]+)\s*/\s*(?P<quote>[A-Za-z0-9]+)\s*-\s*" + _TIMEFRAME)
_HEADER_NAMED = re.compile(r"^📌\s*(?P<display>[^\n(]+?)\s*\((?P<symbol>[A-Za-z0-9]+)\)\s*-\s*" + _TIMEFRAME)
_HEADER_TIMEFRAME = re.compile(r"(?P<timeframe>[1-9]\d?[HDWM])\s*-\s*ТФ\b")
_HEADER_HEDGE_ONE = re.compile(r"\bхэдж-шорт\w*\s+по\s+(?P<ticker>[A-Z0-9]{2,10})\s+на\s+\d", re.IGNORECASE)
_COMMODITIES = frozenset({"Золото", "Серебро", "Медь", "Нефть", "Газ", "Брент", "Палладий", "Платина"})
_CYRILLIC = re.compile(r"[А-Яа-яЁё]")
_FUND = re.compile(r"\bРУ-?\s*фонда\b", re.IGNORECASE)


def tags_in(text: str) -> list[Tag]:
    """The deal tags of a text in order of appearance, each deal once."""
    tags: list[Tag] = []
    seen: set[str] = set()
    for match in _TAG.finditer(text):
        deal_id = match.group(0)[1:]
        if deal_id in seen:
            continue
        seen.add(deal_id)
        tags.append(
            Tag(
                deal_id=deal_id,
                ticker=match.group("ticker"),
                side="long" if match.group("side") == "l" else "short",
            )
        )
    return tags


def read_header(line: str, tag_ticker: str | None = None) -> Header:
    """The 📌 line as a header; a line that names no instrument gives an empty header.

    ``tag_ticker`` is the ticker of the tag the header announces, so a symbol that carries
    the quote (``Медь (XCUUSD)`` for ``#xcu_l_1``) is split into ticker and quote.
    """
    match = _HEADER_TICKER.match(line)
    if match is not None:
        return Header(ticker=match.group("ticker").upper(), quote=match.group("quote").upper(), timeframe=match.group("timeframe"))
    match = _HEADER_NAMED.match(line)
    if match is not None:
        symbol = match.group("symbol").upper()
        ticker, quote = _split_symbol(symbol, tag_ticker)
        return Header(ticker=ticker, quote=quote, display=match.group("display").strip(), timeframe=match.group("timeframe"))
    timeframe = _HEADER_TIMEFRAME.search(line)
    hedge = _HEADER_HEDGE_ONE.search(line)
    if not line.startswith("📌") and timeframe is None and hedge is None:
        return Header()
    return Header(
        ticker=hedge.group("ticker").upper() if hedge is not None else None,
        timeframe=timeframe.group("timeframe") if timeframe is not None else None,
    )


def _split_symbol(symbol: str, tag_ticker: str | None) -> tuple[str, str | None]:
    if tag_ticker is None or symbol == tag_ticker.upper():
        return symbol, None
    if len(tag_ticker) >= 2 and symbol.startswith(tag_ticker.upper()):
        return tag_ticker.upper(), symbol[len(tag_ticker) :]
    return symbol, None


def asset_class_of(display: str | None, body: str) -> AssetClass:
    """The asset class the display name settles, else the channel's default (crypto).

    A metal or oil in the display name is a commodity; any other Russian name, or a body that
    says the deal is on the Russian fund market (``РУ-фонда``), is a stock.
    """
    if display is not None:
        first = display.split()[0] if display.split() else ""
        if first.capitalize() in _COMMODITIES:
            return "commodity"
        if _CYRILLIC.search(display):
            return "stock"
    if _FUND.search(body):
        return "stock"
    return "crypto"


def header_instrument(header: Header, body: str) -> Instrument:
    """The header as a fact's instrument, with the asset class its display name settles."""
    return Instrument(
        ticker=header.ticker,
        quote=header.quote,
        display=header.display,
        timeframe=header.timeframe,
        asset_class=asset_class_of(header.display, body),
    )
