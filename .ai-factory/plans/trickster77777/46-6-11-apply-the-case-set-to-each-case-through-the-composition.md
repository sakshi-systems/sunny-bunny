# Plan: 6.11 — Run every case file through the composition and compare the results

## Context
No test yet checks a case's compared fields against what the product prints. This task adds a comparator over printed JSON lines and a `slow` acceptance test. The test sends each case file's messages through `compose`, using a case feeder and the real OCR reader. Every compared message must match its case, except the five declared misses: each of those must differ, and only in its declared fields. Each `unchecked` message is reported as skipped and is never compared. No code under `src/` changes. The behaviour is defined in the task spec `.ai-factory/specs/trickster77777/0054-apply-the-case-set-to-each-case-through-the-composition.md` and in `docs/workloads/telegram-signals-case-set.md` (sections "What a case records" and "Applying the set").

Grounding at the current code:
- `compose(source, identity, charts, registry)` in `src/analyst/app/composition.py` returns a lazy iterator of JSON lines.
- `serialize` in `src/analyst/adapters/output/serializer.py` prints two kinds of line:
  - a `result` line with the keys `type`, `message_id`, `time`, `source`, `deal`, `deals`, `action_class`, `levels[{role, price, share, share_base}]`, `execution_kind`, `stop{kind, timeframe, level}|null`, `size`, `uncertainty[{element, reason}]`, `wire_support[...]` and `redundant_close`;
  - an `outcome` line with the keys `type`, `message_id`, `time`, `source`, `kind`, `reason_category` and `deals`.
- `SourceObservationProtocol` in `src/analyst/ports/source.py` has a single method, `observations() -> Iterable[Observation]`.
- `Observation` is `MessageObservation`.
- Case files under `reference/telegram-signals/cases/*.json` hold `messages[{id, expected{outcome, reason_category?, deals?, results[...], unchecked?}}]`.
- Optional sub-fields are common in the expected results:
  - A stop may lack `timeframe` or `level`; `{"kind": "none"}` is a typical stop.
  - A level may lack `price` or `share`.
- `CASES` in `tests/profile_oracle.py` is public, so it can be imported. Pyright strict covers `tests/`, so a test module cannot import underscore helpers from another module.
- The `slow` marker is already registered in `pyproject.toml`.

Assumptions:
- For a `signal` message, the comparator reports a structural mismatch under the key `outcome`. This covers an outcome line printed in place of results, or a different number of result lines.
- "Differ only in its declared fields" means the differing field set is non-empty and a subset of the message's entry in `DECLARED_FIELDS`.

## Settings
- Testing: yes (the task's deliverable is tests)
- Logging: minimal
- Docs: no

## Tasks

### Move the chart gap table

- [ ] **Move `CHART_GAPS` into its own module**
  Files: `tests/chart_gaps.py` (new), `tests/test_chart_cases.py`
  - Create `tests/chart_gaps.py` with a one-line module docstring. Move the `CHART_GAPS: dict[int, str]` table into it unchanged, together with its explanatory comment ("The table records a rule, never what the reader outputs.").
  - In `tests/test_chart_cases.py`, delete the table and add `from chart_gaps import CHART_GAPS`, following the existing style of `from profile_oracle import …`.
  - Behaviour stays unchanged. `uv run pytest tests/test_chart_cases.py` must still pass.

### Comparator

- [ ] **Add `tests/printed_oracle.py` with `compare_printed` and a raw case-file reader**
  Files: `tests/printed_oracle.py` (new)
  - Write a module docstring saying it compares a case message's compared fields with the product's printed lines.
  - Get the case-files path with `from profile_oracle import CASES`. Do not define a second path constant.
  - Add small private narrowing helpers of its own: `_obj`, `_items`, `_text`, and `_decimal`/`_fraction`, which accept `None`. They use `cast`, the same way `profile_oracle.py` does, and need no `type: ignore`.
  - **`read_case_files() -> tuple[CaseFile, ...]`**
    - Reads every `CASES/*.json` in sorted order.
    - Defines the frozen slotted dataclass `CaseFile(name: str, messages: tuple[tuple[int, dict[str, object]], ...])`. `name` is the file name. Each entry holds a message `id` and its raw `expected` object, in the file's order.
    - Adds `is_unchecked(expected) -> bool`, which is true when `expected.get("unchecked") is True`.
  - **`compare_printed(expected: dict[str, object], lines: Sequence[dict[str, object]]) -> dict[str, str]`**
    - Returns `{field: detail}` for every differing field. An empty dict means the message matches.
    - If `outcome == "signal"`:
      - Every line must have `type == "result"`, and the number of lines must equal the number of `expected["results"]`. Otherwise return `{"outcome": …}`.
      - Compare each pair in order, on these fields. Accumulate every difference under its field name, with the result index in the detail:
        - `action_class`.
        - `deal`, only when the expected result has a `deal` key.
        - `levels`: compare as sequences of `(role, Decimal price | None, Fraction share | None, share_base | None)`.
          - A missing expected `levels` means `[]`.
          - Read each level's sub-fields with `.get`, so a missing `price`, `share` or `share_base` means `None`.
        - `execution_kind`: a missing expected value means `None`.
        - `stop`: compare as `(kind, timeframe, Decimal level | None)`.
          - A missing expected `stop` means `None`.
          - Read the stop's sub-fields with `.get`, so a missing `timeframe` or `level` means `None`. This applies on both the expected and the printed side.
        - `size`: compare by `Decimal`. A missing value means `None`.
        - `uncertainty`: compare the set of `element` values from `marks.uncertainty` with the set from the printed `uncertainty`. A missing `marks` or list means an empty set.
        - `wire_support`: compare the set from `marks.wire_support` with the set from the printed `wire_support`. A missing list means an empty set.
    - If `outcome` is `no signal` or `not processed`:
      - Expect exactly one line with `type == "outcome"`. Otherwise return `{"outcome": …}`.
      - Compare `kind` (keyed `outcome`), `reason_category` and `deals`. The expected value is `expected.get("deals", [])` and the comparison is ordered.
    - Never compare `redundant_close`, `time`, `source`, the authorities or any explaining field.
    - A message marked `unchecked` must never be passed here. The function raises `ValueError` if it happens.
  - Add `parse_lines(lines: Iterable[str]) -> dict[int, list[dict[str, object]]]`. It decodes each JSON line and groups the lines by `message_id`, keeping their order.
  - The module must pass strict Pyright and Ruff.

### Acceptance test

- [ ] **Add `tests/test_case_acceptance.py`** (depends on both tasks above)
  Files: `tests/test_case_acceptance.py` (new)
  - Mark the whole module with `pytestmark = pytest.mark.slow`. Set `SAMPLE` to the sample export path, as `test_chart_cases.py` does.
  - **`DECLARED_FIELDS: dict[int, frozenset[str]]`** holds:
    - 8763: `{levels, uncertainty}`
    - 8768: `{levels, uncertainty, wire_support}`
    - 8774: `{levels, wire_support}`
    - 8833: `{levels, stop, uncertainty, wire_support}`
    - 8936: `{execution_kind, uncertainty}`

    Add a comment saying that 8936 differs in its `market` execution kind and in the uncertainty that follows from it. Import `CHART_GAPS` from `chart_gaps`, use its rule text in failure messages, and add a module-level assertion that `DECLARED_FIELDS.keys() == CHART_GAPS.keys()`.
  - **`CaseFeeder`** satisfies `SourceObservationProtocol`. It is built from the sample export's observations, keyed by id from `SavedExportReader(SAMPLE).observations()`, and from one case file's ids. `observations()` yields those observations in the file's order. If an id is missing from the export, raise a clear error.
  - At import time, build `CASE_FILES = read_case_files()` and an index `{case_file.name: case_file}`.
  - **Module-scoped fixtures:**
    - `reader`: a single `RapidOcrChartReader(SAMPLE)` for the module.
    - `sample`: the sample observations dict.
    - `printed`: a callable `printed(name: str) -> dict[int, list[dict[str, object]]]`.
      - It holds a cache keyed by the case file's name. A `CaseFile` cannot be hashed, because it holds dicts.
      - On a miss, it looks the `CaseFile` up by name and builds a `CaseFeeder`. It then runs `parse_lines(compose(feeder, TRADERS_TEAM_IDENTITY, reader, default_registry()))`, which gives each file a fresh engine, and stores the result.
      - Each file is composed once.
  - **Parametrisation**, built from `CASE_FILES`, passing the case file's name, with ids such as `"<file>:<message_id>"`:
    - **`test_case_message_matches(case_name, message_id, expected)`** covers every message that is not `unchecked`. It calls `compare_printed(expected, printed(case_name).get(message_id, []))`.
      - For a message in `DECLARED_FIELDS`: assert the result is non-empty and that its keys are a subset of the declared set. The failure message names the rule from `CHART_GAPS`.
      - For any other message: assert that the result is empty, and list every differing field with its detail.
    - **`test_unchecked_message_is_reported(case_name, message_id)`** covers every `unchecked` message. It calls `pytest.skip(f"message {message_id} of {case_name} is unchecked")`. It never runs the composition and never compares anything.
    - Unchecked messages still go through the engine as context, because each file is composed as a whole.
  - Do not change anything under `src/` or `pyproject.toml`. The `slow` marker is already registered and selected by default.

### Verification

- [ ] **Run the gates** (depends on all tasks above)
  Files: none
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`.
  - Expected result, per the spec's Contact section:
    - 55 compared messages pass, the 5 declared ones included.
    - 11 messages are reported as skipped: 8766, 8794, 8807, 8863, 8870, 8967, 9014, 9020, 9045, 9103 and 9104.
    - `test_chart_cases.py` still passes.
  - If any other message differs, or a declared message differs outside its fields, report it. Do not edit a case file or the declared table to make the result match.