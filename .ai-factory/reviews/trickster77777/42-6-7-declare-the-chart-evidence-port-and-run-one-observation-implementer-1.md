The chart evidence port, `ObservationFlow` and its tests are in. `uv run pytest` (662 passed), `uv run pyright` (0 errors) and `uv run ruff check .` all pass.

- **Port:** `ChartEvidenceProtocol` is in `src/analyst/ports/chart.py` and re-exported from `ports/__init__.py` in sorted order.
- **Flow:** `ObservationFlow` is in `src/analyst/app/flow.py`, re-exported from `app/__init__.py`, and follows the plan's shape.
- **Tests:** `tests/test_observation_flow.py` has 12 test cases covering plan cases 1–7. The photo-before-profile case runs for facts, an `Outcome` and a `MissedMessage`.
- **Pyright probe:** I ran it from a temporary directory outside the repo and deleted it afterwards.
  - With `Observation` widened to `MessageObservation | Other`, the only error is `Argument of type "Other" cannot be assigned to parameter "arg" of type "Never"` at the `assert_never` line.
  - Assigning `RapidOcrChartReader` to `ChartEvidenceProtocol` and `SavedExportReader` to `SourceObservationProtocol` type-checked clean.

DEVIATION: plan said the probe files `ed17/decomp/probe/probe_typing.py` and `probe_widen.py` exist / file showed they are not in the repo / done: wrote a fresh probe in a temporary directory, as the plan's own assumption allowed.

DEVIATION: plan said build the stub evidence with a `ChartEvidence` of several fields / file showed `ChartEvidence` has a single field, `tags` / done: the test builds `ChartEvidence(())`.