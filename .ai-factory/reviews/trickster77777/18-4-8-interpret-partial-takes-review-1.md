## Code Review Summary

**Files Reviewed:** 6 code and test files (`rows/takes.py` is new; `table.py`, `reading.py`, `profile_expectations.py`, `test_profile_cited.py` changed; `test_profile_takes.py` is new). I also checked the orchestrator artifacts.
**Risk Level:** 🟢 Low

I ran the gates in a separate worktree at `6c2c0a7`. `uv run pyright` reports 0 errors, `uv run ruff check .` is clean, and `uv run pytest` passes all 275 tests.

I also ran `read` and `interpret` over the whole saved export, once at the base commit and once at the iteration commit, and compared the output:
- **`read`:** 94 messages now give a `partial take`. I checked each one against its text. The shares, bases, prices, kinds and gaps are all correct, including the comma-free prices 0.0197, 2.73 and 81240. The «по текущим» messages 9010 and 9233 read as `market` with no gap, and 8936 reads 4/5 with no size.
- **`interpret`:** only one message changes. 9017 («#flow_l_3 - закрыл еще половину остатка») moves from `outside the vocabulary` to a `partial take` of 1/2 on `remainder`. That is correct: «е» and «ё» compare equal, so it matches the «закрыл ещё половину остатка» row, and the line is fully accounted for.
- **No regressions:** the very general «по ⟨price⟩» qualifier did not make any other export message pass the clause check that it failed before.

### Context Gates
- **Architecture: OK.** `rows/takes.py` imports only `analyst.domain.signals` and the package's own `gaps` and `table` modules, so it stays inside the profile boundary in ARCHITECTURE.md. `without_gap` and `price` sit in `table.py` next to their counterparts, `with_gap` and `_SLOTS`.
- **Rules: OK.** RULES.md sets no project-specific rules.
- **Roadmap: OK.** The work matches the 4.8 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0025-interpret-partial-takes.md`. Every row in the spec's After section is present, and each wording matches the docs Takes table byte for byte, including «еще» against «ещё».

### Critical Issues
None.

### Findings
1. **A test comment cites a ruling that does not support it** (`tests/test_profile_takes.py`, `test_comma_price_reads_as_a_decimal_point`).
   - The comment says `# O14 — the price slot takes a comma between digits; it reads as the decimal point`.
   - O14 in `reference/telegram-signals/owner-answers.md` is about the exit percent in 8936 and taking shares from the accumulated position. It says nothing about how a price is written.
   - Reading the comma as a decimal point comes from the plan's "Comma prices" assumption and the docs' definition of the ⟨price⟩ slot as "a number written with or without «$»". No owner ruling covers it.
   - The spec asks that "each test cites the ruling it pins". A false citation leads a later reader, or task 4.9–4.11 when they reuse `price()`, to think the owner decided this.
   - Fix: remove the O-ruling citation and say what the test pins, as `test_zero_denominator_states_no_share` already does:
     ```python
     # The ⟨price⟩ slot takes a comma between digits; it reads as the decimal point
     ```

### Positive Notes
- `Fraction(int(P), 100)` keeps 25% exactly 1/4, and the zero-⟨M⟩ guard stops a `ZeroDivisionError` without making up a share.
- `_at_price` and `_at_current_price` return the elements unchanged unless the class is `partial take`. So «по ⟨price⟩» and «по текущим» stay safe when they reach other classes, and the take closed by hand, which has no levels, keeps its shape.
- `without_gap` is a small companion to `with_gap`, ready for the «по текущим» row of task 4.11.
- The `Expectation.at` override is documented, its literals are written by hand from the message texts, and every overridden id (9207, 9068, 8832, 9233) is one the docs table cites.
- The read-layer tests check by hand beyond the `assert_matches` comparison, for example the kind gap at 8702, no size at 8936, and the base contrast between «половину» and «половину остатка».

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0021-interpret-deferred-entries.md` (reading pins) / unknown — `read` treats any line whose matched spans are all qualifiers as a qualifier line, without checking that the line is fully accounted for. Example: a line "Следующий тейк по 0.55" after "закрыл половину" would set the earlier take's price to 0.55 at the `read` layer. `interpret` still refuses such a message through the clause check, so no wrong fact is emitted. But the new, very general «по ⟨price⟩» qualifier makes `read` output less reliable for messages the clause check rejects. The docs say "A line of qualifier rows alone, accounted whole, is a qualifier line"; adding the "accounted whole" check to `reading.py`'s qualifier-line rule is a change to the shared reading pins, which are outside this task's rows.