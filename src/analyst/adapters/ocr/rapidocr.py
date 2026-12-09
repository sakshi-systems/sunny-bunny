"""The image-text providers: RapidOCR on CPU (ONNX Runtime, models in the wheel) and a scripted fake.

``RapidOcrEngine`` implements ``ImageTextProtocol`` over ``rapidocr-onnxruntime``: the detection,
classification and recognition models ship inside the wheel and load from its package directory —
nothing is downloaded, no paid API, no external OCR service and no system binary is involved (N1:
OCR runs fully in Python inside the service). The engine is a lazy singleton: it is created at the
first call, on the CPU execution provider only, and every call is serialized behind one lock; the
import of the vendor package is deferred with it, so a composition that never reads an image never
loads the models.

``FakeImageText`` is the same port with a script — image bytes to the text boxes to return — for
tests of the composition (the chart extractor, the profile) that must run without the models
loaded. Both take bytes in and give text boxes in image pixels out; nothing of numpy or OpenCV
crosses the port.
"""

from __future__ import annotations

import gzip
import json
import threading
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from analyst.ports.extraction import Box, TextBox

_engine: Any = None
"""The process-wide OCR engine, created by ``engine()`` at its first call (a lazy singleton)."""

_LOCK = threading.RLock()
"""One lock for the engine's creation and every call through it: the provider is not documented as thread-safe."""

CPU_ONLY = ("det_use_cuda", "cls_use_cuda", "rec_use_cuda")
"""The engine's three device switches, all off: CPU only (N1)."""


def engine() -> Any:
    """The one OCR engine of the process, created now if it does not exist yet.

    The vendor package is imported here, not at the module's import, so that loading the models is
    the choice of the first image read and never of a mere import (the fake provider needs none).
    The engine is built for the CPU: the three ``*_use_cuda`` switches are off, and the ONNX Runtime
    session is created on the CPU execution provider — the only one this machine has.
    """
    global _engine
    with _LOCK:
        if _engine is None:
            from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-untyped] — the vendor package ships no types

            _engine = RapidOCR(det_use_cuda=False, cls_use_cuda=False, rec_use_cuda=False)
        return _engine


def models_loaded() -> bool:
    """Whether the OCR engine — and with it the models — was created in this process."""
    return _engine is not None


def _crop(image: bytes, region: Box | None) -> tuple[np.ndarray[Any, Any] | None, int, int]:
    """Decode ``image`` with OpenCV and cut out ``region``; the offsets map a crop's boxes back onto
    the whole image. ``None`` when the bytes are not an image the decoder knows."""
    buffer = np.frombuffer(image, dtype=np.uint8)
    decoded = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if decoded is None:
        return None, 0, 0
    if region is None:
        return decoded, 0, 0
    height, width = decoded.shape[:2]
    x0, y0, x1, y1 = region
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(width, x1), min(height, y1)
    if x1 <= x0 or y1 <= y0:
        return None, 0, 0
    return decoded[y0:y1, x0:x1], x0, y0


class RapidOcrEngine:
    """``ImageTextProtocol`` over the lazy singleton engine: every text line of the image, or of a
    region of it, in the image's own pixel coordinates; an unreadable image reads as nothing."""

    def read_text(self, image: bytes, *, region: Box | None = None) -> tuple[TextBox, ...]:
        with _LOCK:
            decoded, dx, dy = _crop(image, region)
            if decoded is None:
                return ()
            result, _elapse = engine()(decoded)
        boxes: list[TextBox] = []
        for quad, text, score in result or ():
            xs = [float(point[0]) for point in quad]
            ys = [float(point[1]) for point in quad]
            box: Box = (int(round(min(xs))) + dx, int(round(min(ys))) + dy, int(round(max(xs))) + dx, int(round(max(ys))) + dy)
            boxes.append(TextBox(text=str(text), confidence=float(score), box=box))
        return tuple(boxes)


class FakeImageText:
    """``ImageTextProtocol`` with a script: the text boxes to return for an image, keyed by its
    bytes. For the tests of the composition — the chart extractor, the profile — that must run
    without the OCR models loaded. A ``region`` keeps the scripted boxes whose center lies in it;
    an image the script does not hold reads as nothing. ``calls`` records what was asked."""

    def __init__(self, script: Mapping[bytes, tuple[TextBox, ...]] | None = None) -> None:
        self._script = dict(script or {})
        self.calls: list[tuple[int, Box | None]] = []

    def read_text(self, image: bytes, *, region: Box | None = None) -> tuple[TextBox, ...]:
        self.calls.append((len(image), region))
        boxes = self._script.get(image, ())
        if region is None:
            return boxes
        x0, y0, x1, y1 = region
        return tuple(box for box in boxes if x0 <= (box.box[0] + box.box[2]) / 2 <= x1 and y0 <= (box.box[1] + box.box[3]) / 2 <= y1)

    @classmethod
    def from_json(cls, script: Path, root: Path) -> FakeImageText:
        """A script saved by ``dump_script``: each entry names an image file under ``root`` and the text
        boxes a reading of it produced; the file's bytes become the key. A ``.gz`` script is read
        compressed — the whole export's reading is a large one."""
        opener = gzip.open if script.suffix == ".gz" else open
        with opener(script, "rt", encoding="utf-8") as handle:  # type: ignore[operator] — gzip.open and open agree on the text-mode signature
            entries = json.load(handle)
        return cls(
            {
                (root / name).read_bytes(): tuple(
                    TextBox(text=box["text"], confidence=float(box["confidence"]), box=(box["box"][0], box["box"][1], box["box"][2], box["box"][3]))
                    for box in boxes
                )
                for name, boxes in entries.items()
            }
        )


def dump_script(readings: Mapping[str, tuple[TextBox, ...]], path: Path) -> None:
    """Save a reading per image file name as JSON, for ``FakeImageText.from_json``; a ``.gz`` path is
    written compressed."""
    document = json.dumps(
        {
            name: [{"text": box.text, "confidence": round(box.confidence, 6), "box": list(box.box)} for box in boxes]
            for name, boxes in sorted(readings.items())
        },
        ensure_ascii=False,
        indent=1,
    ) + "\n"
    if path.suffix == ".gz":
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            handle.write(document)
        return
    path.write_text(document, encoding="utf-8")


__all__ = ["CPU_ONLY", "FakeImageText", "RapidOcrEngine", "dump_script", "engine", "models_loaded"]
