"""The OCR engine behind the chart reader: a recogniser over label-box crops, behind a small Protocol.

The provider is RapidOCR (``rapidocr-onnxruntime``, Apache-2.0) running PP-OCRv4 recognition
models as ONNX on ``onnxruntime`` (MIT), CPU only. The wheel ships its models — a 4.6 MB
detector, a 0.6 MB direction classifier and an 11 MB recogniser — so nothing is downloaded at
install or at first run. The reader locates label boxes by colour itself and hands the engine
one crop per box, so only the recogniser runs: the detector, the slow part on a full page, is
never needed. A fake engine in the tests scripts the texts, so the reader's two-pass and doubt
logic is tested without the model.

The package has no type stubs; it is kept behind ``Any`` at this one seam so its unknown types
never leak into the adapter's own signatures.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol, cast

import numpy as np
from numpy.typing import NDArray

__all__ = ["OcrEngine", "RapidOcrEngine", "ScriptedEngine"]

RGBImage = NDArray[np.uint8]
_MIN_SCORE = 0.5


class OcrEngine(Protocol):
    """Reads one text line from each image, in order; ``None`` where nothing legible was found."""

    def read_lines(self, images: Sequence[RGBImage]) -> list[str | None]: ...


class RapidOcrEngine:
    """RapidOCR's recogniser over cropped label boxes, loaded on first use.

    ``model_path`` names an alternative recognition model (an ``.onnx`` file); by default the
    PP-OCRv4 recogniser in the wheel is used. A reading below ``min_score`` confidence counts as
    nothing legible: the reader would rather doubt a label than carry a weak reading.
    """

    def __init__(self, model_path: Path | None = None, *, min_score: float = _MIN_SCORE) -> None:
        self._model_path = model_path
        self._min_score = min_score
        self._ocr: Any = None

    def read_lines(self, images: Sequence[RGBImage]) -> list[str | None]:
        if not images:
            return []
        ocr = self._engine()
        results = cast_lines(ocr.text_rec(list(images), False))
        texts: list[str | None] = []
        for text, score in results:
            texts.append(text if text.strip() and score >= self._min_score else None)
        return texts

    def _engine(self) -> Any:
        if self._ocr is None:
            from rapidocr_onnxruntime import RapidOCR  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType, reportUnknownMemberType]

            options: dict[str, str] = {} if self._model_path is None else {"rec_model_path": str(self._model_path)}
            self._ocr = RapidOCR(**options)
        return self._ocr


def cast_lines(results: object) -> list[tuple[str, float]]:
    """RapidOCR's ``(text, score)`` list as typed data; anything shaped otherwise reads as nothing."""
    lines: list[tuple[str, float]] = []
    if not isinstance(results, tuple) or not results or not isinstance(results[0], list):
        return lines
    for item in cast(list[Any], results[0]):
        if not isinstance(item, (list, tuple)):
            continue
        parts: list[Any] = list(cast(Sequence[Any], item))
        if len(parts) >= 2 and isinstance(parts[0], str):
            score = float(parts[1]) if isinstance(parts[1], (int, float)) else 0.0
            lines.append((parts[0], score))
    return lines


class ScriptedEngine:
    """An engine that returns scripted texts in order, for tests of the reader's own logic.

    ``texts`` are consumed per image across calls; a ``None`` is a label the engine could not
    read. A scripted text the parser would reject (``"09:39:12"``) exercises the doubt path.
    """

    def __init__(self, *texts: str | None) -> None:
        self._texts = list(texts)
        self.calls: list[int] = []

    def read_lines(self, images: Sequence[RGBImage]) -> list[str | None]:
        self.calls.append(len(images))
        out: list[str | None] = []
        for _ in images:
            out.append(self._texts.pop(0) if self._texts else None)
        return out
