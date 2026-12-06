# Join a reused tag to its open deal

## Now

*Close deals* has landed ([0013](0013-close-deals.md)) on top of the entry, pending, take and stop tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `step` handles `market entry`, `deferred entry`, `entry`, `pending change`, `pending cancel`, `partial take`, `take-level change`, `stop set`, `stop move to breakeven`, `breakeven suppression`, `final exit` and `stop-out`. A deal has a `state`, `"open"` or `"closed"`. A fact under the tag of a closed deal reaches that closed deal: a `partial take`, `final exit` or `stop-out` is emitted with `redundant_close`, and the other classes act on the closed record. An `add-on` fact raises `NotImplementedError`, and an entry-class fact under the tag of an open deal is read by this task.

[Deal and position](../../../docs/workloads/telegram-signals.md#deal-meaning) and Tags with no open deal in Deal meaning state the reuse; the result's shape is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

## After

**Deal identity.** A `Deal` gains `serial` (`int`), assigned by the ledger when it opens or creates the deal, from a counter that rises by one per deal. The serial is the deal's identity and its opening order: "latest opened" is the highest serial, and a record that replaces a closed one takes a new serial. The first-take tracking behind the automatic move to breakeven and the message-to-deals record of [0015](0015-bind-replies-and-bulk-selectors.md) key on the serial, not on the tag and not on the ledger's insertion order.

**Resolution.** A fact under a tag reference resolves by this closed list:

- an open deal under the tag is the deal;
- a closed deal under the tag, with an open deal of the same ticker and direction, resolves to that open deal, the one with the highest serial where several are open;
- a closed deal under the tag, with no open deal of the same ticker and direction, is read by the action: an entry-class fact opens a new deal under the fact's tag, replacing the closed record; a `partial take`, `final exit` or `stop-out` is emitted with `redundant_close` as [0013](0013-close-deals.md) states; any other action class gives an `Outcome` of kind `"not processed"` with reason `unresolved deal` (O16; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal);
- an unseen tag creates a deal from the fact ([0009](0009-open-deals-from-entry-facts.md), Shared pins).

The entry classes are `market entry`, `deferred entry` and `entry`. The other action classes of this step are `pending change`, `pending cancel`, `add-on`, `take-level change`, `stop set`, `stop move to breakeven` and `breakeven suppression`.

**Result tag.** The result's `deal` is the tag of the message's own fact, whichever deal the fact resolves to. A fact under a closed tag that joins an open deal under another tag names its own tag in the result.

**Add-on.** `step` handles `add-on`, and an entry-class fact under the tag of an open deal is handled as an add-on: its steps join the deal.

- Its entry levels split its size equally, as an opening does ([0009](0009-open-deals-from-entry-facts.md), Opening, Levels), and join `pendings` when the fact's execution kind is `limit` and `entries` otherwise.
- The deal's `position` grows by the result's size, the fact's size else `Decimal(1)` (O12, O18); a deal whose `position` is `None` stays `None`. The position is the sum of the steps under both tags (O14).
- A share stated against the position stays on base `position`, and the ledger's position is the sum it is taken from.
- The result's stop is resolved as an entry's: a fact with no stop gives `Stop(kind="none")` and an uncertainty on `stop`, which is the stop of the add-on's own message, not the deal's ledger stop. The result's execution kind is the fact's.
- A deal created from an `add-on` fact under an unseen tag carries the fact as it states itself, and its levels join the deal's `pendings` or `entries` by the same rule.

**Tests.** `tests/test_deal_engine_reused_tags.py`, on hand-built facts, each citing the ruling it pins. The cases:

- the sequence of the phase's reused-tag ruling: a deal of 3 СП under one tag, an `add-on` of 3 СП under a closed tag of the same ticker and direction, giving a `position` of 6 and a following `partial take` stated as 4/5 of the position;
- an `add-on` under an open tag joins that deal;
- an `add-on` under a closed tag joins the open deal of the same ticker and direction, and the result names the fact's own tag;
- an `add-on` of `short` direction does not join a `long` deal of the same ticker;
- an `entry` under an open tag adds its steps and `position`;
- an `entry` under a closed tag with no open deal of its ticker and direction opens a new deal;
- a `stop set` under a closed tag with no open deal gives `unresolved deal`;
- a `final exit` under a closed tag with no open deal is emitted with `redundant_close`;
- an `add-on` under an unseen tag creates a deal carrying the fact's levels and size;
- an `add-on` with no stop gives kind `none` and marks `stop`;
- an `entry` under a closed tag A joins an open deal B of the same ticker and direction: B's `position` grows by the entry's size and B gains the level in `entries`, A stays `"closed"`, and the result's `deal` is A;
- a reopened tag holds the highest serial while it sits earliest in the ledger's insertion order: open P and close it, open Q and close it, reopen P by an entry with nothing open to join, close a third tag C, then an `add-on` under C joins P, whose `serial` is above Q's, and leaves Q closed with its position unchanged.

**Rulings.**

- `### O12 — «на всю малину» (2026-11-29, Q12)`
- `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`
- `### O16 — redundant closes (2026-11-30, point 4)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md). The team decisions are in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): Deal and position and Tags with no open deal.

## Contact

- The result names the fact's own tag while the fact acts on the resolved deal, so the two tags differ for a joined fact; a later task that records the deal of a message keys on the resolved deal.
- A join that picks the closed record applies the fact to a closed deal, and a join that picks the first of several open deals applies it to the wrong one.
- A first-take record keyed on the tag reads a replaced record's earlier take as the new deal's, and the serial tells the two deals apart.
- A closed tag that is reused by an entry gets a new deal in the ledger, and the closed record's mark of having closed is replaced with it, so a later close of the new deal is not redundant.
- The sum of steps is a sum of the sizes the facts state, and a deal created from an unseen tag has an unknown position that stays unknown.
