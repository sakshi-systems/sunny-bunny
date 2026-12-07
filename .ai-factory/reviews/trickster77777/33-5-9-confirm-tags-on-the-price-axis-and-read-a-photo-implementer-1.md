`RapidOcrChartReader(root).read(photo)` is built and works: it turns a photo into `ChartEvidence | None`. All three gates are clean: `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes all 560 tests. `tests/test_ocr_tags.py` still passes unchanged, and `grep -rn "cast(" src/analyst/adapters/ocr` shows exactly one cast, in `tags.py`.

- **`tags.py`:**
  - A private `_run` now holds the adapter's single `cast`.
  - `_first_line` calls `_run` with unchanged behaviour.
  - A new public `read_lines(engine, rgb)` returns `(text, mean polygon y)` per line, and `()` when `txts` or `boxes` is missing or empty.
- **`axis.py` (new):** `Column`, `Tick` and `Fit` (with `y_at`) are frozen, slotted dataclasses. `group_columns`, `read_ticks`, `fit_ticks`, `stack_allowances` and `confirm` follow the task spec's numbers and order, and `axis.py` never casts. `stack_allowances` returns a dict keyed by `Box`.
- **`fit_ticks`:** the pairwise consensus runs for the linear and the log candidate. It does the refit loop, the 2.5 px acceptance and the choice by inliers then RMS. A refit where all inliers share one `g` rejects the candidate.
- **`reader.py` (new):**
  - `RapidOcrChartReader` checks `is_file()` before the `try`, so a missing file raises `FileNotFoundError`. Decoding sits in `try/except OSError`, which gives `None`.
  - It follows the spec's work order, reading tag texts only after the axes are decided, and returns tags sorted by `(axis, y)`.
- **`__init__.py`:** exports `RapidOcrChartReader`.
- **`tests/test_ocr_reader.py` (new):** all ten cases, each commented `# N1 — the OCR provider:`. The stack case has comfortable margin: B's displacement measures 20.93 px against its 23 px limit.

No deviations: the files matched the plan.