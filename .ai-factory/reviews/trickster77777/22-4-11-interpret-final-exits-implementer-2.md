I applied the review's one finding, a nit. In `rows/exits.py`, `_at_current_price_of_exit` now calls `_market_on_final_exit` for the `market` change and the gap removal. The two qualifiers can no longer drift apart on that part. It still keeps its own class guard and sets the exit price afterwards.

`uv run pyright` reports no errors, `uv run ruff check .` passes, and `uv run pytest` passes all 357 tests.

No `DEVIATION` lines: the files matched the plan.