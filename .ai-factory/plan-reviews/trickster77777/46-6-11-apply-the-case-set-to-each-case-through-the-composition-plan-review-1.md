## Plan review: 6.11, running each case file through the composition and comparing the printed results

**Files reviewed:** 9. These are the task spec 0054, the case-set doc sections "What a case records" and "Applying the set", `tests/test_chart_cases.py`, `tests/profile_oracle.py`, `src/analyst/app/composition.py`, `src/analyst/app/flow.py`, `src/analyst/ports/source.py`, `src/analyst/adapters/output/serializer.py`, and `pyproject.toml`. I also surveyed all 39 case files.

**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** The change adds tests only. They use the public boundary (`compose`, `SavedExportReader`, `RapidOcrChartReader`, `default_registry`), which matches ARCHITECTURE.md ("`tests/` … protects the product's behavior through its public boundaries"). Reference data stays out of `src/`.
- **Rules: OK.** RULES.md sets no project-specific rules.
- **Roadmap: OK.** The contract line 6.11 in `.ai-factory/roadmaps/trickster77777.md` names spec 0054. The plan matches the contract line and the spec's After section point for point: the comparator signature, the `DECLARED_FIELDS` table, the `CHART_GAPS` move, the `test_unchecked_message_is_reported` skip, the per-file feeder, one reader, and no change under `src/`.
- **Spec against doc: OK.** The doc says to compare `deals` only for a not-processed outcome. The spec and the plan compare it for both outcome kinds. That is equivalent: every `no signal` outcome comes from `Outcome(...)` with its default `deals=()`, and the case's missing list counts as `[]`.

### Checking the plan against the actual result
I wrote a scratch version of the comparator exactly as the plan specifies and ran every case file through `compose(feeder, TRADERS_TEAM_IDENTITY, RapidOcrChartReader(SAMPLE), default_registry())`, one file at a time, at HEAD 746a0b0. It took about 63 seconds. The scratch was deleted afterwards and nothing in the repo changed.
- **50 messages match.**
- **5 messages differ, each only inside its declared fields:**
  - 8763: levels and uncertainty.
  - 8768: levels, uncertainty and wire_support.
  - 8774: levels and wire_support.
  - 8833: levels, stop, uncertainty and wire_support.
  - 8936: execution_kind (`market` against `not stated`) and uncertainty.
- **11 messages are unchecked**, exactly the ids the spec lists.
- **Other facts that hold:**
  - Every case message id is in the sample export.
  - Every `signal` message has a `results` list.
  - `unchecked` is only ever `true`.
  - `marks.wire_support` holds the same plain strings the serializer prints.

So the plan's expected outcome (55 compared tests pass, 11 skipped) is reachable, and its two assumptions are right: a structural mismatch is reported under `outcome`, and "differ only in declared fields" means a non-empty subset.

### Critical issues
None. These smaller issues should be fixed in the plan before implementation:

1. **The case-files path is stored twice.** The "Comparator" task says to use the same `CASES` path as `profile_oracle.py`, "as its own constant".
   - `CASES` in `profile_oracle.py` is public (no underscore), so strict Pyright allows importing it.
   - Copying the path gives it two homes that can drift apart.
   - **Fix:** use `from profile_oracle import CASES`. Only the underscore helpers need their own copies.

2. **Missing stop sub-fields aren't handled.** The plan only says "a missing expected value means None" for the stop as a whole.
   - Of the 31 expected stops, 12 have no `timeframe` and 9 have no `level`. A `stop: {"kind": "none"}` is common.
   - Reading `stop["timeframe"]` or `stop["level"]` directly would raise `KeyError`.
   - **Fix:** say that a missing `timeframe` or `level` means `None`, read with `.get`. The levels already handle this: 33 of 101 have no `price` and 4 have no `share`, and the plan's `None`-accepting `_decimal` and `_fraction` cover them, but the rule should state it.

3. **The `printed` fixture's shape doesn't match how the test uses it.**
   - The fixture is described as a callable `printed(case_file) -> dict[int, list[dict]]`, but the test calls `printed.get(message_id, [])`.
   - If the implementer caches by the `CaseFile` object (for example with `functools.cache`), it fails at runtime. `CaseFile` holds `dict` values inside its `messages` tuple, so it can't be hashed.
   - **Fix:** key the cache by the case file's name, and write the test call as `printed(case_file).get(message_id, [])`. The fixture then looks the `CaseFile` up by name to build the `CaseFeeder`.

4. **The serializer key lists are incomplete (minor).**
   - The result line also carries `type`, `time`, `source` and `deals`. The outcome line also carries `type`, `time` and `source`.
   - The comparator's branching depends on `type`, so the list should include it.
   - Nothing changes in behaviour, but the stated ground truth should match the serializer.

### Positive notes
- The comparator works on the raw `expected` object, so `profile_oracle.read_cases` stays narrow and the oracle stays independent of the engine's internal types, as the case-set doc requires.
- The module-level assertion `DECLARED_FIELDS.keys() == CHART_GAPS.keys()` ties the two tables together without copying the rule text.
- Unchecked messages are still fed to the engine as context, because each file is composed as a whole, yet they are reported only through `pytest.skip`. That matches the spec's "never counts as passed".
- The verification step forbids editing a case file or the declared table to force a pass. That is the right guard for an acceptance oracle.