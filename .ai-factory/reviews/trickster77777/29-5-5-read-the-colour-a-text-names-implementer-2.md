I fixed both review issues; `uv run pytest` (522 passed), `uv run pyright` (0 errors) and `uv run ruff check .` (clean) all pass.

1. **`chart.py` module docstring:** it now says an entry-class fact takes the triggered stop of the one red tag when it lists a stop gap. It adds that a fact that isn't entry-only also takes the take levels of the green tags. That matches the code and the 8769 test.
2. **Test comment for 8804:** `test_a_yellow_add_on_reads_the_yellow_tags` now cites the real O18 heading, "the blue zone of message 8779". Its next line says «по желтым линиям» reads the yellow tags the same way. The O17 citation goes on a second comment line.

No `DEVIATION` lines: the files matched the review.