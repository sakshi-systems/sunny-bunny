I fixed the one review finding. The comment in `test_comma_price_reads_as_a_decimal_point` (`tests/test_profile_takes.py`) no longer cites O14. It now reads «The ⟨price⟩ slot takes a comma between digits; it reads as the decimal point». O14 says nothing about how a price is written. After the edit, `tests/test_profile_takes.py` passes (11 tests) and `ruff check` is clean. I did not re-run the full suite, since only a comment changed.

I did not act on the deferred observation. Adding an "accounted whole" check to the qualifier-line rule would change the shared reading pins in `reading.py`, which this task's rows don't cover.

There are no `DEVIATION` lines; the files and the plan agreed.