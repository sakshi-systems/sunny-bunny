I applied the review's one finding. It was in `tests/test_deal_engine_stops.py`. `test_stop_set_triggered_takes_the_deal_timeframe` and `test_stop_set_without_any_timeframe_is_uncertain` now cite "Stop resolution; Deal meaning, Stops" in their docstrings, using the wording the review suggested.

`uv run ruff check .` and `uv run pyright` are clean. `uv run pytest` passes all 87 tests.

No deviations: the files matched the review.