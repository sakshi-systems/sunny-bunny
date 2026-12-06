Reading done — writing the review now.

## Plan Review Summary

**Files Reviewed:** 12. These are `src/analyst/domain/channel/engine.py`, `deals.py`, `facts.py`, `__init__.py`, `src/analyst/domain/signals/results.py`, the `make_fact` helpers of every `tests/test_deal_engine_*.py` file, task specs 0012, 0014 and 0015, `docs/workloads/telegram-signals.md` (Interpreted facts, Deal meaning, Result contract), `.ai-factory/ARCHITECTURE.md`, `.ai-factory/RULES.md`, and the previous plan review for this task.
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan heading matches task 3.7 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag names 0015, which the plan follows.
- **Architecture:** OK. The message record is deal context kept in the ledger. Nothing stores emitted results, so the plan stays clear of the "second Analyst history" anti-pattern that 0015 cites.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Governing spec:** OK with one exception, issue 1 below. Reply binding, the three selectors, the bulk result shape and `redundant close` on an empty bulk exit all match Deal meaning (Untagged messages, Bulk selectors, Exits) and the Result contract.
- **Previous review:** All three findings are fixed.
  - The automatic move now runs at every message boundary, and a test pins the take-then-`stop set` split.
  - The bulk cancel states its `uncertainty` and uses the same `if removed` guard as `_cancel`.
  - Both bulk branches call `_reject_levels`.
- **Ground-truth checks:**
  - Every existing deal-engine test builds facts with one fixed `message_id`: 8700, or 8936 in `test_deal_engine_reused_tags.py`. Moving the stop at message boundaries therefore leaves every pinned outcome unchanged, as the plan says.
  - `DealLedger._deals` overwrites a closed deal when its tag is reused. Every open deal is still in the dict, so `open_deals()` sees all open deals. Ordering by `serial` is correct.

### Critical Issues

**1. The bulk `pending cancel` drops the `levels` uncertainty when a selected deal's earlier state is unknown.**
Deal meaning → Tags with no open deal names four unknowns the engine must mark. One of them is "the `levels` of a cancel or a change with no known pendings". The tag path does this in `_cancel`: `if deal.prior_unknown and not deal.pendings: own.append(Uncertainty("levels", "the deal holds no known pending to cancel"))`. The plan's bulk branch passes `own=()`.

Scenario: a tag first seen mid-deal makes `create_unknown` build a `prior_unknown` deal with empty `pendings`. A later `pending cancel` under `BulkReference("named tickers", (ticker,), "long")` selects that deal, because named tickers and exception selectors ignore pendings.
- The engine cancels pendings it never knew.
- The result carries no uncertainty.
- The same cancel under the deal's tag would be marked.

The output is wrong and nothing signals it. Note that `all remaining pendings` cannot hit this case, since it selects only deals with known pendings.

Fix inside the planned `_route_bulk`: in the `pending cancel` branch, collect `own = [Uncertainty("levels", "a selected deal holds no known pending to cancel")]` when any selected deal has `prior_unknown and not deal.pendings`, checked before cancelling. Then pass `own` to `_merge_uncertainty(fact.gaps, own)`. Add a matching binding test: a named-ticker bulk cancel that selects an unknown deal marks `levels`.

### Positive Notes
- The plan chose option (a) from the previous review: the automatic move runs at each message boundary.
  - This keeps 0012's rule that a take and a suppression in the same message do not move the stop.
  - It makes replay equality hold for any split between messages.
  - It removes ledger look-ahead in line with Deal meaning → Time (O26).
  - The plan checked that the existing tests do not depend on the old behaviour.
- The record holds `Deal` objects keyed by serial. A reply to a fact that joined a reused tag therefore lands on the open deal, as 0015's Contact section and 0014's Deal identity section require.
- The record is updated after each fact, before the next one is read. That gives no look-ahead and lets a reply bind to an earlier message within the same `step`.
- Having `_route` return the deals each fact concerned keeps the tag, reply and bulk paths uniform. The `_unresolved(fact)` helper removes the duplication a second path would add.
- The assumptions are stated openly:
  - a reply to a closed deal is `redundant close` for closing actions and `unresolved deal` for every other action, with no join;
  - a bulk reference with no direction applies no side filter;
  - uncovered combinations still raise `NotImplementedError`, which matches how the engine has been extended so far.
- The lifecycle tests compare `ledger.deals()` and `message_record()` as well as the results, so a ledger that diverges cannot hide behind equal results.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0012-move-and-hold-the-stop.md` — Its **Automatic move** paragraph still says the move runs "At the end of each `step`". Once this task lands, the move runs when each message closes, so the spec's wording describes the old behaviour. The governing doc (Deal meaning → Stops and Time) never ties the move to a step, so the code still conforms to the governing spec. Only the landed task spec's wording falls behind. The fix lies outside this task's file boundary: whoever owns that spec can update its wording, or leave it as the history of when it was planned.