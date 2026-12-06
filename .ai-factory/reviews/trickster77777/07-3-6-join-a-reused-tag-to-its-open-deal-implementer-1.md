Task 3.6 is implemented. A fact under a closed tag now joins the open deal of the same ticker and direction with the highest serial. `uv run pytest` (121 passed, 20 of them new), `uv run pyright` and `uv run ruff check .` are all clean.

**Ledger** (`src/analyst/domain/channel/deals.py`)
- `Deal` has a `serial: int`. `DealLedger` hands out serials from a counter in both `open` and `create_unknown`.
- A new `latest_open(ticker, direction)` returns the open deal with the highest serial.
- A new `Deal.add_steps(levels, size, pending)` puts levels in `pendings` or `entries` and adds the size to `position`. A `None` position stays `None`.

**Engine** (`src/analyst/domain/channel/engine.py`)
- First-take tracking uses `set[int]` keyed on serial.
- `_dispatch` sends entry-class and `add-on` facts to a new `_add_on`. It raises `NotImplementedError` for an unknown class instead of falling through to breakeven suppression.
- `_step_one` checks the reference and the class first. A new `_route` then applies the closed-tag resolution list. A fact under an open tag goes to that deal. A fact under a closed tag joins `latest_open`. With nothing to join, an entry opens a new deal, a `partial take`, `final exit` or `stop-out` is emitted with `redundant_close`, and any other class gives `Outcome("not processed", "unresolved deal")`.
- Every `Result` is rewritten to the fact's own tag.
- `_add_on` follows the plan's assumptions: a `deferred entry` counts as `limit`, levels go to `pendings` or `entries` by execution kind, size defaults to `Decimal(1)`, and only `entry` levels are accepted. A stated stop replaces the ledger stop. A stop-less add-on leaves it alone and returns `Stop("none")` with a `stop` uncertainty. `_open` and `_add_on` share a new `_split_entries` helper.

**Tests** (`tests/test_deal_engine_reused_tags.py`)
- All 15 plan cases are covered. Cases 4, 10 and 12 each have their second variant as a separate test. I added one test for the deferred-entry-under-open-tag assumption (the entry's level lands in `pendings`).
- Docstrings cite the O12, O14, O15, O16 and O18 rulings or the Deal meaning sections.
- None of them names a spec, the roadmap or an `.ai-factory/` path.

No DEVIATION: the files matched the plan.