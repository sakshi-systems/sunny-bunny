## Plan Review Summary

**Plan:** 6.3 — Name the deals of an outcome and refuse a repeated announcement
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan matches the open line `6.3` in `.ai-factory/roadmaps/trickster77777.md`, which sits right at the `[x]`/`[ ]` boundary below 6.2. That line's spec is `0045-name-the-deals-of-an-outcome-and-refuse-a-repeated-announcement.md`. The plan covers everything the spec's **After** section asks for:
  - the `deals` field goes last, defaulting to `()`;
  - the new reason category;
  - the change is confined to `_route`;
  - `concerned=(deal,)` is returned, so the message is recorded against the deal;
  - an `add-on` under an open tag still joins (the guard);
  - the three entry-class tests, the reply test and the `deals == ()` check.
- **Governing spec:** OK. `docs/workloads/telegram-signals.md` gives the target behaviour in three places, and the plan follows each:
  - § Deal meaning, "Repeated announcement": the outcome names the open deal and nothing in the deal's ledger changes.
  - § Result contract: the reason-category list ends with `unresolved deal` and then `repeated announcement`, which matches where the plan appends the new member.
  - § Interpreted facts: only the engine sets an outcome's deals, which matches the profile and `_unresolved` keeping the default.
- **Architecture:** OK. The only files touched are `domain/signals/results.py` and `domain/channel/engine.py`, and no new dependency edges appear.
- **Rules:** OK. `.ai-factory/RULES.md` sets no counter-default rules.

### Verification against the code
I applied the planned `results.py` and `engine.py` changes in a throwaway detached worktree, which I then removed; the run's tree was not touched.
- `uv run pytest`: 606 passed, 2 failed. The two failures are `test_entry_under_an_open_tag_adds_its_steps` and `test_deferred_entry_under_an_open_tag_joins_the_pendings`, the exact two tests the plan deletes. No other test file breaks, so the gates task has nothing else to rewrite.
- `uv run pyright`: 0 errors. `uv run ruff check .`: clean.
- The plan's assumptions hold in the code:
  - `Outcome` is a frozen slotted dataclass with five fields. It is built positionally only in `tests/test_profile_oracle.py`, and by keyword in `profile.py`, `engine._unresolved` and the tests.
  - Nothing reflects over `Outcome`'s fields (no `fields()` or `asdict`), so adding a trailing field with a default is safe.
  - `_step_one` calls `self.ledger.record(fact.message_id, concerned)` no matter what is routed, so returning `(deal,)` records the link from message to deal.
  - The `replace(..., deal=reference.tag)` rewrite runs only for a `Result`, so it needs no change.
  - `ReplyReference` is exported from `analyst.domain.channel`, as the test import assumes.
  - `ledger.concerned(8866)` returns that one deal, so the planned reply resolves through `_route_reply` to the open deal.
- `make_fact` currently hard-codes `message_id=8936`, so adding a `message_id` parameter is necessary for the reply test, and the plan includes it.

### Critical Issues
None.

### Positive Notes
- The plan places the check inside the existing `deal.state == "open"` branch, before `_dispatch`. That keeps `_dispatch`/`_add_on` unchanged for `add-on`, `_route_reply` and the closed-tag join path, as the spec requires.
- It compares the deal's fields against copied lists before and after the repost, which tests "nothing in the deal's ledger changes" directly.
- It notes that the two existing `== Outcome(...)` unresolved-deal tests still pass through the default, instead of rewriting them needlessly.

PLAN_REVIEW_PASS