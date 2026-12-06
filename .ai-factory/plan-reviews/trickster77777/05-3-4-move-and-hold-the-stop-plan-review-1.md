I checked the plan against the spec, the shared pins in 0009, the engine, ledger, facts and result types, and the existing take tests. It does not pass: it gives the engine ownership of the stop changes, and the shared pins give them to the deal.

## Plan Review Summary

**Risk Level:** 🟡 Medium. The behaviour is right, but one design choice breaks a pinned contract.

### Context Gates
- **Architecture:** OK. The changes stay in the domain package and use only the standard library. `channel` imports from `signals`, which is the allowed direction.
- **Rules:** OK. `RULES.md` has no project-specific rules.
- **Roadmap:** OK. The plan matches the contract line for 3.4 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0012-move-and-hold-the-stop.md`. Leaving `redundant close` to 3.5 and non-tag references to 3.7 matches the lines for those tasks.
- **Spec tree:** WARN. The **Transitions** rule in the 0009 **Shared pins** is broken (issue 1 below).

### Critical Issues

**1. The engine changes the deal's stop and flags directly, but the shared pins give that job to the deal.**
- The **Transitions** rule in `0009-open-deals-from-entry-facts.md` (**Shared pins**) says: "The deal, or the ledger, owns its transitions: close, cancel pendings, count a take **and the move to breakeven**. The engine resolves the reference, picks the transition and builds the result."
- The existing code follows that rule. `Deal.cancel_pendings`, `close_if_spent`, `make_take` and `restate` are deal methods, and the engine only calls them.
- The plan breaks it in three places:
  - The Ledger task calls `Deal.set_stop` "optional" and says "assigning `deal.stop` directly in the engine is also acceptable".
  - `_suppress_breakeven` sets `deal.breakeven_suppressed = True` from the engine.
  - The automatic move sets `deal.stop = Stop("breakeven", None, None)` inside `step`. This is the one transition the pin names explicitly.
- **Fix:** make these transitions methods on `Deal` in `deals.py`, required rather than optional, each with a one-line docstring like the existing methods. For example:
  - `set_stop(stop: Stop) -> None`: assigns the stop unconditionally, so a `stop set` can store `Stop("none", …)`. `restate` cannot do this, because it skips `None`.
  - `move_to_breakeven(level: Decimal | None) -> None`: used by both the `stop move to breakeven` handler and the automatic move.
  - `suppress_breakeven() -> None`
  - Optionally, a method that runs the automatic move after the first take and holds the full check: `first_take_made`, not suppressed, ledger stop kind `triggered`. The engine would then only pick which deals had their first take in this step (the `taken_before` snapshot) and call it.

  Change the engine tasks to call these methods instead of assigning fields.

**2. One of the plan's assumptions about unseen tags is wrong.**
- **Unseen tag** says a deal created by `create_unknown` from a stop-class fact has ledger `stop` `None, so the automatic move never fires for it`.
- That is not true:
  - `_set_stop` stores a resolved stop on the new deal.
  - `_move_to_breakeven` stores `Stop("breakeven", …)`.
  - `_suppress_breakeven` stores the fact's stop when the fact states one.
- So a `stop set` with a `triggered` stop on an unseen tag, followed by a first `partial take` in a later step, does make the automatic move. That is correct by the spec, but the plan says the opposite.
- The code steps would still work, because the move's check is general. But anyone writing or reviewing tests from this plan would be misled.
- **Fix:** say the deal starts with ledger `stop` `None`, so a later first take moves nothing until a fact sets a stop. After that, the general rule applies.

### Positive Notes
- Waiting until the end of the step and comparing against the `taken_before` snapshot handles the spec's main ordering problem correctly: the take fact comes before the `breakeven suppression` fact in the same step. It also covers a deal opened and taken in the same step, and a second take in a later step never fires the move again.
- Only a `triggered` stop is moved. A `none` stop, a missing stop and an existing `breakeven` stop are left alone (O19). The move adds no result (O15, O3), and no deal is exempt as mid-term (O10).
- Reusing `_resolve_stop` with `fact.timeframe or deal.timeframe` matches **Stop resolution** and the existing `_change`.
- The planned `make_fact` and `step_one` helpers match the style of `test_deal_engine_takes.py`. The ten test cases cover every case the spec lists. All four rulings (O3, O10, O15, O19) exist as headings in `owner-answers.md`.
- Rejecting fact levels with `NotImplementedError` matches how the existing handlers treat roles they do not accept.