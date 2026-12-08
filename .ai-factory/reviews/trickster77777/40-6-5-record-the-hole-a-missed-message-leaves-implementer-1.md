`Deal` now has a hole flag, and `DealEngine.step_missed` resolves a missed message's references, marks the deals it reaches and records the message against them. `uv run ruff check .` and `uv run pyright` are clean, and the full `uv run pytest` passes (637 tests).

- **`Deal`:** `hole: bool = False` is the last field. `record_hole()` sets it and is idempotent. `open` and `create_unknown` are unchanged.
- **`step_missed`:** it sits right after `step`. It resolves each reference through a private `_resolve_missed`, which only reads the ledger. It skips unresolved references and repeated serials. It calls `record_hole()` once per deal, then `ledger.record(message_id, deals)`. It returns `replace(outcome, deals=tags)` and never calls `_close_message` or the take bookkeeping.
- **Tests:** I added the `missed(...)` helper and ten tests to `tests/test_deal_engine_binding.py`, one per case in the plan. Each docstring cites "A hole in a deal's chain" or the behavior it checks.

`ruff format --check` reports 43 files that would be reformatted. I didn't run the formatter or look at which files those are, so I can't say whether mine are among them.

DEVIATION: plan said the binding tests use `step_one` and the engine exposes `step`; the file has `engine.step` and a private `_step_one`. The test helper `step_one` wraps `engine.step([fact])`, so I used it as written.