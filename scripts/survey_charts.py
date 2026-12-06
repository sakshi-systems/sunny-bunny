"""Survey the chart reader over a directory of photos: the measurement the chart task reports.

Usage: ``uv run python scripts/survey_charts.py PHOTOS_DIR [--json OUT] [--compare CASES]``

For every photo (``_thumb`` variants skipped) the reader runs once, timed, and the script
reports how many photos yield at least one level, the levels per colour, how many labels are
doubt (``None``), how often nothing could be read and why, how many timer boxes were set
aside, the runtime per image, and — with ``--compare`` — the ten hand-read photos of the task
against what the reader read. ``--json`` writes every photo's reading for later inspection.
The script is a measurement, not a test: it keeps no expectations of its own beyond ``CASES``.
"""

import argparse
import json
import statistics
import time
from collections import Counter
from pathlib import Path
from typing import Any

from analyst.adapters.ocr import BybitChartReader
from analyst.domain.signals.chart import ChartColor
from analyst.ports.extraction import ChartHint

CASES: dict[str, dict[str, list[str]]] = {
    "photo_5759@05-01-2026_20-21-32.jpg": {"magenta": ["0.006244"], "green": ["0.008815"], "red": ["0.003720"]},
    "photo_5761@15-01-2026_00-55-03.jpg": {"magenta": ["12.160"], "green": ["16.380"], "red": ["7.930"]},
    "photo_5763@17-01-2026_23-41-05.jpg": {"magenta": ["566.77"], "green": ["712.30"], "red": ["419.45"]},
    "photo_5802@28-01-2026_17-59-14.jpg": {"magenta": ["0.16770"], "green": ["0.19780", "0.21390"], "red": ["0.12040"]},
    "photo_5815@29-01-2026_22-20-46.jpg": {"magenta": ["106.80"], "green": [], "red": ["72.80"]},
    "photo_5798@28-01-2026_17-00-05.jpg": {"magenta": ["32.730"], "green": ["39.590"], "red": ["25.620"]},
    "photo_5793@25-01-2026_23-57-56.jpg": {"cyan": ["71560.0", "84090.0"]},
    "photo_5825@31-01-2026_23-06-07.jpg": {"cyan": ["510.80", "706.70"]},
    "photo_5841@05-02-2026_23-32-05.jpg": {"yellow": ["64330.0", "50890.0"], "cyan": ["69240.0", "81770.0"]},
    "photo_5942@17-04-2026_18-43-25.jpg": {"green": ["77690.0", "75640.0"], "yellow": ["64330.0"]},
}
"""The task's ten hand-read photos by the colours the screenshots show: 5841's 81770/69240 are cyan (the task and case B10 call them
yellow), and 5942 carries two green labels where the task names one."""

COLORS: tuple[ChartColor, ...] = ("magenta", "green", "red", "cyan", "yellow")


def survey(photos: Path) -> tuple[dict[str, Any], list[float]]:
    reader = BybitChartReader()
    readings: dict[str, Any] = {}
    seconds: list[float] = []
    for path in sorted(photos.glob("*.jpg")):
        if "_thumb" in path.name:
            continue
        start = time.perf_counter()
        reading = reader.read(path, ChartHint())
        seconds.append(time.perf_counter() - start)
        readings[path.name] = {
            "levels": [{"color": level.color, "price": level.price, "doubt": level.doubt} for level in reading.levels],
            "unread_reason": reading.unread_reason,
            "labels": [{"color": label.color, "kind": label.kind, "lines": label.lines} for label in reader.last_labels],
        }
    return readings, seconds


def report(readings: dict[str, Any], seconds: list[float]) -> str:
    with_levels = [name for name, reading in readings.items() if reading["levels"]]
    per_color: Counter[str] = Counter(level["color"] for reading in readings.values() for level in reading["levels"])
    doubted = [level for reading in readings.values() for level in reading["levels"] if level["doubt"]]
    unread: Counter[str] = Counter(reading["unread_reason"] for reading in readings.values() if reading["unread_reason"])
    timers = Counter(label["kind"] for reading in readings.values() for label in reading["labels"] if label["kind"] != "level")
    lines = [
        f"photos: {len(readings)}",
        f"photos with at least one level: {len(with_levels)}",
        "levels per colour: " + ", ".join(f"{color} {per_color[color]}" for color in COLORS),
        f"labels doubted (price None): {len(doubted)} of {sum(per_color.values())} levels",
        "doubted per colour: " + ", ".join(f"{color} {sum(1 for level in doubted if level['color'] == color)}" for color in COLORS),
        "unread photos: " + ", ".join(f"{reason} {count}" for reason, count in sorted(unread.items())),
        "timer boxes set aside: " + ", ".join(f"{kind} {count}" for kind, count in sorted(timers.items())),
        f"runtime per image: mean {statistics.mean(seconds):.3f} s, median {statistics.median(seconds):.3f} s, max {max(seconds):.3f} s",
    ]
    return "\n".join(lines)


def compare(readings: dict[str, Any]) -> list[str]:
    rows: list[str] = []
    for name, expected in CASES.items():
        reading = readings.get(name)
        if reading is None:
            rows.append(f"{name}: not in the survey")
            continue
        got = {color: [level["price"] for level in reading["levels"] if level["color"] == color] for color in expected}
        ok = all(sorted(got[color], key=_key) == sorted(prices, key=_key) for color, prices in expected.items())
        rows.append(f"{name}: {'agrees' if ok else 'DIFFERS'} — read {got}, hand-read {expected}")
    return rows


def _key(price: str | None) -> float:
    return float(price) if price is not None else float("inf")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("photos", type=Path, help="directory of the export's photos")
    parser.add_argument("--json", type=Path, help="write every photo's reading here")
    parser.add_argument("--compare", action="store_true", help="compare the task's ten hand-read photos")
    args = parser.parse_args()
    readings, seconds = survey(args.photos)
    print(report(readings, seconds))
    if args.compare:
        print("\nhand-read comparison:")
        for row in compare(readings):
            print("  " + row)
    if args.json is not None:
        args.json.write_text(json.dumps(readings, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
