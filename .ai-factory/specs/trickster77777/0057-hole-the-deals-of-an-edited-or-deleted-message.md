# Hole the deals of an edited or deleted message

## Now

`Observation` in `src/analyst/domain/channel/observations.py` is `Observation = MessageObservation`, so no edit and no delete exists. `ObservationFlow.step` in `src/analyst/app/flow.py` has one `match` with `case MessageObservation():` and `case _: assert_never(observation)`. `ReasonCategory` in `src/analyst/domain/signals/results.py` already holds `"edit"` and `"delete"`.

`DealEngine.step_missed(missed)` in `src/analyst/domain/channel/engine.py` resolves each reference of a `MissedMessage` with `_resolve_missed`, keeps the distinct deals in reference order, calls `Deal.record_hole()` on each, calls `self.ledger.record(missed.outcome.message_id, resolved)` and returns `replace(missed.outcome, deals=tuple(deal.tag for deal in resolved))`. `DealLedger.concerned(message_id)` returns the deals recorded for a message id in the order recorded, and an empty tuple for an id never recorded.

[Kinds](../../../docs/workloads/telegram-signals.md#observations) says an edit links the message it revises by the id Telegram keeps and carries its own event time and the replacement content, and a delete names one deleted message and carries its own time. [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) and [A hole in a deal's chain](../../../docs/workloads/telegram-signals.md#deal-meaning) say that an edit and a delete are not processed for every channel alike, produced by the flow and never by a profile; that the engine, through one entry for both kinds, names the deals the message concerned from its record of the deals each processed message concerned, one deal or several for a bulk message, and records the hole on each; and that an edit's replacement content is never read into facts.

## After

**Observations.** `observations.py` adds two frozen, slotted dataclasses:

- `EditObservation(source: str, message_id: int, time: datetime, content: Content)`, whose `message_id` is the revised message's own id;
- `DeleteObservation(source: str, message_id: int, time: datetime)`;
- each refuses a naive time with a `ValueError` naming its own class, as `MessageObservation` does;
- `Observation = MessageObservation | EditObservation | DeleteObservation`.

`domain/channel/__init__.py` exports the two classes.

**Engine.** `DealEngine.step_revised(outcome: Outcome) -> Outcome` takes the deals `self.ledger.concerned(outcome.message_id)` holds, closed deals included, and hands them with the outcome to one private method that is also the tail of `step_missed`: `record_hole()` on each deal, `self.ledger.record(outcome.message_id, deals)` and `replace(outcome, deals=<their tags in order>)`. `step_missed` keeps its resolution of references and ends in that method. `step_revised` reads neither `outcome.kind` nor `outcome.reason`, so one entry serves an edit and a delete. A closed deal takes the hole as an open one does. A message id the ledger never recorded gives the outcome with `deals=()`, creates no deal and records nothing.

**Flow.** `ObservationFlow.step` gains `case EditObservation():` and `case DeleteObservation():`. Each builds `Outcome(kind="not processed", reason="edit" or "delete", source, message_id, time)` from the observation's own fields and returns `(self._engine.step_revised(outcome),)`. Neither the profile nor the chart reader is called, whatever the edit's content holds. `ChannelProfileProtocol.interpret` takes `MessageObservation` as it does today.

**Typing, probed.** Under the repo's strict Pyright, a three-member union with a `match` that handles one member and ends in `assert_never` reports `Argument of type "E | D" cannot be assigned to parameter "arg" of type "Never"`; with all three cases it reports no error. The union and the two branches therefore land together, and the engine entry lands with them so that the flow's new cases have the entry they call.

**Tests.**

- `tests/test_deal_engine_revisions.py`, silent-failure surfaces, on facts built by hand and fed to `step`, then an outcome fed to `step_revised`:
  - a message that opened one deal: the deal's `hole` is true and the returned outcome names its tag;
  - a message of a bulk exit that concerned several deals: every one is holed and named in the order recorded;
  - a closed deal the message concerned is holed and named;
  - an id never recorded: the outcome names no deal and the ledger holds no new deal;
  - the next partial take of a holed deal on a remainder base carries the uncertainty with the reason `HOLE_REASON` on `levels`;
  - an outcome of reason `delete` and one of reason `edit` give the same holes.
- `tests/test_revision_observations.py`: each new class refuses a naive time with its own name in the message; an edit keeps its content as given.
- `tests/test_observation_flow.py`, with the recording profile and reader and the real engine:
  - an edit and a delete each yield exactly one `Outcome` of kind `not processed`, reason `edit` or `delete`, with the observation's message id and time;
  - neither calls the profile nor the reader, including an edit whose content holds a photo;
  - after a message that opened a deal, its edit and its delete each name the deal and the deal's `hole` is true;
  - `run` yields a message, an edit and a delete in source order.

## Contact

- The effect of a hole on later results is the engine's existing marking of a holed deal ([Mark the results that follow a hole](0048-mark-the-results-that-follow-a-hole.md)); this task adds a second way to set the hole and a second caller of its one tail.
- `SourceObservationProtocol.observations` returns `Iterable[Observation]`, so a source may now yield the two new kinds; the saved-export reader yields messages only, since the export holds no edit and no delete. The relay ([0061](0061-convert-and-relay-edits-and-deletions.md)) is the only producer of the two.
- The rate of the hole on edits is unmeasured ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)): an edit that fixes a typo holes a deal for its whole life; the count the owner's step prints is the first measure.
