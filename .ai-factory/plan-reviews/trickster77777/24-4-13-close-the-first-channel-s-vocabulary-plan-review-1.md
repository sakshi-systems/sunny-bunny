## Plan review: 4.13 — Close the first channel's vocabulary

**Verdict: needs one fix.** One step of the plan rests on a wrong assumption about the sample export. That step's assertion would fail even though the code is correct. The rest of the plan holds against the code.

**How I checked it:** I read the task spec `0030-close-the-first-channels-vocabulary.md` and the `4.13` contract line in `.ai-factory/roadmaps/trickster77777.md`. I also read the docs' **First channel text grammar** section, rulings O4 and O7 in `owner-answers.md`, `tests/profile_oracle.py`, `tests/profile_expectations.py`, the two test files the plan uses as a layout model, `profile.py`, `reading.py`, `table.py` and every file in `rows/`. Then I ran every assertion the plan proposes against the current code in a scratch script outside the repo.

### Context gates
- **Architecture:** OK. The task only adds a test under `tests/`, which is where `ARCHITECTURE.md` puts behavior tests. No product code changes.
- **Rules:** OK. `RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches `4.13` in `.ai-factory/roadmaps/trickster77777.md`, and its six test groups cover every bullet in the spec's **After → Tests** list. It cites rulings O4 and O7, as the spec's **Rulings** section asks. Phase 4 names no governing spec beyond its phase note.

### Critical issues

**1. The file/video/poll test asserts these messages have no text, but all three do.**
The step "Wordings outside the vocabulary by decision, multi-tag layouts, and non-text media", Test 5, says: "check the content: no text, with media `AbsentMedia(kind="file")`, `AbsentMedia(kind="video")` and a `Poll` respectively". `SavedExportReader` reads these messages as:
- 9281: `Content(text='📌 ТК №23 - Вступление. Что будем делать, …', media=AbsentMedia(kind='file'))`
- 9282: `Content(text='Если у вас не грузится оригинальное видео выше, …', media=AbsentMedia(kind='video'))`
- 9285: `Content(text='Сначала прослушайте аудио-сообщение выше', media=Poll(question='Нужны новые сделки по альте …', answers=('Да', 'Нет')))`

Task spec `0008-read-the-saved-export.md` already records this: "9281: `AbsentMedia("file")` with text; 9282: `AbsentMedia("video")` with text". So a `text is None` assertion fails on all three. The plan tells the implementer to treat a failing assertion as a code-vs-docs defect and not to weaken the test. That points them at a defect that doesn't exist, or worse, at a change to the reader.

It also misstates the rule being tested. The profile returns `not processed` / `outside the vocabulary` here because the text matches no row (`profile.py`: `read()` yields no facts and no outcome row matches). The no-text branch in `profile.py` is never reached for these messages.

Fix the step to:
- check that each message carries its media: `AbsentMedia(kind="file")`, `AbsentMedia(kind="video")`, and an `isinstance(..., Poll)` check. Either assert that text is present or say nothing about text, but don't assert it is absent.
- then assert `not processed` / `outside the vocabulary`;
- drop "non-text media" from the step's title, and make the rule comment say the text is unaccounted, not that the message has no text.

**2. The `profile_oracle` import list is out of Ruff's order.**
The Scaffold step lists `from profile_oracle import CaseMessage, assert_matches, read_cases, read_table, DOCS`. Ruff's isort rules (`I` is selected in `pyproject.toml`, and `order-by-type` is on by default) put constants first: `DOCS, CaseMessage, assert_matches, read_cases, read_table`. Copied as written, `uv run ruff check .` fails with I001. Either list the names in Ruff's order or say to run `ruff check --fix` on the new file.

### What I confirmed
- All 60 case messages match the oracle, and every signal case yields exactly as many facts as it has results.
- The five family tuples plus `OUTCOME_ROWS` contain only `action`, `qualifier` and `outcome` rows, and `REMARK_ROWS` contains only `remark` rows. Their 86 wordings equal the 86 rows `read_table()` returns, as sorted lists.
- Exactly one docs line starts with `- **Listed remarks.**`. The regex `«([^«»]*)»` pulls 50 wordings from it, equal in order to `REMARK_ROWS`.
- `set(EXPECTED)` equals the table rows that cite export messages.
- 8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143, 8971, 9085, 9238, 8856, 8885, 8891, 8951, 8712 and 9202 all yield `not processed` / `outside the vocabulary`. Their texts contain the wordings the plan names, so the plan's case-blind, е/ё-blind containment check works.
- 8803 is a case message with two results. The profile yields two `pending cancel` facts with `TagReference`s for `zec_l_10` then `trx_l_9`.
- `AbsentMedia` and `Poll` are exported from `analyst.domain.channel`, and `AbsentMedia.kind` accepts `"file"` and `"video"`.

### Positive notes
- The plan adds a fact-count check to the case run. That closes a real gap: the oracle's pairing catches extra facts but not missing ones.
- It compares sorted lists instead of sets, so a duplicated row also fails.
- It takes the code's rows from the public per-family tuples rather than the private `reading._ROWS`.
- The containment check on the «у финального тейка» and «готово» messages stops a wrong message id from passing silently.
- The 'Listed remarks' reader fails loudly if the docs line is missing or appears twice.