Tasks 4.6's five rows are in and wired into the reader, and the first channel's profile now yields `add-on` and `pending change` facts. `uv run pytest` passes (241 tests, including the existing cited, entries and outcomes tests). `uv run pyright` and `uv run ruff check .` are clean.

- **Rows:** `rows/pendings.py` is new. It has `PENDING_ROWS` with the five action rows in docs-table order, each with `reference="tag"` and no pin. The ⟨TICKER⟩ slot of «доберу ⟨TICKER⟩ еще» is ignored, so the deal stays the tag's.
- **Reader:** `reading.py` now sets `_ROWS = (*ANNOUNCEMENT_ROWS, *PENDING_ROWS, *REMARK_ROWS)`. No engine or qualifier change was needed.
- **Expectation:** `tests/profile_expectations.py` has the literal entry for «снова поменял отложку», written from the docs table. `test_profile_cited.py` checks it at exports 8974, 8975 and 9123 without edits.
- **Tests:** `tests/test_profile_pendings.py` is new. It covers 8779, 8804, 8701/8768 (parametrised) and 8774 against hand-asserted fields plus `assert_matches`. It also covers the hand-built `#btc_l_22 - доберу ETH еще`, which gives an add-on with reference `btc_l_22`/`BTC`.

I wrote the test file by trimming the head of `test_profile_entries.py` rather than copying it whole. It keeps the same `sample`, `cases`, `hand_built` and `only_fact` helpers.

No deviations: the files matched the plan.