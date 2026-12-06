## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/facts.py`, `src/analyst/domain/signals/results.py`, `tests/test_deal_engine_pendings.py`, specs 0009–0013, `docs/workloads/telegram-signals.md` (the Interpreted facts, Deal meaning and Result contract sections), and owner rulings O2, O8, O9, O13, O13a and O14.
**Risk level:** 🟢 Low

The baseline is clean on `product/signal-engine` at `73693c4`: 67 tests pass, pyright reports 0 errors and ruff passes.

### Context Gates
- **Architecture:** OK. The plan keeps the 0009 Transitions rule: the deal owns "count a take" through `Deal.make_take`, and the engine resolves the reference, picks the transition and builds the result. All changes stay inside the `channel` package. Nothing in `signals` changes, so no import cycle appears.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan heading matches 3.3 in `.ai-factory/roadmaps/trickster77777.md`. That line's `Spec:` tag points to `0011-resolve-takes-and-take-levels.md`, and the plan covers every part of the spec's After section and all ten test cases.

### Verification against the codebase
- **`first_take_made` field.** `Deal` is built only by keyword, at the two calls in `DealLedger`. Adding the field with a default after `entered` breaks no caller and no positional order.
- **Take-level change through `Deal.restate`.** `Deal.restate(takes, None)` replaces `takes` whenever the sequence is not `None`, even an empty one, and leaves `stop` alone. So `_move_takes` needs no new deal method, as the plan says.
- **`_split_takes`.** It already keeps a stated share with its base and gives each level without a share `Fraction(1, n)` on base `position`. Reusing it matches how `_open` and `_change` treat takes.
- **Merged dispatch.** Handling the pending and take classes together keeps the 0009 Resolution rule: a non-entry fact under an unseen tag goes to `create_unknown`. Skipping the `state` check matches 0013's Now section ("a fact under the tag of a closed deal is handled as under an open one").
- **Test case 10.** `_change` calls `deal.restate(takes if takes else None, stop)`. A pending change with no take levels therefore keeps the ledger's takes, so the case will pass as planned. This is 0010's Contact point.
- **Existing tests.** No current test expects `NotImplementedError` for `partial take` or `take-level change`, so the new dispatch cannot break the entry or pending tests.
- **Stops task (0012).** 3.4 needs `first_take_made` to be a plain bool that a partial take sets, and the result to carry no stop. The plan provides both, and it leaves the automatic move to breakeven to 3.4.
- **Its own assumptions.** Each one is explicit and does not contradict the spec:
  - only role `take` is allowed on these facts;
  - a take closed by hand needs `market` and no levels;
  - `stop=None` on both results;
  - the take is counted even when `takes` is empty.

### Critical Issues
None.

### Positive Notes
- The plan cites the "count a take" transition and uses the existing `restate` method instead of adding a new one.
- Shares stay `Fraction` from start to end, and the tests compare them exactly.
- Test case 7 covers the Contact risk that a moved take might be appended instead of replacing the old one: a later take closed by hand must cancel 105, not 100.
- The plan explains the edge that a market partial take with a stated share, like «закрываю 80% позы», is an ordinary take and not a take closed by hand.

## Deferred observations
- Affects: Phase 4 profile / `.ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md` — A `take-level change` replaces the ledger's whole `takes` with the fact's levels, as the spec says (O8). So the profile must state every live take in such a fact. Example: a deal holds two takes and the channel divides only one of them (O13a, «изменение уже установленного тэйка на два других»). If the fact carries only the two halves, the other take is lost from the ledger, and a later take closed by hand cancels the wrong price. The engine task follows its spec correctly; the requirement to state every live take should live in the profile's grammar or in the Interpreted facts section of the governing spec.
- Affects: `docs/workloads/telegram-signals.md` (Deal meaning, Tags with no open deal) — The spec, and the plan's test case 5, mark `levels` as uncertain on a take closed by hand for any deal with empty `takes`. That includes a deal the engine saw announced «без тейка». The doc describes this mark only for a tag the engine has not seen. In code, `_change` limits its matching mark to `prior_unknown` deals. The spec decides the case for this task, but the doc should say whether this mark applies to deals the engine has seen, so the two marks can be made consistent.

PLAN_REVIEW_PASS