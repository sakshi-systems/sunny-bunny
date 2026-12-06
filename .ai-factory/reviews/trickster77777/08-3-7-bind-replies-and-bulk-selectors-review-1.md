## Code Review Summary

**Files reviewed:** 4. These are `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_binding.py` and `tests/test_deal_engine_lifecycle.py`. The plan, sidecar and plan-review files are run artifacts.
**Risk level:** 🟢 Low

I ran the gates in a separate worktree at `0363b6d` and did not move the run's HEAD. `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes 142 tests.

### Context Gates
- **Architecture:** OK. The message record holds `Deal` objects, which is deal context. It does not store emitted signals, so it stays clear of the ARCHITECTURE "Anti-Patterns" rule against a second history. All the changes stay inside the `channel` domain module.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The task is item 3.7 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `0015-bind-replies-and-bulk-selectors.md`. I checked the code against that spec and its governing sections in `docs/workloads/telegram-signals.md`: Interpreted facts, Deal meaning (Tags with no open deal, Untagged messages, Bulk selectors, Stops, Exits, Time) and Result contract (bulk results, `redundant close`). It conforms.

### Critical Issues
None.

**What I checked against the spec:**
- **Replies:** a reply binds only when the record holds exactly one deal for the replied message. Zero deals, several deals or an unrecorded message id give `not processed` / `unresolved deal`, and no deal is recorded for the reply. A reply to a deal the engine saw close takes the `redundant close` path only for `partial take`, `final exit` and `stop-out`. This matches Tags with no open deal: "applies only to a deal the engine saw close".
- **Bulk selectors:**
  - `_select` sorts open deals by serial, not by the tag-keyed dict order, so a reused tag does not change the order.
  - A named ticker picks its highest-serial deal on the selector's side, and duplicate tickers are dropped.
  - Tickers by exception filters by side.
  - All remaining pendings ignores direction.
- **Bulk results:**
  - A bulk exit closes the selected deals and sets `redundant_close` only when nothing was selected (O16).
  - A bulk pending cancel uses the same `cancel_pendings` → `close_if_spent` guard as `_cancel`. It marks `levels` uncertain only for a selected deal that was first seen mid-deal and holds no known pendings.
  - Both are one result with `deal=None` and `deals` in opened order.
  - The combinations the spec leaves open still raise `NotImplementedError`: other classes on a bulk reference, a bulk exit under a tag or reply, and a bulk fact with levels.
- **Automatic move at message boundaries:**
  - A take and a suppression in the same message keep the triggered stop.
  - A stop-out in a later message reports the moved breakeven stop.
  - A take followed by a `stop set` in a later message gives the same ledger whether the facts arrive in one step or two, which is the Deal meaning → Time property. The new replay test targets exactly this.
- **Deviation:** `_open_routed` reads the opened deal back with `ledger.get` right after `_open`. The plan allowed this, and it is correct because `ledger.open` always writes the new deal under that tag.

### Positive Notes
- The record keys on `Deal` objects and dedupes by serial. A reply to a fact that joined a reused tag therefore lands on the joined open deal, not the closed tag's deal, and the binding tests pin this.
- `_close_message` makes the ledger independent of where the facts are split into steps. All existing deal-engine tests pass unchanged, because each one uses a single message id.
- `assert_replay_equal` tries every split point and compares the results, `ledger.deals()` and `message_record()`. The no-look-ahead test covers every prefix and includes a reply.
- The order test hands a reply ahead of its target, out of time order. This shows the step does not sort the facts.
- Factoring out `_unresolved` removes the duplicated `Outcome` construction. The docstrings are one line each and describe behavior, and no comment cites the plan layer.

REVIEW_PASS