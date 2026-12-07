The profile now reads deferred entries into facts. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (221 tests, including the existing outcome, oracle and deal-engine tests).

- **Domain move:** `ENTRY_CLASSES` now lives in `domain/signals/results.py` and is re-exported from `analyst.domain.signals`. The engine imports it from there and its behavior is unchanged.
- **Table model:**
  - `table.py` has `Elements` and `with_gap`.
  - `Row` has the new defaulted fields and the compiled `alias_patterns`.
  - The reason check runs first, then the new build/effect checks.
- **Gaps and rows:**
  - `gaps.py` has the seven reason constants.
  - `rows/remarks.py` has the 50 listed remarks, extracted from the docs text with a script, not retyped.
  - `rows/announcements.py` has the four deferred rows and the four qualifiers, including the «на всю малину» alias.
- **Reading and wiring:** `reading.py` has `read_tag`, `strip_tags`, the pin reader, `read` and `accounted`. `interpret` returns the facts when `accounted` holds, and `not processed` / `outside the vocabulary` when it doesn't.
- **Tests:** I added the literal «Поставил новую отложку по дневке» expectation, `tests/test_profile_cited.py` and `tests/test_profile_entries.py`.

Where the plan was silent, I chose the following:
- **Qualifier on a line with several action rows:** it acts on each distinct fact key on that line.
- **Qualifier line:** a line is a qualifier line only when it has a qualifier span and no action or remark span.
- **Lone tag line:** a lone tag line must contain at least one tag, so a bare «—» line is not one. It is still accounted as symbols only.
- **Action row reference resolved by `read`:** only `tag` and `reply` resolve to a fact reference. An action row with another reference raises `ValueError`, since no such row exists yet and the later rows will supply their own.

Some other sample messages also read as deferred entries, e.g. 8707 and 8724. Because their text is already in the vocabulary, they are no longer `not processed`. 8795 stays `outside the vocabulary` because «пока» is left over.

No `DEVIATION` lines: the files matched the plan.