## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/profiles/traders_team/chart.py`, `src/analyst/profiles/traders_team/reading.py`, `tests/test_profile_chart_changes.py`), plus the iteration's `.ai-factory` plan artifacts
**Risk Level:** 🟢 Low

I ran the gates in my own detached worktree at `bc2149f`, which I removed afterwards: `uv run pyright` gave 0 errors, `uv run ruff check .` passed, and `uv run pytest` passed 533 tests.

### Context Gates
- **Architecture:** OK. The change stays inside the profile's `chart.py` and the docstring of `reading.py`. No new dependencies cross a module boundary.
- **Rules:** OK. Every test comment cites a ruling by name (O8, O24), and no comment cites the plan layer.
- **Roadmap:** OK. Contract line 5.6 in `.ai-factory/roadmaps/trickster77777.md` links to spec `0037`. The behaviour matches the spec's **After** section and the governing spec's **The stop** and **Levels from the chart** paragraphs in `docs/workloads/telegram-signals.md`:
  - a pending change gets its entry and take levels by the announcement rule;
  - a pending change gets a loss-side stop only after its levels settle, and never a stop gap;
  - a breakeven suppression gets the one confirmed red tag with no side test.

### Critical Issues
None.

### Minor Issues
1. **A sentence in the module docstring of `chart.py` now contradicts the new suppression rule.** The rewritten docstring says a breakeven suppression "takes only the one confirmed red tag as its triggered stop, with no side test". A few lines later, an unchanged sentence still states as a general rule: "The levels fill only when every group the fact reads settles, and the stop fills only after them, on the loss side of the entry levels." Read literally, that is false for a suppression: its stop fills with no levels at all and with no side test. This docstring is the one this task changed, so the overgeneral sentence is stale inside the change. Suggested fix: limit the sentence to the facts it covers, e.g. "…and the stop of an entry or a pending change fills only after them, on the loss side of the entry levels."

### Positive Notes
- **Suppression order is correct.** The suppression branch runs after the shared guards for no evidence, no tags and several axes, and before the levels-gap check. Without that order a suppression, which lists no gap, would return early. Because `settled_prices` returns `None` when a red tag is unconfirmed or does not parse, every failing case the spec lists leaves the elements unchanged with no extra branching.
- **Stop-step change is safe for existing paths.** Add-on still returns before any red tag is read, and an entry class still runs the stop step only when it lists a `stop` gap. For a pending change, `replace` sets the stop without calling `without_gap`, so no gap is added or removed. Moving the `evidence is None` check ahead of the class gate gives the same result as before for every class.
- **No existing stop is overwritten.** I checked the `rows/` builders and the qualifier effects. None sets a stop on a `pending change` or a `breakeven suppression`, so the `replace` calls cannot overwrite a stop stated in the text.
- **Tests cover all six plan cases.** They use hand-built evidence and check the whole result: full `levels` tuples, `stop`, and `gaps == ()` rather than only that some gap is missing. The test on the 9227 `partial take` compares it with its evidence-free interpretation, which shows that only the suppression reads the red tag.