## Plan Review Summary

**Files reviewed:** the plan; `src/analyst/domain/channel/engine.py`, `deals.py`, `facts.py`, `__init__.py`; `src/analyst/domain/signals/results.py`; `tests/test_deal_engine_binding.py` (helpers and the hole tests); `tests/test_profile_takes.py` and `tests/profile_oracle.py` (to see how 8948 is checked); task spec `0048-mark-the-results-that-follow-a-hole.md`; the governing doc's "Deal meaning" section, including "A hole in a deal's chain".

**Risk level:** 🟢 Low. The engine change is sound. Four test items need fixing before implementation.

### Context Gates

- **Architecture — OK.** The change stays inside `domain/channel/engine.py`, adds no new imports or modules, and adds no channel-specific branches.
- **Rules — OK.** `RULES.md` sets no project rules beyond the defaults.
- **Roadmap — OK.** Task 6.6 is the open task right after the `[x]` 6.5 line in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `0048`. The contract line says "In `step`". The plan puts the mark in `_step_one`, which only `step` calls, so the behavior is the same.
- **Governing spec — OK.** The three rules, the "existing reason wins" merge, "an outcome is never marked" and "no result is withheld" all match "A hole in a deal's chain".

### Checked against the code

- **`concerned` is available.** `_step_one` already builds `concerned` for every route, including the bulk `selected`, and passes it to `ledger.record`. Calling `_mark_hole(fact, routed, concerned)` after that covers the tag, reply, redundant-close and bulk routes, and every `Outcome` (repeated announcement, unresolved).
- **The plan's change from the task spec is justified.** The spec reads `ledger.concerned(fact.message_id)`, and that set builds up across all facts of one message. But the spec's own stated intent is "so the check sees the deals the fact acted on", and the governing doc says "every later result of *that* deal". The plan's per-fact tuple does what the spec meant. It is not a real departure from the spec.
- **`step_missed` is not affected.** It never calls `_step_one`, so its own outcome is never marked.
- **A hole survives a close.** `Deal.close()` only changes `state` and `pendings`, so the `hole` flag stays. `_resolve_missed` can return a closed deal when nothing is open to join it to. That makes test 6 (redundant close carries `deal`) reachable.
- **The `stop` rule matches each handler:**
  - `_stop_out` with `fact.stop is None` always returns a non-`None` stop: the deal's stop, or `Stop("none")` plus "the deal holds no known stop". So tests 2 and 10 work as described.
  - `_change` returns `deal.stop`, which is `None` for a deal created by a later fact. Such a change gets no `stop` mark, which matches "a pending change that states no stop reports the stop its deal holds" (and that deal holds none).
- **The `levels` rule matches the handlers.** `_take` keeps a level whose share is stated, base `remainder` included (test 1). `_split_takes` keeps a stated share (test 4). `_exit_levels` passes the fact's exit levels through (tests 2, 3, 6).
- **Types are fine.** `UncertaintyElement` includes `"deal"`, `"stop"` and `"levels"`. `Result` is a frozen dataclass, so `replace(routed, uncertainty=...)` is valid. `Sequence` and `replace` are already imported.
- **No end-to-end test needs updating.** `test_profile_takes.py` checks 8948 at the fact level through `profile_oracle.assert_matches`. No end-to-end engine test checks 8948 or 9090, and no `xfail` would flip.

### Critical Issues

1. **The plan's main change from the task spec has no test.** The plan's first assumption replaces `ledger.concerned(fact.message_id)` with the per-fact `concerned` tuple. Its whole justification is that one message can name a holed deal and a clean deal by tag. None of tests 1–11 builds that case, so a later refactor back to the message-level set would go unnoticed: the clean deal would be marked and no test would fail. Add a test like this:
   - open `TAG_A` (PEPE) and `BTC_L` (BTC), and give only `TAG_A` a hole;
   - `engine.step([...])` with two `partial take` facts under the **same** `message_id`, first `TAG_A`, then `BTC_L`, each with `Level("take", price, Fraction(1, 2), "remainder")`;
   - assert that the `TAG_A` result carries `Uncertainty("levels", HOLE_REASON)` and the `BTC_L` result carries no hole mark.

   This test cannot use `step_one`, which unpacks exactly one result.

2. **Test 11 refers to a field that does not exist.** `Outcome` (`signals/results.py`) has no `uncertainty` field, so "no uncertainty field change" cannot be asserted. Assert the whole value instead:

   ```python
   Outcome(kind="not processed", reason="repeated announcement",
           source=..., message_id=..., time=..., deals=(TAG_A,))
   ```

3. **Test 9 and the second assumption claim something no test can observe.** The plan says the bulk test pins "that the check covers every selected deal". But a bulk exit has `levels=()`, `stop=None` and `redundant_close=False` whenever it selects a deal, so none of the three rules can fire. Whether `_mark_hole` reads all selected deals or only the first makes no visible difference. Change the plan so test 9 claims only what it can show:
   - the result is returned;
   - `result.deals == (holed, clean)`, using two different tickers, because `named tickers` picks the latest deal per ticker;
   - `result.uncertainty == ()`.

   Drop the "covers every selected deal" claim from the assumption.

4. **The plan leaves the reason string's source undecided.** "Compare … against an imported `HOLE_REASON` if the implementer exports it … Otherwise use the literal" makes the implementer choose. Choose now: tests use the literal `"an earlier message of this deal was not processed"`, and `HOLE_REASON` stays a module constant that is not re-exported. The other `test_deal_engine_*` files write reasons as literals, and a literal ties the test to the governing doc's wording rather than to the code's constant.

5. **Some test setups are too loose.**
   - **Tests 6 and 10:** assert the full `uncertainty` tuple, not just that one item is present. If test 6 reuses `close_deal`'s exit level, which has base `remainder`, its redundant `final exit` also earns `levels`. The expected tuple is then `(Uncertainty("deal", …), Uncertainty("levels", …))`, in that order.
   - **Test 10:** the fact that creates the deal must not set a stop. Use a `take-level change` or `partial take` under an unseen tag, not `stop set`. Otherwise the deal's stop is known and "the deal holds no known stop" never appears.

### Positive Notes

- Putting the mark at one place after `ledger.record` covers every route with no branch-specific code. The early return for `Outcome` makes the "never marked" guard hold by construction.
- Merging existing items first keeps reasons that were already earned, as `_merge_uncertainty` is designed to. Test 10 pins this.
- The plan checks the bulk route against the actual result shapes and says openly that it produces no mark today, rather than inventing one.
- The `fact.stop is None` check together with the class tuple follows the "stated by the fact" rule and the task spec's Contact note.

## Deferred observations
- Affects: `docs/workloads/telegram-signals.md` § Deal meaning, "A hole in a deal's chain". The sentence "A bulk result is marked when any deal it acts on has a hole" never takes effect with today's bulk results. A bulk exit and a bulk pending cancel always carry `levels=()` and `stop=None`, and carry `redundant close` only when they select no deal, which means no holed deal. So none of the three rules can produce a mark on a bulk result. The sentence only takes effect if a bulk result starts reporting remainder levels or a stop taken from the ledger, for example a bulk exit stating each deal's closed remainder. Whoever owns the governing spec should decide whether the sentence states intended future behavior, or whether bulk exits should report per-deal remainder levels.