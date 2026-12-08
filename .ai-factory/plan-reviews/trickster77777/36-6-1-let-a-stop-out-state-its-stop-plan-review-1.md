## Plan review: 6.1 — Let a stop-out state its stop

**Risk level:** 🟢 Low. The plan has one small, mechanical issue to fix before it passes.

### Context gates
- **Roadmap:** OK. The plan matches contract line 6.1 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0043-let-a-stop-out-state-its-stop.md`. It keeps both guards: the first-take move still runs and the ledger's stop is not rewritten. It also leaves the hole mark to 6.6.
- **Governing spec:** OK. The **Stops** paragraph of [Deal meaning](docs/workloads/telegram-signals.md#deal-meaning) says a «вышла в ноль» stop-out states a `breakeven` stop. It says the result reports the stop its fact states, and a stop-out stating none reports the deal's stop. The grammar table row for 9090 reads «stop kind `breakeven`, no level», and 9274 uses the same row. "Tags with no open deal" marks the stop only for a stop-out "whose fact states none", so the fact-stated branch needs no new reason. The plan matches all of this.
- **Architecture / Rules:** no conflicts found. The change stays inside `domain/channel/engine.py` and one profile row module.

### What I checked against the code
- **`DealEngine._stop_out` (`engine.py`):** the opening lines are exactly as the plan describes: `self._exit_levels(fact)`, then the first-take move. The `fact.stop is None` body matches the plan's description (`Stop("none", …)` with «the deal holds no known stop», and «no stop timeframe was announced»).
- **`_resolve_stop`:** returns `Stop("breakeven", None, fact_stop.level), []` for a breakeven fact. For `FactStop("triggered", 50)` with timeframe `"1D"` it returns `Stop("triggered", "1D", 50), []`. The plan's expected values are right.
- **`_exit_result`:** takes `own` and merges it through `_merge_uncertainty`, as the plan assumes.
- **`_set_stop`:** uses the same `_resolve_stop(fact.stop, fact.timeframe or deal.timeframe)` call.
- **`rows/stops.py`:** `FactStop` is already imported, and `_stop_out_of_remainder` is the shared builder for both rows (9090 and 9274). Its levels and `gaps=()` are as the plan describes.
- **Engine tests (`tests/test_deal_engine_exits.py`):**
  - `open_deal` holds `Stop("triggered", "1D", Decimal("90"))`.
  - `exit_fact(..., stop=...)` exists.
  - `make_fact` defaults `timeframe="1D"`.
  - The three "states none" tests the plan names exist and keep passing.
- **Other stop-out tests:** the two stop-out tests in `tests/test_deal_engine_reused_tags.py` build facts with the default `stop=None`, so this change leaves them alone.
- **Oracle (`tests/profile_oracle.py`):** `_stop_mismatches` compares only when `fact.stop` is set and there is no `stop` gap. After the change it compares kind `breakeven` and skips the level check because the level is `None`, as the plan says.

### Issues

1. **The optional ledger assertion fails strict Pyright as written (Tests → "Invert the engine's stop-out test").**
   - **Problem:** the plan suggests `engine.ledger.get(TAG).stop == Stop("triggered", "1D", Decimal("90"))`. `DealLedger.get` returns `Deal | None`, and `pyproject.toml` runs Pyright in `strict` mode over `tests`. So this line raises `reportOptionalMemberAccess`, and the plan's own `uv run pyright` gate fails.
   - **Why it matters:** every other test in the file narrows first, as `state_of` does: `deal = engine.ledger.get(tag)`, then `assert deal is not None`.
   - **Fix:** write it the same way:
     ```python
     deal = engine.ledger.get(TAG)
     assert deal is not None
     assert deal.stop == Stop("triggered", "1D", Decimal("90"))
     ```
   - **Also recommended:** make this assertion required rather than optional. "The ledger's stop stays" is a named guard of the contract line. Without this assertion nothing in the suite would fail if the implementer wrote the stop through `deal.set_stop`, as `_set_stop` does. That would be a silent failure: the deal is closed straight away, so no other result would show it.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0048-mark-the-results-that-follow-a-hole.md` (task 6.6) — after this task, `_stop_out` has two stop sources, and the dividing rule is `fact.stop is None`. 6.6 must mark only the ledger-read branch. 9090 stops being a stop-uncertainty case once its fact states `breakeven`, because a fact-stated stop is never marked. Its expected hole mark is then on `levels` only, which matches 6.6's contract line.