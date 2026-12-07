## Code Review Summary

**Files Reviewed:** 6 (`table.py`, `reading.py`, `rows/exits.py`, `rows/pendings.py`, `tests/test_profile_exits.py`, `tests/profile_expectations.py`)
**Risk Level:** 🟢 Low

I checked the iteration in a separate worktree, so the run's HEAD was not moved. There I ran `uv run pytest` (365 passed), `uv run pyright` (0 errors) and `uv run ruff check .` (clean). `ruff format --check` lists files to reformat, but those files already differed from that format before this change, and the plan does not require formatting.

I ran `read` and `accounted` directly on the sample messages and on hand-built inputs:
- **8870:** three market `final exit`s, on `zro_l_2`, `super_l_7` and `theta_l_4` in that order. Accounted.
- **9164:** twelve `final exit`s on `remainder`, kind `not stated`, with the `execution kind` gap. Accounted. The «—» line and the remark tail are covered.
- **9277:** one `bulk exit` with `BulkReference("tickers by exception", ("BTC","ETH","BNB","XMR","SOL","ADA","TRX","AVAX"), "long")`. Accounted, including the two remark paragraphs.
- **9025:** one `bulk exit` that excepts `("ICP",)`. Accounted.
- **8734 and 8978:** the «Закрыл эти лонги» facts are present. Both messages are still not accounted because of their other clauses. `test_profile_cited` goes through `read`, so it still passes, as the implementer said.
- **Ticker-list forms:** «btc и eth», «btc И eth», «BTC, ETH и SOL.», «BTC,ETH» and «BTC и ETH и SOL» each give uppercase tickers in the order written and are accounted.
- **Unsupported forms:** «КРОМЕ: BTC/ETH», a ticker list spread over several lines, and «оставил только ICP и SOL» are all refused as `outside the vocabulary`. That is a visible refusal, not a wrong selector produced without any signal.

### Context Gates
- **Architecture:** OK. The profile imports only `analyst.domain.channel.BulkReference` beyond its own package, which fits the rule that a profile imports only the domain, `ports` and the standard library.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The work matches contract line 4.12 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0029-interpret-listed-tag-and-bulk-exits.md`:
  - All five row wordings match the docs Exits table exactly, which 4.13 depends on. The ticker list is added only when the pattern is compiled, through `trailing`, so `wording` stays the docs string.
  - Every point under the spec's "Contact" heading is covered: tickers uppercase, direction `long`, tickers inside the match, and one fact per listed tag.
  - The three ruling headings cited in the tests exist in `reference/telegram-signals/owner-answers.md`.

### Critical Issues
None.

### Positive Notes
- **Per-match bulk selector:** making `Row.bulk` a function of the match's slots is a small, general change. The existing «all remaining pendings» rows keep their behaviour through a function that returns the old constant. The constructor check still requires a selector function on every bulk action row and on no other row. Because of that, the relaxed "no reading" check in `_candidates` (`and row.bulk is None`) cannot skip a misconfigured row.
- **Case-blind split:** `tickers()` splits on «и» without regard to case, like the pattern that matched the list. This closes the silent case where «BTC И ETH» would become one ticker that excepts nothing.
- **Comma and «и» only:** the `TICKERS` slot accepts only commas and the whole word «и» between tickers. Text after the list, such as a Cyrillic word after a comma, is left outside the match, so the accounting refuses the message instead of reading the list wrongly.
- **Tests:** the bulk references are checked by hand, since the oracle does not compare them. The helper `only_bulk_exit` keeps the 9277, 9025 and hand-built tests short. Each test cites its ruling heading.

## Deferred observations
- Affects: unknown (a future bulk row with aliases) — `Row.trailing` is added only to the main pattern, not to `alias_patterns`. A future bulk row with both a trailing `⟨TICKERS⟩` and an alias would make `tickers(slots)` raise `KeyError` on an alias match, because the alias's stated slots hold no `TICKERS`. No current row combines the two, so the fix belongs to whichever task first adds such a row: add the trailing text to its aliases or state their tickers.

REVIEW_PASS