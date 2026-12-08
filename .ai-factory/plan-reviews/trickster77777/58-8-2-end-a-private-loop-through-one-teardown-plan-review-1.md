## Plan Review Summary

**Plan:** 8.2 — End a private loop through one teardown
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** The plan matches contract line 8.2 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0066-end-a-private-loop-through-one-teardown.md`. The new helper's signature, the step order (disconnect, cancel, close), the error handling on steps 1 and 2, the decision not to export it and the three test files all match the spec's "After" section.
- **Phase note:** `.ai-factory/specs/trickster77777/08-steady-the-live-relay.md`, section "Contracts the phase rests on", records the team's teardown-order decision. The plan's docstring rationale restates it correctly. The plan cites the note by filename only; the full path is the one above. This is cosmetic.
- **Rules:** `RULES.md` sets no project-specific rules. No violations.
- **Architecture:** The helper goes in the `client.py` facade, as the phase note decides. Nothing of the loop or the SDK crosses the port. OK.

### Verification against the code
- `relay.py`: the outer `finally` holds `_cancel_pending` and `_disconnect`, runs cancel → disconnect → close, and imports `ClientProtocol` from `client` in a parenthesised block. The relay builds the client through `_client.new_client`, which the tests monkeypatch. The plan's description matches.
- `history.py`: the local `_disconnect`/`_cancel_pending` and the order disconnect → cancel → close match. `asyncio` is still needed for `new_event_loop` in both modules, so no import is left unused. The existing docstring sentence "disconnected before the call returns or raises" still holds.
- `client.py` already imports `asyncio`. `ClientProtocol.disconnect()` is `def ... -> Awaitable[None]`, so wrapping it in a coroutine is correct.
- **Relay test fake:**
  - `connect` creates `_disconnected` on `self.loop`, so a lingering task created there runs on the relay's loop.
  - Later `run_until_complete` calls let the task start before teardown, so its `CancelledError` handler will fire.
  - `disconnect` resolves at once. That gives `["disconnect", "cancelled"]` under the new order.
  - `assert_disconnected_and_closed` is unaffected.
- **History test fake:** `_fetch` may finish without suspending. Even so, the task created in `start` gets its first step in the loop iteration before `run_until_complete`'s stop callback takes effect. The plan also keeps `calls` unchanged, so `test_start_runs_before_dialogs_before_iteration` still holds.
- **Unit tests:** running `loop.run_until_complete(asyncio.sleep(0))` before teardown makes sure the lingering task has started. Without it, a task cancelled before its first step would never record `"cancelled"`. The plan handles this correctly.
- **Gates:** Pyright strict covers `tests`, and the plan's `# pyright: reportMissingTypeStubs=false` header matches the sibling test files. Ruff's isort will place `close_private_loop` after the classes in the relay import block, and the plan's run of the gates covers that.
- **References:** the only references to `_cancel_pending`/`_disconnect` outside the two modules are in stale `.pyc` files, so nothing else breaks.

### Critical Issues
None.

### Positive Notes
- The plan states openly that the relay's order changes. It pins the new order with tests in both callers and in the unit, not only in the unit.
- It explains why the disconnect is wrapped in a coroutine, which stops an implementer from calling `client.disconnect()` outside a running loop.
- It keeps the `_client.new_client` module-attribute call that the existing monkeypatching depends on.
- It holds a reference to each lingering fake task so the task is not garbage-collected mid-test.

PLAN_REVIEW_PASS