Python is now capped to 3.12–3.14, the dev interpreter is pinned to 3.12, and the five OCR packages are declared. All gates pass on the rebuilt 3.12 environment.

- **Range and pin:** `pyproject.toml` has `requires-python = ">=3.12,<3.15"`. A new `.python-version` contains `3.12`. I left the pyright and ruff version settings alone.
- **Dependencies:** I added `rapidocr>=3.10,<4`, `onnxruntime>=1.32,<2`, `opencv-python-headless>=5.1,<6`, `Pillow>=13,<14` and `numpy>=2.5,<3` after the two pydantic entries.
- **Lock and environment:** `uv lock` ran. `uv.lock` now has `requires-python = ">=3.12, <3.15"` plus the five packages and their transitive requirements. `uv sync` recreated `.venv`, and `.venv/bin/python --version` prints 3.12.16.
- **README:** the setup line now reads "Install Python 3.12 to 3.14 and uv…".
- **Gates:** `uv run pyright` reported 0 errors. `uv run ruff check .` passed. `uv run pytest` passed with 449 tests. The `grep` for the OCR packages in `src` returned nothing. `import rapidocr, onnxruntime, cv2, PIL, numpy` succeeds in the venv.

No deviations: the files matched the plan.