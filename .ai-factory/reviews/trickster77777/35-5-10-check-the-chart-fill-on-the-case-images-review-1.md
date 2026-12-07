## Code Review Summary

**Files Reviewed:** 4 (`tests/profile_oracle.py`, `tests/test_profile_oracle.py`, `tests/test_chart_cases.py`, `pyproject.toml`). The `.ai-factory/` run artifacts were not reviewed as code.
**Risk Level:** 🟢 Low

I re-ran the gates on a working tree that matches `3263b73b` for `tests/` and `pyproject.toml`:
- `uv run pyright`: 0 errors.
- `uv run ruff check .`: clean.
- `uv run pytest`: 594 passed in 56 seconds.

### Context Gates
- **Architecture: OK.** The changes stay inside `tests/` and `pyproject.toml`. The product domain does not import reference data. The ARCHITECTURE section on the test suite (`tests/` and gate configuration in `pyproject.toml`) is respected.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work matches `.ai-factory/roadmaps/trickster77777.md` 5.10 and its spec, `0041-check-the-chart-fill-on-the-case-images.md`. The prerequisite 5.9.1 is `[x]`.
- **Spec conformance: OK.**
  - `_SHARED_ATTRIBUTES` covers every `Fact` field except `action_class`, `levels`, `stop` and `gaps`. Action class has its own check. So "a pair may differ only in `levels`, `stop` and `gaps`" holds exactly.
  - `CHART_GAPS` holds exactly 8763, 8768, 8774, 8833 and 8936, each with its rule. 8774's "the same as 8768" is written out in full, which is fine.
  - The `slow` marker is registered with `--strict-markers` and is not deselected by default.
  - The declared DEVIATION about 8701 is correct. The text-only fact lists only a `levels` gap, so the stop is filled through the "neither stated nor gapped, now stated" branch.

### Critical Issues
None.

### Minor Issues

1. **A comment cites ruling O24 for something O24 does not say.**
   - **Where:** `tests/test_profile_oracle.py`, in `test_filled_levels_agree_in_count_and_price_with_the_case`.
   - **The comment:** `# O24 — an omission is not noticed by the comparison; the fill check notices it.`
   - **Why it is wrong:** O24 ("how far the chart arbitrates level counts") decides whether chart counts arbitrate the "по … линиям" family alone. It says nothing about the oracle passing an omission. That comes from the oracle's own gap-aware rule (task spec 0020 and the docstring of `profile_oracle.py`).
   - **Why it matters:** The spec asks every test to cite "the ruling it pins". A wrong citation sends a reader to the owner-answers file for a rule that is not there.
   - **Fix:** Name the oracle rule instead, for example `# The comparison passes an omission by design; the fill check's count notices it.`

2. **A setup step in the skip test does nothing.**
   - **Where:** `tests/test_profile_oracle.py`, in `test_element_still_listed_as_a_gap_is_skipped`.
   - **The problem:** The line before asserts `text_only_fact(obs).gaps == (LEVELS_GAP-equivalent, STOP_GAP-equivalent)`. So `unfilled = replace(text_only, gaps=(LEVELS_GAP, STOP_GAP))` returns a fact equal to `text_only`. That assertion also calls `text_only_fact(obs)` again, which re-runs the profile, instead of using the local `text_only`.
   - **Effect:** The first half of the test only checks that an unchanged reading gives `()`. That is true but is not the skip it claims to pin. The second half (`wrong`) does pin the skip properly.
   - **Fix:** Drop the redundant `replace` and assert on `text_only` directly. Also use the local `text_only` in the gap assertion.

### Positive Notes
- `_partner_role` gives the pending-change pairing a single home, and both `_level_mismatches` and `_filled_level_mismatches` use it. This follows the plan's one-home intent.
- The fill check copies the existing oracle's shape: an identity guard, ending checks that return one line, and class-position pairing through `_case_pairs`. `filled_by_result` reuses that same pairing, so the slow test cannot drift from the oracle.
- The extra line for "stop is filled but the fact states none" closes a real hole. Without it, a gap that disappears without a stated stop would count as filled and pass with nothing checked.
- `CachedReader`, the module-scoped fixtures and the computed selection `SELECTED` meet the spec's "selection is a rule, not a list" and "no reader output recorded" requirements cleanly.
- The parser for `chart_elements` validates the element through `_element` and filters by both `ref` prefix and `flag`, as the spec requires.