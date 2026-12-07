All four plan sections are done. `uv run pytest` passes (232 tests), and `uv run pyright` and `uv run ruff check .` are clean. `tests/test_profile_cited.py` and the `tests/test_deal_engine_*.py` suites are unchanged and pass.

- **Single-tag rows.** `rows/announcements.py` has «С текущих» (`market entry`, kind `market`) and «Хэдж-шорт» (`entry`, kind `not stated`, the four hedge gaps in the planned order). Both are in the docs-table order.
- **Stated timeframe.** `Elements` has a `timeframe` field that defaults to `None`. `read` gives it to entry-class facts only, falling back to the pin's timeframe when it is `None`.
- **Listed tags.** `reading.py` collects every tag on the lone tag lines of a message, including several in one row separated by «|». The `"listed tags"` reference resolves to that list, or to nothing when it is empty.
- **One fact per tag.** `_Span` now carries `references`, and `read` makes one fact per reference with the same `build` result. A qualifier line reaches every fact of the last action span before it. A qualifier whose slots hold `TICKER` reaches only the tag with that ticker, so a tag no list line names keeps no size. `read` still applies no veto.
- **List rows.** The list row «Открыл хэдж-шорты на ⟨TF⟩-ТФ:» (no `requires_pin`, timeframe from `⟨TF⟩`) and the list-line qualifier «⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП» sit after «Хэдж-шорт» and before «на ⟨N⟩ СП».
- **Tests.** `tests/test_profile_entries.py` has the 8720, 8722, 8753, 8884, 8808, 9202, 9286 and 8833 cases, a hand-built commodity pin, a hand-built list with tags on separate lines, and a hand-built list with an unnamed ticker. Each cites its ruling. Every existing test, including 8712's no-fact assertion, still passes.

No `DEVIATION` to report: the files matched the plan.

I did not run `ruff format`. `ruff format --check .` already reports 23 files, and it is not one of the gates you named.