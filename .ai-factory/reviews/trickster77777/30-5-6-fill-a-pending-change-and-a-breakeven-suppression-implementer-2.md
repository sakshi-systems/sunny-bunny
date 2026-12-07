I fixed the one minor issue in the review, in the module docstring of `chart.py`. The sentence now reads: "…the stop of an entry-class fact or a pending change fills only after them, on the loss side of the entry levels." That no longer contradicts the suppression rule. I also rewrapped the end of that paragraph to match the other lines.

I ran `uv run pyright`, `uv run ruff check .` and `uv run pytest` after the first edit: all three passed (533 tests). I didn't re-run them after the rewrap, which only changed line breaks in the docstring.

There were no deviations.