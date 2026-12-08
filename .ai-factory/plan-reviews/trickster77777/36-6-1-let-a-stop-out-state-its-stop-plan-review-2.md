I checked every claim in the plan against the code; the plan is sound, and the one issue from the previous review is fixed.

## Plan review: 6.1 — Let a stop-out state its stop

**Risk level:** 🟢 Low

### Context gates
- **Roadmap:** OK. The plan matches contract line 6.1 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0043-let-a-stop-out-state-its-stop.md`. It keeps both guards: the first-take move and the ledger's stop stay. It leaves the hole mark to 6.6.
- **Governing spec:** OK. The **Stops** paragraph of [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning) says a «вышла в ноль» stop-out states a `breakeven` stop. The result reports the stop its fact states, and a stop-out stating none reports the deal's stop. In the grammar table, 9090's row reads «stop kind `breakeven`, no level», and 9274's row says "as" that row. The plan follows all of this.
- **Architecture / Rules:** no conflicts. The change stays inside `domain/channel/engine.py`, one profile row module and their tests.

### What I checked against the code
- **`DealEngine._stop_out`:** it currently opens with `self._exit_levels(fact)`, then the first-take move, then reads `deal.stop`. Its two reasons («the deal holds no known stop» and «no stop timeframe was announced») are as the plan describes.
- **`_resolve_stop`:**
  - For `FactStop("breakeven", None)` it returns `Stop("breakeven", None, None), []`.
  - For `FactStop("triggered", 50)` with timeframe `"1D"` it returns `Stop("triggered", "1D", 50), []`.
  - `_set_stop` makes exactly the same `fact.timeframe or deal.timeframe` call.
  - The plan's expected values are correct.
- **`_exit_result`:** it merges `own` with `fact.gaps` through `_merge_uncertainty`, and it closes the deal without touching its stop.
- **Routing:** every stop-out reaches `_stop_out` through `_dispatch`:
  - open deals
  - an unseen tag via `create_unknown`
  - joined deals
  - redundant closes on closed deals

  Bulk references take only `bulk exit` and `pending cancel`, so no path is missed.
- **`rows/stops.py`:** `FactStop` is already imported. `_stop_out_of_remainder` is the builder shared by both rows. It currently has `stop=None`, one `exit` level with `price=None`, share `Fraction(1)`, base `remainder`, and `gaps=()`. `_stop_move_to_breakeven` uses the `FactStop(kind="breakeven", level=None)` style the plan cites.
- **`tests/test_deal_engine_exits.py`:**
  - `open_deal` holds `Stop("triggered", "1D", Decimal("90"))`.
  - `exit_fact(..., stop=...)` exists.
  - `make_fact` defaults to `timeframe="1D"` and `gaps=()`.
  - `state_of` narrows `Deal | None` the way the plan's required ledger assertion does, so strict Pyright passes.
  - The three "states none" tests the plan keeps all exist.
  - No take is made before the stop-out, so the ledger's stop stays `triggered 90` and the assertion is sound.
- **Other stop-out tests:** the two stop-out tests in `tests/test_deal_engine_reused_tags.py` build facts with the default `stop=None`, so this change does not affect them.
- **`tests/test_profile_stops.py` and the oracle:** `test_stop_out_exits_the_remainder` is parametrized over 9090 and 9274 and asserts `fact.stop is None`. After the change, `_stop_mismatches` compares kind `breakeven` and skips the level check because the level is `None`, so it matches the expected cases.
- **Previous plan review:** it raised one issue, an optional ledger assertion that would fail strict Pyright. That is fixed: the assertion now narrows with `assert deal is not None` and is required.

### Issues
None.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0048-mark-the-results-that-follow-a-hole.md` (task 6.6) — after this task, `_stop_out` takes its stop from two places, the fact or the ledger, depending on whether `fact.stop` is `None`. 6.6 must put its hole mark only on the ledger-read stop. Once 9090's fact states `breakeven`, its stop is fact-stated and is never marked, so its expected hole mark falls on `levels` only. That matches 6.6's contract line.

PLAN_REVIEW_PASS