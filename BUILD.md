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

- **Caveat:** the builds do not cover the same scope (Hermes has more transports; Paperclip has corrections and a ledger snapshot), and neither the tests nor the behaviour were read.
