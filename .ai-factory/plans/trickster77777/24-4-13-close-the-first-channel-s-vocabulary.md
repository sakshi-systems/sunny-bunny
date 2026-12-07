# Plan: 4.13 — Close the first channel's vocabulary

## Context
This task adds one test file, `tests/test_profile_vocabulary.py`. It checks the profile as a whole:
- every case-set message runs through `TradersTeamProfile` and is compared with the oracle;
- the code's row wordings equal the docs table, and the remark wordings equal the listed remarks;
- the keys of `EXPECTED` equal the table rows that cite export messages;
- every message the docs place outside the vocabulary by decision gives `not processed` / `outside the vocabulary`.

I checked every proposed assertion against the current code, and all of them hold, so no production code changes.

Messages 9281, 9282 and 9285 have both text and media:
- 9281: an `AbsentMedia("file")`;
- 9282: an `AbsentMedia("video")`;
- 9285: a `Poll`.

The profile rejects them because their text matches no row, not because they have no text. If an assertion fails during implementation, treat it as a disagreement between the code and the docs, not as a reason to weaken the test.

## Settings
- Testing: yes (the task's deliverable is a test file)
- Logging: minimal
- Docs: no

## Tasks

### Profile-wide vocabulary test

- [ ] **Scaffold `tests/test_profile_vocabulary.py` with shared fixtures**
  Files: `tests/test_profile_vocabulary.py`
  Follow the layout of `tests/test_profile_exits.py` and `tests/test_profile_cited.py`:
  - `SAMPLE = Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"`.
  - A `sample` fixture with module scope: `{item.message_id: item for item in SavedExportReader(SAMPLE).observations()}`.
  - One module-level `PROFILE = TradersTeamProfile()`.
  - A helper `outcome_of(observation) -> Outcome` that calls `PROFILE.interpret` and asserts the result is an `Outcome`.

  Imports, in Ruff's isort order (constants first):
  - `from profile_expectations import EXPECTED`
  - `from profile_oracle import DOCS, assert_matches, read_cases, read_table`. Add `CaseMessage` after `DOCS` only if a type annotation uses it.

  Take the code's rows from the public tuples of each family, not from the private `reading._ROWS`:
  - `ANNOUNCEMENT_ROWS`, `PENDING_ROWS`, `TAKE_ROWS`, `STOP_ROWS`, `EXIT_ROWS` and `REMARK_ROWS` from `analyst.profiles.traders_team.rows.*`;
  - `OUTCOME_ROWS` from `rows.outcomes`.

  Take `AbsentMedia`, `Poll` and `TagReference` from `analyst.domain.channel`.

  The file must type-check under strict Pyright and pass Ruff. If the import order is in doubt, run `uv run ruff check --fix tests/test_profile_vocabulary.py`.

  Each test carries a short comment citing the rule it pins. That is either the docs section or an owner ruling in `reference/telegram-signals/owner-answers.md`: «O4 — Vocabulary absent from the sample» or «O7 — Bulk exits». No comment cites a roadmap, a plan or an `.ai-factory/` path.

- [ ] **Every case message through the profile against the oracle** (depends on Scaffold)
  Files: `tests/test_profile_vocabulary.py`
  - Compute `CASES = read_cases()` at module level and parametrize over `sorted(CASES)`, so each message id is its own test id.
  - For each case, call `PROFILE.interpret(sample[id])`.
  - Outcome case (`case.outcome != "signal"`): assert the result is an `Outcome` with `kind == case.outcome` and `reason == case.reason`.
  - Signal case: assert the result is a tuple and `len(result) == len(case.results)`. The oracle's pairing catches extra facts but not missing ones.
  - In both cases, call `assert_matches(sample[id], result, case)`.
  - Rule comment: the case set's compared fields, and Result contract (Marks).

- [ ] **Code row wordings equal the docs table and the listed remarks** (depends on Scaffold)
  Files: `tests/test_profile_vocabulary.py`
  - **Test 1:** take the wordings of the five action-family tuples plus `OUTCOME_ROWS`. Assert:
    - every row there has role `action`, `qualifier` or `outcome`;
    - every `REMARK_ROWS` row has role `remark`;
    - `sorted(wordings) == sorted(row.wording for row in read_table())`. Sorted lists, unlike sets, also catch a duplicated row.
  - **Test 2:** add a local `listed_remarks()` reader that:
    - reads `DOCS`;
    - finds the single line starting with `- **Listed remarks.**`, raising `AssertionError` if there is none or more than one;
    - returns `tuple(re.findall(r"«([^«»]*)»", line))`.

    Then assert `sorted(row.wording for row in REMARK_ROWS) == sorted(listed_remarks())`.
  - Rule comment: First channel text grammar ("a closed set of wordings") and the listed remarks' "and nothing else".

- [ ] **`EXPECTED` literals equal the table's export-citing rows** (depends on Scaffold)
  Files: `tests/test_profile_vocabulary.py`
  - Assert `set(EXPECTED) == {row.wording for row in read_table() if row.export_ids}`.
  - On failure, the message names both differences: the missing wordings and the extra ones.

- [ ] **Wordings outside the vocabulary by decision, multi-tag layouts, and the file, video and poll** (depends on Scaffold)
  Files: `tests/test_profile_vocabulary.py`
  - **Test 1, «убрал отложку»:** parametrize over 8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143 and 8971. Assert `outcome_of(...)` has `kind == "not processed"` and `reason == "outside the vocabulary"`. Comment: the docs' «убрал отложку» decision, and O4.
  - **Test 2, «у финального тейка» and «готово»:** parametrize over (9085, «у финального тейка»), (9238, «у финального тейка»), (8856, «готово»), (8885, «готово»), (8891, «готово») and (8951, «готово»).
    - First assert the message's text contains its wording, ignoring case, with «ё» read as «е». A wrong message id then cannot pass silently.
    - Then make the same `not processed` / `outside the vocabulary` assertion.
  - **Test 3, multi-tag layouts:** parametrize over 8712 and 9202 and make the same assertion.
  - **Test 4, message 8803:**
    - the result is a tuple of exactly two `pending cancel` facts;
    - their references are `TagReference`s with tags `zec_l_10`, then `trx_l_9`;
    - `assert_matches` passes against `read_cases()[8803]`.
  - **Test 5, file, video and poll:** parametrize over 9281, 9282 and 9285.
    - First assert each message carries its media: `AbsentMedia(kind="file")` for 9281, `AbsentMedia(kind="video")` for 9282, and an `isinstance(..., Poll)` check for 9285.
    - Make no assertion that the text is absent.
    - Then assert `not processed` / `outside the vocabulary`.
  - Rule comment for Tests 3–5: O4 and O7. A message whose text no row accounts for is not processed.

- [ ] **Run the gates** (depends on all tasks above)
  Files: none
  - Run `uv run pytest tests/test_profile_vocabulary.py`, then the full `uv run pytest`, `uv run pyright` and `uv run ruff check .`.
  - All must pass with no file under `src/` changed.
  - If an assertion fails, report it as a disagreement between the code and the docs.