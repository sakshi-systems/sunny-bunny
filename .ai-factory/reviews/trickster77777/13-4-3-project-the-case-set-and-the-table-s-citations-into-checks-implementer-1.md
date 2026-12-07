I added the oracle, the expectation registry and the oracle's tests. `uv run pytest` (188 passed), `uv run pyright` (0 errors) and `uv run ruff check .` all pass. Nothing under `src/` changed.

- **`tests/profile_oracle.py`:**
  - **Case reader:** `read_cases()` reads all 39 case files into 60 `CaseMessage`s and applies the validation the plan lists. `wire_support` and `unchecked` are left unread, with the comment the plan gave.
  - **Comparison:** `mismatches(...)` and `assert_matches(...)` pair and compare facts under the gap-aware rule. A comment above each rule names it, and none cites a plan or roadmap artifact.
  - **Table reader:** `read_table()` reads the 86 quoted rows across the six sections, with their case ids and export ids. It raises `ValueError` in the three cases the plan names.
- **`tests/profile_expectations.py`:** holds the four dataclasses and an empty `EXPECTED`, plus the docstring. It imports only `analyst.domain.signals` and the standard library.
- **`tests/test_profile_oracle.py`:** covers the ten cases the plan lists, each with a passing and a failing variant. I added a few extra tests beyond the plan:
  - the table reader's id splitting;
  - the reply-reference and tag-reference comparison;
  - a fact whose `message_id` differs from the observation's;
  - the tolerance for a result with no fact partner.

**Typing detail:** Pyright strict would not accept generic narrowing helpers, so I wrote one small typed function per closed set in place of a generic `_closed[T]`.

No point where the files disagreed with the plan, so there are no `DEVIATION:` lines.