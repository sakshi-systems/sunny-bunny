I fixed both minor issues, which were in `tests/test_deal_engine_entries.py`. `uv run pytest` (56 passed), `uv run pyright` and `uv run ruff check .` all still pass.

1. **Wrong ruling cited:** `test_levels_list_entries_first` no longer cites O25. Its docstring now says "A result lists entry levels first, then take levels." The task spec states this ordering, but code can't cite that, so I left the docstring without a citation.
2. **Missing stop citations:** `test_triggered_stop_without_timeframe` and `test_breakeven_stop_keeps_level` now cite "Deal meaning (Stops)" in their docstrings.

I made no code change for the deferred observation. It only matters once later tasks decide whether `step` must be atomic.

No deviations.