## Plan Review Summary

**Plan:** 5.8 — Find the price tags of a chart image
**Risk Level:** 🟢 Low

I found no problems in the plan.

### Context Gates
- **Roadmap — OK.** `.ai-factory/roadmaps/trickster77777.md` has an open `5.8` line. Its `Spec:` tag names `0039-find-the-price-tags-of-a-chart-image.md`. The plan follows that spec, including the Typing and Drawn-images pins that rescue 0005 changed (commit `74e1980`). The sidecar is at `planned:1` on base `d30b037`, which matches that rollback.
- **Architecture — OK.** `ARCHITECTURE.md` already names `adapters/ocr/` for chart evidence from a photo. The plan imports only `analyst.domain.signals` and the third-party libraries, declares no Protocol (the port belongs to the flow that uses it), and adds a grep gate to show that nothing in `domain/`, `ports/` or `profiles/` imports the adapter. This fits the dependency rules.
- **Rules — OK.** `RULES.md` sets no project-specific rules.
- **Governing spec — OK.** `docs/workloads/telegram-signals.md` has the "Product boundary" and "First channel chart grammar" sections (Chart evidence, Detection limit, Colour classes) that the plan cites. Nothing in the plan conflicts with them.

### Codebase assumptions checked against what is installed
- **Libraries.** Installed versions are rapidocr 3.10.0, opencv 5.1.0, numpy 2.5.5 and Pillow 13.0.0. `rapidocr.utils.output.RapidOCROutput` exists, and its `txts` is `Optional[Tuple[str]]`. `RapidOCR.__call__` returns a four-member union, so the one `cast` is needed and enough. The ONNX models ship inside the package, so the tests need no network.
- **Domain types.** `Colour` and `parse_price` are exported from `analyst.domain.signals`. `Colour` has `red`, `green` and `blue` int fields.
- **Code style.** `Box` copies the frozen, slotted dataclass style of `evidence.py`, and `__init__.py` copies the re-export style of `adapters/telegram/__init__.py`. The test comment style `# N1 — the OCR provider: …` matches `tests/test_profile_chart_takes.py` (`# O8 — Prices: …`). The ruling `### N1 — the OCR provider` exists in `reference/telegram-signals/owner-answers.md`.

### Prototype check
I built a throwaway version in a temporary directory outside the repo. It followed the plan literally: the steps, thresholds and typing rules, the 640×400 canvas, x = 500, inclusive rectangle end points, and `load_default(size=16)`. Then I ran strict pyright and the four test cases against it, and deleted it afterwards.

- **Strict pyright passes** on `tags.py` with no errors. It uses one `cast` and no `type: ignore`. The cv2 results stay inferred, and slicing a `MatLike` (`blurred[:, :, c]`) type-checks. `np.hypot(gx, gy)` on raw `Sobel` results also type-checks, followed by `np.max(np.stack(...)) < 200` into an `NDArray[np.bool_]`. The plan's "Typing pin" is therefore sound.
- **Four separate boxes:** 4 found, each at `(501, top+1, 68, 19)`. The 1 px inset is what the plan predicts. Each colour is exact, the centre `(535.0, top+10.5)` is within 1 px, and all four texts read correctly.
- **Two touching boxes:** both found with exact colours, centres within 0.5 px, and both texts read correctly.
- **Background-only image:** returns `()`.
- **Box in the background colour:** not found.

### Critical Issues
None.

### Positive Notes
- The plan settles the three questions the spec left open (which image each step reads, the canvas size and inclusive end points, and the typing rules). It settles them as the rescued spec does, without adding behaviour of its own.
- It asserts each box's centre within 1 px instead of exact rectangles. That correctly allows for the inset caused by the Sobel border.
- The background-colour test claims only what it really pins: the box merges into the background region and is not found. It does not claim to exercise the background-centre check.
- The gates section tells the implementer to report a misread rather than retune thresholds, which keeps the spec's fixed numbers intact.

PLAN_REVIEW_PASS