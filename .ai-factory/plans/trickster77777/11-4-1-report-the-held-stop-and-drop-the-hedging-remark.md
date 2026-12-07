# Plan: Report the held stop and drop the hedging remark

## Context
When a `pending change` states no stop, `DealEngine._change` in `src/analyst/domain/channel/engine.py` returns `stop=None`. The result therefore reads as if the deal held no stop, while the ledger keeps the old one. The change must report the stop the deal holds instead, as the governing spec requires in the docs: `docs/workloads/telegram-signals.md`, Deal meaning, "Changes and cancels". Separately, `ReasonCategory` in `src/analyst/domain/signals/results.py` still lists `"hedging remark"`, which the docs dropped (Result contract, "Outcomes without a signal"). That literal must go. The task spec is `.ai-factory/specs/trickster77777/0018-report-the-held-stop-and-drop-the-hedging-remark.md`.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_pendings.py`)
- Logging: minimal
- Docs: no

## Tasks

### Engine and result contract

- [ ] **Report the held stop on a stop-less change**
  Files: `src/analyst/domain/channel/engine.py`
  In `DealEngine._change`, keep the current branch for a fact that states a stop (`fact.stop is not None`). It resolves the stop through `_resolve_stop(fact.stop, fact.timeframe or deal.timeframe)`, the ledger takes it through `deal.restate`, and the result carries it. When the fact states no stop, `deal.restate(..., None)` leaves the ledger as it was. After that call, set the result's `stop` to `deal.stop` and add the matching uncertainty to `own`:
  - `deal.stop is None` (a deal created by `ledger.create_unknown` under an unseen tag, so `prior_unknown`, with no stop set since): `stop=None` and no `stop` uncertainty.
  - `deal.stop.kind == "none"`: add `Uncertainty("stop", "the channel gave no stop")`. This is the same reason `_resolve_stop` gives.
  - `deal.stop.kind == "triggered"` with `timeframe is None`: add `Uncertainty("stop", "no stop timeframe was announced")`. This is the same reason `_stop_out` raises for that case.
  - Any other held stop (a `triggered` stop with a timeframe, or `breakeven`): carry it with no added uncertainty.
  
  Leave `_merge_uncertainty(fact.gaps, own)` as it is. It already keeps one element per name with the fact's gap first, which is the spec's Contact rule for a `stop` gap the fact states. A small local helper or inline branching is fine; do not change `_stop_out`'s own `None` reason ("the deal holds no known stop"), since that case is different.

- [ ] **Drop the hedging remark category**
  Files: `src/analyst/domain/signals/results.py`
  Remove `"hedging remark"` from the `ReasonCategory` literal. The remaining categories, in order, are `"voice message"`, `"commentary"`, `"companion label"`, `"outside the vocabulary"`, `"edit"`, `"delete"` and `"unresolved deal"`. Nothing in `src/` or `tests/` constructs that literal (checked by grep), so the only check needed is that `uv run pyright` stays clean.

### Tests

- [ ] **Pin the held stop in the pendings tests** (depends on Report the held stop on a stop-less change)
  Files: `tests/test_deal_engine_pendings.py`
  Follow the file's existing helpers (`make_fact`, `step_one`, `elements`, `deferred`). Each test's docstring cites the ruling it pins: O5, O19, O20 or O26 from `reference/telegram-signals/owner-answers.md`, or Deal meaning "Changes and cancels". Import `Stop` from `analyst.domain.signals` where a test needs it.
  - Update `test_change_without_stop_or_takes_keeps_ledger`. Where it asserted `result.stop is None`, assert `result.stop == Stop("triggered", "1D", Decimal("690")) == deal.stop`, so the result reports the level and timeframe. Keep its existing checks that the ledger's stop, takes and position stay as the opening left them. Add `"stop" not in elements(result)`.
  - New test: open a deal with a deferred entry that states no stop (it holds `Stop("none", None, None)`), then send a stop-less change. Assert `result.stop.kind == "none"` and that `elements(result)` contains `"stop"` exactly once.
  - New test: send a stop-less change under an unseen tag. Assert `result.stop is None` and `"stop" not in elements(result)`. This could also be added to `test_change_on_unseen_tag`.
  - New test: open a deal with `FactStop("triggered", Decimal("690"))` and `timeframe=None`, then send a stop-less change with `timeframe=None`. Assert the result carries the held `triggered` stop with timeframe `None` and that the `stop` uncertainty reason is "no stop timeframe was announced".
  - New test: on a deal opened with a stop, a change that states `FactStop("triggered", Decimal("680"))` reports that stop, and `deal.stop` equals it. Alternatively, extend `test_change_restates_ledger` if it already covers this, but assert explicitly that the stated stop replaced the held one.
  
  Finish with `uv run pytest`, `uv run pyright` and `uv run ruff check .` all clean. Per the spec's Contact section, `tests/test_deal_engine_exits.py` (stop-out after a stop-less change) and `tests/test_deal_engine_lifecycle.py` do not assert a change's `stop` and should still pass unchanged.