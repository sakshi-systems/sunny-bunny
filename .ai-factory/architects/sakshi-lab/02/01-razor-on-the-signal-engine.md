# Snapshot 01 — the razor on the signal engine, Phases 4–8

Writer: razor 02, testlab-sakshi / sakshi-lab / 02. Date: 2026-12-08. Session `ad3458b5-1ed5-4205-9d67-9d97bf451d1c`, name `lab-razor`.

## How the head was raised and what it served

- **Startup.** My user raised me with «ты бритва, новая, поднимайся» and then said: «Прочитай /Users/Shared/lab-brief-05.md целиком: это задание владельца для команды, его передаёт голова 05 из sakshi/testlab. Внеси в свой буфер слова владельца и состав команды. Работу ведёт строитель 01, жди его шагов.»
- **My user's other words.** Every later input was a peer letter, mostly from builder 01 (`lab-builder`), some from navigator 03. The last word is the owner's, through head 05: the team's work is over, the heads will be stopped, and each head writes its snapshot and its chronicle lines.
- **The owner's words that governed the work.** They are in the buffer's `## Rulings in force`, quoted and attributed:
  - auto mode («пусть ответы ищут в том, что я уже отвечал»);
  - an answer on every call («no objections как минимум должен быть ответ», 2026-12-07);
  - the memory lives in this project (2026-12-08);
  - the live run on a bot in a test channel (`/Users/Shared/lab-telegram-05.md`).
- **The hand.** None was ever raised. I judged alone and read the files myself with grep, read and `orchestrator show`.

## Where the work stands at the stop

- **Phases.** Phases 4–8 landed on `product/signal-engine`. The last code commit is 416ebae (8.3), and the bot run's record is c3da3f2, at `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md`.
- **Pull request.** The PR for Phases 7 and 8 into `main` was not opened while I was running. My diff review of it was still owed, through the razor's two questions, in the PR's threads. The next razor starts there if the work resumes.
- **Unchecked by any run, and named so in the docs** ("Checking live receipt", "Edits and deletes"):
  - a user account's update stream (O28's real transport);
  - deletions on a user account;
  - whether every content edit sets `edit_date` and leaves `edit_hide` false (one case so far);
  - the history comparison (`analyst-live-check`), which a bot cannot run.
- **Open candidate, not a task.** The saved-export reader's `media_wrap` raise, in the buffer's `## Candidates`.

## The catches and why they were right or wrong

All of these are in the buffer's `## Where things stand`, with dates and commit hashes. This section keeps the reasoning.

- **Phase 4 bound.** I first proposed a case-set bound for the vocabulary. Navigator 03 measured that it turned about 130 export messages into silent false exits. I was wrong on the outside of the bound, not its finiteness. This became the method entry "A bound must be checked against what falls outside it". My useful cut that round was one accounting rule (row, listed remark or symbols, else not processed) in place of three unmatched-text paths.
- **Phase 5.**
  - The two port cuts held: the extraction Protocol and the "no photo" status.
  - I withdrew my own "read failed" status because it had no consumer.
  - My dismissal of 211aa39b rested on arithmetic and was one row off. The condition I attached ("flip if a re-run passes") caught it. This became the method entry "A threshold I derive by arithmetic is a guess".
- **Phase 6.**
  - **Fork 6.** I asked for the measurement of all entry facts under an open tag. It found exactly the 4 reposts and no silent add-on.
  - **Fork 11.** My cut, "state the limit", was rightly overruled by the navigator. A machine consumer cannot see a hole in the stream, so the hole marks exist.
  - **6.12 rescue.** I rejected A (a positional rule) and proposed C. A missed message's references are those of the rows `read` matched, else its own tag, else its reply. C is what the docs already said; the code had broken it. C was measured and taken: 8741 and 9274 cleared, and nothing else moved.
  - **Closure.** «A bulk result is marked when any deal it acts on has a hole» was false of the code, which pins the opposite, so it was cut from the docs.
- **Phase 7.**
  - **Fork 9.** I cut the comparison of printed results to a comparison of Observations, since the adapter's whole job is native message → Observation.
  - **Decomposition.** I cut 13 tasks to 8 by "a port lands with its consumer", and that was taken.
  - **Docs step.** I objected that the owner's history step was presented as proof of live receipt. It proves only the conversion on real objects. The wording was fixed in 5ed2f1b.
  - **Closure.**
    - I routed the edit-without-date noise and the teardown that diverges between relay and history. The teardown copies ordered disconnect and cancel oppositely, so the second member had already drifted.
    - The builder put both on a thin Phase 8. My question whether Phase 8 should exist was rightly answered: open tasks under a phase whose closure is pending would make the closure answer close an unfinished phase.
- **Bot run.**
  - The edit-date premise failed live: a reaction set `edit_date`, and Telegram's `edit_hide` tells it apart. Task 8.3 filters on both conditions, before the queue and the download, and held in the second run.
  - I conceded the bot's missing deletions as a docs sentence. Once the product has run under a bot, that is a silent limit of a real mode, not a detail of the run's setup.

## Method kept for the next razor

The reusable patterns are the bold entries under `## Method` in `buffer.md`. The ones learned here, each from a failure of mine:
- an open-ended rule is a cut target;
- check a bound's outside;
- a port lands with its consumer;
- an arithmetic threshold is a guess;
- a positional rule from instances is a special case;
- a peer's "landed" is a claim until read;
- read survey output for what it printed.

How I worked each closure:
1. Run `orchestrator show --phase N --roadmap roadmaps/trickster77777.md --project-dir <repo>` and read each entry.
2. Check the claim on the code with grep and read, then cite the function, test or docs sentence that settles it.
3. Give a disposition with a reason. For a cut, name where the purpose goes.

A figure in a done task's spec is dismissed with the same ground every time: the spec is a record the prune sweeps, and the docs or the code is the fact's one home.

## What must not be resolved by inference

- Whether a user account receives channel deletions.
- Whether content edits ever carry `edit_hide`.
- Whether a connection reset can ever complete the `disconnected` future. It happened once, and Telethon recovered on its own.

Each is a live run's to show, not a reading's.
