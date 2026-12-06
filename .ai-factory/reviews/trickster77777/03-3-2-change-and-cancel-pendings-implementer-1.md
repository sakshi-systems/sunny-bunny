`pending change` and `pending cancel` are implemented, and `uv run pytest` (66 tests), `uv run pyright` and `uv run ruff check .` all pass. `tests/test_deal_engine_entries.py` still passes unchanged.

- **Ledger transitions** (`deals.py`): added `DealLedger.create_unknown`, `Deal.cancel_pendings`, `Deal.close_if_spent`, `Deal.replace_pendings` and `Deal.restate`, as the plan describes.
- **Shared helpers** (`engine.py`): factored `_split_takes`, `_resolve_stop` and `_merge_uncertainty` out of `_open`. `_open` now calls them, and its behavior is unchanged.
- **Dispatch and handlers** (`engine.py`): `_step_one` looks the deal up by tag and opens entries on an unseen tag. `pending change` and `pending cancel` create an unknown deal when the tag is unseen, then call `_change` or `_cancel`. `_change` and `_cancel` follow the plan's steps.
- **Tests**: `tests/test_deal_engine_pendings.py` covers the nine plan cases plus one extra, a cancel naming only an unpriced level. All state is built through `DealEngine.step`.

DEVIATION: the plan's test case 5 opens the second deal with a `market entry` that has no levels. The close rule (no `pendings` and no `entries`) closes that deal on a cancel, because a level-less market entry leaves `entries` empty (the existing entries test asserts `deal.entries == []`). The test now opens it with `market entry` plus one entry level, so `entries` is non-empty and the deal stays open as the plan expects.

That leaves a gap in the plan's rule. A level-less market entry, followed by a `pending change` and then a `pending cancel` of all pendings, still closes a deal that holds a position. Fixing it needs a decision on how a deal records a held position with no entry price; I did not make it.