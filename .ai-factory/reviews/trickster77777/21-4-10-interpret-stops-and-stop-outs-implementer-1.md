The stop rows, stop-out rows and the СЛ / ГП aliases are in. `uv run pytest` (316 tests), `uv run pyright` and `uv run ruff check .` all pass. I also read all nine cited messages through `interpret`. They now give these facts:

- **8702, 8776, 8936, 9111:** a `stop move to breakeven` after the take facts. 8936 carries level 64330 and the other three carry none.
- **8703:** one `stop set` on `ReplyReference(8702)`, breakeven at 86230.
- **9087, 9227:** a `breakeven suppression` with no stop.
- **9090, 9274:** one `stop-out` with an exit level of share 1 on `remainder`.

**What changed**
- **Aliases:** `compile_wording` in `table.py` now reads a whole word «стоп» as `(?:стоп|СЛ)` and a whole word «БУ» as `(?:БУ|ГП)`. It only matches at a word start and word end, so «Стопы» and «БУк» are left alone.
- **Rows:** the new `rows/stops.py` holds `STOP_ROWS` in the docs table's order. «Без БУ» carries the «Стоп в БУ пока что НЕ» alias, and each «пока» form is its own `Row`. No build produces a stop of kind `none`.
- **Reader:** `reading.py` puts `*STOP_ROWS` between `*TAKE_ROWS` and `*REMARK_ROWS`.
- **New tests:** `tests/test_profile_stops.py` covers the cases listed in the plan, each citing its ruling (O3, O4 or O15).
- **Cited literals:** `tests/profile_expectations.py` has the three «пока» literals, built through a small `_suppression()` helper. `test_profile_cited.py` picks them up unchanged.
- **Carried-tag test:** in `tests/test_profile_carried_tag.py` I narrowed the 9113 assertion to the `partial take` facts, since «Без БУ пока» now also yields a `breakeven suppression`.

No `DEVIATION` points: the files matched the plan everywhere I checked.