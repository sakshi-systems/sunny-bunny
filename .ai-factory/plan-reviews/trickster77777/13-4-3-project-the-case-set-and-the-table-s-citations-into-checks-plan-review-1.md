## Plan Review: 4.3 — Project the case set and the table's citations into checks

**Risk Level:** 🟡 Medium. The structure is sound and nearly every grounding claim holds. One oracle rule can let a wrong result pass without any signal, and that needs fixing before the family tasks depend on the oracle.

### Context Gates
- **Roadmap:** OK. The plan matches the open seam line 4.3 in `.ai-factory/roadmaps/trickster77777.md`: same files, the guard "a fact with no partner fails" and the guard "every cited id exists in the export". It follows spec 0020 and the rule it extends in 0019 (*Checks of the profile*, **Shared pins**).
- **Architecture:** OK. The work is test-side only, and the reference data stays out of `src/`. `profile_expectations.py` imports nothing from `analyst.profiles`, so it stays independent of the profile's rows.
- **Rules:** OK. `RULES.md` sets no project-specific rules.

### What I checked against the files
- **Case files:** 39 files with 60 messages, and no message id appears twice. 52 messages are `signal`, 5 are `no signal` and 3 are `not processed`. Every value is a string. The results with no `deal` are exactly 9001, 9025, 9046 and 9277. Every case id exists in the export.
- **Docs table:** 86 quoted rows across the six sections (12, 11, 21, 9, 30, 3). Every cited case id and export id exists in the export, and each one has a line matching `compile_wording`. Splitting the `Messages` cell on `export` gives the right lists for all three cell forms. No export id after `export` is also a case id.
- **Test messages:**
  - 8779 has entry `"706.70"`, share `"1/2"` on `size`, and size `"2"`.
  - 8702 has a partial take at 97000, share 2/3 on `position`, `not stated`, with an execution-kind gap.
  - 9014 is a final exit with `market` and share 1 on `position`, with no price.
  - 8742 has size 3.
  - 8703 is a stop set, `breakeven`, level 86230, and its `reply_to` is 8702.
  - 8787 and 9280 match their outcomes.
- **Imports:** I ran Pyright strict and Ruff on a copy of the tree with a sibling `tests/` module import. Both pass, so the `extraPaths` fallback won't be needed. Ruff puts `profile_oracle` in the third-party group: `import pytest` / `from profile_oracle import …`, a blank line, then `from analyst…`.
- `Fact.gaps` is `tuple[Uncertainty, ...]`, so "the gaps list element X" means `any(g.element == X for g in fact.gaps)`. `TagReference.tag` has no `#`, so it compares directly with a case's `deal`.

### Critical Issues

1. **An empty tuple of facts passes every signal case.**
   - **Problem:** The plan's rules say only a fact with no partner fails, and extra results don't. So `mismatches(obs, (), case)` returns nothing for any `signal` case. It's also unclear whether `()` counts as "facts" against a `no signal` / `not processed` case.
   - **Why it matters now:** Spec 0019 (**Shared pins**, *Protocol*) says the tuple is never empty, because a message with no fact returns the `Outcome`. But spec 0021 has the family tasks check most messages at the reading layer, and `read(observation)` *can* be empty. For example, 8723 has no pin, so `read` gives nothing. If a reading-layer test hands an empty `read` result for a signal message to the oracle, it passes with no signal. That is exactly the kind of failure the oracle exists to catch.
   - **Fix:** Under **Outcome vs signal**, add that an empty tuple is a kind disagreement against every case: one mismatch, such as "no fact where the case has a signal". Add a passing and a failing test for it in `tests/test_profile_oracle.py`, for example `()` against 8702.

2. **`wire_support` and `unchecked` are called "explaining fields".**
   - **Problem:** *What a case records* in `docs/workloads/telegram-signals-case-set.md` lists the causes of wire support and the unchecked marker as **compared** fields. Its explaining fields are only the case name, `origin`, `action_classes` and the authority fields (`element`, `kind`, `ref`, flag, `basis`).
   - **What to keep:** Skipping them in a fact oracle is right. A `Fact` has no wire support, which the output adapter adds, and `unchecked` marks a message rather than a fact.
   - **Fix:** Change the plan's reason so the implementer doesn't write a code comment that contradicts the case-set doc. For example: "not read: a fact carries no wire support, and `unchecked` marks the message, not a fact."

3. **"A missing key becomes `None`" is wrong for list fields.**
   - **Problem:** 15 results have no `levels`, and `CaseResult.levels` and `uncertainty` are tuples.
   - **Fix:** State that a missing `levels` or `marks.uncertainty` becomes `()`, and only a missing scalar (`deal`, `price`, `share`, `share_base`, `execution_kind`, `stop`, `stop.level`, `stop.timeframe`, `size`) becomes `None`.

### Minor points
- **Mismatched ids pass silently.** `mismatches` never checks that `observation.message_id == case.message_id`, or that each fact's `message_id` matches. A test that passes the wrong case for an observation, such as a fixture lookup typo, would still compare and could pass. One extra mismatch line for an id disagreement would close this cheaply.
- **No `reason_category`.** `read_cases` should also raise when a `no signal` / `not processed` message has no `reason_category`. Today only a signal message with no results is guarded.
- **`reply_to` type.** `observation.reply_to` is `int | None`, so test 7 needs `assert obs.reply_to is not None` before `ReplyReference(obs.reply_to)` to pass Pyright strict.
- **Bold lines that aren't sections.** The section is tracked from bold lines, but the grammar section has other bold lines (`**Reading the table.**`, `**Accounting.**`, `**Repeating wordings with no row.**`, `**Aliases.**`). Have the reader take a section name only from the six named headers, and raise if a quoted table row comes before one of them. Otherwise a layout edit could misfile rows without any error.

### Positive Notes
- The grounding is accurate and specific: the `deal`-less bulk results, the voice row that isn't quoted, all three `Messages` cell forms, and the case and export id lists not overlapping.
- The registry is kept independent of the profile's rows, as the spec's *Contact* requires.
- Values compare by number (`Decimal` / `Fraction`), as the case-set doc requires.
- Every rule gets both a passing and a failing variant.