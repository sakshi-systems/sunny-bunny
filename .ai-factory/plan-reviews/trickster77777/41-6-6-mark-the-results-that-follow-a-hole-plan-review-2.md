## Plan Review Summary

**Files reviewed:** the plan; the task spec `0048-mark-the-results-that-follow-a-hole.md`; the contract line for 6.6 in `.ai-factory/roadmaps/trickster77777.md`; the governing spec `docs/workloads/telegram-signals.md` § Deal meaning, "A hole in a deal's chain" (and the bulk-result and pending-change paragraphs it relies on); `src/analyst/domain/channel/engine.py`, `deals.py`, `__init__.py`; `src/analyst/domain/signals/results.py`; `tests/test_deal_engine_binding.py`; and the earlier plan review `41-…-plan-review-1.md`.

**Risk level:** 🟢 Low

### Context Gates

- **Architecture — OK.** The change stays inside `domain/channel/engine.py`. It adds no import, no module and no channel-specific branch, so the rule "the common deal engine contains no channel-name branches" holds.
- **Rules — OK.** `RULES.md` sets no project rules beyond the defaults.
- **Roadmap — OK.** 6.6 is the first open line after the 6.5 `[x]` line. Its `Spec:` tag points to `0048`, and the plan names that task spec and the governing spec. The contract line says "In `step`". The plan puts the mark in `_step_one`, and only `step` calls `_step_one`, so the behavior is the same.
- **Governing spec — OK.** The plan follows the spec's three rules (`levels` on a remainder share base whatever the share, `stop` on a stop-out or pending change that states none, `deal` on a redundant close). It also follows "an element the fact itself states is not marked", "no result is withheld" and "the hole belongs to the deal, not to its tag". The last one holds because the check reads the deals the fact acted on, not the tag. A tag that joins an open deal is checked against that open deal. A tag reused to open a new deal is checked against the new deal, which has no hole.

### Earlier plan review: all five issues fixed

1. The per-fact test is in (test 12).
2. Test 13 now asserts the whole `Outcome` instead of a field `Outcome` does not have.
3. The bulk test and the bulk assumption now claim only what can be observed.
4. The test uses the reason string as a literal; `HOLE_REASON` stays an internal constant.
5. Every test asserts the full uncertainty tuple, and test 11 builds its deal with a fact that sets no stop.

### Checked against the code

- **One call covers every route.** `_step_one` builds `concerned` for every route: tag (including a joined deal and a redundant close), reply (including a redundant close), and bulk (`selected`). It then calls `ledger.record(fact.message_id, concerned)`. Returning `self._mark_hole(fact, routed, concerned)` from that point reaches every `Result`. For an `Outcome` the method returns early, so "an outcome is never marked" holds by construction.
- **The change from the task spec is justified, and test 12 tells the two readings apart.** `DealLedger.record` adds to the message's list and never replaces it. So the task spec's `ledger.concerned(fact.message_id)` would, on the second fact of one message, also see the first fact's holed deal. The plan reads the per-fact tuple instead. That matches what the task spec itself says it wants ("the deals the fact acted on") and the governing spec's "every later result of *that* deal".
- **`step_missed` is untouched.** It never calls `_step_one`, so its outcome is never marked.
- **The hole survives a close.** `Deal.close()` changes only `state` and `pendings`, so test 7 can be reached.
- **Types check out.**
  - `UncertaintyElement` contains `"deal"`, `"stop"` and `"levels"`.
  - `Result` is a frozen dataclass, so `replace(...)` is valid.
  - `Sequence` and `replace` are already imported.
  - `_merge_uncertainty(gaps, own)` keeps the first item for each element, so a reason the handler already gave wins over the hole reason.
  - Once the method returns early for an `Outcome`, Pyright narrows `routed` to `Result`.
- **All 12 expected values I could run match the current engine.** I ran a scratch check outside the repo: a subclass of the current `DealEngine` with the plan's `_mark_hole` applied after `record` in `_step_one`, using the helpers from `test_deal_engine_binding.py`. Tests 1–8 and 10–13 produced exactly the plan's expected values:
  - Test 2 gives `(stop, levels)`.
  - Test 5 gives `(stop,)`. Its cancelled levels have no share base and its placed levels have share base `size`, so no `levels` mark.
  - Test 7 gives `redundant_close=True` with `(deal, levels)`.
  - Test 10 gives `deals == (TAG_A, BTC_L)` and `()`.
  - Test 11 gives `(stop "the deal holds no known stop", levels HOLE)`.
  - Test 12 gives `(levels,)` and `()`.
  - Test 13 gives the full `repeated announcement` `Outcome` with `deals=(TAG_A,)`.

  Test 9 is test 1 without the hole, so it gives `()`.
- **No existing test breaks.** Only `test_deal_engine_binding.py` calls `step_missed`. Its single later fact is a `stop set` reply, which none of the three rules mark, and the test checks only `result.deal`. The profile and oracle tests do not run the engine with holes.

### Critical Issues

None.

### Positive Notes

- Putting the mark at one point after `ledger.record` covers every route without code per route, and an `Outcome` can never be marked.
- Test 12 pins down the one place where the plan departs from the task spec, so a later refactor back to the message-wide set would fail.
- The `stop` rule checks the result class and also requires `fact.stop is None`. That matches both "the fact states it" and the task spec's note that an add-on's stop and a breakeven move are not marked.
- The plan is honest about bulk results. It does not invent a mark that the current result shapes cannot produce. The governing-spec question about bulk results was already deferred to the spec's owner by the earlier plan review.

PLAN_REVIEW_PASS