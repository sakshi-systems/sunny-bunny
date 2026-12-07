# Cap Python and add the OCR dependencies

## Now

*Close the first channel's vocabulary* has landed ([0030](0030-close-the-first-channels-vocabulary.md)). `pyproject.toml` declares `requires-python = ">=3.12"` and two dependencies, `pydantic>=2,<3` and `pydantic-settings>=2,<3`, each capped at its next major. Pyright's `pythonVersion` and ruff's `target-version` already name 3.12. No `.python-version` file exists, the `.venv` runs Python 3.15, `uv.lock` carries `requires-python = ">=3.12"`, and the README's setup line says "Install Python 3.12+". No OCR library is declared and nothing in `src/` imports a provider.

[The phase note](05-extract-the-first-channels-chart-evidence.md) states the provider and the Python range it needs, and [Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary) states the provider's kind: an in-process library with a bundled model.

## After

**Python range.** `requires-python = ">=3.12,<3.15"` in `pyproject.toml`, and a `.python-version` file at the repository root whose one line is `3.12`. The tool settings of pyright and ruff stay on 3.12.

**Dependencies.** These entries join `dependencies`, each in the style of the two already there, a lower bound and the next major as the cap:

| Package | Declared | Version the measurements ran on |
|---|---|---|
| `rapidocr` | `rapidocr>=3.10,<4` | 3.10.0 |
| `onnxruntime` | `onnxruntime>=1.32,<2` | 1.32.0 |
| `opencv-python-headless` | `opencv-python-headless>=5.1,<6` | 5.1.0.95 |
| `Pillow` | `Pillow>=13,<14` | 13.0.0 |
| `numpy` | `numpy>=2.5,<3` | 2.5.5 |

All of them are declared directly because the OCR adapter imports `rapidocr`, `cv2`, `PIL` and `numpy`, and `onnxruntime` is the runtime `rapidocr` runs on and is not among its requirements. `opencv-python-headless`, `Pillow` and `numpy` are also requirements of `rapidocr`; the direct declaration states the adapter's own imports.

**Lock and setup line.** `uv.lock` is re-locked and carries the new range. The README's setup line states Python 3.12 to 3.14 in place of "3.12+".

**Models.** `rapidocr`'s models, the PP-OCRv6 detection and recognition small models and the classifier mobile model, ship inside its wheel, so nothing is downloaded at run time.

**Tests.** No test of its own; the existing suite runs under 3.12.

**Rulings.**

- `### N1 — the OCR provider`

In [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- `uv sync` rebuilds the `.venv` on 3.12, because the pin selects it and 3.15 is outside the range; `uv python list` shows 3.12.16 from Homebrew, 3.14.10 managed by uv and 3.15.2 from Homebrew on the development machine.
- The first `uv sync` after the change downloads the wheels, so a sandbox without network fails there.
- The versions of the table are the ones the spike over the saved export ran on; a lower bound under them is untested.
- Pyright reads the `.venv` through its own settings, so the new packages are typed from their installed copies: `rapidocr` ships `py.typed`, `cv2` ships stubs, and `numpy` and `Pillow` are typed.
