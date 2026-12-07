I applied the review's one finding in `tests/test_profile_chart_takes.py`. `uv run pytest` passes (546 tests), `uv run pyright` reports 0 errors, and `uv run ruff check .` is clean.

- **Divided-take test:** the 8793 case no longer shares a parametrized test with 8757 and 8792. `test_divided_take_halves_take_two_green_tags_in_order` now covers only those two and keeps the `# O8 — Prices` and `# O13a — «разделил тейк пополам»` comments.
- **New 8793 test:** `test_two_equal_takes_take_two_green_tags_in_order` covers 8793 (green 121.49 and 140.30, shares 1/2 on base `position`, no gaps). It cites only `# O8 — Prices`.

No production code changed, and the file matched the review, so there is no DEVIATION line.