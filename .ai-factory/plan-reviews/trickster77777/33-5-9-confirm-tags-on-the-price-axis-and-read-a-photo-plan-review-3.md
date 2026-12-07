## Plan Review Summary

**Files Reviewed:** 9
- The plan, spec 0040, and spec 0039's **Shared pins**.
- `src/analyst/adapters/ocr/tags.py` and `__init__.py`.
- `src/analyst/domain/signals/evidence.py` and `src/analyst/domain/channel/observations.py`.
- `tests/test_ocr_tags.py`.
- The installed `rapidocr` package (`main.py`, `utils/output.py`, `utils/process_img.py`).

I also read the two earlier plan reviews for this task.

**Risk Level:** 🟢 Low

### Context Gates

- **Architecture — OK.** ARCHITECTURE.md describes `adapters/ocr/` as "chart evidence from a photo: price tags with measured colour, OCR text, position and tick-fit confirmation", and the plan builds exactly that.
  - The adapter imports only `analyst.domain` and third-party packages.
  - It declares no Protocol. Spec 0040 (**Contact**) and spec 0039 (**Package**) both say the port belongs to the flow that uses it.
- **Rules — OK.** RULES.md sets no project-specific rules.
- **Roadmap — OK.** The plan matches 5.9 in `.ai-factory/roadmaps/trickster77777.md`, the first open line after 5.8 `[x]`. The line's `Spec:` tag points to 0040. I followed 0040's links to 0039 (**Shared pins**) and checked the domain types they name.
- **Governing spec — OK.** The plan follows 0040 closely:
  - **Columns:** the 8 and 40 px edge tolerances, and the first member as reference.
  - **The price axis:** the `x0 - 6` / `x1 + 4` strip, blanking ±2 rows, 2× cubic resize, and at least 3 positive ticks.
  - **The fit:** the 2.0 px inlier band, the stand and refit rules, the 2.5 px residual, and choosing by inliers then RMS.
  - **Confirmation:** 4.0 px plus the stack allowance.
  - **Reader:** the order of work.

  Both earlier reviews' findings are fixed in this plan: measured versus drawn geometry, contrasting fills for the stack case, which inlier count `Fit` keeps, deterministic bad bytes, and the context-managed `Image.open`.

### What I checked against the code

1. **RapidOCR output when nothing is detected.** A blank or fully blanked strip, as for the stray column in case 3, makes `detect_and_crop` raise `RapidOCRError` inside the engine. `run_ocr_steps` catches it, and `build_final_output` returns an empty `RapidOCROutput()`.
   - So `engine(rgb)` does not raise on an empty strip.
   - The plan's guard ("`()` when `txts` or `boxes` is `None` or empty") covers that case exactly.
   - Detection boxes and texts are filtered together, so the indices of `boxes` and `txts` stay aligned.
2. **Strict typing of `read_lines`.** I wrote the planned `_run` / `read_lines` as a scratch file and type-checked it with the project's strict pyright config: 0 errors. That code holds one `cast`, uses `np.asarray(output.boxes, dtype=np.float64)` and takes `polygons[i, :, 1].mean()`.
3. **The tick strip on a drawn chart.** I drew a chart as the plan describes:
   - background (19, 23, 34), light tick labels left-anchored at x + 2, `load_default(size=16)`;
   - one lime 70×21 box at x = 500.

   I then ran the planned strip read: clip, blank, 2× cubic, one engine pass, and the polygon's mean y halved.
   - `find_boxes` returns only the tag box (68×19, trimmed). The tick labels make no false boxes.
   - Linear ticks `110.00…85.00` read exactly, with y within 0.25 px of the drawn rows.
   - Log ticks `80/40/20/10` read exactly, with y within 1.1 px.
   - A `0` label reads as `"0"`. The plan's `> 0` rule drops it, as the spec wants.

   So the plan's assumptions hold on real code: the narrow strip is read, light-on-dark text is read, and polygon y lines up with label position.
4. **Case 6 stack margin.** The two boxes measure `top_a+1, h=19` and `top_a+23, h=19`, a gap of 3, so they are a stack. B gets an allowance of 19 and is confirmed when 21 + fit error ≤ 23. The measured tick error is ≤ 1.1 px, so this holds. The lone box, at 21 > 4, is unconfirmed.
5. **The exception boundary.** `is_file()` runs before the `try`, and `except OSError` wraps only `Image.open` and `convert`. This matches the spec: Pillow errors, including truncated files that fail at load, give `None`, and nothing else is caught.

### Critical Issues

None.

### Positive Notes

- **One cast.** Keeping the single `cast` in a private `_run` that both readers use satisfies the Typing pin and leaves `_first_line`, and so `test_ocr_tags.py`, unchanged.
- **Measured geometry stated.** The plan writes down the measured-geometry facts the implementer would otherwise find the hard way: the 1 px trim, the blanked band being the drawn rows ±1, and same-colour boxes merging. These are the silent failures in the drawn tests.
- **Fit details pinned.** `Fit.inliers` is the post-refit count, so **Choose** compares inliers and RMS from one set. The degenerate-refit guard covers an edge the spec leaves open without changing any rule.
- **Order of work.** Tag texts are read only after the axes are decided, as the spec's **Reader** section orders. This avoids OCR work on boxes that get dropped.
- **Gates.** The gate step checks that `test_ocr_tags.py` passes unchanged and that the package holds exactly one `cast(`.

PLAN_REVIEW_PASS