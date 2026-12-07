## Code Review Summary

**Files Reviewed:** 4 source/test files: `table.py`, `reading.py`, `rows/pendings.py` and `tests/test_profile_pendings.py`. The diff also adds run artifacts under `.ai-factory/`. I also read spec 0024, contract line 4.7 and the docs table rows.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The profile imports only from the domain (`BulkReference` comes from `analyst.domain.channel`, next to `FactStop`), so no new dependency boundary is crossed.
- **Rules:** OK. RULES.md sets no project-specific rules.
- **Roadmap:** OK. This is the open task **4.7 — Interpret pending cancels** in `roadmaps/trickster77777.md`. Its `Spec:` tag points to `specs/trickster77777/0024-interpret-pending-cancels.md`.
  - The spec's **After** rows and tests are all present.
  - The four **Contact** points hold:
    - «Кроме товарки» is a gap on `deal`, not a ticker exception.
    - The 8803 line `#link_l_11 - этот откупился` yields no fact.
    - The bulk selector, tickers and direction are asserted by hand.
    - A bulk fact names no deal.
- **Docs table:** OK. The six wordings match the docs rows for «снял отложку» through «Кроме товарки» in `docs/workloads/telegram-signals.md` byte for byte, along with their kinds, reference types and gaps.

### Verification performed
- I made a separate worktree at `ae261c1`. There `uv run pytest` passed (246 tests), `uv run pyright` reported 0 errors, and `uv run ruff check .` was clean.
- **Blast radius.** I interpreted every message in the saved sample export at the base commit and again at `ae261c1`, then compared the results.
  - Exactly eight messages change, each from `not processed / outside the vocabulary` to facts.
  - Five are the planned cases: 8706, 8716, 8803, 9001 and 9046.
  - The other three are 8783 (`#axs_l_2 - снял эту отложку`), 8788 (`#zro_l_1 - снял эту отложку`) and 9200 (`#zec_l_16 - снял эту отложку`). Each now gives a correct tag-referenced `pending cancel` under the «снял эту отложку» row.
  - No message that already gave facts changes, and nothing raises.
- **Guard.** The new `Row.__post_init__` check requires a `bulk` selector on an action row with reference `"bulk"` and forbids it on every other row. All 73 rows pass it: 13 action/tag, 2 action/listed tags, 2 action/bulk, 6 qualifier/none and 50 remark/none.
  - The `()` fallback in the `"bulk"` arm of `_references_of` can be reached only by a non-action row, so the `ValueError` in `_candidates` can no longer fire for a well-formed bulk action row.
- **Qualifier reach.** In 9001, «* Кроме товарки» sits on a line of its own. The existing rule that a line holding only qualifiers acts on the nearest action row before it carries it to the bulk fact, so the `deal` gap lands, as asserted.

### Critical Issues
None.

### Positive Notes
- The selector is data on the row, and the constructor rejects a bulk action row without one. `read` stays unchanged, and task 4.12 can extend the selector without touching the reading flow.
- Both bulk rows share one `_ALL_REMAINING_PENDINGS` constant, so the selector is defined once.
- The tests check by hand the one thing the oracle skips, the `BulkReference` selector. That is the one place this change could fail silently.
- The 8803 test checks the order of the listed tags and that `link_l_11` gives no fact, which pins the spec's Contact point directly.
- Each new test cites its ruling (O7, O17, O22, O23), as the existing tests do.
- The implementer reverted the unrelated `ruff format` churn, so the diff holds only the intended changes.

REVIEW_PASS