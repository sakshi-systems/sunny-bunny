I fixed the review's one finding: `test_run_yields_entries_in_source_order` now checks source order. The 12 tests pass, and `uv run pyright` and `uv run ruff check .` are clean. I did not rerun the full `uv run pytest` suite after the change.

- **Fix:** the stub profile now looks up its return by `observation.message_id` (a `dict[int, Returned]`) instead of popping from a list. It also records the `message_id` of each observation it sees. The test asserts that the entries come out as `[5, 6, 7]` and that the profile saw `[1, 2, 3]`.
- **Mutation check:** I changed `run` to iterate `reversed(tuple(source.observations()))`. The test failed, so the order check is real. I then restored `flow.py` and the test passed again.
- **Why the second assertion records ids separately:** I first tried asserting on the existing `calls` list. Strict Pyright rejected it, because `call[1]` is typed `object`. A separate `seen: list[int]` avoids that.

No DEVIATION: the files matched the review.