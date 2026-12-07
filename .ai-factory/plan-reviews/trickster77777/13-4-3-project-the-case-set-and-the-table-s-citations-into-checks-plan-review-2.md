## Plan Review: 4.3 — Project the case set and the table's citations into checks

**Risk Level:** 🟢 Low. The plan is ready to implement. I re-checked every grounding claim against the files and ran the import setup it depends on. All three critical issues from the first review are fixed, and so are its four minor points.

### Context Gates
- **Roadmap — OK.** Line 4.3 is the first open line in `.ai-factory/roadmaps/trickster77777.md`; 4.2 is commit `9919579`. The plan covers the line's files, both of its guards and its test file. It follows spec 0020 (*After*, *Contact*) and the rule it extends in spec 0019 (**Shared pins**, *Checks of the profile*).
  - Later specs use what this plan builds in the way it is shaped. Spec 0021 and later fill `EXPECTED` with literals and `no_fact_at` ids. Spec 0025 compares reading-layer results through the oracle. Spec 0030 adds a check that the number of facts equals the number of results. That is why it is right for this task to let extra results pass.
- **Architecture — OK.** No file under `src/` changes, and the reference data stays out of the domain (`ARCHITECTURE.md`, Dependency Rules). `profile_expectations.py` imports nothing from `analyst.profiles`, so the literals stay independent of the profile's code, as spec 0020 *Contact* requires.
- **Rules — OK.** `RULES.md` sets no project-specific rules.

### What I checked against the files
- **Case files.**
  - There are 39 files holding 60 messages, and no message id appears twice.
  - They hold 78 results. 74 of them have `deal`; the four without it are 9001, 9025, 9046 and 9277. 15 results have no `levels`.
  - Every value is a string. Every closed value is in its `Literal` in `analyst.domain.signals.results`, including stop kind `none`. Every case message id exists in the export.
  - Message-level `authority` (8 times) and `unchecked` (11 times) appear. The plan leaves both unread, which is correct. The comment it allows for `wire_support` and `unchecked` agrees with the case-set doc's list of compared fields.
- **Test messages.**
  - 8779: entry `"706.70"`, share `"1/2"` on `size`, size `"2"`.
  - 8702: a `partial take` at 97000, share 2/3 on `position`, `not stated` with an execution-kind gap. The message also has a `take-level change` and a `stop move to breakeven` with stop kind `breakeven`. So the "second partial take" variant and the "stop=None passes" variant both work as planned.
  - 8703: a `stop set`, `breakeven` at 86230, `reply_to == 8702`.
  - 9014: a `final exit`, `market`, exit share 1 on `position`, no price.
  - 8742: a `deferred entry` with size 3.
  - 8787 and 9280 have the outcomes the plan expects.
- **Docs table.**
  - `## First channel text grammar` has 86 quoted rows: 12, 11, 21, 9, 30 and 3 across the six sections. Each row has exactly three cells and one pair of guillemets around the wording.
  - All three forms of the `Messages` cell split correctly on `export`.
  - Every cited id exists in the export, and each cited message has a line that `compile_wording` matches.
  - The voice row is unquoted, so the reader skips it.
  - The other bold lines (`**Reading the table.**`, `**Repeating wordings with no row.**`, `**Aliases.**`) contain no table rows. `**Accounting.**` is inside a bullet. The rule "take a section only from the six names" handles all of them.
- **Imports.** I added a sibling `tests/profile_oracle.py` and a test importing it in a throwaway worktree, then removed the worktree. `pyright` strict reported 0 errors, `ruff check` passed, and `pytest` passed with no config change. Ruff wants this order: `import pytest`, `from profile_oracle import …`, a blank line, then `from analyst…`.
- **Types.**
  - `Fact.gaps` is `tuple[Uncertainty, ...]`.
  - `observation.reply_to` is `int | None`, which is why the plan's `assert … is not None` is needed.
  - `Level` and `Stop` in `analyst.domain.signals` fit `CaseResult` as planned.
  - `FactStop` has no timeframe, so leaving the stop's timeframe uncompared is consistent.

### Critical Issues
None.

### Positive Notes
- **The first review's issues are all fixed:**
  - An empty tuple of facts is now a kind disagreement, with tests on 8702.
  - Identity is checked for the case and for each fact.
  - Missing list fields become `()`, and missing scalars become `None`.
  - A `no signal` or `not processed` message without a reason raises.
  - The reader takes sections only from the six names and raises when a row comes before any of them.
  - The `reply_to` narrowing is in the plan.
- **The comparison rules follow spec 0020's *Comparison* list closely:**
  - Only a fact with no partner fails; an extra result does not.
  - Cancelled roles are dropped before levels are paired.
  - The execution kind is skipped on an `execution kind` gap, and the stop on a `stop` gap.
  - A size, price or share is compared only where the fact states it.
- **Every rule gets a passing and a failing variant**, and the test data sits on case messages whose values I confirmed.
- **The registry is set up correctly:** `EXPECTED` ships empty, and its types are built only from `analyst.domain.signals` literals.

PLAN_REVIEW_PASS