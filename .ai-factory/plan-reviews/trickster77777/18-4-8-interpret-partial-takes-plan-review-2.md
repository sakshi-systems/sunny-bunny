## Plan review: 4.8 — Interpret partial takes

**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** `rows/takes.py` stays inside the `traders_team` profile. It imports only the domain and the package's own `gaps` and `table` modules, which ARCHITECTURE.md allows for a profile. Putting `without_gap` and `price` in `table.py` follows the existing `with_gap` / `_SLOTS` pattern.
- **Rules: OK.** RULES.md sets no project-specific rules.
- **Roadmap: OK.** 4.8 is the first open task in `.ai-factory/roadmaps/trickster77777.md`. I read the spec it names (`0025-interpret-partial-takes.md`), the docs Takes table and the Takes rules in Deal meaning. The plan's rows, qualifiers, tests and rulings match all of them. The three ruling headings (`### O2 — Shares`, `### O9 — «первый тейк закрыл вручную»`, `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`) exist byte-for-byte in `owner-answers.md`.
- **Earlier review:** The plan addresses both findings of plan-review-1:
  - Comma prices go through a shared `price(slots)` helper, with a hand-built «0,45$» test.
  - Every hand-built message carries a deal tag.
  - It also adds a guard for a zero denominator.

### What I checked against the code and data
- **Cited messages.** I read the text of every message the plan uses from the sample export. Every literal and override in the registry table is correct:
  - 9003 and 9204 are 2/3; 9207 is 1/3.
  - 9212, 9214 and 9241 are «еще 1/3».
  - 8713 is 75% (3/4); 9068 is 80% (4/5).
  - 9016, 9077 and 9155 are «еще треть» with no price.
  - 8832 is «половину по 4540$»; 8864 and 8881 have no price.
  - 8882 and 9007 are «половину остатка».
  - 9010 is «еще треть по текущим» (1/3 on `position`, `market`).
  - 9233 is «еще половину остатка по текущим» (1/2 on `remainder`, `market`).
- **Tag at 9212.** 9212 writes the tag without « - ». `_TAG.match(line.lstrip())` still reads it as the line's opening tag.
- **Case results.** The case results for 8702, 9111, 8936, 9227, 9087, 8948 and 8776 agree with the plan's assertions:
  - 8936's case has kind `market`. The fact's gap on `execution kind` makes the oracle skip that comparison.
  - 8776's case has a `cancelled take` level, which `_UNCOMPARED_ROLES` excludes, and a `take` level that the fact's `levels=()` never pairs with.
- **Qualifier reach at 9227.** «Тоже еще из старых лонгов, на 2 СП» on its own line could have sent the size qualifier to the take. It does not: the longer listed remark wins the overlap, and `_size` also checks the action class. So the take gets no size.
- **Cited test mechanics.** `cited_cases()` runs over both the case ids and the export ids. A `dict(expectation.at).get(message_id, expectation.fact)` lookup works next to `no_fact_at`. The registry keys the plan names («закрыл еще ⟨N⟩/⟨M⟩», «закрыл половину остатка» and the others) are exact docs wordings, so `table_row` resolves them.
- **Regressions.** 9015, 9118 and 9165 carry no deal tag, so no take row applies to them, and `test_profile_outcomes` stays green.
  - The messages whose accounting changes because «по ⟨price⟩» now accounts for its clause are 8743, 8746, 8755, 8831, 8834 and 9047–9055. No existing test reads any of them.
  - 8794's «по 2375$» is a qualifier-only line with no earlier action, so it reaches nothing.
- **Typing and API.**
  - `Level` is a frozen dataclass, so `dataclasses.replace` works on it.
  - `UncertaintyElement` and `ShareBase` come from `analyst.domain.signals`. `table.py` will need to import `UncertaintyElement` for `without_gap`'s signature; the gates step already covers that.

### Critical issues
None.

### Positive notes
- `Fraction(int(P), 100)` builds the percent share exactly, so 25% stays 1/4, as the spec's Contact section requires.
- Both qualifiers check the action class, so «по ⟨price⟩» and «по текущим» can appear next to 4.11's exits without changing other facts.
- The per-message `at` override keeps the registry literals hand-written from the message texts, so the cited check stays independent of the code.
- The plan states why the tests read through `read` (every case message also holds a clause from a later task) rather than leaving it implicit.

PLAN_REVIEW_PASS