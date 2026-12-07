## Code Review Summary

**Files Reviewed:** 5 (`src/analyst/adapters/ocr/axis.py`, `reader.py`, `tags.py`, `__init__.py`, `tests/test_ocr_reader.py`)
**Risk Level:** 🟢 Low

I re-ran the gates in a separate detached worktree at `2b69db31`. `tests/test_ocr_reader.py` and `tests/test_ocr_tags.py` gave 14 passed. Ruff reports "All checks passed!" and pyright reports 0 errors. `grep -rn "cast("` finds one cast, in `_run` in `tags.py`.

### Context Gates
- **Architecture — OK.** The adapter lives in `adapters/ocr/` and imports only `analyst.domain` and third-party packages. It declares no Protocol, which matches ARCHITECTURE's Chart evidence axis and the spec's **Contact** (0041 builds the class directly).
- **Rules — OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap — OK.** Task 5.9 in `.ai-factory/roadmaps/trickster77777.md` links to spec 0040. The work matches both the contract line and the governing doc's "Confirming a tag" in `docs/workloads/telegram-signals.md`.

### Critical Issues

1. **`reader.py`, `RapidOcrChartReader.read`: `except OSError` also catches file-access errors, not only decoding errors.**
   - **What the spec says.** Spec 0040 **Reader** returns `None` only for a file Pillow cannot decode: `PIL.UnidentifiedImageError`, or an `OSError` from a truncated file. It then says: "No other exception is caught."
   - **What the code does.** `Image.open(path)` opens the file itself inside the `try`. Any OS-level failure to open the file therefore lands in the same `except OSError` and becomes `None`.
   - **Reproduced.** On a file with mode `000`, `Image.open(Path(...))` raises `PermissionError`. That is a subclass of `OSError`, so `read` returns `None`.
   - **Why it matters.** A deployment fault, such as wrong permissions on the export folder, looks like "the photo cannot be decoded". 0041 and the profile then treat the photo as unreadable with no signal. This is the silent-failure case the spec's "fact of composition" ruling is meant to keep loud. The plan's own assumption ("the `except OSError` covers only Pillow decoding") is not true while the `open` happens inside the `try`.
   - **Fix (within the task's files).** Read the file before the `try`, so the `try` covers only Pillow:
     ```python
     path = self._root / photo.path
     if not path.is_file():
         raise FileNotFoundError(path)
     data = path.read_bytes()  # access errors propagate
     try:
         with Image.open(io.BytesIO(data)) as opened:
             rgb = np.asarray(opened.convert("RGB"), dtype=np.uint8)
     except OSError:
         return None
     ```
     With this change, the `OSError` caught can only be `UnidentifiedImageError` or Pillow's "image file is truncated" error, which is exactly what the spec allows.

### Positive Notes
- **Fit.** `fit_ticks` / `_candidate` follow the spec's **The fit** exactly:
  - the strict `>` keeps the earlier pair on a tie;
  - `best_count * 2 <= count` rejects any candidate without more than half the ticks;
  - the refit loop stops at 3 inliers and rejects the candidate when its worst residual is still over 2.5;
  - `inliers` and `rms` come from the same final set;
  - a degenerate refit, where all inliers share one `g`, returns `None` instead of dividing by zero.
- **Blanking.** `read_ticks` uses the right half-open overlap test (`box.left < high and box.left + box.width > low`). Its row range is `[top-2, top+height+2)`, which is 2 px on each side. It works on a contiguous copy, so the image is never changed.
- **Engine output.** `read_lines` relies on `txts` and `boxes` staying the same length. RapidOCR's `filter_by_text_score` filters them together, so `zip(strict=True)` is safe and would fail loudly if that ever stopped being true.
- **Work order.** Tag texts are read only for axis columns, after the axes are decided, as the spec requires. Axis indices count only axis columns, which the "too few ticks" test checks: the weak column takes no axis number.
- **Tests.**
  - The drawings use measured geometry correctly. In the stack case, a 1 px drawn gap measures 3 px, and contrasting fills keep `find_boxes` from merging the boxes.
  - The no-fit case uses scrambled ticks, which get only 2 inliers on either scale, so it really tests "no fit".
  - The log case cannot pass on the linear candidate.