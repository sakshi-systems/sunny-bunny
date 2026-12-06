`DealEngine.step` now opens deals from `entry`, `market entry` and `deferred entry` facts under unseen tags, and returns broker-shaped results. `uv run pytest` (56 passed), `uv run pyright` and `uv run ruff check .` all pass.

- **Result types:** the new `domain/signals` package imports only the standard library. `results.py` holds the closed-value `Literal` types, `Level`, `Stop`, `Uncertainty`, `Result` and `Outcome`. `Result` and `Outcome` raise `ValueError` on a naive `time`.
- **Facts:** `domain/channel/facts.py` holds `TagReference`, `ReplyReference`, `BulkReference`, `FactStop` and `Fact`. `Fact` also rejects a naive `time`.
- **Ledger:** `deals.py` holds the mutable `Deal`, with required fields before the defaulted lists. `DealLedger` has `get` and a narrow `open`.
- **Engine:** `engine.py` implements the dispatch and opening rules as the plan states them. Every unhandled case raises `NotImplementedError`: other action classes, `ReplyReference`, `BulkReference`, an entry under a tag the ledger already holds, and level roles other than entry or take. The shares are computed only when there are levels, so a market entry with no levels never hits `ZeroDivisionError`.
- **Re-exports:** `domain/channel/__init__.py` exports the new names in the `X as X` style, in the order Ruff's `I` rule sorts them.
- **Tests:** `tests/test_deal_engine_entries.py` covers all twelve planned cases, each citing its `### O…` ruling. I added four small extras: a stated take share staying as stated, a certain triggered stop, a breakeven stop keeping its level, and market-entry levels landing in `entries`.

I left `ruff format` alone. It already flags five files, including existing ones, and it isn't one of the three gates.

No plan-versus-file deviations.