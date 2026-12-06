The formatter findings were already in `engine.py` before my changes (the check also fails with them stashed), and `ruff format` isn't one of the project's gates. I left them alone.

I applied the review's one fix. In the levels branch of `DealEngine._take`, I renamed `held` to `consumed`. It now matches the take-closed-by-hand branch above it and the plan's wording. The value and logic are unchanged: the share and base still come from the return value of `deal.make_take()`.

After the change, `uv run pytest` passes with 144 tests, and `uv run pyright` and `uv run ruff check .` are clean.

The deferred observation needs no code change. A partial take with several unstated levels still consumes one ledger take. Whether each level should consume its own is for the governing spec to settle first.

No deviations: the files matched the review.