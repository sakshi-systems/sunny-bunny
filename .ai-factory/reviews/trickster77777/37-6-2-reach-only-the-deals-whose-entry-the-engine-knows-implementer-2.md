I fixed the two owner-ruling citations in the new test docstrings in `tests/test_deal_engine_binding.py`. The 17 tests in `tests/test_deal_engine_binding.py` pass and `uv run ruff check .` is clean. I didn't re-run the full suite or pyright, since only docstrings changed.

- `test_bulk_exit_by_exception_reaches_only_deals_an_entry_opened` now cites `(O7)` instead of `(O7, O16)`.
- `test_bulk_exit_by_exception_over_only_a_stop_move_deal_is_a_redundant_close` now cites `(O7, O16)` instead of `(O16)`.

DEVIATION: none — the files matched the review.