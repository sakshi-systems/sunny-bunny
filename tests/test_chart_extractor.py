"""The real chart extractor — RapidOCR on CPU over the channel's chart screenshots — against the
hand-verified expectations of ``expectations/charts.json``: every pinned level is read with its exact
label text, the current-price box is never a level, no level is doubted, the per-photo timing is
recorded, and the extraction needs no network at run time (MUSA-7, Phase 5; N1)."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
from chart_support import EXPORT, ROOT, expectations, extract, photo

from analyst.adapters.ocr import rapidocr
from analyst.adapters.ocr.chart import COUNTDOWN, parse_price
from analyst.ports.extraction import ChartEvidence

TIMINGS: dict[int, float] = {}


@pytest.fixture(scope="module")
def _timings() -> Iterator[dict[int, float]]:
    yield TIMINGS
    slowest = sorted(TIMINGS.items(), key=lambda item: -item[1])[:5]
    print("\nper-photo extraction seconds (OCR on CPU, first read includes the model load):")
    for photo_id, seconds in sorted(TIMINGS.items()):
        print(f"  {photo_id}: {seconds:.2f}")
    print(f"  slowest: {slowest}")


def pinned(photo_id: int) -> dict[str, Any]:
    return next(entry for entry in expectations()["charts"] if entry["photo_id"] == photo_id)


@pytest.mark.parametrize("photo_id", [entry["photo_id"] for entry in expectations()["charts"]], ids=lambda value: f"photo_{value}")
def test_the_hand_verified_chart_is_read_as_pinned(photo_id: int, _timings: dict[int, float]) -> None:
    """The levels of the photo — panel, color and the label's exact text as a ``Decimal`` — are the
    pinned ones and no others; the current-price box is excluded; nothing is doubted (the axis check
    holds on every pinned chart, so none is marked doubtful in the file)."""
    started = time.perf_counter()
    evidence = extract(photo(photo_id))
    TIMINGS[photo_id] = time.perf_counter() - started
    expected = pinned(photo_id)
    assert evidence.size == tuple(expected["size"]), "the photo's size"
    assert len(evidence.panels) == len(expected["panels"])
    for panel in expected["panels"]:
        extracted = sorted(((level.color, level.price) for level in evidence.levels if level.panel == panel["index"]), key=lambda item: (item[0], item[1]))
        wanted = sorted(((level["color"], parse_price(level["text"])) for level in panel["levels"]), key=lambda item: (item[0], item[1]))
        assert extracted == wanted, f"panel {panel['index']}"
        assert all(level.text in {wanted_level["text"] for wanted_level in panel["levels"]} for level in evidence.levels if level.panel == panel["index"]), "the label as drawn"
        assert all(level.doubt is None for level in evidence.levels), [level.doubt for level in evidence.levels]
        current = parse_price(panel["current_price"]) if panel.get("current_price") is not None else None
        assert evidence.panels[int(panel["index"])].current_price == current, "the current-price box"
        assert all(not COUNTDOWN.search(level.text) for level in evidence.levels), "the countdown line is never a level"
    assert "chart_doubt" not in evidence.markers and "no_axis" not in evidence.markers
    assert TIMINGS[photo_id] < 15, "one photo must not take a quarter minute on this machine"


def test_the_pinned_levels_cover_the_briefs_cases() -> None:
    """The acceptance list: one take, two blue zones, touching purple/red/blues, blue and yellow, a
    three-take chart, a three-decimal commodity, the three-panel composite, a short side, a stop
    label touching a zone label — each by its export message id."""
    by_message = {entry["message_id"]: entry for entry in expectations()["charts"]}
    levels = {message_id: {(level["color"], level["text"]) for panel in entry["panels"] for level in panel["levels"]} for message_id, entry in by_message.items()}
    assert levels[8700] == {("purple", "0.006244"), ("green", "0.008815"), ("red", "0.003720")}
    assert levels[8742] == {("blue", "84,090.0"), ("blue", "71,560.0")}
    assert levels[8779] == {("purple", "950.80"), ("red", "715.10"), ("blue", "706.70"), ("blue", "510.80")}
    assert levels[8804] == {("blue", "81,770.0"), ("blue", "69,240.0"), ("yellow", "64,330.0"), ("yellow", "50,890.0")}
    assert levels[8946] == {("green", "96.079"), ("purple", "81.840"), ("red", "67.649")}
    assert len(by_message[8833]["panels"]) == 3
    three_takes = [message_id for message_id, found in levels.items() if sum(1 for color, _ in found if color == "green") == 3]
    assert {8951, 8891, 9266} <= set(three_takes)
    assert by_message[8808]["notes"].startswith("short side") and by_message[8809]["notes"].startswith("short side")
    assert by_message[8779]["notes"].startswith("purple, red and two blues touching")


@pytest.mark.parametrize("entry", expectations()["unread_charts"], ids=lambda value: f"photo_{value['photo_id']}")
def test_a_chart_without_levels_is_marked_and_never_yields_one(entry: dict[str, Any]) -> None:
    """The light theme, the phone locale, and the screenshots that are not the channel's charts: no
    priced level, and the markers say why."""
    evidence = extract(entry["file"])
    assert [level.price for level in evidence.levels if level.price is not None] == []
    assert set(entry["markers"]) <= set(evidence.markers), evidence.markers
    assert not (set(entry["not_markers"]) & set(evidence.markers)), evidence.markers
    assert len(evidence.panels) == (0 if "no_axis" in entry["markers"] else 1)


def test_the_extraction_needs_no_network() -> None:
    """A fresh process with every socket forbidden loads the models from the wheel and reads the two
    charts exactly as this process does: no download, no service (N1)."""
    program = """
import json, socket, sys, time
class NoSockets(socket.socket):
    def __init__(self, *args, **kwargs):
        raise OSError("network access attempted during chart extraction")
socket.socket = NoSockets
socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(OSError("network access attempted"))
socket.getaddrinfo = lambda *a, **k: (_ for _ in ()).throw(OSError("network access attempted"))
sys.path.insert(0, "tests")
from decimal import Decimal
from chart_support import _EXTRACTOR, photo
started = time.perf_counter()
out = {}
for photo_id in (5759, 5850):
    evidence = _EXTRACTOR.extract(__import__("analyst.domain.channel", fromlist=["MediaReference"]).MediaReference(kind="photo", path=photo(photo_id)))
    out[photo_id] = {"levels": [[level.panel, level.color, str(level.price)] for level in evidence.levels], "current": [str(panel.current_price) for panel in evidence.panels], "seconds": round(time.perf_counter() - started, 2)}
print(json.dumps(out))
"""
    completed = subprocess.run([sys.executable, "-c", program], cwd=ROOT, capture_output=True, text=True, check=False, timeout=180)
    assert completed.returncode == 0, completed.stderr[-2000:]
    assert "network access attempted" not in completed.stderr
    offline: dict[int, Any] = {int(key): value for key, value in json.loads(completed.stdout.strip().splitlines()[-1]).items()}
    for photo_id in (5759, 5850):
        evidence: ChartEvidence = extract(photo(photo_id))
        assert offline[photo_id]["levels"] == [[level.panel, level.color, str(level.price)] for level in evidence.levels]
        assert offline[photo_id]["current"] == [str(panel.current_price) for panel in evidence.panels]


def test_the_engine_is_one_lazy_singleton_safe_under_threads() -> None:
    """Two providers share one engine; concurrent reads are serialized behind the lock and all answer."""
    first, second = rapidocr.RapidOcrEngine(), rapidocr.RapidOcrEngine()
    assert rapidocr.engine() is rapidocr.engine()
    data = (EXPORT / photo(5767)).read_bytes()
    results: list[int] = []
    lock = threading.Lock()

    def read() -> None:
        boxes = second.read_text(data)
        with lock:
            results.append(len(boxes))

    threads = [threading.Thread(target=read) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 3 and len(set(results)) == 1 and results[0] > 0
    assert any("712.30" in box.text for box in first.read_text(data))


def test_the_ports_carry_no_numpy_or_opencv_types() -> None:
    """Provider-neutral ports: the evidence types are built of ``Decimal``, ``float``, ``int`` and
    tuples; importing them does not import numpy or OpenCV (architecture: a provider choice at the
    composition, vendor types behind the port)."""
    program = """
import sys
import analyst.ports.extraction, analyst.ports
assert "numpy" not in sys.modules and "cv2" not in sys.modules, [m for m in sys.modules if m in ("numpy", "cv2")]
import inspect
for name in ("Box", "TextBox", "ImageTextProtocol", "ChartLevel", "AxisTick", "ChartPanel", "ChartEvidence", "SignalExtractionProtocol", "EvidenceMarker"):
    assert hasattr(analyst.ports, name), name
print("ok")
"""
    completed = subprocess.run([sys.executable, "-c", program], cwd=ROOT, capture_output=True, text=True, check=False, timeout=120)
    assert completed.returncode == 0, completed.stderr[-2000:]
    assert completed.stdout.strip() == "ok"
