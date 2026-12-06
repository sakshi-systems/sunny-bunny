## Plan Review Summary

**Files Reviewed:** 7. These are `engine.py`, `deals.py`, `facts.py`, `signals/results.py`, `tests/test_deal_engine_reused_tags.py`, task spec 0015 with the 0012 and 0014 specs it depends on, and `docs/workloads/telegram-signals.md` (sections Interpreted facts, Deal meaning and Result contract).
**Risk Level:** 🟡 Medium

### Context Gates
- **Roadmap:** OK. Plan heading matches `.ai-factory/roadmaps/trickster77777.md` task 3.7, the line just before `---STOP---`. Its `Spec:` tag points to 0015, and the plan follows it.
- **Architecture:** OK. The message record is held as deal context in the ledger, not as a history of emitted signals. That matches the anti-pattern the spec cites.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Governing spec:** OK with one exception, the replay finding below. Reply binding, bulk selection, the bulk result shape and `redundant close` on an empty bulk exit all match Deal meaning (Untagged messages, Bulk selectors, Exits) and Result contract.
- **Baseline:** 122 tests pass and pyright reports 0 errors on the current tree.

### Critical Issues

**1. The replay-equality test does not hold for every split, and the plan does not say so.**
The plan says: run `engine_a.step(earlier); engine_a.step(later)`, compare with `engine_b.step(earlier + later)`, and require `ledger.deals()` to be equal. But `DealEngine.step` makes the automatic move to breakeven once, at the end of each `step` call (0012, Automatic move). So the step boundary changes the ledger whenever a take in `earlier` is followed in `later` by a `stop set` or `breakeven suppression` on the same deal.

I ran this against the current engine. The facts were: a market entry with a triggered stop and one take, a `partial take`, then in `later` a `stop set` at 95.
- `engine_a` ledger stop: `Stop('triggered', '1D', 95)`
- `engine_b` ledger stop: `Stop('breakeven', None, None)`. The earlier take's move overwrote the later message's stop, which goes against Deal meaning → Time ("a later message never revises…").

The results were equal; only the ledgers differed.

As written, the test passes or fails depending on which facts the implementer happens to pick. Sequence A's own order (take, then an explicit stop move to breakeven) happens to pass. A test that only passes on lucky data does not show the property the spec asks for. The plan should pick one of these:
- **(a)** Make the automatic move at each message boundary inside `step`, as well as at its end. That is, run the move when the next fact's `message_id` differs from the current one. This keeps 0012's within-message rule (a take followed by a suppression in the same message does not move the stop) and makes replay equality hold for any split at a message boundary. The change stays inside `engine.py`, within this task's files.
- **(b)** Keep the current behaviour. Then the plan must state the limit: splits never separate a take from a later stop restatement of the same deal. It must also pin the test's facts and split point so the implementer is not left to find this out when the test fails.

Either way, add a lifecycle case for exactly this split (take in `earlier`, `stop set` in `later`). Otherwise the case where the property breaks is never tested.

**2. The bulk `pending cancel` result is missing a field, and its close call differs from `_cancel`.**
- The plan gives no `uncertainty` for the bulk `pending cancel` result; it only gives one for `bulk exit`. State `_merge_uncertainty(fact.gaps, ())` so the implementer does not have to guess.
- The plan calls `deal.close_if_spent()` on every selected deal. `_cancel` calls it only `if removed`. Under `named tickers` or `tickers by exception`, a selected deal can hold no pendings: for example, a deferred entry whose `pending change` placed no levels, so it is open, not entered and has no pendings. The bulk cancel would then close a deal it cancelled nothing on, which a tag-referenced cancel would not do. Use the same `if removed` guard as `_cancel`, so 0010's Closing by cancel works the same way in both paths.

**3. Bulk facts that carry levels are silently dropped.**
Every existing handler raises `NotImplementedError` on a level role it does not handle (`_reject_levels`, `_exit_levels`, the role checks in `_open`, `_cancel` and others). The plan's `_route_bulk` gives `levels=()` and ignores `fact.levels` without checking them. A `bulk exit` with exit levels, or a bulk cancel that names prices, would lose data with no signal. Add `self._reject_levels(fact)` at the top of both bulk branches to follow the existing pattern.

### Positive Notes
- Holding `Deal` objects in the record and ordering by `serial` deals with the reused-tag problem the spec and 0014 (Deal identity) warn about. The plan correctly says not to use the dict's insertion order.
- Recording each fact before the next one is processed gives the no-look-ahead property. It also lets a reply bind to an earlier message in the same `step`.
- Keeping `"bulk exit"` out of `HANDLED_CLASSES`, and raising for the reference and class combinations the spec does not cover, matches the existing step-by-step extension pattern.
- The assumption about replying to a closed deal (closing actions marked `redundant_close`, every other action `unresolved deal`, no join) is stated openly. It is consistent with Deal meaning → Exits and with the spec's Contact note on the closed tag's record.
- Pulling `_unresolved(fact)` into a helper removes the duplication the new reply path would otherwise add.