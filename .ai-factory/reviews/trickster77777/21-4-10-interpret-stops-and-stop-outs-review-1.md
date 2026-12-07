## Code Review Summary

**Files Reviewed:** 6 (`table.py`, `reading.py`, `rows/stops.py`, `tests/test_profile_stops.py`, `tests/profile_expectations.py`, `tests/test_profile_carried_tag.py`)
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. `rows/stops.py` imports only from `analyst.domain.channel`, `analyst.domain.signals`, the standard library and its own `table` module. That stays inside the profile import rule in `ARCHITECTURE.md`. The stop grammar lives in the profile; the shared engine is untouched.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The work matches contract line 4.10 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0027-interpret-stops-and-stop-outs.md`. The rows, their order, their references and their builds match the **Stops** rows of the docs table and its **Aliases** paragraph in `docs/workloads/telegram-signals.md`. No build produces `FactStop(kind="none")`, as § Interpreted facts requires.

### Verification performed
- I checked out the iteration commit in a separate worktree and ran the three gates: `uv run pytest` (316 passed), `uv run pyright` (0 errors) and `uv run ruff check .` (clean).
- I compared `TradersTeamProfile().interpret` over the whole saved sample at base `52e24cb` and at `15a1dee`:
  - **No regressions:** no message that already yielded facts lost them or changed them.
  - **New facts:** every changed message moved from `not processed / outside the vocabulary` to facts.
  - **Cited messages:** 8702, 8703, 8776, 8936, 9087, 9090, 9111, 9227 and 9274 yield the facts the task spec states.
  - **Two-clause line:** 8881 and 8915 («закрыл половину, стоп в БУ») now yield a partial take plus a `stop move to breakeven`. This matches the two-clause reading in the docs.
  - **Docs-table exports:** the export messages the docs table cites for the «пока» forms (9005, 9032, 9035, 9113, 9161, 8991, 8997, 8998) each yield a `breakeven suppression`.
- I read the source text of a sample of the newly read messages. The readings are correct:
  - **8936:** «Стоп в БУ, на 64330$» reads as one clause with level 64330. It is not mistaken for the reply row «БУ на ⟨price⟩ имеется ввиду».
  - **8703:** the reply row resolves to `ReplyReference(8702)`.
  - **9274:** the parenthesised clause and the remark line stay accounted.

### Critical Issues
None.

### Positive Notes
- **Whole-word aliases:** `_word_alias_end` checks the word boundary on both sides. «Стопы» or «БУк» would not be rewritten, and the alias is checked before slot and separator handling without getting in their way. The aliases reach `Row.aliases` patterns for free, because those also go through `compile_wording`.
- **One home for the alias table:** `_WORD_ALIASES` holds the mapping in one place, and the `compile_wording` docstring was updated to describe the new behavior.
- **Longest match wins:** the four suppression wordings and the «Стоп в БУ пока что НЕ» alias are resolved by the existing longest-wording rule in `_accept`. That is the behavior the spec's Contact section asks for, and the prefix test pins it through `interpret`, so accounting is checked too.
- **Carried-tag test:** narrowing the 9113 assertion to `partial take` facts keeps the test's intent without hiding the new fact.
- **Ruling citations:** each new test cites the owner ruling it pins (O3, O4 or O15), not the plan layer.

REVIEW_PASS