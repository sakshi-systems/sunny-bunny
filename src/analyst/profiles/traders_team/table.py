import re
from dataclasses import dataclass, field
from typing import Literal

from analyst.domain.signals import ReasonCategory

RowRole = Literal["action", "qualifier", "outcome", "remark"]
RowReference = Literal["tag", "listed tags", "reply", "bulk", "none"]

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
    "TF": r"(?P<TF>\d+[A-Za-z])",
    "k": r"(?P<k>\d+)",
}

_SLOT_TOKEN = re.compile(r"⟨[^⟩]*⟩")
_YO_LETTERS = frozenset("еёЕЁ")


def compile_wording(wording: str) -> re.Pattern[str]:
    """Compile a docs wording into a whole-word, case-blind pattern.

    A run of separators matches one or more separators, a slot is a named
    group holding only its value, and «е» and «ё» are equal.
    """
    parts: list[str] = []
    position = 0
    length = len(wording)
    while position < length:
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
class Row:
    wording: str
    pattern: re.Pattern[str] = field(init=False, repr=False, compare=False)
    role: RowRole
    reference: RowReference
    reason: ReasonCategory | None = None

    def __post_init__(self) -> None:
        if (self.role == "outcome") != (self.reason is not None):
            raise ValueError(
                f"Row {self.wording!r}: a reason is required on an outcome row "
                "and only there"
            )
        object.__setattr__(self, "pattern", compile_wording(self.wording))
