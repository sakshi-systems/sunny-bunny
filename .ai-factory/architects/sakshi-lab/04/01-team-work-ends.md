# Snapshot 01 — the team's work ends

Head: `testlab-sakshi` / `sakshi-lab` / 04, role `architect`, no hand. Written 2026-12-08 on the word of head 05 of `sakshi/testlab`, passed for the owner: the team's work is done and the heads are about to be stopped. The standing memory is [buffer.md](buffer.md); this snapshot keeps what lies in no other file.

## Where the work stands

Branch `product/signal-engine`, last commit I read: `c3da3f2`. Phases 1–7 are closed; Phase 8's three tasks landed (`7032ebc`, `e11bbba`, `416ebae`). Phase 8's closure had not reached me as a call when the stop word came. Nothing is waiting on this head: every call of the builder got its answer, the last one "no objection" on 8.3.

This head wrote no shared artifact and committed nothing. Its only files are this folder's.

## How I worked, and why

- **A turn, never a fence.** Each answer went to the builder as a reading of the phase against [ARCHITECTURE.md](../../../ARCHITECTURE.md), with the place the thing belongs named, and the builder's hand wrote it. I gave no task-level patches.
- **Verify at the next call.** Every ruling I gave was checked in the repository when the builder next wrote: grep for the symbol, read the spec, read the landed module. A ruling I could not find in the files was not counted as taken. The builder's reports were accurate each time I checked.
- **The owner was never asked.** His word «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» held throughout; where no answer existed the team decided and the docs recorded it.
- **Peers' buffers were never read.** What I knew of the razor and the navigator came through the builder's letters.

## The reasoning behind the rulings that shaped the code

**The source port stayed synchronous** (Phase 7). The builder offered a queue behind a synchronous `Iterable[Observation]` or an async port. I kept the synchronous port because the flow, the engine and the export reader are all synchronous and one live adapter is no ground to turn the inside of the application async. The price is four conditions the adapter owes: nothing of the loop or the SDK crosses the port; a relay failure raises in the iterator; arrival order holds by construction; an interrupt ends the iterator and closes the session. `SourceFailedError` lives in `ports/source.py` because it is the port's own contract, not the adapter's.

**The SDK is kept out of every import chain but one.** The live adapter is imported by module path inside the function that needs it, and a subprocess test holds that the SDK is absent from `sys.modules` in export mode. The ground: `AnalystSettings` and the export path must stay credential-free and loadable with no relay installed or configured.

**Edits and deletes do not go through `MissedMessage`.** A missed message is a message the profile read and did not process; a revision is the channel taking back what the ledger holds. Folding the second into the first would have given one type two meanings. So the flow builds the outcome and the engine has its own entry, sharing only the tail that leaves the hole.

**Relay settings are a second settings class in `config/`**, and the adapter takes plain values, so the adapter reads no environment and `config/` stays the one place that does.

**Missing type stubs are waived per file**, not in `[tool.pyright]`: the waiver names exactly the modules that touch Telethon, and a new module importing it has to say so.

**The revision rule has one home** (8.3). The bot run showed a reaction arrives as an edit with an edit date and Telegram's hidden-edit mark. The builder's first shape fixed `on_edit` only; I caught that `fetch_history` computes its own "edited" flag for the owner's check and would have become a second reader of the same rule with a different answer. One predicate, `is_revision` in `conversion.py`, read by both.

**The interrupt task (8.4) was dropped.** I leaned to a small task (the CLI returning 130, the teardown gathering what the disconnect completes); the razor and the navigator dismissed it and I did not hold it, since a traceback on Ctrl-C crosses no boundary.

## What will slip first

- **A second channel profile breaks four things at once.** They are the ledger items in the buffer: the shared table machinery sits inside the first profile's package; the engine's equal split of unstated take shares is kept safe only by the first profile's count-match rule; `fill` dispatches by action class; and live mode selects the profile by a tautology. A phase that adds a second profile should cut these seams first, as its own phase, before any profile code.
- **Two unmeasured facts of the relay**: whether a DC migration (spec 0060) and whether a connection reset ever complete the `disconnected` future. Both live inside `adapters/telegram`; a repair stays behind `SourceFailedError`.
- **What the bot run did not check**, by the bot's nature: deletions (a bot receives none), reply links (forwarding drops them), the history check, and a user account's stream. The record is `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md`.

## What must not be resolved by inference

- The meaning of a delete, and the verdict (N3), are unsettled by the owner. The hole is the honest mark until he rules; do not read it as an exit.
- The relay's environment lies under `/Users/Shared/sakshi-lab-telegram`; values are never printed or committed, and one process holds the session file at a time.

## Pointers

- Declared architecture: `.ai-factory/ARCHITECTURE.md`. Governing spec: `docs/workloads/telegram-signals.md`. Roadmap: `.ai-factory/roadmaps/trickster77777.md`. Specs and phase notes: `.ai-factory/specs/trickster77777/`.
- Rescue reports: `.ai-factory/rescue-reports/trickster77777/` (0007 for 6.12, 0008 for 7.4).
- Owner's words as passed: `/Users/Shared/lab-brief-05.md`, `/Users/Shared/lab-memory-move-05.md`, `/Users/Shared/lab-telegram-05.md` (outside the repository; quoted in the buffer's `## Rulings in force`).
- The project's chronicle: `.ai-factory/chronicle/sakshi-lab.md`.
