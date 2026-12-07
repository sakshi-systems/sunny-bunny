# Plan: 5.1 — Cap Python and add the OCR dependencies

## Context
This task limits the project to Python 3.12–3.14, pins the development interpreter to 3.12 and declares the in-process OCR provider stack: `rapidocr`, `onnxruntime`, `opencv-python-headless`, `Pillow` and `numpy`. This lets later Phase 5 tasks import them. The versions and rationale come from the task spec `.ai-factory/specs/trickster77777/0032-cap-python-and-add-the-ocr-dependencies.md` and the Phase 5 phase note. Nothing in `src/` imports a provider in this task.

Assumptions:
- The interpreter is a Homebrew 3.12. Per the spec it is 3.12.16 and is present on the development machine.
- `uv sync` needs network access to fetch the wheels.

## Settings
- Testing: no
- Logging: minimal
- Docs: no

## Tasks

### Declare the range and dependencies

- [ ] **Cap the Python range and pin the interpreter**
  Files: `pyproject.toml`, `.python-version`
  - In `[project]`, change `requires-python = ">=3.12"` to `requires-python = ">=3.12,<3.15"`.
  - Create `.python-version` at the repository root. Its only line is `3.12`, followed by a trailing newline.
  - Leave `[tool.pyright] pythonVersion = "3.12"` and `[tool.ruff] target-version = "py312"` as they are.

- [ ] **Declare the OCR dependencies** (depends on Cap the Python range)
  Files: `pyproject.toml`
  - Add these entries to `[project].dependencies` after the two pydantic entries. Use the same style as the existing ones: a lower bound plus the next major as the cap.
    - `"rapidocr>=3.10,<4"`
    - `"onnxruntime>=1.32,<2"`
    - `"opencv-python-headless>=5.1,<6"`
    - `"Pillow>=13,<14"`
    - `"numpy>=2.5,<3"`
  - Do not touch `[tool.uv]`, `[dependency-groups]` or any other section.

### Re-lock and update setup text

- [ ] **Re-lock and rebuild the environment on 3.12** (depends on Declare the OCR dependencies)
  Files: `uv.lock`, plus `.venv` (not tracked)
  - Run `uv lock`. Confirm `uv.lock` now has `requires-python = ">=3.12, <3.15"` (uv's own formatting) and entries for the five packages and their transitive requirements.
  - Run `uv sync`. The `.venv` is on 3.15, which is outside the new range, so uv should recreate it on 3.12. Confirm with `.venv/bin/python --version`, which should print 3.12.x.
  - Do not edit `uv.lock` by hand.
  - If `uv sync` fails because there is no network, report it as a halt cause. Do not change the declared versions to work around it.

- [ ] **State the range in the README setup line** (depends on Cap the Python range)
  Files: `README.md`
  - In the `## Repository setup` area, change "Install Python 3.12+ and [uv](…)" so it gives the range from 3.12 to 3.14, for example "Install Python 3.12 to 3.14 and [uv](…)". Keep the rest of the sentence and the link unchanged.

### Verify

- [ ] **Run the gates under 3.12 and check the guards** (depends on Re-lock and rebuild, State the range in the README)
  Files: none changed
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All three must pass on the 3.12 venv, with no new tests.
  - Check the guard: `grep -rnE "rapidocr|onnxruntime|cv2|PIL|numpy" src` must return nothing, because no provider import lands in `src` in this task.
  - Optionally confirm the packages import inside the venv without adding any code: `uv run python -c "import rapidocr, onnxruntime, cv2, PIL, numpy"`.