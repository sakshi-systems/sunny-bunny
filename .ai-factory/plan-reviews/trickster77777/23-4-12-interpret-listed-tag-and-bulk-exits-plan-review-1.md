## Plan review: Interpret listed-tag and bulk exits

**Risk level:** 🟢 Low. The plan is not passed because of one small gap in the ticker-list split.

I checked the plan against the code and the corpus, then ran a prototype of it in a scratch copy outside the repo:
- **Reading:** all four messages read as the plan and spec expect, and all are fully accounted.
  - 8870 gives three `final exit` facts (`zro_l_2`, `super_l_7`, `theta_l_4`), kind `market`, on base `position`.
  - 9164 gives twelve `final exit` facts in the listed order, on base `remainder`, with the gap.
  - 9277 gives one `bulk exit` with tickers `BTC`…`AVAX` and direction `long`.
  - 9025 gives the same with `ICP`.
  - The hand-built «…КРОМЕ: btc и eth» reads `("BTC", "ETH")`.
- **Tests:** the whole existing suite passes (359 tests), with the new literal added to `tests/profile_expectations.py`. That includes the pendings tests (9001, 9046) and the new cited check for «Закрыл эти лонги» at 8734 and 8978.
- **Pyright:** reports no errors.

### Context gates
- **Architecture** (`.ai-factory/ARCHITECTURE.md`): nothing about row or bulk machinery that the plan conflicts with. OK.
- **Rules** (`.ai-factory/RULES.md`): it sets no project-specific rules. OK.
- **Roadmap:** task 4.12 in `.ai-factory/roadmaps/trickster77777.md` names spec 0029. The plan covers every row, test, literal and ruling in that spec. Its Docs: no setting is right, because the [Exits table](docs/workloads/telegram-signals.md#first-channel-text-grammar) already lists all five rows (`docs/workloads/telegram-signals.md`). OK.

### Verified assumptions
- `Row.bulk` is fixed in advance, and `_references_of` reads it before any match. So a selector built from the match needs the change the plan describes. Only the two «all remaining pendings» rows in `rows/pendings.py` use `bulk`, and no test refers to `Row.bulk`.
- `_line_accounted` would reject the «и» in 9277's ticker list if the list sat outside a match. Clause commas inside a span are protected, so once the row's pattern covers the list, the line is accounted.
- The remarks for the tails of 9164 and 9277 are in `rows/remarks.py`, and the «—» line counts as symbols only.
- A lone tag line never sets the carried tag. So the tag rows «закрыл около ноля» and «около ноля» take no part in 8870, and the longer wording wins anyway.
- The oracle does not compare bulk references, so checking the `BulkReference` by hand is needed.
- `read_cases()` keys cases by message id, so `cases[8870]` resolves to `zro_l_2__super_l_7__theta_l_4.json`.
- The engine selects tickers by exact spelling, and its tickers are uppercase. So uppercasing the tickers and stating direction `long` are both needed.

### Critical issues
None.

### Minor issues
1. **The ticker split must ignore case, as the pattern does.**
   - **Where:** the "Let a row's pattern take a trailing ticker list" step, in `src/analyst/profiles/traders_team/table.py`.
   - **Problem:** the plan says the `TICKERS` slot also matches «И», because `compile_wording` compiles with `re.IGNORECASE`. But the `tickers(slots)` helper is only said to split "on commas and the word «и»".
   - **What goes wrong:** if the split is case-sensitive, «КРОМЕ: BTC И ETH» still matches the row and is fully accounted. But the helper returns one ticker, `"BTC И ETH"`. The engine then excepts nothing and also closes the BTC and ETH longs, with no error.
   - **Fix:** say the helper splits case-blind, for example `re.split(r"\s*,\s*|\s+и\s+", value, flags=re.IGNORECASE)`. Then extend the hand-built test so it also covers capital «И», e.g. «…КРОМЕ: btc И eth» reads `("BTC", "ETH")`.

### Positive notes
- The selector built per match is a small, local change. It stays inside the `Row` and `_candidates` code, keeps the pendings rows working unchanged, and keeps the check that a bulk action row has a selector and only it has one.
- Adding the ticker list only when the pattern is compiled keeps `wording` exactly equal to the docs string, which 4.13 relies on.
- The tests cover the spec's cases, assert the bulk reference by hand where the oracle is blind, and cite the right rulings by heading.