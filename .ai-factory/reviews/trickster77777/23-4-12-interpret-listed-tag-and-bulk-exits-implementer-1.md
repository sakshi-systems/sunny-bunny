All the rows and the row machinery are in. `uv run pytest` (365 passed), `uv run pyright` (0 errors) and `uv run ruff check .` all pass. I didn't touch ARCHITECTURE.md, AGENTS.md or CLAUDE.md.

**Row machinery**
- **`table.py`:**
  - `Row.bulk` is now a function of the match's slot values that returns a `BulkReference`. The check that a bulk action row has a selector, and only it, is kept, with its message reworded to say "selector builder".
  - There is a new `TICKERS` slot: tickers separated by a comma or by the whole word «и», in either case.
  - The new field `Row.trailing` is appended only when the pattern is compiled, so `wording` stays the docs string.
  - The `tickers(slots)` helper splits case-blind, uppercases and keeps the written order. «BTC И ETH» gives `("BTC", "ETH")`.
- **`pendings.py`:** the two «all remaining pendings» rows pass a function that returns the existing constant. 9001 and 9046 still pass.
- **`reading.py`:**
  - `_references_of` returns `()` for a bulk row.
  - Each match, alias matches included, gets `row.bulk(slots)` through a new `_references_for` helper.
  - The "reference has no reading" guard skips rows that have a selector builder.

**Exit rows (`rows/exits.py`)**
- The three listed-tags rows build as planned:
  - «Вот эти ⟨N⟩ позы закрыл около ноля и в микро-убыток в случае с ⟨TICKER⟩» uses `_position_at_market`.
  - «Закрыл все эти оставшиеся лонги в общий убыток» and «Закрыл эти лонги» use `_remainder_not_stated`.
- The two bulk rows share a new `_bulk_exit` build with no levels, kind `not stated` and the `execution kind` gap.
  - «Закрыл все оставшиеся лонги, КРОМЕ:» takes `trailing=" ⟨TICKERS⟩"` and states direction `long`.
  - «из последних лонгов оставил только ⟨TICKER⟩» excepts the one uppercased ticker, also with direction `long`.
- I read messages 8870, 9164, 9277 and 9025 and the two hand-built «btc и eth» / «btc И eth» inputs. Each gives the expected facts and is fully accounted.
- 8734 and 8978 still don't pass `accounted`, because their other clauses match no row. The cited test only runs `read`, so it passes.

**Tests**
- `tests/test_profile_exits.py` has tests for 8870, 9164, 9277 and 9025, plus a parametrized hand-built test. The 9277 and 9025 tests check the bulk reference by hand, since the oracle doesn't compare it. Each test carries a comment naming the O7, O16 or O21 ruling, in the short form the file already uses.
- `tests/profile_expectations.py` has the `"Закрыл эти лонги"` literal. `tests/test_profile_cited.py` checks it at 8734 and 8978.

No deviations: the files matched the plan.