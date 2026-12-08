# Name the deals of an outcome and refuse a repeated announcement

## Now

`Outcome` in `src/analyst/domain/signals/results.py` has five fields (`kind`, `reason`, `source`, `message_id`, `time`) and names no deal; `ReasonCategory` ends at `"unresolved deal"`. `DealEngine._route` dispatches an entry-class fact under an open tag to `_add_on`, which raises `NotImplementedError: level role 'take' is not handled on an add-on`: the landed engine fails on the whole export at 8866, 8897, 8910 and 9009, the exact reposts that [Repeated announcement](../../../docs/workloads/telegram-signals.md#deal-meaning) names. Tests build `Outcome` positionally in `tests/test_profile_oracle.py` and by keyword elsewhere, and compare with `==`.

[Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) and [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks) state: a not-processed outcome names the deals the engine resolved for its message, none where it resolves none, and only the engine sets them; an entry-class fact under the tag of an open deal yields the not-processed outcome with the reason category `repeated announcement`, naming the open deal, and changes nothing in the deal's ledger.

## After

**Outcome.** A sixth field `deals: tuple[str, ...] = ()`, last, so positional construction and `==` against an outcome with no deals stay valid. `ReasonCategory` gains `"repeated announcement"`. The profile builds outcomes without `deals`; only the engine passes it.

**Engine.** In `_route`, after `self.ledger.get(reference.tag)` finds a deal whose `state == "open"` and `fact.action_class in ENTRY_CLASSES`, the engine returns `Outcome(kind="not processed", reason="repeated announcement", source=..., message_id=..., time=..., deals=(deal.tag,))` with `concerned=(deal,)`, so `ledger.record` keeps the message's link to the deal as for any resolved fact. The `add-on` class under an open tag still joins (`test_add_on_under_an_open_tag_joins_that_deal`); the closed-tag paths (join the open deal of the ticker, or open a new deal) are untouched. `_unresolved` passes no deals.

**Tests.** In `tests/test_deal_engine_reused_tags.py`: an entry, a market entry and a deferred entry fact under an open tag each yield that outcome naming the deal and leave `ledger.get(tag)` equal (position, pendings, takes, stop) to its state before; a following reply fact to that message resolves to the deal; an unresolved-deal outcome has `deals == ()`. A test that feeds an entry class under an open tag and expects an add-on states the new rule (found by running the suite).

## Contact

- The record call is a judgment the docs leave open: they say the outcome names the deal and the ledger of the deal is unchanged, and the message record is the ledger's link from a message to its deals. Measured at ca3741e on the saved export, recording changes no result (the two later replies, 8869 and 8932, carry their own tags).
- Measured at ca3741e on the saved export, the outcomes at 8866, 8897, 8910 and 9009 replace the crashes there; no other result moves.
- `deals` is the one home of an outcome's resolved deals; the hole task and the printed form read it.
