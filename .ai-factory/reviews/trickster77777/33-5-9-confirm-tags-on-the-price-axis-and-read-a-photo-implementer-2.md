I fixed the review's one critical issue in `src/analyst/adapters/ocr/reader.py`. A file that exists but can't be opened (for example `PermissionError`) now raises instead of returning `None`.

`read` now reads the file with `path.read_bytes()` before the `try`, so access errors propagate. The `try` covers only `Image.open(io.BytesIO(data))` and the conversion. The `except OSError` can therefore catch only what Pillow raises while decoding: `UnidentifiedImageError` or a truncated-image error.

The gates pass: `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes all 560 tests. I did not add a test for the permission case.

No deviations: the review's fix applied as written.