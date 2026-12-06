## Plan Review Summary

**Files reviewed:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `src/analyst/domain/channel/facts.py`, `src/analyst/domain/signals/results.py`, `tests/test_deal_engine_exits.py`, `tests/test_deal_engine_pendings.py` (plus the test-function lists of the other engine tests), specs 0009, 0013, 0014 and 0015, the Deal meaning section of `docs/workloads/telegram-signals.md`, O14 and O17 in `owner-answers.md`, the cases `btc_l_22__btc_l_23`, `bnb_l_19` and `eth_l_19`, and rescue report 0002.
**Risk level:** 🟡 Medium

### Context Gates
- **Architecture: OK.** All changes stay in `domain/channel/` (`deals.py`, `engine.py`). There are no channel-name branches and no new imports across boundaries. The ledger's new transition (`add_steps`) follows the Shared pins rule that the deal owns its transitions.
- **Rules: OK.** `.ai-factory/RULES.md` has no project-specific rules.
- **Roadmap: OK.** Task 3.6 in `.ai-factory/roadmaps/trickster77777.md` names spec 0014 and `tests/test_deal_engine_reused_tags.py`, and the plan's title and test file match. The plan includes the two cases the rescue added to 0014's tests (cases 13 and 14). Its serial identity matches the new Deal identity paragraph in 0014 and the clause added to 0015.

### Critical Issues

**1. The ledger-stop assumption stretches a spec clause beyond what it covers (Ledger stop assumption; `_add_on` › Stop).**
- The plan says a stop stated on an add-on never changes the ledger stop. It cites the spec calling it "the stop of the add-on's own message, not the deal's ledger stop".
- In 0014 that clause qualifies only the stop-less case: "a fact with no stop gives `Stop(kind="none")` and an uncertainty on `stop`, which is the stop of the add-on's own message, not the deal's ledger stop." It stops silence from wiping the held stop.
- The spec says nothing about an add-on that states a stop. The plan presents its choice as if the spec had made it.
- **Why it matters:** this would fail silently. Suppose an add-on states «стоп 60000» and the deal later stops out. `_stop_out` reports the ledger stop (O15), which is still the stop from before the add-on. The stop-out would report a stop the channel had replaced, with no signal.
- The codebase already has a precedent for this exact question. `_change` updates the ledger stop only when the fact states one (`deal.restate(takes if takes else None, stop)`, where `stop` is `None` when `fact.stop is None`). `test_stop_out_after_a_stopless_pending_change_keeps_the_original_stop` pins that half.
- **Suggested fix:** follow the same precedent in `_add_on`. Resolve the result's stop as planned, and also store it in the ledger when the fact states one:

  ```python
  stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
  if fact.stop is not None:
      deal.restate(None, stop)
  ```

  Add a test: an add-on stating a triggered stop changes the stop a later `stop-out` reports, and a stop-less add-on leaves it alone. If the planner keeps "never changes", the assumption should say plainly that this is a choice the spec leaves open, not something the spec quote decides.

**2. The test citation instruction invites citing the plan layer in test docstrings (Tests › Style).**
- The plan says each test cites "the ruling it pins (O12, O14, O16, O18, or the spec's resolution rule)".
- "The spec's resolution rule" means task spec 0014 under `.ai-factory/`. Per the user's global documentation style, no code or test comment cites a note number, the roadmap or an `.ai-factory/` path.
- Several cases have no O-ruling in that list, so an implementer would likely write "0014" in them:
  - case 7 (first take on a replacing deal),
  - case 12 (several open deals),
  - case 14 (latest opened by serial).
- The existing engine tests cite the governing doc instead, for example "Deal meaning (Tags with no open deal)".
- **Suggested fix:**
  - Cite "Deal meaning (Deal and position)" or "Deal meaning (Tags with no open deal)" for the resolution cases (4, 6, 8, 9, 12, 13, 14).
  - Cite O15 for case 7, because the automatic move to breakeven after the first take is O15/O3.
  - Say explicitly that no docstring names a spec number or an `.ai-factory/` path.

### Verified and holding
- **Field order.** `Deal` is built only through keywords in `DealLedger.open` and `create_unknown`; no test constructs it directly. A non-default `serial` placed before the defaulted fields works.
- **First-take tracking keyed on serial.**
  - The `_taken_before: set[str]` declaration in `__init__` must change to `set[int]`. Pyright strict would flag it loudly if missed.
  - Case 7 correctly needs the entry and the take in one step. A snapshot taken at step start after the replacement would let tag-keyed tracking pass by accident.
- **Resolution paths match 0014's closed list.**
  - Unseen tag, entry: `_open`.
  - Unseen tag, other class: `create_unknown` then `_dispatch`.
  - Open tag: `_dispatch`.
  - Closed tag with a joinable deal: `_dispatch` on that deal.
  - Closed tag, nothing to join, entry: `_open`, which replaces the record through `self._deals[tag] = deal`.
  - Closed tag, nothing to join, closing class: redundant close on the closed record.
  - Closed tag, nothing to join, any other class: `Outcome("not processed", "unresolved deal", …)`. The `Outcome` and `ReasonCategory` types already exist.
- **Existing tests survive the new routing.**
  - Every existing test that sends a fact to a closed deal sends a `REDUNDANT_CLOSE_CLASSES` fact with no other open deal of 1000PEPE long. These are `test_second_final_exit_is_marked_redundant`, `test_partial_take_on_a_closed_deal_is_marked_redundant` and `test_final_exit_under_an_unseen_tag_marks_only_the_second_close`.
  - `test_one_message_two_deals` cancels two deals that are both open when each cancel arrives.
  - No existing test expects `NotImplementedError` for `add-on` or for an entry under a held tag.
- **Agreement with the case set.**
  - Case set message 8804 (`add-on` under closed `btc_l_22`) expects `deal: "btc_l_22"`, two entry levels at 1/2 on base `size`, `limit`, `Stop(kind="none")` with a `stop` uncertainty, and size 3. That is exactly the plan's result shape and the rule that the result names the fact's own tag.
  - 8779 (`bnb_l_19`) agrees the same way.
  - No case has an entry-class fact or an `add-on` with take levels under a held tag, so the entry-only level guard rejects no case.
- **The single routing point in `_dispatch` with a final raise** closes the old fall-through to `_suppress_breakeven`. Case 10's second variant pins it.

### Positive Notes
- The serial as identity and order is argued well (against `id()` reuse and against dict order) and matches the rescued spec exactly.
- Checking the handled classes first, before resolving the deal, keeps unhandled classes failing loudly whatever deal state they meet.
- Pulling out the shared `_split_entries` helper and routing every class through `_dispatch` give one home each for the entry split and the routing.
- The note that 3.7 must key on the engine's own resolution, not on `Result.deal`, makes the hand-off to 0015 explicit.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md` / Phase 3 governing chain — Case set message 8936 (`partial take` under closed `btc_l_22`, joined to `btc_l_23`) expects a result `size` of `"6"`, with O14 as the authority ("the position is the sum of the blue-line and yellow-line adds"). Spec 0011 says the size of a `partial take` result is the fact's size, else none. The message's own text says «по этой покупке на 3 СП», so no profile can state 6. After 3.6 the ledger position will be 6, but `_take` will still emit the fact's size. The Phase 6 comparison will show a mismatch on this message unless 0011 or the case set is reconciled. The fix is a spec decision about the size a take carries against a summed position, so it lies outside this task's boundary.