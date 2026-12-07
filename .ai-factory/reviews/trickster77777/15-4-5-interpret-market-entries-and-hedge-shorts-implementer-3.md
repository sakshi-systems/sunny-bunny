I fixed the one open finding by rewriting the comment on `test_commodity_pin_gives_its_timeframe_to_a_market_entry` in `tests/test_profile_entries.py`. It now says what O1 supports and where the commodity-pin part comes from:

```python
# O1 — Tickers: the owner quoted «С текущих» as a deal announcement; the commodity
# pin «📌 Серебро (XAG) - ⟨TF⟩» is a pin per the workload's first channel text grammar
```

I did not change any code. `uv run pytest` gives 232 passed, and `uv run pyright` and `uv run ruff check .` are clean.

I did not re-check O1 in `owner-answers.md` myself. I took the review's account of what it says.

No `DEVIATION`: the files matched the review.