"""Record the OCR's reading of every photo of the canonical export into ``tests/fixtures/ocr/export_readings.json.gz``
— the script the acceptance harness replays the image-text provider from (``tests/test_acceptance.py``).

Not a test: run it by hand when the export's photos or the OCR engine change, and commit the result.

    uv run python tests/record_ocr_readings.py

The real engine reads each photo once (about four and a half minutes on the CPU for the export's 466 photos); the
script it writes is what ``FakeImageText.from_json`` loads, so the suite runs the chart extractor, the profile and
the engine over every photo without loading the models.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from mozart_support import EXPORT  # noqa: E402

from analyst.adapters.ocr.rapidocr import RapidOcrEngine, dump_script  # noqa: E402
from analyst.ports.extraction import TextBox  # noqa: E402


def main() -> None:
    engine = RapidOcrEngine()
    readings: dict[str, tuple[TextBox, ...]] = {}
    started = time.perf_counter()
    photos = sorted(path for path in (EXPORT / "photos").iterdir() if path.is_file() and "_thumb" not in path.name)
    for index, path in enumerate(photos, start=1):
        readings[path.relative_to(EXPORT).as_posix()] = engine.read_text(path.read_bytes())
        if index % 50 == 0:
            print(f"{index}/{len(photos)} photos, {time.perf_counter() - started:.0f}s", flush=True)
    target = ROOT / "tests" / "fixtures" / "ocr" / "export_readings.json.gz"
    dump_script(readings, target)
    print(f"{len(readings)} photos read in {time.perf_counter() - started:.0f}s → {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
