I applied both minor fixes from the review. `uv run pytest` passes (232 tests), and `uv run pyright` and `uv run ruff check .` are clean.

1. **`_Span.references` comment** (`reading.py`): it now reads `# Empty for a row whose reference is "none" or "bulk": it names no deal reference of its own.` That covers the outcome rows too.
2. **Commodity-pin test** (`tests/test_profile_entries.py`): `test_commodity_pin_gives_its_timeframe_to_a_market_entry` now has a `# O1 — Tickers: …` comment. I picked O1 as the review suggested, and I did not check it against `owner-answers.md`.

No `DEVIATION` to report: the files matched the review.