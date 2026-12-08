`references` in `reading.py` now reads a missed message through its rows, and all three gates pass: 754 tests passed (11 skipped), pyright reports 0 errors, and ruff is clean.

**`reading.py`**
- `references` takes the `TagReference`/`ReplyReference` of each fact `read` yields, keeping each reference once and skipping `BulkReference`. If there are none, it takes the message's own tags, then the reply, then `()`.
- The message's own tags are the tag each non-lone-tag line opens with, plus the pin's ending tag for a pinned message. No other lone-tag line is read.
- I moved the pin's ending-tag rule into a private `_pin_tag(raw)` helper, which both `_analyse` and `references` call. `_analyse` behaves as before.
- I updated the docstring of `references` and the module docstring to describe this reading.

**`tests/test_profile_outcomes.py`**
- I renamed the lone-tag test to `test_lone_tag_line_under_no_row_adds_no_tag`, and it now expects `missed(obs, VET)` only.
- Added tests on the export sample:
  - 8712, 9173, 8957 and 8811 (parametrized) each give the bare `Outcome`.
  - 8734 gives the four listed tags in order.
  - 8984 gives `flow_l_3`.
  - 9171 gives `ReplyReference(9164)`.

Nothing was committed.

No deviations: the files matched the plan.