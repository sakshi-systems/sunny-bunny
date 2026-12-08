## Plan review: 6.11, running every case file through the composition and comparing the results

**Files reviewed:** 10. These are the task spec 0054, the case-set doc ("What a case records" and "Applying the set"), the roadmap line 6.11 in `.ai-factory/roadmaps/trickster77777.md`, `tests/test_chart_cases.py`, `tests/profile_oracle.py`, `src/analyst/app/composition.py`, `src/analyst/ports/source.py`, `src/analyst/adapters/output/serializer.py`, `pyproject.toml` and the earlier plan review (`…-plan-review-1.md`). I also checked the shape of all 39 case files directly.

**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** The plan adds tests only, under `tests/`. They go through public boundaries (`compose`, `TRADERS_TEAM_IDENTITY`, `default_registry`, `SavedExportReader`, `RapidOcrChartReader`), all exported from their packages. Nothing under `src/` changes.
- **Rules: OK.** RULES.md sets no project-specific rules that this plan touches.
- **Roadmap: OK.** Contract line 6.11 names spec 0054. The plan matches the spec's "After" section on every point:
  - the comparator's signature and the fields it compares;
  - the `DECLARED_FIELDS` table;
  - the move of `CHART_GAPS` to `tests/chart_gaps.py`;
  - the per-message `test_unchecked_message_is_reported` skip;
  - one reader per module and a fresh engine per file;
  - the `slow` marker, and no change under `src/`.
- **Docs: OK.** Nothing in `docs/`, `README.md`, `CLAUDE.md` or `ARCHITECTURE.md` mentions `CHART_GAPS` or the test files, so "Docs: no" is correct. "Applying the set" already describes this mode.

### Checking the plan's claims against the code
- **`compose`** takes `(source, identity, charts, registry)`. It builds a new `DealEngine()` on each call and returns `map(serialize, …)`, which is lazy. So "a fresh engine per file" holds.
- **`SourceObservationProtocol`** has a single method, `observations() -> Iterable[Observation]`, and `Observation = MessageObservation`. Both are as the plan says.
- **The serializer's key lists** in the plan now match `_result_line` and `_outcome_line` exactly, `type`, `time`, `source` and `deals` included. Outcome `kind` is `Literal["no signal", "not processed"]`, the same strings as the case `outcome`.
- **The case-file structure** matches the plan:
  - Every message is `{id, expected}`, and no message id appears in more than one file.
  - The `expected` keys are `outcome`, `results`, `unchecked`, `reason_category`, `authority` and `deals`.
  - Every result carries `marks.uncertainty` as `[{element}]` and `marks.wire_support` as plain strings, which are the strings the serializer prints.
  - `stop` appears on 31 of 82 results, `execution_kind` on 65, `size` on 24 and `deal` on 78.
  - 33 levels have a `null` price and 4 have no `share` or `share_base`.

  The plan already covers each of these optional sub-fields with `.get` and `None`.
- **Message counts:** 66 messages in total, 11 of them `unchecked`. That leaves 55 compared: 45 single-result signals, 10 multi-result signals, 5 `no signal` and 5 `not processed`. This agrees with the spec's Contact section and with the plan's verification step.
- **Imports:** `CASES` in `profile_oracle.py` is public, so importing it is fine. Pyright already resolves local test modules such as `from profile_oracle import …`, so `from chart_gaps import CHART_GAPS` will resolve the same way. Under pytest the default `prepend` import mode applies, there is no `__init__.py` in `tests/`, and no conftest is needed.
- **Marker:** `slow` is registered and `addopts` does not deselect it, so "selected by default" holds.
- **Earlier review:** all four fixes it asked for are in this plan:
  - the shared `CASES` import;
  - `.get` on the stop's sub-fields;
  - the `printed(case_name)` cache keyed by name;
  - the complete serializer key lists.

### Critical issues
None.

### Positive notes
- The comparator reads the raw `expected` object. `profile_oracle.read_cases` stays narrow, and the oracle does not depend on the engine's types.
- Unchecked messages still pass through the engine as context, because each file is composed as a whole. They are reported only through `pytest.skip`, never as passed, which is what the spec requires.
- Declaring `DECLARED_FIELDS` next to a module-level key-equality assertion against `CHART_GAPS` ties the two tables together without copying the rule text.
- The verification step forbids editing a case file or the declared table to force a pass, which is the right guard for an acceptance oracle.

PLAN_REVIEW_PASS