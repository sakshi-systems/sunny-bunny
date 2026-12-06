I fixed the critical issue, and `uv run pytest` (67 tests), `uv run pyright` and `uv run ruff check .` all pass.

- **Fix:** `Deal` has a new `entered` flag. `_open` passes it through `DealLedger.open` as true for `market entry` and `entry`, whether or not they carry levels, and false for `deferred entry`. `Deal.close_if_spent` now closes only a known deal (`prior_unknown` false) with `entered` false and no pendings. A deal that entered with no stated levels stays open after `pending change` then `pending cancel`.
- **Tests:** I added `test_levelless_market_entry_stays_open_after_cancel`. It covers a level-less `market entry` and a level-less `entry`, each followed by a `pending change` and a `pending cancel` naming no level. The earlier priced-market-entry case is kept.

DEVIATION: the plan's `close_if_spent` closed when `pendings` and `entries` were both empty. The file showed that a level-less `market entry` leaves `entries` empty while the deal holds a position. I made it close on "never entered, no pendings" instead, which makes the earlier `entries` check redundant. The `entries` check is gone, and `DealLedger.open` has the new `entered` parameter.

I did not touch the deferred observation about marking `levels` on a `prior_unknown` deal after a change, which is for the spec owner to settle.