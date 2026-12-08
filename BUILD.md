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
