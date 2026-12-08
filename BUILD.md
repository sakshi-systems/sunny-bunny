# Build: Paperclip with Hermes agents (team mustAdont)

This branch is one implementation of the reference governing spec on testlab's `main`; `main` never receives it.

- **Started from:** seed `9669a6d` (testlab `main` `dbcec6d` without the heads' memory, handoffs and the lab's experiment phases), in a clean repository of its own.
- **Ran:** 2026-12-06 – 2026-12-07; MUS-2 closed with the acceptance record in `reference/telegram-signals/acceptance/`.
- **Orchestration:** Paperclip `paperclipai` 2026.1202.0, adapter `hermes-paperclip-adapter` 2026.1202.0 (`hermes_gateway`), Paperclip's own `paperclip` skill installed, no run time limit.
- **Agents:** Hermes Agent `a6d60eda2a` (2026-12-01), three profiles — Sauron assigns, Angmar implements, Khamul reviews; only Sauron assigns.
- **Model:** `glm-5.4` on Z.ai keys for all three; a quota watchdog paused at 90 % of the 5-hour and weekly windows.
- **Passed in by the board:** answers to Sauron's questions (acceptance, live smoke); the test bot's token through the Hermes profile environment.
