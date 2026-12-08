# Plan: Hole the deals of an edited or deleted message

## Context
Add edits and deletes to the observation model. Both reach `ObservationFlow.step`, which builds the matching `not processed` outcome of reason `edit` or `delete` and hands it to a new `DealEngine.step_revised` entry. That entry marks a hole on every deal the ledger recorded for the revised message, names those deals on the outcome, and reuses the ending that `step_missed` already has. Governing spec: `docs/workloads/telegram-signals.md` § Edits and deletes, § A hole in a deal's chain. Task spec: `.ai-factory/specs/trickster77777/0057-hole-the-deals-of-an-edited-or-deleted-message.md`. The three source changes below form one change: under strict Pyright, a widened `Observation` without both new `match` cases fails at `assert_never`. They are ordered steps of a single task, and the gates run only once all three are done.

## Settings
- Testing: yes (the task spec names three test files)
- Logging: minimal
- Docs: no

## Tasks

### Domain

- [ ] **Add the edit and delete observations and widen `Observation`**
  Files: `src/analyst/domain/channel/observations.py`, `src/analyst/domain/channel/__init__.py`
  Add two `@dataclass(frozen=True, slots=True)` classes below `MessageObservation`:
  - `EditObservation(source: str, message_id: int, time: datetime, content: Content)`. Here `message_id` is the id of the revised message.
  - `DeleteObservation(source: str, message_id: int, time: datetime)`.

  Each copies the `__post_init__` naive-time check from `MessageObservation` and raises `ValueError("EditObservation.time must be timezone-aware")` or `ValueError("DeleteObservation.time must be timezone-aware")`. Replace `Observation = MessageObservation` with `Observation = MessageObservation | EditObservation | DeleteObservation`. In `__init__.py`, export both classes with the `from .observations import X as X` re-export style the file already uses, keeping the imports in alphabetical order. `ChannelProfileProtocol.interpret` keeps its `MessageObservation` parameter, and `SourceObservationProtocol` stays as it is.

- [ ] **Add `DealEngine.step_revised` with the ending it shares with `step_missed`**
  Files: `src/analyst/domain/channel/engine.py`
  - Move the end of `step_missed` into a private method, e.g. `_hole(self, outcome: Outcome, deals: Sequence[Deal]) -> Outcome`. It calls `deal.record_hole()` on each deal, calls `self.ledger.record(outcome.message_id, deals)`, and returns `replace(outcome, deals=tuple(deal.tag for deal in deals))`.
  - `step_missed` keeps how it resolves references (`_resolve_missed`, distinct deals by serial, kept in reference order) and ends with `return self._hole(missed.outcome, resolved)`. Its behaviour does not change.
  - Add `step_revised(self, outcome: Outcome) -> Outcome`, with a one-line docstring in the style of `step_missed`. It returns `self._hole(outcome, self.ledger.concerned(outcome.message_id))`.
    - It never reads `outcome.kind` or `outcome.reason`.
    - Closed deals get the hole exactly as open ones do; there is no state filter.
    - For an id the ledger never recorded, `concerned` returns `()`. The outcome then names no deal, and `DealLedger.record` returns early on an empty sequence, so nothing is recorded and no deal is created.
    - Re-recording an id that already has deals is idempotent, because `record` deduplicates by serial.

### Flow

- [ ] **Route edits and deletes in `ObservationFlow.step`** (depends on both tasks above)
  Files: `src/analyst/app/flow.py`
  Import `EditObservation` and `DeleteObservation` from `analyst.domain.channel`. Add `case EditObservation():` and `case DeleteObservation():` before `case _: assert_never(observation)`. Each case builds `Outcome(kind="not processed", reason="edit"` or `"delete", source=observation.source, message_id=observation.message_id, time=observation.time)` and returns `(self._engine.step_revised(outcome),)`. Neither case calls `self._profile` or `self._charts`, and an edit's `content` is never read. The `MessageObservation` branch and `run` stay unchanged.

### Tests

- [ ] **Engine revision tests** (depends on Add `DealEngine.step_revised`)
  Files: `tests/test_deal_engine_revisions.py` (new)
  Build facts by hand and feed them through `engine.step`, following the helper style of `tests/test_deal_engine_holes.py` (`make_fact`, `TagReference`, `BulkReference`, `TIME`, and `HOLE_REASON` imported from `analyst.domain.channel.engine`). Then pass `Outcome(kind="not processed", reason=..., source="channel", message_id=..., time=TIME)` to `step_revised`. Cases:
  - A message that opened one deal: `deal.hole` is true and the returned outcome's `deals == (tag,)`.
  - A bulk-exit message that concerned several deals: each one is holed and named in the order recorded.
  - A closed deal (after a final exit) that the revised message concerned: it is holed and named.
  - An id that was never recorded: `deals == ()`, the deals in `engine.ledger` are unchanged, and `message_record()` has no entry for that id.
  - After a hole set by `step_revised`, the deal's next partial take on a `remainder` base carries `Uncertainty("levels", HOLE_REASON)`.
  - Outcomes with reason `delete` and reason `edit` on twin engines give the same holes and the same named deals.

- [ ] **Observation class tests** (depends on Add the edit and delete observations)
  Files: `tests/test_revision_observations.py` (new)
  - Each new class given a naive `datetime` raises `ValueError`, and the message contains its own class name (`pytest.raises(..., match="EditObservation")` / `"DeleteObservation"`).
  - An `EditObservation` keeps the `Content` it was given, compared by equality.

- [ ] **Flow tests for edits and deletes** (depends on Route edits and deletes)
  Files: `tests/test_observation_flow.py`
  Add tests that use the existing `RecordingProfile`, `RecordingReader`, `StubSource` and a real `DealEngine`:
  - An edit and a delete each yield exactly one `Outcome` with `kind == "not processed"`, reason `edit` or `delete`, and the observation's `message_id` and `time`.
  - Neither calls the profile or the reader (`calls == []`), including an edit whose content holds a `Photo`.
  - A message whose profile returns facts that open a deal under `TAG`, followed by its edit (on one engine) and by its delete (on another engine): each names `(TAG,)`, and that deal's `hole` is true.
  - `run` over a `StubSource` of a message, an edit and a delete yields their outputs in source order.

### Gates

- [ ] **Run the gates** (depends on all above)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All three must pass. Pyright must report no `assert_never` error in `flow.py`, and the existing suites (`test_deal_engine_binding.py`, `test_deal_engine_holes.py`, `test_composition.py`, `test_case_acceptance.py`) must stay green, since `step_missed` behaves as before.