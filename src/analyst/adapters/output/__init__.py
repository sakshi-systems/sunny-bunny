"""Wire output adapter: ``MessageResult`` → JSON-lines dicts (007 Part D)."""

from __future__ import annotations

from analyst.adapters.output.matrix import (
    MATRIX,
    MatrixRow,
    WireSupport,
    classify,
    wire_notes,
)
from analyst.adapters.output.serialize import serialize

__all__ = [
    "MATRIX",
    "MatrixRow",
    "WireSupport",
    "classify",
    "serialize",
    "wire_notes",
]
