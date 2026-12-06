# Bind replies and bulk selectors

## Now

*Join a reused tag to its open deal* has landed ([0014](0014-join-a-reused-tag-to-its-open-deal.md)) on top of the other deal tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `step` handles the action classes of the earlier tasks, and it resolves a tag reference only. A fact whose reference is a `ReplyReference` or a `BulkReference`, and a `bulk exit` fact, raise `NotImplementedError`. The engine records no message-to-deal context. Each `Deal` has `state`, `pendings`, `entries`, `ticker` and `direction`.

[Untagged messages](../../../docs/workloads/telegram-signals.md#deal-meaning) and Bulk selectors in Deal meaning state the binding; [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the deal context; the bulk result is in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

## After

**Deal context.** The ledger lists its open deals in the order they were opened. The engine keeps a record from a message id to the deals its facts concerned, in the `Deal` objects the facts resolved to, not their tags. A step records, for each fact, its message id and the deal or deals it concerned. The record holds deals by their serial, and "latest opened" is the highest serial ([0014](0014-join-a-reused-tag-to-its-open-deal.md), Deal identity). The record is deal context and not a history of emitted signals ([ARCHITECTURE](../../ARCHITECTURE.md), "Anti-Patterns"; [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts)).

**Reply reference.** A fact with a `ReplyReference` resolves to the one deal of the replied message when the record holds exactly one deal for that message id. A reply to a message that concerned several deals, to one that concerned none, and to a message id the record does not hold gives an `Outcome` of kind `"not processed"` with reason `unresolved deal`, and the engine guesses no deal ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Untagged messages). A fact with a `TagReference` takes its deal from the tag; a tagged message names its deal itself.

**Bulk selectors.** A fact with a `BulkReference` selects deals from the deals the ledger holds open at its message, by the selector's kind ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Bulk selectors; O7, O23).

- Named tickers select, for each ticker, its latest opened open deal of the selector's direction.
- Tickers by exception select every open deal of the selector's direction except the deals of the excepted tickers.
- All remaining pendings select every open deal with a live pending in `pendings`, whatever its direction.

The selected deals are listed in the order they were opened.

**Bulk exit.** `step` handles `bulk exit` on a `BulkReference` as one result, with `deal` `None` and the selected tags in `deals`; its execution kind is the fact's and it carries no levels, stop or size. Each selected deal closes. A bulk exit whose selector selects no deal is still emitted, with an empty `deals` and `redundant_close` true (O16).

**Bulk pending cancel.** `step` handles `pending cancel` on a `BulkReference` as one result, with `deal` `None` and the selected tags in `deals`, execution kind `limit` and no levels. Each selected deal cancels its pendings, and a deal left with no `entries` step closes ([0010](0010-change-and-cancel-pendings.md), Closing by cancel). A selector that selects no deal is still emitted, with an empty `deals` and `redundant_close` false.

**Record of bulk and reply facts.** The deals a bulk fact selected are recorded for its message id. A fact that resolves to `unresolved deal` records no deal.

**Tests.** `tests/test_deal_engine_binding.py`, on hand-built facts, each citing the ruling it pins. The cases:

- a reply to a message that concerned one deal binds to it;
- a reply to a message that concerned three deals gives `unresolved deal`;
- a reply to an unrecorded message id gives `unresolved deal`;
- a reply to a message whose fact joined a reused tag binds to the open deal, not to the closed tag's record;
- a bulk exit by named tickers closes the latest open deal of each and lists them in the order opened;
- a bulk exit by exception leaves the excepted deals open;
- a bulk exit of one direction leaves open deals of the other direction;
- a bulk pending cancel of all remaining pendings selects the deals with live pendings, cancels them and closes a deal left with no `entries`;
- a bulk exit that selects no deal is emitted with an empty `deals` and `redundant_close`;
- a bulk pending cancel that selects no deal is emitted with an empty `deals` and no `redundant_close`;
- a bulk exit lists exactly the open deals of the selector and no closed deal.

**Lifecycle.** `tests/test_deal_engine_lifecycle.py`, on hand-built facts, holds the properties a test of one class does not reach. The cases:

- whole-deal sequences, one with a placement, a change, a take closed by hand, a stop move and a close, and one with a reused tag and a bulk exit;
- replay equality: a fresh engine fed the earlier facts step by step, then continued with the later facts, returns the same results as one engine fed the whole sequence, and its ledger holds equal deals and the same message record;
- no look-ahead: the results for the first n facts are equal whether or not later facts follow in the same sequence (O26);
- order: a sequence handed in an order other than the facts' times is processed in the order handed, and the step does not sort it.

**Rulings.**

- `### O7 — Bulk exits`
- `### O16 — redundant closes (2026-11-30, point 4)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`
- `### O23 — bulk pending cancels (2026-11-30, Q16)`
- `### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md). The team decisions are in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): Untagged messages and Bulk selectors.

## Contact

- The record holds the `Deal` objects: tags would resolve a reply to a joined fact to the closed tag, and the reply would act on a closed deal.
- A reply to a message with a bulk fact concerns the deals it selected, which can be several, so it is `unresolved deal`.
- The bulk exit's `redundant_close` marks a selector that finds no deal; a selected open deal is by definition not a redundant close.
- The latest open deal of a ticker is the latest opened, and a result that picks the first opened closes the older deal.
- The bulk cancel clears `pendings` on the open deals it selects; a deal with an `entries` step stays open after it.
- The no look-ahead property holds because a step reads the ledger and the record built from earlier facts; a step that reads a fact later in the sequence breaks the property, and a single-fact test does not show it.
