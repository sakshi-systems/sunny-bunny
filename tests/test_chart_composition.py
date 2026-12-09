"""The chart extractor over the scripted OCR provider: the composition runs without the OCR models
loaded, and the pieces of the pipeline — hue classes, axis strips on both themes, price parsing, the
tick sanity chain, line confirmation against a chart region, the current-price exclusion and the
doubt markers — behave as the hand-verified charts showed they must (MUSA-7, Phase 5)."""

from __future__ import annotations

import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, cast, get_args

import cv2
import numpy as np
import numpy.typing as npt
import pytest
from chart_support import EXPORT, ROOT, expectations

from analyst.adapters.ocr import chart as chart_module
from analyst.adapters.ocr.chart import (
    ChartExtractor,
    assign_lines,
    axis_strips,
    doubt_markers,
    hue_masks,
    parse_price,
)
from analyst.adapters.ocr.rapidocr import FakeImageText
from analyst.domain.channel import MediaReference
from analyst.domain.signals.vocabulary import Marker
from analyst.ports.extraction import AxisTick, ChartLevel, EvidenceMarker, TextBox

# ---- the composition without the models ----------------------------------------------------------------------


def scripted_reading(photo_ids: tuple[int, ...]) -> dict[int, dict[str, Any]]:
    """The scripted provider's reading of the photos in a fresh interpreter: the process never loads
    the models, whatever ran before in the suite — asserted inside that process and printed here."""
    program = """
import json, sys
sys.path.insert(0, "tests")
from decimal import Decimal
from chart_support import EXPORT, SCRIPT, photo
from analyst.adapters.ocr import rapidocr
from analyst.adapters.ocr.chart import ChartExtractor
from analyst.adapters.ocr.rapidocr import FakeImageText
from analyst.domain.channel import MediaReference
extractor = ChartExtractor(FakeImageText.from_json(SCRIPT, EXPORT), root=EXPORT)
out = {}
for photo_id in PHOTO_IDS:
    evidence = extractor.extract(MediaReference(kind="photo", path=photo(photo_id)))
    out[photo_id] = {"levels": [[level.panel, level.color, str(level.price), level.doubt] for level in evidence.levels], "current": [str(panel.current_price) for panel in evidence.panels], "markers": list(evidence.markers), "models": rapidocr.models_loaded()}
print(json.dumps(out))
""".replace("PHOTO_IDS", repr(photo_ids))
    completed = subprocess.run([sys.executable, "-c", program], cwd=ROOT, capture_output=True, text=True, check=False, timeout=180)
    assert completed.returncode == 0, completed.stderr[-2000:]
    reading = json.loads(completed.stdout.strip().splitlines()[-1])
    assert all(entry.pop("models") is False for entry in reading.values()), "the scripted provider loaded the models"
    return {int(key): value for key, value in reading.items()}


def test_the_fake_provider_reads_the_charts_without_the_models_loaded() -> None:
    """The composition — scripted OCR boxes, then the extractor — reproduces the pinned levels of the
    hand-verified charts in a process that never loads a model, whatever ran before (N1: nothing to
    load, nothing to download)."""
    reading = scripted_reading((5759, 5793, 5825, 5850))
    pinned = {entry["photo_id"]: entry for entry in expectations()["charts"]}
    for photo_id, entry in reading.items():
        assert entry["levels"] == [[panel["index"], level["color"], str(parse_price(level["text"])), None] for panel in pinned[photo_id]["panels"] for level in panel["levels"]], photo_id
        assert entry["current"] == [str(parse_price(panel["current_price"])) if panel.get("current_price") is not None else None for panel in pinned[photo_id]["panels"]]


def test_the_scripted_light_theme_read_is_a_doubt_and_no_level() -> None:
    """5849 — the light theme: the volume label ``209.9K`` is not a price and is carried as a doubt, the
    teal current box is excluded, and no level is asserted (UNC-1, UNC-5)."""
    entry = scripted_reading((5849,))[5849]
    assert entry["levels"] == [[0, "blue", "None", "label_unread: '209.9K' is not a price"]]
    assert set(entry["markers"]) >= {"current_price_excluded", "chart_doubt", "label_unread"}


# ---- a synthetic chart through the whole pipeline ----------------------------------------------------------------

DARK = (12, 12, 12)
PURPLE, GREEN, RED = (255, 0, 255), (80, 230, 80), (60, 60, 245)
TICKS = (("80,000.0", 50), ("70,000.0", 150), ("50,000.0", 350))


def synthetic_chart(*, light: bool = False, with_lines: bool = True, extra_red: bool = False) -> tuple[bytes, dict[bytes, tuple[TextBox, ...]]]:
    """A 600x400 chart: an axis strip of tick labels at x 545-575, a purple, a green and a red label box
    with their lines, and a red two-line current-price box; ``extra_red`` adds a second red label."""
    background = (245, 245, 245) if light else DARK
    image = np.full((400, 600, 3), background, np.uint8)
    ink = (40, 40, 40) if light else (255, 255, 255)
    texts: list[TextBox] = []
    for text, y in TICKS:
        cv2.rectangle(image, (545, y - 5), (575, y + 5), ink, -1)
        texts.append(TextBox(text=text, confidence=0.99, box=(545, y - 5, 575, y + 5)))
    for color, text, y in ((PURPLE, "75,000.0", 100), (GREEN, "65,000.0", 200), (RED, "55,000.0", 300)):
        cv2.rectangle(image, (540, y - 10), (600, y + 10), color, -1)
        if with_lines:
            cv2.line(image, (100, y), (500, y), color, 2)
        texts.append(TextBox(text=text, confidence=0.99, box=(545, y - 7, 595, y + 7)))
    cv2.rectangle(image, (540, 230), (600, 270), RED, -1)
    texts.append(TextBox(text="60,012.3", confidence=0.99, box=(545, 233, 595, 247)))
    texts.append(TextBox(text="07:44:02", confidence=0.99, box=(545, 253, 595, 267)))
    if extra_red:
        cv2.rectangle(image, (540, 310), (600, 330), RED, -1)
        texts.append(TextBox(text="54,000.0", confidence=0.99, box=(545, 313, 595, 327)))
    ok, encoded = cv2.imencode(".png", image)
    assert ok
    return encoded.tobytes(), {encoded.tobytes(): tuple(texts)}


def read(data: bytes, script: dict[bytes, tuple[TextBox, ...]], tmp_path: Path) -> chart_module.ChartEvidence:
    (tmp_path / "chart.png").write_bytes(data)
    return ChartExtractor(FakeImageText(script), root=tmp_path).extract(MediaReference(kind="photo", path="chart.png"))


def test_a_synthetic_chart_yields_its_levels_and_excludes_the_current_price(tmp_path: Path) -> None:
    data, script = synthetic_chart()
    evidence = read(data, script, tmp_path)
    assert [(level.color, level.text, level.price, level.confirmed, level.doubt) for level in sorted(evidence.levels, key=lambda level: level.y)] == [
        ("purple", "75,000.0", Decimal("75000.0"), True, None),
        ("green", "65,000.0", Decimal("65000.0"), True, None),
        ("red", "55,000.0", Decimal("55000.0"), True, None),
    ]
    assert evidence.panels[0].current_price == Decimal("60012.3")
    assert evidence.markers == ("current_price_excluded",)
    assert [str(tick.price) for tick in evidence.ticks] == ["80000.0", "70000.0", "50000.0"]


def test_a_synthetic_chart_on_the_light_theme_reads_the_same(tmp_path: Path) -> None:
    data, script = synthetic_chart(light=True)
    evidence = read(data, script, tmp_path)
    assert [(level.color, level.text) for level in sorted(evidence.levels, key=lambda level: level.y)] == [("purple", "75,000.0"), ("green", "65,000.0"), ("red", "55,000.0")]
    assert evidence.markers == ("current_price_excluded",)


def test_a_label_without_its_line_is_unconfirmed_but_no_doubt(tmp_path: Path) -> None:
    data, script = synthetic_chart(with_lines=False)
    evidence = read(data, script, tmp_path)
    assert sorted((level.color, level.confirmed) for level in evidence.levels) == [("green", False), ("purple", False), ("red", False)]
    assert [level.doubt for level in evidence.levels] == [None, None, None]
    assert evidence.markers == ("current_price_excluded", "line_unconfirmed")


def test_a_misread_label_fails_the_axis_check(tmp_path: Path) -> None:
    """A green label whose text does not fit the scale at its y — read as ``85,000.0`` where the axis
    puts 65,000 — is carried as a doubt, never as a level (UNC-1, UNC-5)."""
    data, script = synthetic_chart()
    boxes = tuple(TextBox(text="85,000.0" if box.text == "65,000.0" else box.text, confidence=box.confidence, box=box.box) for box in script[data])
    evidence = read(data, {data: boxes}, tmp_path)
    green = next(level for level in evidence.levels if level.color == "green")
    assert green.price == Decimal("85000.0") and green.doubt is not None and green.doubt.startswith("axis_check_failed")
    assert "chart_doubt" in evidence.markers and "axis_check_failed" in evidence.markers


def test_an_unreadable_image_is_a_marker_not_an_exception(tmp_path: Path) -> None:
    (tmp_path / "chart.png").write_bytes(b"not an image")
    evidence = ChartExtractor(FakeImageText(), root=tmp_path).extract(MediaReference(kind="photo", path="chart.png"))
    assert evidence.markers == ("image_unreadable",) and evidence.levels == () and evidence.panels == ()


# ---- the pieces -------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("84,090.0", Decimal("84090.0")),
        ("84,090.0 ", Decimal("84090.0")),
        ("0.006244", Decimal("0.006244")),
        ("96.079", Decimal("96.079")),
        ("1 234.5", Decimal("1234.5")),
        ("1,3466", Decimal("1.3466")),
        ("4700,3", Decimal("4700.3")),
        ("07:44:02", None),
        ("3d 14h", None),
        ("209.9K", None),
        ("", None),
        ("−84,090.0", None),
        ("84,09.0", None),
    ],
)
def test_parse_price(text: str, expected: Decimal | None) -> None:
    assert parse_price(text) == expected, text


def test_hue_classes_are_separate_masks() -> None:
    image = np.zeros((1, 5, 3), np.uint8)
    image[0, 0] = (255, 0, 255)  # purple, the entry
    image[0, 1] = (80, 230, 80)  # green, the take
    image[0, 2] = (60, 60, 245)  # red, the stop
    image[0, 3] = (255, 210, 80)  # cyan, a blue zone
    image[0, 4] = (80, 220, 255)  # yellow, a yellow zone
    masks = hue_masks(image)
    assert sorted((color, int(mask.sum())) for color, mask in masks.items()) == [("blue", 1), ("green", 1), ("purple", 1), ("red", 1), ("yellow", 1)]
    assert int(masks["purple"][0, 0]) == 1 and int(masks["blue"][0, 3]) == 1 and int(masks["yellow"][0, 4]) == 1 and int(masks["red"][0, 2]) == 1 and int(masks["green"][0, 1]) == 1
    dark_band = np.zeros((1, 1, 3), np.uint8)
    dark_band[0, 0] = (40, 90, 40)  # a dark green channel band: saturated but dim
    assert int(hue_masks(dark_band)["green"].sum()) == 0


def test_axis_strips_on_both_themes_and_none_on_a_plain_chart() -> None:
    data, _ = synthetic_chart()
    dark = cast(npt.NDArray[np.uint8], cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR))
    light_data, _ = synthetic_chart(light=True)
    light = cast(npt.NDArray[np.uint8], cv2.imdecode(np.frombuffer(light_data, np.uint8), cv2.IMREAD_COLOR))
    assert len(axis_strips(dark)) == 1 and axis_strips(dark)[0][0] >= 500
    assert len(axis_strips(light)) == 1 and axis_strips(light)[0][0] >= 500
    plain = np.full((400, 600, 3), DARK, np.uint8)
    assert axis_strips(plain) == []


def test_a_misread_tick_leaves_the_monotonic_chain() -> None:
    ticks = [AxisTick(price=Decimal("80000.0"), text="80,000.0", confidence=0.99, y=50, box=(0, 50, 10, 60)), AxisTick(price=Decimal("70000.0"), text="70,000.0", confidence=0.99, y=150, box=(0, 150, 10, 160)), AxisTick(price=Decimal("98000.0"), text="98,000.0", confidence=0.95, y=250, box=(0, 250, 10, 260)), AxisTick(price=Decimal("50000.0"), text="50,000.0", confidence=0.99, y=350, box=(0, 350, 10, 360))]
    kept = chart_module.monotonic_ticks(ticks)
    assert [str(tick.price) for tick in kept] == ["80000.0", "70000.0", "50000.0"]


def test_a_chart_region_is_not_a_line_and_a_thin_line_is() -> None:
    mask = np.zeros((120, 400), bool)
    mask[40:70, 50:350] = True  # a channel band, thirty rows thick
    mask[100:102, 60:340] = True  # a line, two rows thick
    labels = [
        chart_module.Label("green", (410, 35, 470, 50), (410, 35, 470, 50)),
        chart_module.Label("green", (410, 95, 470, 110), (410, 95, 470, 110)),
    ]
    lines = assign_lines(mask, (0, 0, 400, 120), labels)
    assert lines[0] is None, "the band under the label is not a line"
    assert lines[1] is not None and lines[1][0] == 100


def test_doubt_markers_follow_the_levels() -> None:
    def level(*, doubt: str | None, confirmed: bool = True) -> ChartLevel:
        return ChartLevel(color="green", text="0.1", price=Decimal("0.1"), confidence=0.99, box=(0, 0, 1, 1), panel=0, y=0, confirmed=confirmed, doubt=doubt)

    assert doubt_markers([level(doubt=None)]) == ()
    assert doubt_markers([level(doubt=None, confirmed=False)]) == ("line_unconfirmed",)
    assert doubt_markers([level(doubt="low_confidence: 0.80")]) == ("low_confidence", "chart_doubt")
    assert doubt_markers([level(doubt="label_unread"), level(doubt="axis_check_failed: x")]) == ("axis_check_failed", "label_unread", "chart_doubt")


def test_the_evidence_markers_are_the_ones_the_extraction_raises() -> None:
    """``EvidenceMarker`` names what the extraction raises on the evidence and nothing else: the
    markers the brief lists for the facts live in the domain's vocabulary, raised by the profile."""
    emitted = {"chart_doubt", "axis_check_failed", "line_unconfirmed", "low_confidence", "label_unread", "current_price_excluded", "image_unreadable", "no_axis"}
    assert set(get_args(EvidenceMarker)) == emitted
    assert not emitted & {"level_unresolved_chart", "candidates_not_picked", "panel_mapping_by_order", "price_from_text_overrides_chart", "chart_doubt_count", "chart_candidates_unpicked"}
    assert {"level_unresolved_chart", "candidates_not_picked", "chart_doubt", "panel_mapping_by_order", "price_from_text_overrides_chart"} <= set(get_args(Marker))


# ---- the expectations file -------------------------------------------------------------------------------------------------


def test_the_chart_expectations_are_consistent() -> None:
    """``charts.json`` names photos that exist, one role per color, every message id in the export."""
    from analyst.adapters.telegram.export import ExportReader

    document = expectations()
    chart_list = document["charts"]
    assert len(chart_list) >= 30
    messages = {observation.id for observation in ExportReader(EXPORT).observations()}
    roles = {"purple": "entry", "green": "take", "red": "stop", "blue": "zone", "yellow": "zone"}
    for entry in chart_list:
        assert (EXPORT / entry["file"]).is_file(), entry["file"]
        assert f"photo_{entry['photo_id']}@" in entry["file"] and entry["message_id"] in messages
        assert entry["notes"]
        for panel in entry["panels"]:
            for level in panel["levels"]:
                assert roles[level["color"]] == level["role"]
                assert parse_price(level["text"]) is not None
    three_takes = [entry["photo_id"] for entry in chart_list if any(sum(1 for level in panel["levels"] if level["color"] == "green") >= 3 for panel in entry["panels"])]
    assert three_takes, "a three-take chart is expected"
    assert any(len(entry["panels"]) == 3 for entry in chart_list), "the three-panel composite is expected"
    assert any(level["color"] == "yellow" for entry in chart_list for panel in entry["panels"] for level in panel["levels"])
    assert "every pinned level" in document["verified"] or "viewing the photo" in document["verified"]
