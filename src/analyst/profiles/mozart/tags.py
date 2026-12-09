"""The deal tag (O1, O5, FACT-13): ``#<ticker>_<l|s>_<n>``.

``_l_`` is a long, ``_s_`` a short (O5); the number is the deal's own and never parsed. Single- and
double-letter tickers are valid (O1: ``#h_l_1`` is H, ``#at_l_1`` is AT). The tag is the lower-case
symbol: ``1000PEPE`` ↔ ``1000pepe``; a symbol that carries its quote as a suffix loses it
(``XCUUSD`` ↔ ``xcu``, the rule recorded in ``TAG_SYMBOLS``). The reverse direction — the symbol of a
tag whose announce the text does not carry — is the token upper-cased, with the same table applied
(FACT-13: when no announce is in the window the symbol is the tag's own token, upper-cased).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from analyst.domain.signals.vocabulary import Side

TAG = re.compile(r"#(?P<token>[a-z0-9]+)_(?P<side>[ls])_(?P<number>\d+)\b", flags=re.IGNORECASE)

# The tag tokens whose symbol is not the upper-cased token: a commodity quoted in USD on one
# exchange writes its quote into the symbol (message 8893: «Медь (XCUUSD)» → #xcu_l_1).
TAG_SYMBOLS: dict[str, str] = {"xcu": "XCUUSD"}
_QUOTE_SUFFIX = "usd"


@dataclass(frozen=True)
class Tag:
    """One deal tag as the channel writes it (``text``); ``deal`` is the fact's deal id — the tag
    normalized: lower-case token, the side's letter, the number (O1's normalization, so a tag the channel
    writes in mixed case is still one ledger deal)."""

    token: str
    side: Side
    number: int
    text: str

    @property
    def deal(self) -> str:
        return f"{self.token}_{'l' if self.side == 'long' else 's'}_{self.number}"

    @property
    def symbol(self) -> str:
        return symbol_of(self.token)


def parse_tag(text: str) -> Tag | None:
    """The one tag ``text`` consists of, or ``None``."""
    match = TAG.fullmatch(text.strip())
    return None if match is None else _tag(match)


def find_tags(text: str) -> tuple[Tag, ...]:
    """Every tag in the text, in writing order."""
    return tuple(_tag(match) for match in TAG.finditer(text))


def _tag(match: re.Match[str]) -> Tag:
    return Tag(
        token=match.group("token").lower(),
        side="long" if match.group("side").lower() == "l" else "short",
        number=int(match.group("number")),
        text=match.group(0),
    )


def tag_token(symbol: str) -> str:
    """The tag token of an announce's symbol: lower-case, minus a quote suffix (``XCUUSD`` → ``xcu``)."""
    token = symbol.lower()
    if len(token) > len(_QUOTE_SUFFIX) + 1 and token.endswith(_QUOTE_SUFFIX):
        token = token[: -len(_QUOTE_SUFFIX)]
    for known, known_symbol in TAG_SYMBOLS.items():
        if known_symbol.lower() == symbol.lower():
            return known
    return token


def symbol_of(token: str) -> str:
    """The symbol of a tag token when the text carries no announce (FACT-13)."""
    return TAG_SYMBOLS.get(token.lower(), token.upper())


__all__ = ["TAG", "TAG_SYMBOLS", "Tag", "find_tags", "parse_tag", "symbol_of", "tag_token"]
