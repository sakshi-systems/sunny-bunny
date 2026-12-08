## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_binding.py`)
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays inside `domain/channel/`. The new entry reads and writes only the deal ledger and has no channel-name branches, so it keeps "a channel profile owns source grammar; the shared engine owns deal meaning". The profile still names no deal; only the engine sets the outcome's `deals`, as the governing doc requires.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap and spec:** OK. Contract line 6.5 in `.ai-factory/roadmaps/trickster77777.md` points to `specs/trickster77777/0047-record-the-hole-a-missed-message-leaves.md`, and the code matches both. That spec cites `docs/workloads/telegram-signals.md` § "Deal meaning" (A hole in a deal's chain; Tags with no open deal; Untagged messages) and § "Interpreted facts" (A message the profile does not process). The code matches those sections too:
  - **Open tag:** resolves to that deal.
  - **Closed tag:** resolves to `latest_open(ticker, direction)`, and otherwise to the closed deal itself. The spec pins this choice.
  - **Unseen tag:** resolves to nothing and never calls `create_unknown` or `_open`.
  - **Reply:** resolves to the single concerned deal whatever its state. With zero or several concerned deals it resolves to nothing.
  - **Deduplication:** deals are deduplicated by `serial` in reference order.
  - **Hole flag:** `record_hole()` is called once per deal.
  - **Recorded message:** `ledger.record(message_id, resolved)` stores the message so a later reply resolves.
  - **Outcome:** `replace(outcome, deals=tags)` keeps every other field.
  - **Bookkeeping:** neither `_close_message` nor `_refresh_taken_before` runs.
- **DEVIATION check:** The implementer's note about `step_one` is correct. The test module's own `step_one` helper wraps `engine.step([fact])`, so test 10 drives the public entry as intended.

**Gates:** I ran these on a separate worktree of `2a66743`:
- `uv run ruff check .`: clean.
- `uv run pyright`: 0 errors.
- `uv run pytest`: 637 passed.

**Formatting:** `ruff format --check` flags `engine.py` and the test file, but both files were already unformatted at the base commit `63c1fa0`. The new code adds one more such line, the `all(...)` condition in `step_missed`. The project's declared gates are pyright, ruff check and pytest; format is not one of them, so this is not a finding.

### Critical Issues
None.

### Positive Notes
- **Read-only resolver:** `_resolve_missed` only reads the ledger, so the guard against creating deals holds by construction, and test 7 also checks it.
- **Matching the file:** deduplication repeats `DealLedger.record`'s serial rule, so the outcome's `deals` and the ledger's record agree.
- **Test 10:** it only passes because `step_missed` records the message. The opening fact records its own message id, not the missed one, so without that `record` call the reply would stay unresolved.
- **State checks:** both closed-deal cases (tests 3 and 5) check that `state` stays `"closed"`, so the hole changes nothing but the flag.
- **`Deal.record_hole`:** it follows the transition style of its neighbours, and nothing else assigns `hole`.

REVIEW_PASS