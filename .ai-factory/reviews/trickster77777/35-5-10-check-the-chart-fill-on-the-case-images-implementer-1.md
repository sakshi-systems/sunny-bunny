The oracle now checks the chart fill, and a slow test module runs the real reader over the 26 selected case images. All the gates pass:

- `uv run pyright` and `uv run ruff check .` are clean.
- `uv run pytest` passes 594 tests in about 56 seconds.
- `uv run pytest -m "not slow"` passes 568 and deselects the 26 new cases.

**`tests/profile_oracle.py`**
- `CaseResult` has a last field `chart_elements`. It holds the `levels` or `stop` elements of authority entries with a `photos/…` ref and the flag `curator chart reading`.
- `_partner_role` pairs a pending change's `entry` with `placed entry`. `_level_mismatches` and the fill check both use it.
- `filled_elements` and `fill_mismatches` follow the plan. The ending checks give exactly one line:
  - either reading is an `Outcome`;
  - the readings differ in length.
- A pair whose action classes differ gets one line and is left out of the other checks and the case pairing.

**`pyproject.toml`**
- It now has `addopts = "--strict-markers"` and the `slow` marker. `slow` is not deselected by default.

**`tests/test_profile_oracle.py`**
- The new oracle tests cover:
  - `chart_elements` for 8700, 8742 and 8936;
  - counts and prices on 8700's deferred entry;
  - 8701's pending change, which passes both `mismatches` and `fill_mismatches`;
  - the stop kind and level checks;
  - the shape checks;
  - the skip when a gap is still listed.
- I cited O24 and O8 where they apply. I did not cite O18, which does not fit the stop rule, so the stop test names the fill rule in its comment.

**`tests/test_chart_cases.py`**
- It is marked `slow`. One `RapidOcrChartReader` sits behind a cache keyed by `Photo.path`.
- Selection is computed from `read_cases()`. `CHART_GAPS` holds exactly 8763, 8768, 8774, 8833 and 8936, each with its rule from the spec.
- Every selected message passes `fill_mismatches` and `mismatches`. A message outside `CHART_GAPS` must fill every cited element. A message in it must leave at least one unfilled.
- No reader output is recorded as an expectation. I did not edit `CHART_GAPS` or weaken any check.

**Additions beyond the plan**
- The slow test needs the same pairing as the oracle, so I added a public helper `filled_by_result(text_only, filled, case)`. It maps a case result's index to the elements filled on it.
- When a stop is filled because its gap went away but the fact states no stop, `fill_mismatches` reports a line. The plan did not name this case.

DEVIATION: the plan said a filled `levels` check also applies when `levels` is filled with 8701's text-only fact; the file showed 8701's text-only fact lists only a `levels` gap and no `stop` gap. The stop of 8701 is therefore filled by the "neither stated nor gapped, now stated" branch, and the test fills it that way.