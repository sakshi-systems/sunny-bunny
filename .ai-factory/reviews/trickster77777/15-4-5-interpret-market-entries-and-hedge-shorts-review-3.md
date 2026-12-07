## Code Review Summary

**Files Reviewed:** 1 changed since the last pass (`tests/test_profile_entries.py`). I also re-checked the whole diff from the base to `98e0df81`: `reading.py`, `rows/announcements.py`, `table.py` and `tests/test_profile_entries.py`. The other changed files are orchestrator artifacts.
**Risk Level:** 🟢 Low

The only change since `d192fe86` is the two-line comment on one test. No code changed.

I re-ran the gates in a separate worktree at `98e0df81` and removed it afterwards. The run's HEAD did not move. `uv run pytest` gave 232 passed, `uv run pyright` gave 0 errors and `uv run ruff check .` was clean.

### Verdicts on the previous findings

1. **The `_Span.references` comment listed only some of the rows with an empty tuple** — **Fixed** (it was already fixed and has not changed since). The current text in `reading.py`:
   ```python
       # Empty for a row whose reference is "none" or "bulk": it names no deal reference of its own.
       references: tuple[Reference, ...]
   ```
   This still matches `_references_of`, which returns `()` for `case "bulk" | "none":`.

2. **The commodity-pin test's comment attributed to O1 something it never says** — **Fixed.** The current text in `tests/test_profile_entries.py`:
   ```python
   def test_commodity_pin_gives_its_timeframe_to_a_market_entry() -> None:
       # O1 — Tickers: the owner quoted «С текущих» as a deal announcement; the commodity
       # pin «📌 Серебро (XAG) - ⟨TF⟩» is a pin per the workload's first channel text grammar
   ```
   - **The O1 part is accurate.** In `### O1 — Tickers` the owner's verbatim answer quotes the message «📌 H / USDT - 4H / С текущих, но это рисковая сделка / #h_l_1». `docs/workloads/telegram-signals.md` § First channel text grammar cites it the same way: "the owner quoted «С текущих» as a deal announcement (O1)".
   - **The commodity-pin part now names its real source.** That is the same section's "Two commodity pins repeat in the saved export and are pins as well: «📌 Серебро (XAG) - ⟨TF⟩»…".

### Context Gates
- **Architecture:** OK. All changes stay inside the `traders_team` profile.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. Task 4.5 in `.ai-factory/roadmaps/trickster77777.md` links to spec `0022`. The row order matches the Announcements table in the workload doc.

### Critical Issues
None.

### New issues
None. The iteration changed only a test comment, and no behavior changed.

### Positive Notes
- The test comment now separates what the owner ruled (O1) from what the workload doc decides (commodity pins). Neither claim is attributed to the wrong source.

REVIEW_PASS