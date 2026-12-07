I added `tests/test_profile_vocabulary.py`. The new file's 84 tests pass, and so do the full suite (449 tests), `uv run pyright` and `uv run ruff check .`. No file under `src/` changed. The only change is the new test file; the other untracked files in `git status` are plan artifacts under `.ai-factory/`.

- **Case messages:** each case message is its own test. It runs through `TradersTeamProfile` and is compared with the oracle. An outcome case also checks `kind` and `reason`, and a signal case checks the number of facts.
- **Row wordings:** the five action-family tuples plus `OUTCOME_ROWS` equal the docs table, compared as sorted lists so a duplicated row fails. `REMARK_ROWS` equals the «…» wordings on the single `- **Listed remarks.**` docs line.
- **`EXPECTED` keys:** they equal the table rows that cite export messages. A failure names both the missing and the extra wordings.
- **Outside the vocabulary:**
  - The «убрал отложку» messages, the «у финального тейка» and «готово» messages, the layouts 8712 and 9202, and the file, video and poll messages (9281, 9282, 9285) all give `not processed` / `outside the vocabulary`. For the «у финального тейка» and «готово» messages, the text is first checked to contain the wording.
  - Message 8803 gives two `pending cancel` facts with tags `zec_l_10`, then `trx_l_9`, and matches its case.
  - 9281 and 9282 are checked to carry `AbsentMedia("file")` and `AbsentMedia("video")`, and 9285 a `Poll`.

I took the `AbsentMedia`, `Poll`, `TagReference` and `MessageObservation` imports from `analyst.domain.channel`, as the plan said. The row tuples come from `analyst.profiles.traders_team.rows.*`, as the plan said.

Every assertion held against the current code, so I found no disagreement between the code and the docs.

DEVIATION: the plan said to put each rule in a comment and add `CaseMessage` after `DOCS` only if an annotation uses it / the file showed no annotation uses `CaseMessage` / I did not import it.