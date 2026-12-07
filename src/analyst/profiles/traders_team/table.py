import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from decimal import Decimal
from typing import Literal

from analyst.domain.channel import BulkReference, FactStop
from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    Level,
    ReasonCategory,
    Uncertainty,
    UncertaintyElement,
)

RowRole = Literal["action", "qualifier", "outcome", "remark"]
RowReference = Literal["tag", "listed tags", "reply", "bulk", "none"]
EntryColour = Literal["purple", "cyan", "yellow"]

# Emoji and pictographic marks that count as separators: the main emoji planes,
# dingbats and miscellaneous symbols, arrows, technical and symbol blocks, and
# the marks that decorate an emoji (keycap, variation selector, joiner).
_EMOJI = (
    "\U0001f000-\U0001faff"
    "\u2600-\u27bf"
    "\u2190-\u21ff"
    "\u2300-\u23ff"
    "\u2b00-\u2bff"
    "\u203c\u2049"
    "\u20e3\ufe0f\u200d"
)
_SEPARATOR_CLASS = r'[\s,:()~«»"*•' + _EMOJI + "]"
_SEPARATOR_CHAR = re.compile(_SEPARATOR_CLASS)
_SEPARATOR_RUN = _SEPARATOR_CLASS + "+"

_NUMBER = r"\d+(?:[.,]\d+)?"
_SLOTS: dict[str, str] = {
    "N": r"(?P<N>\d+)",
    "M": r"(?P<M>\d+)",
    "P": r"(?P<P>\d+)",
    "price": rf"\$?(?P<price>{_NUMBER})\$?",
    "TICKER": r"(?P<TICKER>[0-9A-Za-z]+)",
    # One or more tickers, separated by a comma or by the whole word «и».
    "TICKERS": (
        r"(?P<TICKERS>[0-9A-Za-z]+(?:\s*,\s*[0-9A-Za-z]+|\s+и\s+[0-9A-Za-z]+)*)"
    ),
    "TF": r"(?P<TF>\d+[A-Za-z])",
    "k": r"(?P<k>\d+)",
}


def price(slots: Mapping[str, str]) -> Decimal:
    """The ⟨price⟩ slot as a number; the slot's comma is a decimal point."""
    return Decimal(slots["price"].replace(",", "."))


_TICKER_SEPARATOR = re.compile(r"\s*,\s*|\s+и\s+", re.IGNORECASE)


def tickers(slots: Mapping[str, str]) -> tuple[str, ...]:
    """The ⟨TICKERS⟩ slot as uppercase tickers in the order written.

    The split is case-blind like the pattern that matched the slot, so «BTC И ETH»
    is two tickers.
    """
    parts = (part.strip() for part in _TICKER_SEPARATOR.split(slots["TICKERS"]))
    return tuple(part.upper() for part in parts if part)


_SLOT_TOKEN = re.compile(r"⟨[^⟩]*⟩")
_YO_LETTERS = frozenset("еёЕЁ")
# A whole word of a wording and the pattern that reads it: the owner's terms
# «СЛ» and «ГП» stand for «стоп» and «БУ».
_WORD_ALIASES: dict[str, str] = {
    "стоп": "(?:стоп|СЛ)",
    "бу": "(?:БУ|ГП)",
}


def compile_wording(wording: str) -> re.Pattern[str]:
    """Compile a docs wording into a whole-word, case-blind pattern.

    A run of separators matches one or more separators, a slot is a named
    group holding only its value, «е» and «ё» are equal, and a whole word
    «стоп» or «БУ» also reads as its owner's term.
    """
    parts: list[str] = []
    position = 0
    length = len(wording)
    while position < length:
        alias_end = _word_alias_end(wording, position)
        if alias_end is not None:
            parts.append(_WORD_ALIASES[wording[position:alias_end].lower()])
            position = alias_end
            continue
        slot = _SLOT_TOKEN.match(wording, position)
        if slot is not None:
            name = slot.group()[1:-1]
            if name not in _SLOTS:
                raise ValueError(f"Unknown slot {slot.group()!r} in wording {wording!r}")
            parts.append(_SLOTS[name])
            position = slot.end()
            continue
        if _is_separator(wording, position):
            while position < length and _is_separator(wording, position):
                position += 1
            parts.append(_SEPARATOR_RUN)
            continue
        char = wording[position]
        parts.append("[её]" if char in _YO_LETTERS else re.escape(char))
        position += 1
    return re.compile(r"(?<!\w)" + "".join(parts) + r"(?!\w)", re.IGNORECASE)


def _word_alias_end(wording: str, position: int) -> int | None:
    """The end of the aliased whole word starting at the position, if one does."""
    if position > 0 and _is_word_char(wording[position - 1]):
        return None
    for word in _WORD_ALIASES:
        end = position + len(word)
        if wording[position:end].lower() == word and (
            end == len(wording) or not _is_word_char(wording[end])
        ):
            return end
    return None


def _is_word_char(char: str) -> bool:
    return char.isalnum() or char == "_"


def _is_separator(wording: str, position: int) -> bool:
    char = wording[position]
    if char == "," and _between_digits(wording, position):
        return False
    return _SEPARATOR_CHAR.fullmatch(char) is not None


def _between_digits(wording: str, position: int) -> bool:
    return (
        0 < position < len(wording) - 1
        and wording[position - 1].isdigit()
        and wording[position + 1].isdigit()
    )


@dataclass(frozen=True, slots=True)
class Elements:
    """The elements of a fact that a wording states, before the reader adds the rest."""

    action_class: ActionClass
    execution_kind: ExecutionKind | None
    levels: tuple[Level, ...]
    size: Decimal | None
    stop: FactStop | None
    gaps: tuple[Uncertainty, ...]
    # A timeframe the wording itself states; an entry without one takes the pin's.
    timeframe: str | None = None
    # The colour whose chart tags are the entry levels; purple unless the text names one.
    entry_colour: EntryColour = "purple"
    # The deal states entry levels only, so the chart's take tags are not read.
    entry_only: bool = False
    # The wording names the deal's last take, so the farthest green tag is read whatever
    # their number.
    last_take: bool = False


def with_gap(elements: Elements, gap: Uncertainty) -> Elements:
    """Give the gap's element this reason, replacing the gap already on it."""
    if any(existing.element == gap.element for existing in elements.gaps):
        gaps = tuple(
            gap if existing.element == gap.element else existing
            for existing in elements.gaps
        )
    else:
        gaps = (*elements.gaps, gap)
    return replace(elements, gaps=gaps)


def without_gap(elements: Elements, element: UncertaintyElement) -> Elements:
    """The elements with any gap on this element removed."""
    return replace(
        elements,
        gaps=tuple(gap for gap in elements.gaps if gap.element != element),
    )


@dataclass(frozen=True, slots=True)
class Row:
    wording: str
    pattern: re.Pattern[str] = field(init=False, repr=False, compare=False)
    role: RowRole
    reference: RowReference
    reason: ReasonCategory | None = None
    # An action row's build turns the slot values of a match into its elements.
    build: Callable[[Mapping[str, str]], Elements] | None = None
    # A qualifier row's effect changes the elements of the row it reaches.
    effect: Callable[[Elements, Mapping[str, str]], Elements] | None = None
    requires_pin: bool = False
    # The selector a row with reference "bulk" states, built from the slot values of
    # each match: a row that names the tickers it excepts states them per match.
    bulk: Callable[[Mapping[str, str]], BulkReference] | None = None
    # Slot text appended to the wording when the pattern is compiled; the wording
    # itself stays the docs string.
    trailing: str = ""
    # Pairs of an alias wording and the slot values the alias states.
    aliases: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = ()
    alias_patterns: tuple[re.Pattern[str], ...] = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if (self.role == "outcome") != (self.reason is not None):
            raise ValueError(
                f"Row {self.wording!r}: a reason is required on an outcome row "
                "and only there"
            )
        if self.role == "action" and (self.build is None or self.effect is not None):
            raise ValueError(
                f"Row {self.wording!r}: an action row needs a build and no effect"
            )
        if (self.role == "action" and self.reference == "bulk") != (
            self.bulk is not None
        ):
            raise ValueError(
                f"Row {self.wording!r}: a bulk action row needs its selector "
                "builder, and only it"
            )
        if self.role == "qualifier" and (self.effect is None or self.build is not None):
            raise ValueError(
                f"Row {self.wording!r}: a qualifier row needs an effect and no build"
            )
        if self.role in ("outcome", "remark") and (
            self.build is not None or self.effect is not None
        ):
            raise ValueError(
                f"Row {self.wording!r}: a {self.role} row has neither build nor effect"
            )
        object.__setattr__(
            self, "pattern", compile_wording(self.wording + self.trailing)
        )
        object.__setattr__(
            self,
            "alias_patterns",
            tuple(compile_wording(alias) for alias, _ in self.aliases),
        )
