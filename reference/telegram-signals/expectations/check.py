"""Check the composed product against the representative cases.

Usage::

    uv run python reference/telegram-signals/expectations/check.py [--photos] [--only CASE_ID ...]

Lab-owned, under ``reference/``: this is the experiment's comparison, not a product module, and
nothing under ``src/`` imports it. It runs the composed path (``analyst.app.run_export``) over
the saved export the cases name and, for every case in ``cases.json``, compares the results of
the case's messages with the case's ``results`` as a subset match: every field the case lists
must be equal, list-valued fields compare in order, ``null`` must equal ``null``, and a field
the case does not name is free. It prints one line per case — ``PASS``, or ``FAIL`` with the
differing field path and both values (further differences on indented lines) — and a final
count, and exits 0 only when every checked case passes.

The cases are the task setter's: this script reports a disagreement and never amends a case.
Without ``--photos`` no chart is read, so a case resting on a chart-priced field fails on that
field alone; with ``--photos`` the configured OCR engine (``ANALYST_OCR_ENGINE``) reads them.
"""

import argparse
import json
import sys
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CASES_FILE = HERE / "cases.json"

Json = Mapping[str, Any] | list[Any] | str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class Difference:
    """One field the case names that the product's result does not carry with the same value."""

    path: str
    expected: Json
    actual: object

    def __str__(self) -> str:
        return f"{self.path}: expected {self.expected!r}, got {self.actual!r}"


def _equal(expected: Json, actual: object) -> bool:
    # ``True`` is not ``1`` and ``1`` is not ``1.0`` here: a case's literal must match in kind
    if isinstance(expected, bool) != isinstance(actual, bool):
        return False
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return type(expected) is type(actual) and expected == actual
    return expected == actual


def subset_differences(expected: Json, actual: Json, path: str = "") -> list[Difference]:
    """Every listed field of ``expected`` that ``actual`` does not carry with the same value.

    A mapping is compared key by key and only for the keys it names; a list is compared item by
    item in order and must be of the same length; a scalar must be equal, ``None`` to ``None``.
    The empty list means the subset check passes.
    """
    if isinstance(expected, Mapping):
        if not isinstance(actual, Mapping):
            return [Difference(path, expected, actual)]
        found: list[Difference] = []
        for key, value in expected.items():
            child = f"{path}.{key}" if path else str(key)
            if key not in actual:
                found.append(Difference(child, value, "<missing>"))
                continue
            found.extend(subset_differences(value, actual[key], child))
        return found
    if isinstance(expected, list):
        if not isinstance(actual, list):
            return [Difference(path, expected, actual)]
        if len(expected) != len(actual):
            return [Difference(path, f"a list of {len(expected)} items", f"a list of {len(actual)} items")]
        found = []
        for index, (want, have) in enumerate(zip(expected, actual, strict=True)):
            found.extend(subset_differences(want, have, f"{path}[{index}]"))
        return found
    return [] if _equal(expected, actual) else [Difference(path, expected, actual)]


def results_by_message(results: list[dict[str, Any]]) -> dict[int, list[dict[str, Any]]]:
    """The results grouped by the message each was read from, in yield order."""
    by_message: dict[int, list[dict[str, Any]]] = {}
    for result in results:
        source = cast(dict[str, Any] | None, result.get("source"))
        message_id: object = source.get("message_id") if source is not None else None
        if isinstance(message_id, int):
            by_message.setdefault(message_id, []).append(result)
    return by_message


def check_case(case: Mapping[str, Any], by_message: Mapping[int, list[dict[str, Any]]]) -> list[Difference]:
    """The case's expected results against the product's results for the case's messages, in message order."""
    actual = [result for message_id in case["messages"] for result in by_message.get(message_id, [])]
    return subset_differences(case["results"], actual)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the composed product against the representative cases.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--photos", action="store_true", help="read chart photos with the configured OCR engine")
    parser.add_argument("--only", nargs="+", metavar="CASE_ID", help="check only these cases")
    args = parser.parse_args(argv)

    from analyst.app import run_export
    from analyst.config import AnalystSettings

    cases_document = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = cases_document["cases"]
    known = {case["id"] for case in cases}
    if args.only and (unknown := sorted(set(args.only) - known)):
        print(f"error: unknown case ids: {', '.join(unknown)}", file=sys.stderr)
        return 2
    if args.only:
        cases = [case for case in cases if case["id"] in set(args.only)]
    export = ROOT / cases_document["export"]

    started = time.perf_counter()
    run = run_export(AnalystSettings(), export, photos=args.photos)
    results = [result.to_dict() for per_observation in run.results() for result in per_observation]
    seconds = time.perf_counter() - started
    print(
        f"{export.relative_to(ROOT)} with photos {'on' if args.photos else 'off'}: "
        f"{len(results)} results in {seconds:.1f} s; checking {len(cases)} cases"
    )

    by_message = results_by_message(results)
    failures = 0
    for case in cases:
        differences = check_case(case, by_message)
        if not differences:
            print(f"PASS {case['id']}")
            continue
        failures += 1
        print(f"FAIL {case['id']}: {differences[0]}")
        for difference in differences[1:]:
            print(f"     {difference}")
    passed = len(cases) - failures
    print(f"{len(cases)} cases: {passed} PASS, {failures} FAIL ({seconds:.1f} s, photos {'on' if args.photos else 'off'})")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
