# Reach only the deals whose entry the engine knows

## Now

`DealEngine._select` in `src/analyst/domain/channel/engine.py` picks from `ledger.open_deals()` by side. `named tickers` takes each ticker's latest open deal of the side, `tickers by exception` takes every open deal of the side but the excepted tickers, `all remaining pendings` takes every open deal with a live pending. A deal known only from a later fact (`Deal.prior_unknown`, set by `DealLedger.create_unknown`) is selected like any other: a bulk exit by exception closes it.

[Bulk selectors](../../../docs/workloads/telegram-signals.md#deal-meaning) states the rule: the `tickers by exception` selector reaches only the deals whose entry the engine knows, those an entry fact opened; a deal known only from a later fact is not selected (O7); a selector that finds none still yields its result, which lists none, and a bulk exit that finds none carries `redundant close`.

## After

`_select` drops every `prior_unknown` deal from the result of the `tickers by exception` selector. `all remaining pendings` is unchanged: a deal known from a pending change carries a live pending and is selected by `all remaining pendings`. `_route_bulk` stays: an empty selection gives a result listing no deal, with `redundant_close=True` for a bulk exit and not for a pending cancel.

**Tests.** In `tests/test_deal_engine_binding.py`, beside `test_bulk_exit_by_exception_leaves_the_excepted_deals_open`: a deal opened by an entry fact is selected by `tickers by exception`; a deal created by a stop move under an unseen tag is not selected by it, stays open, and a bulk exit by exception that meets only it lists no deal and carries `redundant close`; a deal known from a pending change under an unseen tag is still selected by `all remaining pendings`.

## Contact

- The rule is the selector's own and reads one flag; the ledger and `create_unknown` stay. A prior-unknown deal that later receives an entry fact stays prior-unknown, so it is never reached by this selector (the docs state the engine's knowledge of the entry, and an entry under a known tag is an add-on).
- Measured at ca3741e on the saved export with the landed profile and engine, the exception selectors of 9227 and 9204 reach deals from before the export. Dropping prior-unknown deals from `tickers by exception` alone clears them: 9227 then prints its expected `breakeven suppression` and 9204 a stop move to breakeven in place of an unresolved deal. It also shifts the deal sets of 9025, 9046 and 9277.
- Probe on the landed engine: a deal made by a `pending change` under an unseen tag has `prior_unknown True` and one live pending, and `all remaining pendings` lists it.
