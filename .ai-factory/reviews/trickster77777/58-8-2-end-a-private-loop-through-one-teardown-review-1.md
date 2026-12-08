## Code Review Summary

**Files Reviewed:** 6 (`client.py`, `relay.py`, `history.py`, plus `test_telegram_client.py` (new), `test_telegram_relay.py` and `test_telegram_history.py`). The other changed files are orchestrator and architect records under `.ai-factory/`.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. `close_private_loop` stays inside the `adapters/telegram` facade (`client.py`) and is not exported from `adapters/telegram/__init__.py`, as the spec requires. The only callers are `relay.py` and `history.py`, both in the same package, so no module boundary is crossed.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules. No new code comment refers to the plan layer.
- **Roadmap:** OK. The work maps to task 8.2 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag points to `specs/trickster77777/0066-end-a-private-loop-through-one-teardown.md`, and the change matches that spec's "After" and "Tests" sections point by point:
  - The order is disconnect, then cancel, then close.
  - Each of the first two steps has its own `try/except Exception: pass`.
  - The docstring gives the reason for the order.
  - Neither caller still defines `_cancel_pending` or `_disconnect`.

### Critical Issues
None.

Checked and found correct:
- **Teardown behaviour:**
  - `close_private_loop` behaves exactly as the old `history.py` teardown did.
  - The relay now ends disconnect-then-cancel, which is the change the spec intends.
  - `client` stays `None` until it is built in both callers, so a failure in `_build`, `new_client` or before it still skips the disconnect and still cancels and closes.
  - The function is called from `finally`, so a caller's `SourceFailedError` or `GeneratorExit` is not masked, because both steps swallow only `Exception`.
- **Imports:** `relay.py` still uses both `asyncio` and `ClientProtocol`, and `history.py` still uses `asyncio`. No import is left unused.
- **The tests pin the order:**
  - If the order were reversed, every new test would record `["cancelled", "disconnect"]` and fail.
  - The failing-disconnect test shows that cancelling still runs after an error.
  - The `client=None` test covers the case where no client was built.
  - In the history fake, `calls` keeps its old contents, so `test_start_runs_before_dialogs_before_iteration` still holds.
  - In the relay fake, starting the lingering task in `connect` before the `connect_error` check is harmless: the task is cancelled at teardown.
- **Gates:** I ran these myself on the iteration commit in a separate worktree:
  - The three Telegram test files: 34 passed.
  - `ruff check .`: clean.
  - `pyright` on `src` and the three test files: 0 errors.

### Positive Notes
- The shared helper keeps the old local coroutine names and shapes, so the diff is easy to read and the behaviour can be checked line by line against the old history teardown.
- The docstring explains *why* the order is this one (the library's disconnect stops its own tasks and saves the session), not just *what* the function does.
- The relay and history tests drive the real public entry points (closing the generator at a yield, and a successful `fetch()`), so they check the order a real run ends in, not only the helper on its own.

REVIEW_PASS