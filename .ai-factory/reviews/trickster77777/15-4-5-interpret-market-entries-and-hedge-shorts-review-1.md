## Code Review Summary

**Files Reviewed:** 4 (`reading.py`, `table.py`, `rows/announcements.py`, `tests/test_profile_entries.py`). The other four changed files are orchestrator artifacts.
**Risk Level:** 🟢 Low

I ran the gates in a separate worktree at `f4511377`, then removed it. The run's HEAD did not move. `uv run pytest` gave 232 passed, `uv run pyright` gave 0 errors and `uv run ruff check .` was clean.

I also ran some hand-built messages through `read` and `accounted`. All gave the expected results:
- **Lowercase ticker on a list line:** `1) btc - на 3 СП` sets BTC's size.
- **Two tags with the same ticker:** both take the size.
- **List row with no listed tags:** the row is skipped and the message is not accounted, so the profile refuses it.
- **List-line qualifier with a foreign ticker under «С текущих»:** it gives no size.
- **«С текущих» / «Хэдж-шорт» with «на N СП» on the same line:** the size applies.
- **List row under a pin:** it takes the stated `1D` instead of the pin's timeframe.

### Context Gates
- **Architecture:** OK. The changes stay inside the `traders_team` profile (`reading.py`, `table.py`, `rows/`), and no other module is touched.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. Task 4.5 in `.ai-factory/roadmaps/trickster77777.md` links to spec `0022`. The order of the four new rows (after «Поставил новую отложку по дневке», before «на ⟨N⟩ СП») matches the Announcements table in `docs/workloads/telegram-signals.md` § First channel text grammar. The tie-break order is therefore correct.

### Critical Issues
None.

### Minor Issues

1. **The new comment on `_Span.references` lists only some of the rows with an empty tuple.** File: `src/analyst/profiles/traders_team/reading.py`, field `_Span.references`.
   - The comment says: "Empty for a row that names no reference of its own: a qualifier or a remark."
   - But `_references_of` returns `()` for any row whose reference is `"none"` or `"bulk"`. That includes every outcome row in `rows/outcomes.py`, which all use `reference="none"`.
   - A reader will take the list after the colon as complete and conclude that outcome spans carry a reference.
   - Suggested wording: `# Empty for a row whose reference is "none" or "bulk": it names no deal reference of its own.`

2. **One new test cites no ruling.** File: `tests/test_profile_entries.py`, `test_commodity_pin_gives_its_timeframe_to_a_market_entry`.
   - Spec 0022 § After, **Tests**, says the cases are "each citing the ruling it pins". The plan says the same ("Each test cites its ruling in a comment by heading").
   - Every other new test has a `# O… —` comment. This one has none.
   - The fix: add the ruling heading the case pins. That is probably `### O1 — Tickers`, since the owner quoted «С текущих» as a deal announcement. If no ruling applies, say so in a short comment that ties the case to the commodity-pin paragraph of the workload doc.

### Positive Notes
- **References as a tuple.** Replacing `Reference | Literal[True] | None` with a tuple of references (`None` meaning absent) is cleaner. It also lets one action span cover a whole list without a special case in `read`.
- **The ticker join is narrow.** `_reaches` only applies when a qualifier's slots hold `TICKER`, so the qualifier rows that existed before behave exactly as they did.
- **Timeframe precedence is in one place.** `_timeframe` holds it, and the qualifier effects keep `Elements.timeframe` because they use `replace`/`with_gap`.
- **«Хэдж-шорт» cannot match «хэдж-шорты».** `compile_wording` ends the pattern with `(?!\w)`.
- **The longer list-line wording wins over «на ⟨N⟩ СП» through `_accept`.** So in a single-tag message, a list line naming another ticker sizes nothing instead of sizing the wrong deal.
- **No literal reasons.** Gap reasons come from `..gaps` constants, and `read` still applies no veto.