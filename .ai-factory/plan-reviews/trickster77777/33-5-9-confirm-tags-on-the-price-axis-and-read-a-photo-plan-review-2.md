Still reviewing: I've checked the plan against `tags.py`, the domain types and specs 0039/0040, and run probes on box finding and Pillow decoding. Writing up the review now.

## Code Review Summary

**Files Reviewed:** 8. These are the plan, specs 0040 and 0039 (**Shared pins**), `src/analyst/adapters/ocr/tags.py` and `__init__.py`, `src/analyst/domain/signals/evidence.py`, `src/analyst/domain/channel/observations.py` and `tests/test_ocr_tags.py`. I also read the earlier plan review (`…-plan-review-1.md`).
**Risk Level:** 🟡 Medium

All four issues from the earlier review are fixed in this plan: measured versus drawn geometry, deterministic bad bytes, the `with Image.open(...)` context manager, and the wording on `_first_line`.

I ran two probes against the project's own environment (`uv run`, the real `find_boxes`):
1. **Bad bytes.** Both `bytes(range(256)) * 4` and `random.Random(0).randbytes(1024)` raise `UnidentifiedImageError` from `Image.open`. So test case 10's `None` path works with either.
2. **Stacked boxes and colour.**
   - Lime over muted green with a 1 px drawn gap is found as two boxes: `(top=101, h=19)` and `(top=123, h=19)`. The measured gap is 3, as the plan expects.
   - Two **same-colour** red boxes are found as **one** box when the drawn gap is 0, 1 or 2 px: `(101, 41)`, `(101, 41)` and `(101, 42)`.
   - They only separate once the drawn gap is at least 3 px. That gap measures at least 5, which is already past the stack limit.

### Context Gates

- **Architecture — OK.** Nothing here breaks a boundary in ARCHITECTURE.md:
  - The adapter imports only `analyst.domain` and third-party packages.
  - It declares no Protocol; the port is declared with the flow that consumes it (spec **Contact**, 0039 **Package**).
  - The root comes from composition.
- **Rules — OK.** RULES.md sets no project-specific rules that this plan touches.
- **Roadmap — OK.** The plan matches 5.9 in `.ai-factory/roadmaps/trickster77777.md`, which is the next open line after 5.8. Its `Spec:` tag points to 0040, and that spec's links to 0039 and 0034 were followed.
- **Governing spec — OK.** Columns, tick strip, fit, confirmation and reader order all restate 0040 faithfully.

### Critical Issues

1. **Test case 6 (stack) does not say which colours to use, and same-colour boxes merge.**
   - **What happens.** Probe 2 shows that two boxes of the same fill colour, drawn 0–2 px apart, come back from `find_boxes` as one box about 41 px tall. Separate same-colour boxes are always measured at least 5 px apart. So a same-colour pair can never form a stack under the 3 px rule.
   - **How it fails.** The plan draws A and B with a 1 px gap but never says their colours must differ. An implementer who reuses one fill colour, which is natural when tags are drawn by a helper, gets a single merged box at centre ≈ 121.5. The stack test then fails, and nothing points to the reason.
   - **Fix.**
     - In case 6, pin two contrasting fills for A and B, as in the touching-boxes test of `test_ocr_tags.py`: lime (13, 252, 4) with black text over muted green (105, 168, 79) with white text.
     - Add a line to the drawing helper: boxes drawn in the same colour must be at least 3 px apart, or `find_boxes` merges them.
     - Add to the helper that tags meant to stand alone must have a measured gap over 3 px, i.e. drawn gap ≥ 2 px. Otherwise they pick up an allowance. This is what keeps cases 1, 2 and the lone-box half of case 6 from forming stacks by accident.

2. **`Fit.inliers` does not say which inlier count it holds.**
   - **The gap.** The **Choose** step ranks candidates by "more inliers". By then a candidate has two counts: the consensus count at **Stand**, and the smaller count left after **Refit** drops ticks. `Fit(…, inliers: int, rms: float)` holds one of them, and the plan never says which.
   - **Fix.** Pin it to the count remaining after the refit loop, the set the accepted line and its `rms` are computed on. Then both numbers that **Choose** compares come from the same set of ticks.

### Positive Notes

- **One cast, shared.** Moving the single cast into a private `_run` is a clean reading of the Typing pin. `_first_line` keeps its exact logic, because it still only checks `txts`. `read_lines` adds the polygon requirement only for ticks, so `test_ocr_tags.py` really is unchanged.
- **Exception boundary.** `is_file()` runs before the `try`, and the `try` covers only decoding. That is correct, because `FileNotFoundError` and `UnidentifiedImageError` are both `OSError`s. Probe 1 confirms which path the bad-bytes test takes.
- **Measured geometry.** The stack, allowance, blanking and `PriceTag.y` rules all work on measured boxes. The note that the blanking band is the drawn rows ±1 matches the finder's 1 px trim, which probe 2 reproduces.
- **Order of work.** Tag texts are read only after the axes are decided, as the spec's **Reader** section orders. The degenerate-refit guard and the strip's clip bounds close edges the spec leaves open.