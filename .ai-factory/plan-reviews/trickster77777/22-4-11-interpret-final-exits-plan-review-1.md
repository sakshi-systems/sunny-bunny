## Plan Review: 4.11 — Interpret final exits

The plan holds up. I built its rows in a throwaway script against the current reader without changing any repository file, and every claim I checked against the code is correct.

### Context Gates
- **Architecture:** OK. `.ai-factory/ARCHITECTURE.md` says nothing about the row modules. Putting the new rows in `rows/exits.py` and adding them to the reader's row list in `reading.py` follows how `stops.py` and `takes.py` are done.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project rules beyond the defaults.
- **Roadmap:** OK. The plan matches roadmap line 4.11 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0028-interpret-final-exits.md`. The listed-tag and bulk exits in the docs table (8870, 9164, 9277, 9025) are correctly left for 4.12. The three rulings O9, O15 and O21 all exist in `owner-answers.md`.

### Assumptions checked against the code
- **«по текущим» extended to `final exit`.** The docs table row says this qualifier applies to "a `partial take` or a `final exit`". Today `_at_current_price` returns early for anything other than a `partial take`. The task spec's Now/After sections leave this out. Following the docs here is correct, because the docs are the governing spec. Without this change, 9265 and 9268 would still read correctly, because the longer row «закрыл остаток по текущим» wins.
- **«по текущей цене (~⟨price⟩)» also removes the gap.** Case 8741 expects `uncertainty=()` and kind `market`, so removing the `execution kind` gap is required.
- **The longest wording wins (`_accept`).** In the prototype this held for every overlap the plan lists:
  - «закрыл около ноля» beats «около ноля» (8863).
  - «откупился, но вышел около ноля» beats both shorter wordings (8766).
  - «здесь вышел в ноль на отскоке» beats «здесь вышел» and «вышел в ноль» (8807).
  - «Учитывая профит сверху…» beats «закрыл около ноля» in 9103. Its second line then holds only qualifiers and reaches the fact from line 1.
  - «закрыл остаток по текущим» beats «закрыл остаток» plus «по текущим».
  - None of the new rows matches «вышла в ноль» (9274), so the stop-out rows keep that message.

### Results with the plan's rows
- **All 11 cases** (8741, 8766, 8794, 8807, 8863, 8967, 9014, 9020, 9045, 9103, 9104): `interpret` returns facts that pass `assert_matches` against their case results.
  - 8741 gives price 87900 on `remainder`, kind `market`.
  - 8794 gives price 2375, kind `market`, no gaps.
- **Every other case message still matches.** Zero mismatches across the whole case set.
- **Cited export messages** for each new `EXPECTED` key: `read` gives the expected fact at every one. Each key is found by `table_row` exactly as the plan writes it. At 9199, «этого лонга» gives a `partial take` of 1/2 on `position`, which matches the plan's `at=` entry.
- **Existing take wordings** «по ⟨price⟩» and «по текущим» still give the same take facts at 8702, 9010 and 9233.
- **Messages tests expect to stay unprocessed** (9015, 9118, 9165, 8712, 9202) are still outcomes rather than facts.
- **The three hand-built messages** give the kinds, gaps and bases the plan expects.

### Critical Issues
None.

### Positive Notes
- The plan reads the docs table directly. That is how it caught the missing «по текущим» extension and the gap removal for «по текущей цене», both of which the task spec leaves out.
- It sets «по ⟨price⟩» by the fact's class rather than on every level of the line. This avoids the problem the spec's Contact section warns about: a qualifier that sets both levels sets the wrong one.
- The `EXPECTED` literals are written from the docs table, not copied from the code, which keeps that check independent of the code it tests.
- It correctly adds no row for «Сделка закрыта», since that line is already a listed remark.

PLAN_REVIEW_PASS