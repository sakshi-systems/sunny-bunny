## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/deals.py`, `tests/test_deal_engine_takes.py`, task spec `0017-consume-one-take-per-take-level.md`, `docs/workloads/telegram-signals.md` (Deal meaning → Takes), `reference/telegram-signals/owner-answers.md` (O2, O13)
**Risk level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan matches task 3.9 in `.ai-factory/roadmaps/trickster77777.md`, whose `Spec:` tag names `0017-consume-one-take-per-take-level.md`. The plan covers every point in the spec's "After" and "Contact" sections.
- **Governing spec:** OK. The Takes paragraph under Deal meaning already says: "A partial take consumes one ledger take per take level, in order… levels beyond the ledger's takes fall back to the equal split of those levels." The docs already describe this behaviour, so leaving them unchanged is correct.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Architecture:** OK. The change stays inside `DealEngine._take`. `Deal.make_take` already pops one take per call and sets `first_take_made`, so `deals.py` needs no change.

### Verification of the plan's claims against the code
- **Which branch changes:** the plan calls it the "non-market branch", but the code's `else` arm covers more than that. It also handles `market` facts that carry levels. The plan defines the untouched branch exactly (`fact.execution_kind == "market" and not fact.levels`), so the behaviour is right and only the label is loose.
- **Counting the first take:** `_first_take_this_step` compares against `_taken_before`, and that set is refreshed only in `step` and `_close_message`. Several `make_take` calls inside one fact therefore lead to one `move_after_first_take` when the message closes. The plan's claim is correct.
- **Levels beyond the held takes:** running `_split_takes(beyond)` gives `1/len(beyond)` on `position` only to levels with no share, and leaves stated shares alone. That matches the spec and how `_split_takes` behaves today. If no take is held, every level is beyond, so `test_partial_take_splits_shares_equally_without_held_take` still gets 1/2 and 1/3.
- **The plan's expected test values:**
  - Three held takes and two price-only levels: the two levels pop 110 and 120, so the result is `(1/3, position)` twice and `[130]` stays held. ✔
  - A `take-level change` to one take at 1/2 on `remainder`, then two levels: the first gets `(1/2, remainder)`, the second is beyond and gets `(1, position)`, and no take stays held. ✔ This matches the spec's "share 1 over their count".
  - A stated 1/4 level plus a price-only level against three held takes: the result is `(1/4, position)` and `(1/3, position)`, and `[130]` stays held. ✔
- **Existing tests:** `test_take_closed_by_hand_cancels_first_take` already asserts the held takes are `[120]`. The plan's conditional "extend … if it doesn't already" therefore resolves to adding nothing, so no duplicate test is created. The other single-level tests the plan lists still pass, because one level consumes one take, as it does today.
- **Assumptions the spec doesn't decide:** two cases are left open by the spec, and the plan states a conservative choice for each.
  - A level beyond the held takes that states a share keeps it and still counts toward the split.
  - A non-market partial take with no levels keeps today's single `make_take` call.

  Neither choice contradicts the docs or the rulings.

### Critical Issues
None.

### Positive Notes
- The plan explicitly keeps the result in the same order as `fact.levels`. A naive "paired first, then beyond" concatenation would scramble that order.
- The plan consumes the paired take even when its level states a share. This is the spec's first "Contact" hazard: without it, a later take closed by hand would cancel the wrong price. The third test pins it.
- The plan reuses the existing test helpers and follows the existing docstring style that cites rulings.

PLAN_REVIEW_PASS