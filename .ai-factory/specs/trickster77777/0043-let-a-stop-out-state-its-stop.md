# Let a stop-out state its stop

## Now

`DealEngine._stop_out` in `src/analyst/domain/channel/engine.py` takes `stop = deal.stop` and never reads `fact.stop`: with no stop held it reports `Stop("none", None, None)` with the uncertainty «the deal holds no known stop», and with a held triggered stop of no timeframe it adds «no stop timeframe was announced». `test_stop_out_ignores_a_stop_of_its_own` in `tests/test_deal_engine_exits.py` pins that the fact's stop loses. In `src/analyst/profiles/traders_team/rows/stops.py`, `_stop_out_of_remainder` builds `Elements(..., stop=None, ...)` for both stop-out rows, «оставшаяся треть вылетела в БУ» and «эта также спустя долгое время наконец-то вышла в ноль», so a stop-out printed after a not-yet-moved stop (9090, 9274) reports the ledger's `triggered` stop where the cases expect `breakeven`.

[Stops](../../../docs/workloads/telegram-signals.md#deal-meaning) states the rule: the fact of a position that «вышла в ноль» states a `breakeven` stop, and the result reports the stop its fact states, while a stop-out whose fact states none reports the stop its deal holds. The grammar table row of 9090 reads «stop kind `breakeven`, no level».

## After

**Engine.** `_stop_out` reports the fact's stop when `fact.stop is not None`: it takes `stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)` as `_set_stop` does, `own` joins the result's uncertainty through `_exit_result`, and the deal's ledger stop is not rewritten. With `fact.stop is None` the body stays as it is. The first-take move (`_first_take_this_step` then `move_after_first_take`) and `_exit_levels` run first in both branches, as now.

**Profile.** `_stop_out_of_remainder` states `stop=FactStop("breakeven", None)`; both rows share it, and its `gaps` stay `()`. `FactStop` is imported from `analyst.domain.channel` as `reading.py` and the other rows do.

**Tests.** `test_stop_out_ignores_a_stop_of_its_own` is renamed and inverted: a stop-out stating `FactStop("breakeven", None)` over a held `Stop("triggered", "1D", Decimal("90"))` reports `Stop("breakeven", None, None)` and no stop uncertainty; one stating `FactStop("triggered", Decimal("50"))` reports `Stop("triggered", "1D", Decimal("50"))`; one stating none keeps the three existing reports. `tests/test_profile_stops.py` pins both rows' fact stop as `FactStop("breakeven", None)` on the case texts of 9090 and 9274 (the oracle reads the case messages already).

## Contact

- The stop-out's result stop has two sources now, the fact's and the ledger's, and the rule that tells them apart is the fact's `stop is None`. A later task marks the ledger-read one under a recorded hole ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), A hole in a deal's chain); a fact-stated stop is never marked.
- Measured at ca3741e on the saved export with the landed profile and engine: only the two rows above yield stop-out facts, and 9090 and 9274 are the case messages whose result changes; no other case result moves.
- The oracle's stop check (`_stop_mismatches` in `tests/profile_oracle.py`) compares a fact's stop with the case's only where the fact states one, so the two cases now compare their `breakeven` kind with no level.
