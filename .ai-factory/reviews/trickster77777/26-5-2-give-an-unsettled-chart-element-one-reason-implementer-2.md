I fixed the one review finding. The comment in `test_colour_row_with_without_take_keeps_the_chart_reason` (`tests/test_profile_entries.py`) now cites `O18 — the blue zone of message 8779`. It had said `8742`. The collapsing-reasons note below it is unchanged.

`ruff check` passes, and the 42 tests in `tests/test_profile_entries.py` pass. I did not re-run pyright or the full suite, since only a comment changed.

I made no change for the deferred observation. It is about spec 0036 and sits outside this fix.

DEVIATION: plan said to cite `O18 — the blue zone of message 8779` in that comment / my first pass kept the wrong `8742` citation / the comment now cites message 8779.