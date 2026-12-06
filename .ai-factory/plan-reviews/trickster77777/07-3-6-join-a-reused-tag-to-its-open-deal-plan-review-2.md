## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/facts.py`, `src/analyst/domain/signals/results.py`, `tests/test_deal_engine_exits.py` (helpers and redundant-close tests), `tests/test_deal_engine_pendings.py` (the tests that close deals), the specs 0014 and 0009 (Shared pins, Opening), `docs/workloads/telegram-signals.md` § Deal meaning and § Result contract (Marks), O17 in `owner-answers.md`, the case `bnb_l_19`, and the previous plan review.
**Risk level:** 🟢 Low

### Context Gates
- **Architecture: OK.** All changes stay in `domain/channel/` (`deals.py`, `engine.py`). There are no new imports across boundaries. `add_steps` and `latest_open` sit on the deal and the ledger, which follows the Shared pins rule that the deal or the ledger owns its transitions.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** Line 3.6 in `.ai-factory/roadmaps/trickster77777.md` names spec 0014 and `tests/test_deal_engine_reused_tags.py`. The plan's title, files and cases match it. The serial matches the Deal identity paragraph in 0014. This is also the `serial` field that the Shared pins "Each later task names the fields it adds" clause expects.

### Critical Issues
None.

Both findings from the previous review are resolved:
- **Ledger stop on an add-on.** The assumption now says the spec leaves the stated-stop case open. It adopts the `_change` precedent (`deal.restate(None, stop)` only when `fact.stop is not None`). Case 12 pins both variants: a stop-less add-on keeps the ledger stop, and a stated stop replaces it.
- **Test citations.** Every case now cites an owner ruling or a named Deal meaning paragraph. The Style section explicitly forbids spec numbers, roadmap references and `.ai-factory/` paths in docstrings.

### Verified against the code
- **`serial` placement.** `Deal` is built only through keywords, at the two `Deal(` sites in `DealLedger.open` and `create_unknown`. No test constructs it directly. A non-default `serial` placed before the defaulted fields keeps the slotted dataclass valid.
- **Replacing a closed record.** `DealLedger.open` already does `self._deals[tag] = deal`, so `_open` under a closed tag with nothing to join replaces the record. The new record has `state="open"`, `prior_unknown=False` and a fresh serial, so a later close is not redundant (case 6).
- **First take keyed on serial.** `_taken_before` is declared `set[str]` in `__init__`, and the plan changes it to `set[int]`. Case 7 needs the new deal's entry and its take in the same step, because only then does tag-keyed tracking fail. The plan gets this right.
- **Routing.** Today `_dispatch` falls through to `_suppress_breakeven`. The plan adds an explicit branch and a final `raise`, and the second variant of case 10 (an add-on with no levels leaves `breakeven_suppressed` false) pins that fall-through closed.
- **Resolution list.** It matches 0014's closed list and the doc's Tags with no open deal paragraph point for point. `Outcome` and the `"unresolved deal"` `ReasonCategory` already exist with the fields the plan uses.
- **Existing tests survive.**
  - The only facts sent to closed deals are the `REDUNDANT_CLOSE_CLASSES` facts in `test_second_final_exit_is_marked_redundant`, `test_partial_take_on_a_closed_deal_is_marked_redundant` and `test_final_exit_under_an_unseen_tag_marks_only_the_second_close`. Each has no other open deal of 1000PEPE long, so each still takes the redundant path.
  - `test_one_message_two_deals` cancels two deals that are both open.
  - `test_cancel_all_closes_only_a_deal_without_entries` sends nothing after its close.
- **Add-on shape against the case set.** `bnb_l_19` (8779, an add-on under an unseen tag) expects:
  - `deal` set to its own tag;
  - two entry levels at 1/2 on base `size`;
  - `limit`;
  - `Stop(kind="none")` with a `stop` uncertainty;
  - size 2.

  This is the plan's `create_unknown` → `_dispatch` → `_add_on` path. The shared `_split_entries` handles zero entry levels without dividing by zero, because the comprehension never runs.
- **Execution kind of a `deferred entry` joining a deal.** Forcing `limit` matches 0009 § Opening (Execution kind) and O17. The plan declares it as an assumption. It never changes a case-set expectation.

### Positive Notes
- The serial gives one home to both deal identity and opening order. The plan also explains why `id()` and dict order would be wrong.
- Checking `HANDLED` before resolving the deal keeps unhandled classes failing loudly, whatever state the deal is in. The final `raise` in `_dispatch` does the same for any class routed there by mistake.
- The result-tag rule (rewrite to `reference.tag`) is applied at a single point in `_step_one`, not spread across the handlers.
- The test list covers every case in 0014 and adds cases for the parts that would otherwise fail silently: first take on a replacing deal (7), the two ledger-stop variants (12), the add-on with no levels (10b), and the direction-match variant with a second short deal (4b).

PLAN_REVIEW_PASS