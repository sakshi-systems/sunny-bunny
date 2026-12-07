## Plan review: Interpret listed-tag and bulk exits

**Risk level:** 🟢 Low

I found no problems. I checked the plan against the code on base `bb30264`, the corpus messages, the docs Exits table and the task spec 0029. The one gap from plan review 1 (the ticker split ignoring case) is now fixed. The plan uses a case-blind `re.split` and adds a parametrized test for «…КРОМЕ: btc И eth».

### Context gates
- **Architecture** (`.ai-factory/ARCHITECTURE.md`): OK. A profile may import only the domain, `ports` and the standard library. The plan adds only `re` and `BulkReference` from the domain, and keeps every change inside `profiles/traders_team`.
- **Rules** (`.ai-factory/RULES.md`): OK. The file sets no rule that touches this work.
- **Roadmap:** OK. Task 4.12 in `.ai-factory/roadmaps/trickster77777.md` names spec 0029, and the plan covers every row, test, literal and ruling heading in the spec. "Docs: no" is right: the [Exits table](docs/workloads/telegram-signals.md#first-channel-text-grammar) already lists all five rows with their cited messages. Keeping each row's `wording` equal to the docs string fits 4.13, which will compare the code's wordings with the docs table.

### Checked against the code
- **Fixed selector:** `Row.bulk` holds one constant `BulkReference`, and `_references_of` reads it before any match. The only users are the two «all remaining pendings» rows in `rows/pendings.py`. No test reads `Row.bulk`, so changing it into a function of the match stays local.
- **Raise guard:** `_candidates` raises when an action row has empty references. The plan sets a bulk row's references per match and exempts those rows from the guard. That keeps `read`'s `assert span.references` true.
- **Fact keys:** `BulkReference` is a frozen dataclass whose tickers are a tuple, so it can serve as part of a fact key in `read`.
- **Ticker list in the match:** I prototyped the `TICKERS` slot outside the repo. With the trailing slot added, `compile_wording('Закрыл все оставшиеся лонги, КРОМЕ:' + ' ⟨TICKERS⟩')` matches 9277's whole first line.
  - Its `TICKERS` group splits into `BTC`…`AVAX` in written order.
  - «btc И eth» gives `("BTC", "ETH")`.
  - The «:» and the space join into one separator run, and the span ends at a word boundary.
- **Message texts:**
  - 8870's three tags are lone tag lines, so they never become the carried tag. The tag rows «закрыл около ноля» and «около ноля» therefore take no part. The longer 8870 wording wins in any case, and its ⟨TICKER⟩ takes «THETA».
  - The tails of 9164 and 9277 are covered by remarks already in `rows/remarks.py`. That includes «Так BTC может и до ⟨price⟩ падать», whose price slot reads «68000$».
- **Cited check:** `tests/test_profile_cited.py` takes the export ids 8734 and 8978 from the table's «Закрыл эти лонги» row. Both messages are lone tag lines, a «—» line and then the wording. `_exit("remainder")` defaults to kind `not stated` with the gap, which matches the row.

### Critical issues
None.

### Positive notes
- Building the selector from the match is the smallest change that fits the engine. It keeps the rule that a bulk action row has a selector and only it has one, and the pendings rows keep their behaviour.
- Adding the ticker list only when the pattern is compiled keeps the docs wording exact, which 4.13 depends on.
- The tests check the `BulkReference` by hand where the oracle does not compare it. They cite the rulings by heading, as the spec asks.

PLAN_REVIEW_PASS