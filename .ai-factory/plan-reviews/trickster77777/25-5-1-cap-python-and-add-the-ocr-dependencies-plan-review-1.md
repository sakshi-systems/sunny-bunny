## Plan Review Summary

**Plan:** 5.1 — Cap Python and add the OCR dependencies
**Risk Level:** 🟢 Low

The plan is correct. I made each planned change in a scratch copy of the repository, outside the run's tree, and every step worked as described.

### Context Gates
- **Roadmap / task spec:** OK. The plan matches the contract line for 5.1 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0032-cap-python-and-add-the-ocr-dependencies.md`. It covers:
  - the `requires-python` range;
  - the `.python-version` file holding `3.12`;
  - the five dependencies, with the bounds and casing from the spec's table;
  - the re-lock;
  - the README setup line;
  - the rule that nothing in `src` imports a provider.

  The phase note `05-extract-the-first-channels-chart-evidence.md` states the same range and pin.
- **Architecture:** OK. This is a dependency and tooling change only, with no change to module boundaries.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Docs:** OK. The README setup line is the only place in `docs/`, `CLAUDE.md`, `README.md` and `ARCHITECTURE.md` that states a Python version, so "Docs: no" plus the README edit covers all of them.

### Checked against the codebase
- `pyproject.toml` currently has `requires-python = ">=3.12"` and only the two pydantic entries. Pyright's `pythonVersion` and ruff's `target-version` are already 3.12, as the plan assumes.
- No `.python-version` file exists. `.venv/bin/python --version` prints 3.15.2, and the `uv.lock` header has `requires-python = ">=3.12"`.
- `uv python list` shows Homebrew `cpython-3.12.16` at `/opt/homebrew/bin/python3.12`, so the interpreter assumption holds.
- The `src` guard grep currently finds nothing.

### Scratch-copy results
- **`uv lock`** (uv 0.13.6) resolved and wrote `requires-python = ">=3.12, <3.15"`, which is exactly the format the plan expects. It locked:
  - rapidocr 3.10.0
  - onnxruntime 1.32.0
  - opencv-python-headless 5.1.0.95
  - pillow 13.0.0
  - numpy 2.5.5

  These are the versions in the spec's table. It also added transitive packages such as omegaconf, pyclipper, shapely, requests and protobuf.
- **Rebuilding the venv:** I started from a `.venv` on 3.15, as in the real repository. `uv sync` printed "Removed virtual environment", recreated the venv on CPython 3.12.16 and installed everything from wheels, with no source builds. So the plan is right that `uv sync` replaces the 3.15 venv on its own.
- **Checks on the new 3.12 venv:**
  - `uv run python -c "import rapidocr, onnxruntime, cv2, PIL, numpy"` succeeds.
  - `uv run pyright` reports 0 errors.
  - `uv run ruff check .` passes.
  - `uv run pytest` passes 449 tests.
  - The `src` guard grep finds nothing.

### Critical Issues
None.

### Positive Notes
- The plan keeps the change small: it leaves `[tool.uv]` and `[dependency-groups]` alone and forbids hand-editing `uv.lock`.
- If there is no network, it reports a halt instead of loosening the declared versions.
- It states and checks the interpreter switch, rather than assuming it.
- It runs all three project checks on 3.12 and confirms no provider import landed in `src`.

PLAN_REVIEW_PASS