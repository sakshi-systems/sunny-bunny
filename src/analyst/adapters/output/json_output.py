"""The shared result form as JSON: one object per line, or one array.

A result is written exactly as :meth:`~analyst.domain.signals.results.Result.to_dict` gives it:
flags, the ``wire`` support mark with its notes and the deal's state ``after`` are included, and
nothing is added before or changed after. The adapter serves every profile because it consumes
only the shared result; the wire mark a result carries is printed as is, never resolved into
broker or core shapes, and no transport lives here.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TextIO

from analyst.domain.signals.results import Result

__all__ = ["result_to_json", "write_json_array", "write_json_lines"]


def result_to_json(result: Result) -> str:
    """One result as JSON text without a trailing newline: ``to_dict()`` verbatim, non-ASCII kept."""
    return json.dumps(result.to_dict(), ensure_ascii=False)


def write_json_lines(results: Iterable[Result], stream: TextIO) -> int:
    """Writes one JSON object per line, in the given order; returns how many results were written."""
    count = 0
    for result in results:
        stream.write(result_to_json(result) + "\n")
        count += 1
    return count


def write_json_array(results: Iterable[Result], stream: TextIO) -> int:
    """Writes every result as one indented JSON array, in the given order; returns the count."""
    records = [result.to_dict() for result in results]
    json.dump(records, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
    return len(records)
