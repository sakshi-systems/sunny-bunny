## Plan Review Summary

**Plan:** 3.2 — Change and cancel pendings
**Files the plan touches:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_pendings.py`
**Risk Level:** 🟡 Medium

### Context Gates

- **Architecture: OK.** The new transitions go in `deals.py` and the dispatch goes in `engine.py`, which matches 0009's **Modules** and **Transitions** pins. The plan adds no imports outside the standard library or from `signals` into `channel`, so the domain boundary in `.ai-factory/ARCHITECTURE.md` holds.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches contract line 3.2 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0010-change-and-cancel-pendings.md`. I read that spec, the Shared pins and Opening rules of 0009, Deal meaning (Changes and cancels, Tags with no open deal) and the Result contract in `docs/workloads/telegram-signals.md`, and rulings O17, O18, O22, O23 and O24.
- **WARN: downstream specs.** 0011, 0013, 0014 and 0015 state what 3.2 must leave behind in their **Now** sections. Finding 2 below conflicts with one of them.

### Critical Issues

**1. A `pending change` on a deferred-entry deal closes the deal (Engine, "Implement `_change`", step 2; Ledger, `Deal.cancel_pendings`)**

The ledger task says `cancel_pendings` closes the deal when it held pendings, now holds none and has no `entries`. Step 2 of `_change` then offers two fixes and says "Pick one". The first fix is "call `replace_pendings` straight after", and it does not work:
- `cancel_pendings(None)` on a deal opened by a `deferred entry` empties `pendings` while `entries` is empty, so it sets `state = "closed"`.
- `replace_pendings(placed)` then restores the pendings but does not reopen the deal.
- The deal ends up `"closed"` while it holds live pendings.

That state contradicts 0013 ("A closed deal holds no live `pendings`"). It also hides the deal from the open-deal selectors of 3.6 and 3.7. No planned test checks `state` after a change, so the bug would pass the gates unnoticed.

Fix: keep the close rule out of the pure removal, and remove the "pick one" choice. For example:
- `Deal.cancel_pendings(prices) -> list[Level]` only removes and returns pendings.
- A separate transition, such as `Deal.close_if_blueprint_spent(held_before: bool)`, applies O22. Only `_cancel` calls it, and later the bulk cancel of 3.7 can call it too.

An explicit `close: bool` parameter would also work, but the plan must pin one design, not leave both open. Add an assertion to test 1 or 2 that the deal is still `"open"` after the change.

**2. Raising `NotImplementedError` on a closed deal conflicts with 0013's Now (Engine, "Extend `_step_one` dispatch", step 4)**

The plan raises when `deal.state == "closed"` and says 3.6 owns that case. But 0013 (3.5), which lands before 3.6, describes the state it expects in its **Now**: "a fact under the tag of a closed deal is handled as under an open one". 0014's Now repeats it: "the other classes act on the closed record".

0009's rule says only an unhandled action class or reference kind raises `NotImplementedError`. A closed state is neither. 3.5 decides what happens to closes on a closed deal, and 3.6 decides how closed tags resolve.

Fix: drop the `closed` check for `pending change` and `pending cancel`, so they act on the ledger's deal whatever its state. Then remove the matching bullet from the plan's Assumptions. Once finding 1 is fixed, a cancel on a deal already closed by cancel does nothing, because it holds no pendings to remove. Under that design a change on a closed deal places pendings on a closed record. 3.6 replaces that path through its resolution list, so do not invent anything for it here.

**3. Inconsistent close rule for `prior_unknown` deals (Assumptions; `_cancel`, step 3)**

The plan never closes a `prior_unknown` deal with empty pendings, "because its prior state is unknown". But consider a deal created on an unseen tag, given pendings by a `pending change`, then hit by a `pending cancel` that names no level. It closes, because `entries` is empty. Its prior state, including whether it had a filled entry before the export, is just as unknown.

Deal meaning (Tags with no open deal) says the engine "never guesses" and never fills in unknowns. Closing that deal asserts it had no position. Choose one rule and state it:
- close only when `not deal.prior_unknown`; or
- spell out why pendings placed during the export make the deal's "before any entry" status known.

Then add a test for whichever rule you choose.

**4. `_cancel` price extraction is not type-safe and leaves an edge open (`_cancel`, step 2)**

`Level.price` is `Decimal | None`. Under strict Pyright, a list built from `fact.levels` does not satisfy `Sequence[Decimal]`. That is a loud failure, but the plan should say how a level with `price=None` is handled.

There is also a meaning edge. A fact naming one level with an unreadable price yields `prices == []`, which cancels nothing. Without the level it would yield `None`, which cancels all. Pin the behavior, for example: drop `None` prices and add an `Uncertainty("levels", …)` when a named level has no price, or raise `NotImplementedError`.

**5. Test 5 builds the market-entry-plus-pendings deal by mutating the ledger (Tests, case 5)**

There is a legitimate path to the same state that uses only `step`: a `market entry`, then a `pending change`, gives a deal with `entries` and `pendings`. Setting `deal.pendings` directly skips the transitions the spec is about. Using `step` also tests that a change on a deal with no pendings and `prior_unknown` false lists no `cancelled entry` and adds no mark, which the plan does not cover now. Build the deal through `step` instead.

### Minor

- `Deal.restate` is offered "or the equivalent inline assignments". 0009's **Transitions** pin says the deal owns its transitions, so name one method and drop the alternative. That keeps the plan free of open choices for the implementer.
- `_change` step 1 raises on a `cancelled entry` role in a change fact. That is a defensible loud failure, but say in the Assumptions that a change fact must not carry its cancelled levels, since the ledger supplies them.

### Positive Notes

- Factoring out `_split_takes`, `_resolve_stop` and `_merge_uncertainty` without changing `_open`'s output, and keeping `test_deal_engine_entries.py` as the regression gate, is the right way to share the stop and uncertainty rules.
- The plan keeps the spec's Contact points: cancelled levels before placed levels, placement replaces pendings instead of appending, a change leaves `takes` and `stop` unless the fact states them, a change does not touch `position`, and prices match by `Decimal` value (`706.7 == 706.70`).
- `create_unknown` follows the existing `DealLedger.open` pattern and matches 0009's **Resolution** pin.
- The nine test cases follow the spec's Tests list one for one, and each cites its ruling.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0013-close-deals.md` / `0014-join-a-reused-tag-to-its-open-deal.md`. 0013 says "a closed deal holds no live `pendings`", while 0013's and 0014's Now let non-closing classes act on a closed record. A `pending change` on a closed deal would therefore leave a closed deal with live pendings until 3.6's resolution replaces that path. The two specs should agree on what a change does to a closed record before 3.5 and 3.6 run.