# Build: Sakshi (our skills and orchestrator)

This branch is one implementation of the reference governing spec on testlab's `main`; `main` never receives it.

- **Started from:** seed `9669a6d` (testlab `main` `dbcec6d` without the heads' memory, handoffs and the lab's experiment phases), in a clean repository of its own.
- **Ran:** 2026-12-06 – 2026-12-08, roadmap Phases 1–8, in auto mode («автоматический режим. пусть ответы ищут в том, что я уже отвечал.»).
- **Skills:** `sakshi-systems/skills` `6b988ec6` (`v0.10.0-28-g6b988ec6`, between v0.10.0 and v0.11.0), frozen for the run.
- **Orchestrator:** `sakshi-systems/orchestrator` `d751a9e` (`v0.17.0-7-gd751a9e`, package 0.5.0), frozen for the run; scenario mode `orchestrator run implement`.
- **Runtime:** Claude Code 2.1.337, a separate macOS user `sakshi-lab`.
- **Heads:** builder and razor Opus medium; navigator and architect Fable medium.
- **Orchestrator roles:** planner Opus medium, plan reviewer Opus high, implementer Sonnet high, code reviewer Opus high.
- **Setup as it was:** the six `~/.claude/settings.json` surfaces of the skills' Setup (four hooks, two keys) were not installed for this user — no compact hook, `idleCompaction` unset.
- **Passed in mid-run, in the owner's words:** silence is never an answer (an objection or «no objection»); rescue reports and the chronicle live in the project (from skills at that time, only those two rules); live receipt ran on a test bot in a test channel instead of the owner's account.

## Measured

### Time and interventions

- **Worked:** 2026-12-06 ~19:50 – 2026-12-08 17:50 (+06), minus the owner's stop 2026-12-07 ~15:05 – 2026-12-08 ~10:40.
- **Interventions, by cause:**
  - agents: the navigator kept silent on a "reply only on objection" call and was pinged with the owner's rule;
  - owner: the run was stopped and resumed by the owner;
  - setup: rescue reports and the chronicle were moved into the project by the owner's word;
  - missing resource: the live test needed a bot session and posts supplied from outside;
  - outside actor: the builder waited ~1 h 20 min on the outside actor for the second live round.

### The code it left

Read by skills 07 from the branch as of 2026-12-08, from the code only, never built or run.

| commits past `main` | `src` lines | largest file | functions / median length | over 50 / over 100 lines | longest |
|---|---|---|---|---|---|
| 102 | ~5.3k | `domain/channel/engine.py` 738 | 275 / 7 | 8 / 1 | `relay.observations` 116 |

Cleanest layout: `domain`, `ports`, `adapters` (telegram, ocr, cli, output), `profiles/traders_team` with the channel's wordings as tables of rows, `app/composition`. Weakest kind model: in `engine.py` an action is a string dispatched by a chain of ten `if action_class == "…"` beside a separate `HANDLED_CLASSES` list, so a new kind changes three places; `Result(...)` is built by hand about ten times with twelve fields; the level-role check is copied seven times; uncertainty texts are duplicated; `NotImplementedError` stands for a contract violation. The engine is the first heap in the making.

### How the heads held the skills

Read from the four heads' transcripts and their hands' by testlab's `scripts/skill-loads.py`, against the branch's commits, as testlab's "Measuring a build" has it. Times are UTC. A skill counts as present at a step when it was loaded in full at or before the step with no compact between.

**Compacts and the heads' start.** Every compact was automatic, near 370k tokens, since the role had no `autoCompactWindow`, and no snapshot was written before any of them. With no compact hook installed, a head's start ran again after a compact only if the head ran it itself:

| Head | Compacts | Start run again after a compact |
|---|---|---|
| builder | 6 (12-06 20:27, 23:23; 12-07 05:07; 12-08 03:24, 07:07, 10:28) | never: from 12-06 20:27 to the end it worked without `architect-editor-engine`, `architect-runtime-claude` and `architect-role-builder` |
| razor | 2 (12-06 23:22; 12-08 05:40) | never: without its role skill from 12-06 23:22 |
| navigator | 2 (12-07 01:05; 12-08 08:43) | both times |
| architect | 3 (12-07 01:48; 12-08 05:40, 10:23) | the first two; not after 12-08 10:23 |

**The builder's hand.** It raised 26 hands over the run instead of keeping one; several compacted automatically in the middle of their round.

**The builder's steps:**

| Step | Skill | Came |
|---|---|---|
| Phase 1 outline (12-06 19:52) | `roadmap-outline` | a hand read it in full, then compacted before the commit; the head read it only in parts |
| Phase 1, 2 docs | `aif-docs` | yes, the head |
| Phase 3, 4, 5, 6, 7 docs | `aif-docs` | no: unloaded by the compact at 12-06 20:27, never loaded again |
| Phase 2, 3, 5, 7, 8 decomposition | `roadmap-decompose` | yes, a hand; Phase 6 the head |
| Phase 1 decomposition | `roadmap-decompose` | no: the head read it in parts only |
| Phase 4 decomposition (12-07 00:09) | `roadmap-decompose` | a hand read it in full and compacted seven minutes before the commit |
| 8.3 re-decomposition | `roadmap-decompose` | no |
| Phase 3, 4, 5, 7 deepening | `roadmap-outline-deep` | yes, a hand; Phase 7 the head too |
| Phase 6 deepening (12-07 08:51) | `roadmap-outline-deep` | no: a hand read it in parts only |
| Phase 8 outline (12-08 09:00) | `roadmap-outline` | no |
| Rescues 3.6, 4.4, 4.9, 6.12 | `task-rescue` | yes, the head |
| Rescues 5.8, 5.10, 7.4 | `task-rescue` | no: unloaded by the compacts of 12-07 05:07 and 12-08 07:07 |
| Every phase closure (2, 3 twice, 4, 5, 6, 7) and the pipeline's close | `orchestrator-artifacts` | never loaded in the run: the deferred observations were disposed of without their grammar |
| Commits after 12-06 20:27 | `committing` | no: loaded once at 19:15, unloaded by the next compact |

The skeleton pass, `roadmap-decompose-skeleton`, was read in parts once, by a hand at Phase 4. The pull request and release markers were placed while the builder's role skill, which holds them, was unloaded.

- **Caveat:** the builds do not cover the same scope (Hermes has more transports; Paperclip has corrections and a ledger snapshot), and neither the tests nor the behaviour were read.
