## Code Review Summary

**Files Reviewed:** 12 — `table.py`, `reading.py`, `profile.py`, `rows/takes.py`, `rows/remarks.py`, `tests/profile_oracle.py`, `tests/profile_expectations.py`, `tests/test_profile_cited.py`, `tests/test_profile_carried_tag.py`, `tests/test_profile_takes.py`, the task spec 0027, and the docs table § First channel text grammar (Stops, Aliases)
**Risk Level:** 🟢 Low

I checked the plan by building it in a temporary worktree at `52e24cb` and running it there. That worktree is now removed, and the run's HEAD was not moved.

- **Suite:** `uv run pytest` gave 292 passed and 1 failed. The failure was `test_third_of_the_position_below_a_tagged_line_takes_its_tag`, the test the plan's last task already names. `pyright` on `src` reported 0 errors.
- **The nine cited messages, through `interpret`:**
  - 8702, 8776, 8936, 9087, 9111 and 9227 return their stop facts after their take facts, in line order, on the carried tag.
  - 8703 returns `stop set` on `ReplyReference(8702)` with level 86230.
  - 8936 returns `stop move to breakeven` with level 64330.
  - 9090 and 9274 each return one `stop-out` with an exit level of share 1 on `remainder`.
  - Every one gives `mismatches(...) == ()` against its case. Each message is fully accounted for, including the remark lines and the parenthesised clause of 9274.
- **Hand-built messages:**
  - «СЛ в БУ», «Стоп в ГП» and «СЛ в ГП, на 5$» read as stop moves.
  - «Стоп в БУ пока что НЕ» and «Без БУ пока что» each give exactly one `breakeven suppression`.
- **Cited messages for the «пока» forms:** 9005, 9032, 9035, 9087, 9113, 9161, 8991, 8997 and 8998 each return a `breakeven suppression` agreeing with the planned literal. The docs table has the exact wordings «Без БУ пока что», «Без БУ пока» and «Пока что без БУ», so `table_row` finds them.
- **No stop of kind `none`:** no message in the whole sample produces one.

Each assumption the plan states matches the code:

- **Reply rows:** `_references_of` returns `None` for a `"reply"` row when `reply_to` is `None`, and `ReplyReference(reply_to)` otherwise.
- **Longer wording wins:** `_accept` sorts by length first, then start, then row order.
- **Qualifiers leave stop facts alone:** `_at_price` and `_at_current_price` return the elements unchanged for any class other than `partial take`.
- **Insertion order:** `bases` is a dict that keeps the order facts are added in.

The word-boundary rule for the aliases matters. Remark wordings contain «буду» (for example «Буду пробовать откупать ниже»), so a plain case-blind search would find «бу» there. The plan's rule that the next character must not be a word character keeps those wordings as they are, and I confirmed they compile unchanged.

Other messages also change behaviour, and none of them breaks an existing test:

- **8723** stays `()`: «выбил остатки в БУ» matches no stop row.
- **8921** gives no fact: «без БУ» there sits on a line that has no carried tag.
- **8925** now becomes `outside the vocabulary` through the alias plus the unaccounted «перевожу». This is consistent with the docs.

### Context Gates
- **Architecture:** OK. The new `rows/stops.py` stays inside the profile package and imports only the domain and the profile's own `table`, as ARCHITECTURE.md's dependency rules require. The engine gets no channel-specific branch.
- **Rules:** OK. RULES.md sets no project-specific rules.
- **Roadmap:** OK. The plan matches the 4.10 contract line in `.ai-factory/roadmaps/trickster77777.md` and its spec `0027-interpret-stops-and-stop-outs.md`, covering the rows, aliases, the no-`none` guard, the tests over the nine messages and the three literals. The rulings O3, O4 and O15 are cited as the spec names them.

### Critical Issues
None.

### Positive Notes
- The plan predicts the one regression (9113 now also carries a `breakeven suppression`) and fixes it without losing the test's purpose.
- Putting the aliases in `compile_wording` makes the spec's Contact point hold automatically: every wording containing «стоп» or «БУ», alias wordings included, also matches СЛ and ГП.
- The literals in `profile_expectations.py` are written from the docs table, not copied from the code, which keeps the cited check independent of the rows.
- The `STOP_ROWS` slot in `_ROWS` follows the docs table's section order and the oracle's `_SECTIONS`.

PLAN_REVIEW_PASS