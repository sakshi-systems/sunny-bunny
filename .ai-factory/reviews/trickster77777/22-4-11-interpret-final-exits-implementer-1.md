All four plan tasks are done and the three gates pass. `uv run pyright` reports no errors, `uv run ruff check .` passes, and `uv run pytest` passes 357 tests. All eleven case messages now give one `final exit` with one exit level of share 1, on the base the plan states. A probe of the cases showed kind `market` on each, 8794 with price 2375 and 8741 with price 87900 on `remainder`.

- **Rows:** the new `rows/exits.py` holds `EXIT_ROWS` in docs-table order:
  - the position rows and the remainder rows, each as `market` or `not stated`, with the `EXECUTION_KIND_NOT_STATED` gap on the `not stated` ones;
  - the qualifiers «около ноля», «считаю что в ноль», «Учитывая профит сверху в общем закрыл около ноля», «по текущей цене (~⟨price⟩)» and «этого лонга».
- **Shared qualifiers:** in `rows/takes.py`, «по ⟨price⟩» now sets the exit level's price on a `final exit` and the take level's price on a `partial take`. «по текущим» now gives `market` and removes the gap on a `final exit` too.
- **Reader:** `reading.py` registers `*EXIT_ROWS` after `*STOP_ROWS` and before `*REMARK_ROWS`.
- **Tests:** the new `tests/test_profile_exits.py` covers the cited cases and the hand-built wordings, each commenting its ruling. `tests/profile_expectations.py` gains an `_exit` helper and the eleven literals, and `tests/test_profile_cited.py` picks them up unchanged.
- **Existing take and stop tests:** they still pass, as does the oracle test.

Nothing in the files contradicted the plan, so there are no `DEVIATION` lines.