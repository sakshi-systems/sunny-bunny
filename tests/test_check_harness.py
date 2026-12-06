"""The case harness's comparison on synthetic result pairs.

The harness is lab-owned under ``reference/`` and reads the cases file, which the product tests
never read; this module loads only the harness's code by path, so the comparator tested here is
the one the harness runs, and no reference data enters the product suite.
"""

import importlib.util
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol, cast

HARNESS = Path(__file__).resolve().parent.parent / "reference" / "telegram-signals" / "expectations" / "check.py"
Json = dict[str, Any] | list[Any] | str | int | float | bool | None


class Difference(Protocol):
    path: str
    expected: object
    actual: object


Comparator = Callable[[Json, Json], list[Difference]]


def comparator() -> Comparator:
    spec = importlib.util.spec_from_file_location("case_check", HARNESS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return cast(Comparator, module.subset_differences)


def paths(compare: Comparator, expected: Json, actual: Json) -> list[str]:
    return [difference.path for difference in compare(expected, actual)]


def test_a_subset_passes_when_every_listed_field_matches_and_unlisted_fields_are_free() -> None:
    compare = comparator()
    actual: Json = {
        "kind": "exit",
        "deal": "btc_l_22",
        "side": "long",
        "ticker": "BTC",
        "share": {"basis": "original", "fraction": "2/3"},
        "after": {"status": "open", "remaining": "0.3333", "accumulated_size": "1"},
        "flags": [],
    }

    assert compare({"kind": "exit", "deal": "btc_l_22"}, actual) == []
    assert compare({"share": {"fraction": "2/3"}, "after": {"remaining": "0.3333"}}, actual) == []


def test_a_differing_field_is_reported_with_its_path_and_both_values() -> None:
    compare = comparator()
    differences = compare(
        {"levels": [{"price": "0.006244", "source": "chart"}], "after": {"remaining": "1"}},
        {"levels": [{"price": None, "source": "chart"}], "after": {"remaining": "0.5"}},
    )

    assert [(d.path, d.expected, d.actual) for d in differences] == [
        ("levels[0].price", "0.006244", None),
        ("after.remaining", "1", "0.5"),
    ]
    assert str(differences[0]) == "levels[0].price: expected '0.006244', got None"


def test_a_missing_field_is_reported_as_missing() -> None:
    compare = comparator()

    differences = compare({"stop": {"kind": "candle_close"}}, {"kind": "entry"})

    assert [(d.path, d.expected, d.actual) for d in differences] == [("stop", {"kind": "candle_close"}, "<missing>")]


def test_lists_compare_in_order_and_by_length() -> None:
    compare = comparator()

    assert paths(compare, {"flags": ["U-TAG-REUSE", "U-LEVEL-ON-CHART"]}, {"flags": ["U-LEVEL-ON-CHART", "U-TAG-REUSE"]}) == [
        "flags[0]",
        "flags[1]",
    ]
    assert compare({"flags": ["U-TAG-REUSE"]}, {"flags": ["U-TAG-REUSE", "U-LEVEL-ON-CHART"]})[0].actual == "a list of 2 items"
    assert compare({"levels": [{"price": "1"}, {"price": "2"}]}, {"levels": [{"price": "1"}]})[0].expected == "a list of 2 items"


def test_null_must_equal_null() -> None:
    compare = comparator()

    assert compare({"price": None, "stop": {"price": None}}, {"price": None, "stop": {"price": None}}) == []
    assert paths(compare, {"price": None}, {"price": "0.006244"}) == ["price"]
    assert paths(compare, {"price": "0.006244"}, {"price": None}) == ["price"]
    assert paths(compare, {"takes": [None]}, {"takes": ["0.008815"]}) == ["takes[0]"]


def test_a_scalar_where_a_container_was_expected_is_one_difference() -> None:
    compare = comparator()

    assert paths(compare, {"levels": [{"price": "1"}]}, {"levels": None}) == ["levels"]
    assert paths(compare, {"after": {"remaining": "1"}}, {"after": "open"}) == ["after"]
    assert paths(compare, {"flags": []}, {"flags": ()}) == ["flags"]


def test_booleans_and_numbers_match_only_in_kind() -> None:
    compare = comparator()

    assert compare({"bulk": True}, {"bulk": True}) == []
    assert paths(compare, {"bulk": True}, {"bulk": 1}) == ["bulk"]
    assert paths(compare, {"amends": 8702}, {"amends": 8702.0}) == ["amends"]
    assert compare({"remaining": "0.3333"}, {"remaining": "0.3333"}) == []
