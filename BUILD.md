# Build: Paperclip with Hermes agents (team mustAdont)

This branch is one implementation of the reference governing spec on testlab's `main`; `main` never receives it.

- **Started from:** seed `9669a6d` (testlab `main` `dbcec6d` without the heads' memory, handoffs and the lab's experiment phases), in a clean repository of its own.
- **Ran:** 2026-12-06 – 2026-12-07; MUS-2 closed with the acceptance record in `reference/telegram-signals/acceptance/`.
- **Orchestration:** Paperclip `paperclipai` 2026.1202.0, adapter `hermes-paperclip-adapter` 2026.1202.0 (`hermes_gateway`), Paperclip's own `paperclip` skill installed, no run time limit.
- **Agents:** Hermes Agent `a6d60eda2a` (2026-12-01), three profiles — Sauron assigns, Angmar implements, Khamul reviews; only Sauron assigns.
- **Model:** `glm-5.4` on Z.ai keys for all three; a quota watchdog paused at 90 % of the 5-hour and weekly windows.
- **Passed in by the board:** answers to Sauron's questions (acceptance, live smoke); the test bot's token through the Hermes profile environment.

## Measured

### Time and interventions

- **Worked:** 2026-12-06 ~14:00 – 2026-12-07 13:39 UTC, of which ~9 h stood still.
- **Interventions, by cause:**
  - setup: a 30-minute run limit set by the lab left an execution blocker, cleared by a board attestation;
  - infrastructure: Angmar's full test suite exhausted max-hermes's memory, the gateway died and Paperclip kept the dead run, which took three releases in three systems;
  - infrastructure: an orphaned reviewer run was stopped on Hermes;
  - missing resource: the bot token had to reach Hermes agents through their profile environment;
  - owner's question: Sauron's board questions on acceptance and the live smoke.

### The code it left

Read by skills 07 from the branch as of 2026-12-08, from the code only, never built or run.

| commits past `main` | `src` lines | largest file | functions / median length | over 50 / over 100 lines | longest |
|---|---|---|---|---|---|
| 28 | ~8.0k | `domain/channel/engine.py` 1556 | 373 / 7 | 11 / 1 | `_exit_fact` 129 |

Best kind model: each fact is its own class, dispatched by `match fact: case EntryAnnounced(): …`, so a new kind is a class and one branch and the type checker holds it. Two heaps: the engine is one class of 1556 lines, and the profile's `reading.py` (inside `adapters/telegram/profile/`) is 1455.

- **Caveat:** the builds do not cover the same scope (Hermes has more transports; Paperclip has corrections and a ledger snapshot), and neither the tests nor the behaviour were read.
