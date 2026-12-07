"""Live smoke check: the same posts, received live, must yield the same results as from the export.

Usage::

    uv run python reference/telegram-signals/expectations/live_vs_export.py --live live.json --expect 8700-8703 [--export DIR] [--no-photos]
    uv run python reference/telegram-signals/expectations/live_vs_export.py --live live.json --as-sequence 8700-8703   # posts copied into the test channel

``live.json`` is the array printed by ``analyst live --json`` (a trailing ``--summary`` is
tolerated) after the owner forwarded the channel's posts to the bot, in channel order, starting
from the export's first message (8700). Posts copied into the test channel carry that channel's
own ids; ``--as-sequence 8700-8703`` maps them to the export's messages by arrival order. Two
checks run over the live results, grouped by message id:

1. every representative case whose messages are all present is checked against the live
   results exactly as ``check.py`` checks the export path;
2. each live result is compared, field by field, with the export path's result for the same
   message and position — everything except the ``source`` block (the live source names
   another source, another photo path and the same instant in UTC).

The export side applies the export from its first message, so the comparison is meaningful
over the export's messages in the expected range (``--expect``, a comma list or ``first-last``;
default: the live ids): an expected message the live run produced nothing for is a failure; a
live-only message (a re-delivery, a deletion, a post outside the expectation) is reported as a
note. Lab-owned; never imported by ``src/`` or ``tests/``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

from check import check_case, results_by_message, subset_differences  # noqa: E402

from analyst.app.flow import run_export  # noqa: E402
from analyst.config import AnalystSettings  # noqa: E402

EXPORT_DEFAULT = REPO / "reference/telegram-signals/ChatExport_2026-11-02_sample"
CASES = HERE / "cases.json"


def load_live(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if text.startswith("["):
        # `--summary` appends the ledger summary after the array: read the array and nothing else
        records, _ = json.JSONDecoder().raw_decode(text)
        return cast(list[dict[str, Any]], records)
    return [
        cast(dict[str, Any], json.loads(line))
        for line in text.splitlines()
        if line.strip()
    ]


def parse_expect(spec: str) -> list[int]:
    ids: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            first, last = part.split("-", 1)
            ids.extend(range(int(first), int(last) + 1))
        elif part:
            ids.append(int(part))
    return ids


def without_source(result: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in result.items() if key != "source"}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--live",
        type=Path,
        required=True,
        help="JSON array or JSON lines printed by `analyst live`",
    )
    parser.add_argument(
        "--export", type=Path, default=EXPORT_DEFAULT, help="the saved export directory"
    )
    parser.add_argument(
        "--no-photos", action="store_true", help="do not read charts on the export side"
    )
    parser.add_argument(
        "--expect",
        default=None,
        help="message ids the owner forwarded: a comma list or first-last (default: the live ids)",
    )
    parser.add_argument(
        "--as-sequence",
        default=None,
        help="export message ids that the live posts copy, in arrival order (comma list or first-last); "
        "the live posts are mapped to them by order, not by id, and `amends`/`retargets` ids are remapped",
    )
    args = parser.parse_args(argv)

    live = load_live(args.live)
    live_by_message = results_by_message(live)
    ids = sorted(live_by_message)
    if args.as_sequence:
        # Posts copied into the test channel carry the channel's own ids: map them to the export's
        # messages by arrival order and re-key everything the comparison reads.
        sequence = parse_expect(args.as_sequence)
        order = sorted(
            ids,
            key=lambda i: (
                str((live_by_message[i][0].get("source") or {}).get("time")),
                i,
            ),
        )
        if len(order) != len(sequence):
            print(
                f"live posts: {len(order)} ({order}); sequence names {len(sequence)} ({sequence})"
            )
            return 1
        remap = dict(zip(order, sequence, strict=True))
        rekeyed: dict[int, list[dict[str, Any]]] = {}
        for live_id, export_id in remap.items():
            for result in live_by_message[live_id]:
                copy = dict(result)
                for key in ("amends", "retargets"):
                    if isinstance(copy.get(key), int):
                        copy[key] = remap.get(cast(int, copy[key]), copy[key])
                rekeyed.setdefault(export_id, []).append(copy)
        live_by_message = rekeyed
        ids = sorted(live_by_message)
        print(f"sequence mode: live posts {order} read as export messages {sequence}")
    if not ids and not args.expect:
        print("no live results with a message id: nothing to compare")
        return 1
    print(f"live results: {len(live)} over messages {ids}")

    failures = 0

    # The comparison is driven by the expected range: a message the owner forwarded that the live
    # run produced nothing for is a failure, not a silent skip.
    range_ids = (
        parse_expect(args.expect) if args.expect else list(range(ids[0], ids[-1] + 1))
    )
    for message_id in range_ids:
        if message_id not in live_by_message:
            failures += 1
            print(
                f"FAIL {message_id}: expected from the forwarded posts, the live run yielded nothing"
            )

    # 1. representative cases whose messages lie in the range
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    covered = [case for case in cases if set(case["messages"]) <= set(range_ids)]
    print(
        f"representative cases covered by the live range {range_ids[0]}–{range_ids[-1]}: {len(covered)}"
    )
    for case in covered:
        differences = check_case(case, live_by_message)
        status = "PASS" if not differences else "FAIL"
        failures += bool(differences)
        print(f"{status} {case['id']}")
        for difference in differences:
            print("     ", difference)

    # 2. field-by-field with the export path over the same prefix
    export_run = run_export(
        AnalystSettings(),
        args.export,
        photos=not args.no_photos,
        from_id=min(range_ids[0], ids[0]),
        to_id=max(range_ids[-1], ids[-1]),
    )
    export_by_message: dict[int, list[dict[str, Any]]] = {}
    for results in export_run.results():
        for result in results:
            d = result.to_dict()
            export_by_message.setdefault(
                int(cast(dict[str, Any], d["source"])["message_id"]), []
            ).append(d)
    export_ids = sorted(export_by_message)
    missing = [i for i in export_ids if i not in live_by_message]
    live_only = [i for i in ids if i not in export_by_message]
    for message_id in missing:
        failures += 1
        print(
            f"FAIL {message_id}: the export path yields {len(export_by_message[message_id])} results, the live run none"
        )
    for message_id in live_only:
        kinds = ", ".join(
            sorted({str(r.get("kind")) for r in live_by_message[message_id]})
        )
        print(f"note {message_id}: live-only results ({kinds}); no export counterpart")
    compared = 0
    for message_id in ids:
        if message_id not in export_by_message:
            continue
        have = live_by_message[message_id]
        want = export_by_message[message_id]
        if len(have) != len(want):
            failures += 1
            print(
                f"FAIL {message_id}: {len(want)} results from the export, {len(have)} live"
            )
            continue
        for index, (live_result, export_result) in enumerate(
            zip(have, want, strict=True)
        ):
            differences = subset_differences(
                without_source(export_result), without_source(live_result)
            )
            compared += 1
            if differences:
                failures += 1
                print(f"FAIL {message_id}[{index}]")
                for difference in differences:
                    print("     ", difference)
    print(f"export comparison: {compared} results compared field by field")

    print(f"live smoke: {'PASS' if failures == 0 else 'FAIL'} ({failures} failing)")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
