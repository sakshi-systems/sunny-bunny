## Plan Review: 4.8 — Interpret partial takes

**Risk level:** 🟡 Medium. The plan is sound overall. One finding needs a fix before implementation (a crash path), and one is a minor clarification.

### Context gates
- **Architecture:** OK. The new module `rows/takes.py` stays inside the `traders_team` profile and imports only the domain and the package's own `gaps` and `table` modules, which matches the profile boundary in ARCHITECTURE.md. Putting `without_gap` in `table.py` next to `with_gap` follows the existing pattern.
- **Rules:** OK. RULES.md sets no project-specific rules.
- **Roadmap:** OK. Task 4.8 is the next open task (the `[ ]` line) in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag points to `0025-interpret-partial-takes.md`. I read that spec, the "Shared pins" section of 0021 it relies on, and the docs Takes table. The plan's rows, qualifiers, tests and registry wordings match all three, including «ещё» vs «еще».

### What I checked against the code and data
- **Message texts and literals.** I read every message the plan cites from the sample export (8702, 9111, 8936, 9227, 9087, 8948, 8776, 9003/9204/9207, 9212/9214/9241, 8713/9068, 9016/9077/9155, 8832/8864/8881, 8882/9007, 9010/9233). Every default value and override in the plan's table is correct:
  - 9207 is 1/3.
  - 9068 is 80% (4/5).
  - 8832 is the only «закрыл половину» with «по 4540$».
  - 9233 is «закрыл еще половину остатка по текущим», which gives 1/2 on `remainder`.
- **Case set.** The case results agree with the plan's tests:
  - 8936's case has kind `market`. The fact's `execution kind` gap makes the oracle skip that comparison, so the test passes.
  - 8776's fact has `levels=()`, so no level is compared against the case's cancelled take level.
  - `_fact_mismatches` pairs only the facts it is given, so passing only the `partial take` facts to `assert_matches` works.
- **Overlap tie-break.** `_accept` sorts by `(start − end, start, order)`, so the longer wording wins:
  - «закрыл ⟨N⟩/⟨M⟩ позы» beats «закрыл ⟨N⟩/⟨M⟩».
  - «закрыл половину остатка» beats «закрыл половину».
  - The 8936 row beats «на ⟨N⟩ СП».
  - «/» and «%» are not separators in `compile_wording`, so they stay literal characters in the pattern.
- **Regressions.** Among the messages the existing tests use, none gains a new match except through the intended rows. 9015, 9118 and 9165 stay `outside the vocabulary`: «по тем же ценам» has no number after «по». The «по ⟨price⟩» matches across the whole sample are only at 8702, 8743, 8746, 8755, 8794, 8831, 8832, 8834 and 9047–9055, and none of the existing tests calls `interpret` on them.
- **Typing.** `ShareBase`, `UncertaintyElement` and `Level` are in `analyst.domain.signals`. `Level` is a frozen, slotted dataclass, so `dataclasses.replace` works on it.
- **Registry override.** Adding `at` to `Expectation` is a reasonable answer to the single-literal limit. A wrong id in `at` would fail loudly, because the default literal would not match at that message.

### Critical issues

1. **`Decimal(slots["price"])` crashes on a comma-decimal price, and the slot grammar accepts one.**
   - In `table.py`, `_SLOTS["price"]` is `\$?(?P<price>\d+(?:[.,]\d+)?)\$?`, and `_is_separator` and `_between_digits` treat a comma between two digits as part of the number. So «закрыл половину по 0,45$» matches «по ⟨price⟩» with `price == "0,45"`.
   - `Decimal("0,45")` raises `decimal.InvalidOperation`. The error escapes `read`, so `TradersTeamProfile.interpret` raises instead of returning facts or an `Outcome`.
   - This qualifier is the first code that reads the `price` slot, so the plan sets the conversion every later price row will copy (the «На остаток тейк на ⟨price⟩» rows, «Стоп в БУ, на ⟨price⟩», 4.11's exit prices).
   - **Fix:** read the price as `Decimal(slots["price"].replace(",", "."))`. Better, add one shared `price(slots)` helper in `table.py` next to `_SLOTS`, so the slot pattern and its conversion live in one place. Add one hand-built test (for example «#x_l_1 - закрыл половину по 0,45$» → price `Decimal("0.45")`).
   - **Related:** `Fraction(int(N), int(M))` raises `ZeroDivisionError` on «закрыл 1/0», which ⟨M⟩ also accepts. A one-line guard, such as having the build return a levels gap or not matching when M is 0, would keep `read` from crashing on that text. This is lower priority than the comma case.

2. **Minor: the hand-built remainder cases do not say they need a deal tag.**
   - The 25% case is written with its tag («#x_l_1 - закрыл 25% позы»). The cases «закрыл половину остатка» and «закрыл половину» are written without one.
   - Every take row has reference `"tag"`, and `_references_of` returns `None` without a tag, so without one `read` returns `()` and the test fails.
   - **Fix:** write those two cases with a tag too, for example «#x_l_1 - закрыл половину остатка» and «#x_l_1 - закрыл половину».

### Positive notes
- `Fraction(int(P), 100)` instead of `P / 100` deals with the exactness trap the spec warns about.
- Both qualifiers check the action class, so «по ⟨price⟩» can match in other lines, such as 8794's exit or 9047–9055, without changing any other fact.
- Reading through `read` rather than `interpret` is correct: every take case message also holds a clause from a later task.
- The registry literals are written from the message texts, not copied from the rows, which keeps the cited check independent of the code.