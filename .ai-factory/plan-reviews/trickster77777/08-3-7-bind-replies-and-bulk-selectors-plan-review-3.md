I've checked the plan against the engine, the ledger, the fact types, the governing doc and the task specs. I found nothing that needs changing.

## Plan Review Summary

**Files Reviewed:** 13
- Code: `src/analyst/domain/channel/engine.py`, `deals.py`, `facts.py`, `__init__.py` and `src/analyst/domain/signals/results.py`.
- Tests: the `make_fact` and `step_one` helpers in every `tests/test_deal_engine_*.py`.
- Specs: task specs 0012 and 0015, and `docs/workloads/telegram-signals.md` (Interpreted facts, Deal meaning, Result contract).
- Project files: `.ai-factory/ARCHITECTURE.md`, `.ai-factory/RULES.md`, the named roadmap, and the two earlier plan reviews for this task.

**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan heading matches task 3.7 in `.ai-factory/roadmaps/trickster77777.md`, the last open line before `---STOP---`. Its `Spec:` tag names 0015, and the plan follows that spec section by section: deal context, reply reference, bulk selectors, bulk exit, bulk pending cancel, record, tests and lifecycle.
- **Architecture:** OK. The message record is kept in the ledger as deal context. Nothing stores emitted results, so the plan avoids the anti-pattern "Storing emitted signals as a second Analyst history".
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Governing spec:** OK.
  - Reply binding matches Deal meaning → Untagged messages: exactly one deal, otherwise `unresolved deal`, never a guess.
  - The three selectors and their side handling match Bulk selectors.
  - The single bulk result with `deal=None` and the tags in `deals` matches Result contract.
  - `redundant close` on an empty bulk exit, but not on an empty bulk cancel, matches O16 and Result contract → Marks.
  - The `levels` uncertainty on a bulk cancel of an unknown deal matches Tags with no open deal.
- **Earlier reviews:** All findings from rounds 1 and 2 are in the plan.
  - The automatic move runs at each message boundary, and a test pins the take-then-`stop set` split.
  - The bulk cancel states its `uncertainty` and uses the same `if removed` guard as `_cancel`.
  - Both bulk branches call `_reject_levels`.
  - The bulk cancel marks the `levels` of a selected `prior_unknown` deal that holds no pendings, and a test covers it.
- **Baseline:** `uv run pytest` passes 122 tests on the current tree.

### Ground-truth checks
- **Message-boundary move.** Every existing deal-engine test uses a single `message_id` (8700, or 8936 in the reused-tags tests), so each `step` call holds one message and the new move happens exactly where it does now.
  - `_stop_out` still behaves the same. A take in an earlier message of the same step already had its move at that message's close, so the stop-out reads the same breakeven stop as before.
  - 0012's Contact frames the rule as "within a message", so moving at message close matches its intent.
- **`open_deals()`.** Every open deal is in `DealLedger._deals`. A tag's entry is overwritten only when its deal is closed (`_open` on a closed tag) or missing (`create_unknown`). Ordering by `serial` is the right order; dict order would not be.
- **Record of deal objects.** A deal that a reused tag pushed out of `_deals` stays reachable through the record. So a reply to its message still sees the closed deal, and the closed-deal assumption takes over.
- **Replay equality.** `Deal` is a non-frozen dataclass with field equality, and `deals()` keeps insertion order. Two engines fed the same facts insert in the same order, so comparing `ledger.deals()` and `message_record()` holds across any split between messages.
- **Reply guard.** The reply path keeps the `HANDLED_CLASSES` guard, so a `bulk exit` under a reply still raises `NotImplementedError`, as the plan assumes. An entry-class reply to one open deal goes through `_add_on`, the same as the tag path on an open deal.
- **Close by cancel.** `close_if_spent` closes on `entered`, not on non-empty `entries`. The planned test "closes the deal with no `entries`" works only if that deal comes from a deferred entry, and the plan's lifecycle facts already use one.

### Critical Issues
None.

### Positive Notes
- Moving the automatic move to message boundaries fixes a real dependence on how facts are split into steps, and the plan checks that no pinned test changes.
- `_route` returning the deals each fact concerned gives the tag, reply and bulk paths one shape. Recording each fact before the next one is read gives no look-ahead and lets a reply bind within the same step.
- The assumptions the spec leaves open are written down rather than left to the implementer:
  - a bulk selector with no direction applies no side filter;
  - a reply to a closed deal is a redundant close for closing actions and `unresolved deal` otherwise;
  - combinations the spec does not cover still raise.
- The lifecycle tests compare the ledger and the message record as well as the results, so a diverging ledger cannot hide behind equal results.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0012-move-and-hold-the-stop.md` — Its **Automatic move** paragraph and its Contact note still describe the move as happening "at the end of each `step`". After this task, the move happens when each message closes. The governing doc (Deal meaning → Stops and Time) never ties the move to a step, so the code still follows the governing spec; only the landed task spec's wording falls behind. The fix is outside this task's files, so it is left to whoever owns that spec.

PLAN_REVIEW_PASS