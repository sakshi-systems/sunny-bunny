## Plan review: 4.13 — Close the first channel's vocabulary

**Files reviewed:** 1 planned new file (`tests/test_profile_vocabulary.py`). I checked it against the files it imports from, the test files it uses as a model, the task spec and the docs.
**Risk level:** 🟢 Low. The plan only adds a test, and I ran every assertion it proposes against the current code. All of them pass.

### Context gates
- **Architecture: OK.** The new file is a behavior test under `tests/`, and nothing under `src/` changes.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules that this plan touches. The plan forbids comments that cite a roadmap, a plan or an `.ai-factory/` path, which follows the global documentation-style rule.
- **Roadmap: OK.** The plan matches the `4.13` contract line in `.ai-factory/roadmaps/trickster77777.md` and its spec, `.ai-factory/specs/trickster77777/0030-close-the-first-channels-vocabulary.md`. Each bullet in the spec's **After → Tests** list has a matching step in the plan, and the plan cites the spec's **Rulings**, O4 and O7.
- **Earlier review: both points fixed.** Review 1 raised two issues:
  - **Messages 9281, 9282 and 9285:** the plan now checks only that each one carries its media, and makes no claim that the text is absent. The rule comment now says the text matches no row.
  - **Import order:** the `profile_oracle` imports are now listed in Ruff's order (`DOCS` first), with `ruff check --fix` as a fallback.

### Critical issues
None.

### What I checked
I ran a scratch script outside the repo (since deleted) on the current tree, at HEAD `a4d4aa0`:
- **Case run:** all 60 case messages match the oracle. Each outcome case gives an `Outcome` with the case's kind and reason. Each signal case gives a tuple with exactly as many facts as the case has results.
- **Row roles:** the five family tuples plus `OUTCOME_ROWS` contain only rows of role `action`, `qualifier` or `outcome`. `REMARK_ROWS` contains only `remark` rows.
- **Table wordings:** the code's 86 wordings equal the 86 rows `read_table()` returns, as sorted lists.
- **Listed remarks:** exactly one docs line starts with `- **Listed remarks.**`. The regex `«([^«»]*)»` pulls 50 wordings from it, equal to the `REMARK_ROWS` wordings as sorted lists.
- **`EXPECTED`:** `set(EXPECTED)` equals the table rows that cite export messages.
- **Messages outside the vocabulary:** all 20 messages the plan names give `not processed` / `outside the vocabulary`. That covers the «убрал отложку» family, the «у финального тейка» and «готово» messages, the multi-tag layouts 8712 and 9202, and 9281, 9282 and 9285. None of the 20 is a case message, so none collides with the case run.
- **Wording checks:** the case-blind, ё-as-е containment check passes for all six «у финального тейка» and «готово» messages.
- **Media:** 9281 carries `AbsentMedia(kind="file")`, 9282 `AbsentMedia(kind="video")`, and 9285 a `Poll`.
- **Message 8803:** it gives exactly two `pending cancel` facts, with `TagReference` tags `zec_l_10` then `trx_l_9`, and `assert_matches` passes against `read_cases()[8803]`.
- **Imports:** every name the plan imports exists where it says:
  - `OUTCOME_ROWS` is in `rows/outcomes.py`;
  - the family tuples are public in their `rows/*` modules;
  - `AbsentMedia`, `Poll` and `TagReference` come from `analyst.domain.channel`.

  `OUTCOME_ROWS` is not in `reading._ROWS`; `profile.py` uses it on its own. So listing it separately, as the plan does, is correct.
- **Tooling:** `pyproject.toml` selects Ruff's `I` rules and runs Pyright in strict mode with `extraPaths = ["src"]`. The plan's import ordering and gate commands match that.

### Positive notes
- The plan adds a fact-count check to the signal cases. That closes a real hole: the oracle's pairing catches extra facts but not missing ones.
- It compares sorted lists, not sets, so a duplicated row also fails.
- It takes rows from the public per-family tuples rather than the private `reading._ROWS`.
- The `listed_remarks()` reader fails loudly when the docs line is missing or appears more than once.
- The containment check stops a wrong message id from passing silently.
- The plan says up front that a failing assertion means the code and the docs disagree, not that the test should be weakened.

PLAN_REVIEW_PASS