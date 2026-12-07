`_analyse` in `reading.py` now carries a line's tag to the tagless lines below it. `uv run pytest` (283 passed), `uv run pyright` and `uv run ruff check .` all pass.

- **Baseline:** before any edit I recorded the `interpret` verdict of every export message to a temp file outside the repo. `reading.py` was still the `bb766b4` version, and I used no stash.
- **Carried tag:** a line that opens with a tag sets `carried` and takes it. A tagless line in a pinned message takes the message tag, as before. A tagless line in an unpinned message takes `carried`, and blank lines don't change it. The pin line and lone tag lines are still skipped, so they neither set nor take it. Above the first tag, `carried` is `None`, so a `"tag"` row takes no part. The module docstring didn't describe which tag a line takes, so I left it. I added a short comment at the new variable.
- **Tests:** `tests/test_profile_carried_tag.py` has all the planned cases plus the optional blank-line case. Each test is commented with the ruling it pins: O2 or O22.
  - 8947 yields one `partial take` for `chr_l_5`, half of the remainder.
  - 9113 yields one for `xag_l_3`, a third of the position.
  - 8803 yields two `pending cancel` facts, `zec_l_10` then `trx_l_9`, and none for `link_l_11`.
  - The two hand-built wording-above-a-tag cases, 9119 and the three-lone-tag-lines case each yield `()`.
- **Verdicts:** I re-ran the baseline script on the edited tree and diffed it against the recording. All 576 messages have the same verdict. 8947 and 9113 stay `not processed` / `outside the vocabulary`. I deleted the temp script and its outputs.

No `DEVIATION`: the files matched the plan.