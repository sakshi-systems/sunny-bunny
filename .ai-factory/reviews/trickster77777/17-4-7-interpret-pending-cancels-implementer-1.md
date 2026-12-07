The pending-cancel rows, the «Кроме товарки» qualifier and the bulk reference are in. `uv run pytest` passes (246 tests), and `uv run pyright` and `uv run ruff check .` are clean.

**Bulk reference (`table.py`, `reading.py`)**
- `Row` has a new field `bulk: BulkReference | None`. `__post_init__` raises `ValueError` unless an action row with reference `"bulk"` has a `bulk` and every other row has none.
- `_references_of` now returns `(row.bulk,)` for `"bulk"`, and `()` for `"none"`.
- The `_Span.references` comment now says an empty tuple means a `"none"` row or a non-action row.

**Cancel rows (`rows/pendings.py`)**
- The two single-tag rows, the listed-tags row, the two bulk rows and the «Кроме товарки» qualifier are appended in the docs table's order, with the wordings as the plan gave them. Both bulk rows share `_ALL_REMAINING_PENDINGS`.
- I added no row for «этот откупился». It stays a remark, so `link_l_11` in 8803 yields no fact.

**Tests (`tests/test_profile_pendings.py`)**
- The new tests pin 8716 and 8706 (parametrized), 8803, 9001 and 9046. They check the facts by hand, plus `assert_matches` against the case set.
- The 9001 and 9046 tests assert the `BulkReference` selector by hand, because the oracle doesn't compare bulk references.

I ran `ruff format` once and it reformatted files I hadn't touched. I reverted them with `git checkout`, and I undid the formatting noise in my four files. The repo isn't formatted at ruff's default line width, so my files show only the intended changes.

No `DEVIATION` lines: the files matched the plan.