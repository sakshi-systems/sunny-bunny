"""Compares a case message's compared fields with the product's printed lines."""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import cast

from profile_oracle import CASES

Level = tuple[str, Decimal | None, Fraction | None, str | None]
Stop = tuple[str, str | None, Decimal | None]


@dataclass(frozen=True, slots=True)
class CaseFile:
    """One case file: its name and its messages' raw expected objects, in order."""

    name: str
    messages: tuple[tuple[int, dict[str, object]], ...]


def _obj(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected an object")
    return cast("dict[str, object]", value)


def _items(value: object, where: str) -> list[object]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{where}: expected a list")
    return cast("list[object]", value)


def _text(value: object, where: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{where}: expected a string")
    return value


def _decimal(value: object, where: str) -> Decimal | None:
    text = _text(value, where)
    return None if text is None else Decimal(text)


def _fraction(value: object, where: str) -> Fraction | None:
    text = _text(value, where)
    return None if text is None else Fraction(text)


def is_unchecked(expected: dict[str, object]) -> bool:
    return expected.get("unchecked") is True


def read_case_files() -> tuple[CaseFile, ...]:
    files: list[CaseFile] = []
    for path in sorted(CASES.glob("*.json")):
        raw = _obj(json.loads(path.read_text(encoding="utf-8")), path.name)
        messages: list[tuple[int, dict[str, object]]] = []
        for entry in _items(raw.get("messages"), path.name):
            item = _obj(entry, path.name)
            message_id = item.get("id")
            if not isinstance(message_id, int):
                raise ValueError(f"{path.name}: a message has no integer id")
            messages.append((message_id, _obj(item.get("expected"), path.name)))
        files.append(CaseFile(path.name, tuple(messages)))
    return tuple(files)


def parse_lines(lines: Iterable[str]) -> dict[int, list[dict[str, object]]]:
    """Decode printed JSON lines and group them by message id, keeping order."""
    grouped: dict[int, list[dict[str, object]]] = {}
    for line in lines:
        entry = _obj(json.loads(line), "printed line")
        message_id = entry.get("message_id")
        if not isinstance(message_id, int):
            raise ValueError("printed line has no integer message_id")
        grouped.setdefault(message_id, []).append(entry)
    return grouped


def _levels(raw: object, where: str) -> list[Level]:
    found: list[Level] = []
    for entry in _items(raw, where):
        item = _obj(entry, where)
        role = _text(item.get("role"), where)
        if role is None:
            raise ValueError(f"{where}: a level has no role")
        found.append(
            (
                role,
                _decimal(item.get("price"), where),
                _fraction(item.get("share"), where),
                _text(item.get("share_base"), where),
            )
        )
    return found


def _stop(raw: object, where: str) -> Stop | None:
    if raw is None:
        return None
    item = _obj(raw, where)
    kind = _text(item.get("kind"), where)
    if kind is None:
        raise ValueError(f"{where}: a stop has no kind")
    return (
        kind,
        _text(item.get("timeframe"), where),
        _decimal(item.get("level"), where),
    )


def _elements(raw: object, where: str) -> set[str]:
    found: set[str] = set()
    for entry in _items(raw, where):
        element = _text(_obj(entry, where).get("element"), where)
        if element is not None:
            found.add(element)
    return found


def _names(raw: object, where: str) -> set[str]:
    return {name for entry in _items(raw, where) if (name := _text(entry, where))}


def _result_differences(
    expected: dict[str, object], printed: dict[str, object], index: int
) -> dict[str, str]:
    where = f"result {index}"
    marks = _obj(expected.get("marks", {}), where)
    pairs: list[tuple[str, object, object]] = [
        ("action_class", expected.get("action_class"), printed.get("action_class"))
    ]
    if "deal" in expected:
        pairs.append(("deal", expected["deal"], printed.get("deal")))
    pairs += [
        (
            "levels",
            _levels(expected.get("levels"), where),
            _levels(printed.get("levels"), where),
        ),
        (
            "execution_kind",
            _text(expected.get("execution_kind"), where),
            _text(printed.get("execution_kind"), where),
        ),
        ("stop", _stop(expected.get("stop"), where), _stop(printed.get("stop"), where)),
        (
            "size",
            _decimal(expected.get("size"), where),
            _decimal(printed.get("size"), where),
        ),
        (
            "uncertainty",
            _elements(marks.get("uncertainty"), where),
            _elements(printed.get("uncertainty"), where),
        ),
        (
            "wire_support",
            _names(marks.get("wire_support"), where),
            _names(printed.get("wire_support"), where),
        ),
    ]
    return {
        field: f"{where}: expected {want!r}, printed {got!r}"
        for field, want, got in pairs
        if want != got
    }


def compare_printed(
    expected: dict[str, object], lines: Sequence[dict[str, object]]
) -> dict[str, str]:
    """Return {field: detail} for every compared field the printed lines differ on."""
    if is_unchecked(expected):
        raise ValueError("an unchecked message is never compared")
    outcome = expected.get("outcome")
    if outcome == "signal":
        wanted = _items(expected.get("results"), "results")
        types = [line.get("type") for line in lines]
        if len(lines) != len(wanted) or any(kind != "result" for kind in types):
            return {
                "outcome": (
                    f"expected {len(wanted)} result lines, printed line types {types!r}"
                )
            }
        differences: dict[str, str] = {}
        for index, (want, line) in enumerate(zip(wanted, lines, strict=True)):
            for field, detail in _result_differences(
                _obj(want, f"result {index}"), line, index
            ).items():
                differences[field] = (
                    f"{differences[field]}; {detail}" if field in differences else detail
                )
        return differences
    if outcome in ("no signal", "not processed"):
        if len(lines) != 1 or lines[0].get("type") != "outcome":
            return {
                "outcome": (
                    f"expected one outcome line, printed line types "
                    f"{[line.get('type') for line in lines]!r}"
                )
            }
        line = lines[0]
        pairs: list[tuple[str, object, object]] = [
            ("outcome", outcome, line.get("kind")),
            ("reason_category", expected.get("reason_category"), line.get("reason_category")),
            ("deals", _items(expected.get("deals"), "deals"), _items(line.get("deals"), "deals")),
        ]
        return {
            field: f"expected {want!r}, printed {got!r}"
            for field, want, got in pairs
            if want != got
        }
    raise ValueError(f"unknown outcome {outcome!r}")
