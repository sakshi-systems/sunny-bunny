I applied both review findings in `src/analyst/profiles/traders_team/reading.py`. The gates are clean: pyright reports 0 errors, ruff passes, and pytest gives 754 passed and 11 skipped.

1. **Double filter:** `named` is now typed `dict[TagReference | ReplyReference, None]`, and `references` returns `tuple(named)` directly. The repeated `isinstance` filter is gone, so the rule that skips bulk references lives only in the loop over the facts.
2. **Pin-tag guard:** `_pin_tag(raw, pin_index)` now returns `None` when the message has no pin, so the helper owns the "opens with a pin" condition. `references` and `_analyse` both call `_pin_tag(raw, pin_index)` with no guard of their own.

DEVIATION: in the first pass I reported none, but the plan gave the helper as `_pin_tag(raw, pin_index)` and I had written `_pin_tag(raw)`. The signature now matches the plan.