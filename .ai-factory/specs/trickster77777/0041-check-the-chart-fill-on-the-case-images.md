# Check the chart fill on the case images

## Now

*Confirm tags on the price axis and read a photo* has landed ([0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md)) and *Measure a stack on the drawn extent of its boxes* has landed ([0042](0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md)), so `RapidOcrChartReader` reads a photo into evidence and `TradersTeamProfile.interpret` fills a fact's chart elements from it. `tests/profile_oracle.py` ([0020](0020-project-the-case-set-and-the-tables-citations-into-checks.md)) compares only what a fact states: a stated level pairs in order with the case result's level of the same role, a missing level is not noticed, the cancelled roles are not compared, and a stop is compared where the fact states one and lists no gap on it. `CaseResult` holds the action class, the deal, the levels, the execution kind, the stop, the size and the uncertainty elements, and no authority. A pending change's `entry` level pairs with no level of a case, whose role there is `placed entry`. `pyproject.toml` configures pytest with `testpaths` only, and no test runs the reader over an image.

[Case set](../../../docs/workloads/telegram-signals-case-set.md) (What a case records) states what a case holds and that its authorities are explaining fields, and [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states that a pending change carries entry and take levels; [Experiments](../../../docs/experiments.md) (reference inputs and expectations) states why the case file is the oracle for a chart value.

## After

**Case reader.** `CaseResult` gains `chart_elements: frozenset[UncertaintyElement]`: the `element` of each of the result's authority entries whose `ref` begins with `photos/` and whose `flag` is `curator chart reading`, kept when it is `levels` or `stop`. No comparison reads it; the fill check selects by it.

**Pairing.** A pending change fact's level of role `entry` pairs with the case result's levels of role `placed entry`, in order, where the oracle pairs levels by role; every other role pairs with its own.

**Fill check.** `tests/profile_oracle.py` holds `fill_mismatches(observation, text_only, filled, case)`, one readable line per disagreement, where `text_only` is `interpret(observation)` and `filled` is `interpret(observation, evidence)`.

- The two readings hold the same facts in the same order, and a pair may differ only in `levels`, `stop` and `gaps`.
- An element is filled where the text-only fact lists a gap on it and the filled fact does not, or where the text-only fact neither states nor lists a gap on it and the filled fact states it; otherwise it is unfilled.
- A filled `levels` carries, for each of the roles `entry` and `take`, as many levels as the paired case result holds non-cancelled levels of that role, a pending change's `entry` counted against `placed entry`, and the prices agree in order by the pairing above.
- A filled `stop` is of kind `triggered` and its level equals the case's.
- An element on which the filled fact still lists a gap is skipped.

**Slow cases.** `tests/test_chart_cases.py` sets `pytestmark = pytest.mark.slow`. A module-scoped fixture builds `RapidOcrChartReader` once over the root `reference/telegram-signals/ChatExport_2026-11-02_sample` and caches the evidence of each photo path.

- The selection is a rule, not a list: every case message that has a result with a non-empty `chart_elements`, read from the export's observation of that message id.
- Each selected message must fill every element its results cite, filled as the Fill check defines, except a message declared in `CHART_GAPS`, a mapping of message id to the rule that leaves it unfilled. A message in the mapping that fills fails.
- Every selected message's filled facts also pass the oracle's `mismatches` against the case.

`CHART_GAPS` holds exactly these:

| Message | Rule that leaves it unfilled |
|---|---|
| 8763 | its axis reads 3 ticks and one is misread, so the fit has too few inliers |
| 8768 | the text names no colour, so the fact reads purple, and the chart holds cyan tags only |
| 8774 | the same as 8768 |
| 8833 | the image holds several charts, one panel per hedge-short |
| 8936 | the text states the take and the stop, and the fill drawn on the chart that settles the close's execution kind has no grammar rule |

**pytest.** `pyproject.toml` holds

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers"
markers = ["slow: runs the real OCR reader over images"]
```

and the slow cases run in the default `uv run pytest`; `-m "not slow"` is the quick loop.

**Tests.** The checks of the oracle itself go in `tests/test_profile_oracle.py`, each citing the ruling it pins, on hand-built facts and the case files. The cases:

- `CaseResult.chart_elements` of 8700 is `levels` and `stop`, of 8742 `levels`, and of 8936 `levels` and `stop`;
- a filled `levels` one level short of the case's count for a role fails, and one with a level too many fails;
- a pending change's `entry` levels pair with 8701's `placed entry` and its `take` with the take, and pass;
- a filled stop of a kind other than `triggered`, or with a level that disagrees, fails;
- a filled fact that differs from the text-only fact in its action class or its size fails;
- an element still listed as a gap is skipped.

The slow cases are those of `tests/test_chart_cases.py` above.

**Rulings.**

- `### O8 — Prices`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The oracle passes an omission by design ([0020](0020-project-the-case-set-and-the-tables-citations-into-checks.md)), so a fill that is missing or short passes the existing comparison; the per-role count and the anti-vacuity rule are what fail it.
- Without the pairing of `entry` to `placed entry`, 8701 fails with "no level of the case pairs with this one".
- A replay of the grammar over the selected messages with the spike's tags, those of the colour pass with the stack-aware status, filled every selected message that is not in `CHART_GAPS` and passed the oracle once the pairing existed. The colour pass is not the real reader: the palette-free detector finds 110 of the 111 tags of the case images, the miss being the green tag of 41 by 13 pixels in the third panel of 8833, and none of the case images holds a fused box. The real reader confirms the stacked tags of 8720 and 8779 only once [0042](0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md) lands, so this task depends on it.
- The ascending half of the entry order for a short has no case behind it: no case holds a short with two entry levels, and [0035](0035-fill-an-announcements-levels-and-stop-from-the-chart.md) holds it with a hand-built chart.
- The slow cases cost about 40 seconds for the case images plus the model load. The orchestrator's gate is `uv run pytest`, so a test deselected by default would never run in the loop.
- The tests of [0039](0039-find-the-price-tags-of-a-chart-image.md) and [0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md) draw their images, so they run unmarked.
- The case file is the independent oracle for a chart value: no output of the reader is recorded as an expectation.
- The tests of the engine and the profile that call `interpret(observation)` do not move.
