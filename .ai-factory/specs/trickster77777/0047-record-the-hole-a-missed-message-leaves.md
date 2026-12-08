# Record the hole a missed message leaves

## Now

`DealEngine` has one entry, `step(facts)`, and `Deal` in `src/analyst/domain/channel/deals.py` has no field for what the ledger lacks. A `MissedMessage` (the previous task) reaches no engine entry.

[A hole in a deal's chain](../../../docs/workloads/telegram-signals.md#deal-meaning) states: a message the profile does not process leaves a hole in the chain of each deal its references reach; the engine records the hole on every known deal it finds for such a message, resolving the references as it resolves a fact's ([Untagged messages and Tags with no open deal](../../../docs/workloads/telegram-signals.md#deal-meaning)); the hole belongs to the deal, not to its tag, and lasts as long as the deal; the outcome stays in sequence, naming the deals the engine resolved, none where it resolves none.

## After

**Deal.** A last field `hole: bool = False`, and a method `record_hole(self) -> None` that sets it, a transition of `Deal` like `close`, `set_stop`, `move_to_breakeven` and `restate`; `step_missed` calls it and nothing outside `Deal` assigns the field. The ledger is not otherwise changed.

**Engine entry.** `DealEngine.step_missed(self, missed: MissedMessage) -> Outcome`. For each reference of `missed.references` in order: a `TagReference` resolves as `_route` does for a tag, to `ledger.get(tag)` when that deal is open, to `ledger.latest_open(ticker, direction)` when the tag's deal is closed, else to the closed deal itself when it exists, and to nothing for a tag the ledger has not seen; a `ReplyReference` resolves to the one deal of `ledger.concerned(message_id)` when exactly one, else to nothing. Each resolved deal gets `record_hole()` called once, whatever its state; a deal created by no entry fact is a known deal. The returned outcome is `replace(missed.outcome, deals=<tags in reference order, each once>)`, and `ledger.record(message_id, resolved)` is called with the deals, so a later reply to the message resolves.

**Tests.** `tests/test_deal_engine_binding.py`: a tag of an open deal, a tag of a closed deal with an open deal of its ticker, a reply to a message of one deal, a reply to a message of two deals, and a tag never seen yield respectively the open deal named with its `hole`, the open deal named, the deal named, no deal, no deal; a second missed message names the deal once and the hole stays one flag; the outcome keeps its reason and kind; `step_missed` never creates a deal.

## Contact

- Judgment the docs leave open and this task pins: a closed tag with no open deal of its ticker names the closed deal, as `_route` reaches it for a redundant close, and the ledger records the message against the resolved deals. Measured at ca3741e on the saved export the record changes no result (25 messages reply to a missed message that resolved a deal, and each resolves through its own tag or leaves its result as it is).
- The hole is read only by the next task; after this one it changes no printed value but the outcome's `deals`.
- Measured at ca3741e with the landed profile, 89 of the 112 missed messages that name a reference resolve to a known deal.
