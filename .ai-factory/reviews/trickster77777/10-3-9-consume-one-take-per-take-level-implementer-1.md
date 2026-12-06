`DealEngine._take` now consumes one ledger take per take level, in order. `uv run pytest` passes (147 tests), and `uv run pyright` and `uv run ruff check .` are clean.

**Engine (`src/analyst/domain/channel/engine.py`).** Only the non-market branch of `_take` changed. The take-closed-by-hand branch is untouched.
- **Pairing:** each level calls `deal.make_take()` once. A level with no stated share takes the paired take's share and base. A level with a stated share keeps its own share and base, and its paired take is still consumed.
- **Levels beyond the held takes:** a level whose call returns `None` is collected. Those levels get `_split_takes` over themselves only, then go back into their original positions.
- **No levels:** a non-market `partial take` with no levels still makes a single `make_take()` call and returns empty levels, as before.
- **First take:** `first_take_made` is still set once per fact, so the breakeven move happens once.

**Tests (`tests/test_deal_engine_takes.py`).** I added three tests:
- Two price-only levels against three held takes give 1/3 each and leave `[130]` held.
- Two levels against one held take give `(1/2, remainder)` and `(1, position)` and leave nothing held.
- A stated share still consumes its take: `(1/4, position)` and `(1/3, position)`, with `[130]` held.

The existing `test_take_closed_by_hand_cancels_first_take` already checks that one take (120) remains, so I added no duplicate.

**Formatting.** `ruff format --check` reports both touched files as unformatted. Both were already unformatted, and my edits add a few formatter diffs of their own (one in `engine.py`, none in the new tests). The plan and `CLAUDE.md` don't list the formatter as a gate, so I left it alone.

No DEVIATION: the files matched the plan.