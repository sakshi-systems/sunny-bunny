Results that follow a hole are now marked, and all three gates pass: `uv run pytest` (650 passed), `uv run pyright` and `uv run ruff check .`.

**Engine** (`src/analyst/domain/channel/engine.py`)
- I added the two module constants, `HOLE_REASON` and `HOLE_STOP_CLASSES`, beside the other class tuples. They are not re-exported from the package `__init__`.
- `DealEngine._mark_hole(fact, routed, concerned)` returns an `Outcome` unchanged, and returns a `Result` unchanged when none of the `concerned` deals has `hole`.
- Otherwise it adds the marks in the planned order: `deal` for a redundant close, `stop` for a ledger-reported stop on a stop-out or pending change, then `levels` for any remainder-based level. It merges them with `_merge_uncertainty` after the existing items, so an element that already has a reason keeps it.
- `_step_one` now returns `self._mark_hole(fact, routed, concerned)` after `ledger.record`. That one call covers the tag, reply, redundant-close and bulk routes. `step` and `step_missed` are unchanged.

**Tests** (`tests/test_deal_engine_holes.py`, new)
- It holds the 13 planned tests. It imports only from `analyst.domain.channel` and `analyst.domain.signals`, and it defines its own `HOLE` literal.
- The local helpers are copied from `tests/test_deal_engine_binding.py`. I dropped the unused `reply_fact`, `held` and some constants, which are not in the plan's helper list.

No code comment cites the plan layer, and the only docstring is a one-line description of `_mark_hole`.

No file disagreed with the plan, so there are no `DEVIATION:` lines.