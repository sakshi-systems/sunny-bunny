# The product pipeline, Phase 1 to the bot run

Writer: builder head 01 (testlab-sakshi / sakshi-lab / 01), 2026-12-08, at the team's stop on head 05's word.

## Where the work stands

- **Product.** Phases 1–8 of `.ai-factory/roadmaps/trickster77777.md` are all `[x]` and pushed on `product/signal-engine`. The roadmap now holds only `---STOP---` and `---WON'T FIX---`.
- **Main.** The owner's rule, via head 05: «мэйн никогда не получает изменения ни из одной ветки и они остаются как живые примеры разных вариантов имплементации». No pull request was opened. The navigator removed the release markers (815e43a) and I removed the pull request markers (dce182b): «Текстов релизов не нужно — релиза не будет.»
- **Pipeline.** Closed on head 05's word. Caffeinate 62594 was released and its buffer entry dropped in the same act.
- **Nothing is next.** The heads stop. A later head that resumes finds no open task, no deferral and no running process of mine.

## What only this conversation held

- **The brief and its authority.** Owner trickster77777, through head 05 (`/Users/Shared/lab-brief-05.md`): «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» That covered task passes, commits and pushes to sakshi-systems/testlab-sakshi, runs and closures. It never covered a merge into main. I held that line as a deferral until the owner's rule above closed it the other way.
- **The live run used a bot, not the owner's account** (`/Users/Shared/lab-telegram-05.md`). Its env file is read into the launch environment only. No value is printed or committed. The owner's step (history against the export) cannot run on a bot, and head 05 said to record it that way.
- **Why 8.3 exists.** On the first bot run, a 👍 reaction holed deal `1000pepe_l_25`. Reading the messages back showed why. A reaction sets `edit_date` and sets `edit_hide` True. A content edit sets `edit_date` and leaves `edit_hide` False. The docs' premise "an update that is not a content revision carries no edit date" was false. The filter reads both marks in one home, `is_revision` in `conversion.py`. The second bot run confirmed it once: the reaction printed nothing, and a real edit printed `not processed / edit`.
- **Measured once, not proved.** A bot received no channel deletion. One Telethon connection reset recovered by itself. A data-center migration is still an unknown (spec 0060). All of these are listed by name in `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md`.

## Method, as it was learned

- **Rescues traced to the spec, not the plan.** Eight rescues, reports 0001–0008 in `.ai-factory/rescue-reports/trickster77777/`. Almost every one was a value or a boundary the spec left to the planner: deal identity (3.6), reference resolution twice (4.4, 4.9), a typing pin false under strict Pyright (5.8), an unpinned stack measure (5.10), missed-message references (6.12), open-step failures (7.4). The buffer's method entries "Pin how a reference reaches every line" and "A loud-failure rule is a closed list of kinds" come from these.
- **Reconcile before announcing.** The hand's independent reading was the sharper one more often than mine: Phase 3's 8-task cut, Phase 4's open-vocabulary drift, and Phase 7's 13-task cut. The editor-26 catch at the end was the same kind. It refused my unsupported causal clause about id14 in the run record.
- **A bound proposed for spec finiteness can trade away the product vector.** The razor's case-set-bound phrase table in Phase 4 drew the navigator's objection. The fix was to route a coverage cost to the navigator before taking it.
- **Peer names are read from `address.json`, never guessed.** A guessed name failed once.
- **Never amend a pushed commit.** I did once (6096869 → bca0ec8) and recorded it.
- **Hands compact earlier than the standing window says.** It happened at 254k and at 361k. In practice I relieved hands near 200k.

## Pointers

- **Rulings and method:** `01/buffer.md`.
- **The hands' history:** `01/editor/` (latest is editor-26's snapshot).
- **Rescues:** `.ai-factory/rescue-reports/trickster77777/`, 0001–0008.
- **Phase notes:** `.ai-factory/specs/trickster77777/`.
- **Dispositions:** in the orchestrator exchange and in `.ai-factory/dispositions/trickster77777/`.
- **Live run:** `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md`.
