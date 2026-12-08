## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/facts.py`, `src/analyst/domain/channel/__init__.py`, `src/analyst/domain/signals/results.py` (`Outcome`), `tests/test_deal_engine_binding.py`, `tests/profile_oracle.py`, the task spec `0047-record-the-hole-a-missed-message-leaves.md`, `.ai-factory/roadmaps/trickster77777.md` (6.4–6.6) and `docs/workloads/telegram-signals.md` (§ "Deal meaning", § "Interpreted facts").
**Risk level:** 🟢 Low

### Checked against the code
- **`Deal`** is `@dataclass(slots=True)` and not frozen. Its last field is `breakeven_suppressed: bool = False`, so a trailing `hole: bool = False` is valid. `DealLedger.open` and `create_unknown` build `Deal` with keywords and need no change.
- **`MissedMessage`** holds `outcome: Outcome` and `references: tuple[TagReference | ReplyReference, ...]`. It is defined in `facts.py` and exported from `analyst.domain.channel`. The import line the plan extends in `engine.py` exists exactly as quoted, and `replace` is already imported there.
- **Tag resolution in `_resolve_missed`:**
  - It follows `_route` in this order: the open deal of the tag, then `ledger.latest_open(ticker, direction)`, then the closed deal.
  - It leaves out `_route`'s final unresolved branch and the `create_unknown`/`_open` paths.
  - This matches the spec's After section: "else to the closed deal itself when it exists, and to nothing for a tag the ledger has not seen".
- **Reply resolution:** dropping `_route_reply`'s open-state guard matches the spec ("the one deal of `ledger.concerned(message_id)` when exactly one").
- **`DealLedger.record`** returns early on an empty sequence and removes duplicates by `serial`. Calling it with the missed message's id is what makes test 10 work: the reply goes through `_route_reply`, finds one concerned deal that is open, and dispatches.
- **`Outcome`** has `deals: tuple[str, ...] = ()` and is a dataclass, so `replace(missed.outcome, deals=...)` keeps `kind`, `reason`, `source`, `message_id` and `time`. `"outside the vocabulary"` is the reason the profile already uses.
- **Skipping `_close_message`/`_refresh_taken_before`** is safe. `step` refreshes `_taken_before` when it starts, and `step_missed` changes neither `first_take_made` nor the stop.
- **Test helpers:** `open_deal(..., message_id=)`, `close_deal`, `held`, `reply_fact`, `step_one`, `_ids`, `TIME`, `PEPE`, `TAG_A` and `TAG_B` all exist with the signatures the plan uses. Opening two tags under one `message_id` (case 6) follows the pattern of the existing `test_reply_to_a_message_of_three_deals_is_unresolved`.
- **No missing wiring:** nothing in `src` or `tests` runs the engine over profile output. `MissedMessage` is only unwrapped by the profile oracle. So the plan has no gap on the caller side, which matches the spec's note that only the outcome's `deals` changes.
- **Baseline:** `uv run pytest` passes now (627 tests).
- **The earlier plan-review finding is closed:** the plan now has cases 3 and 5, which cover a closed tag with nothing open to join and a reply to a closed deal.

### Context Gates
- **Architecture: OK.** The change stays inside `domain/channel`, and the ledger is still the one place that holds deal state. `hole` is set only through a `Deal` transition.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.**
  - The plan matches contract line 6.5 in `.ai-factory/roadmaps/trickster77777.md` and its task spec 0047.
  - It also matches the governing spec `docs/workloads/telegram-signals.md`, § "Deal meaning" (A hole in a deal's chain; Tags with no open deal; Untagged messages) and § "Interpreted facts" (A message the profile does not process).
  - Task 6.6 reads the flag added here, and its boundary is left alone.

### Critical Issues
None.

### Positive Notes
- `_resolve_missed` only reads the ledger and never calls `create_unknown` or `_open`, so it cannot create a deal. Case 7 also checks that guard.
- The plan states openly where it differs from `_route` and `_route_reply`. Cases 3 and 5 are there so that nobody can later copy the stricter fact-routing guards back in without a test failing.
- Duplicates are removed by `serial`, the same key `DealLedger.record` uses, so "each deal once" follows one rule.
- Case 10 tests the ledger-record side effect end to end. That effect is the easiest part to drop without anything failing.

PLAN_REVIEW_PASS