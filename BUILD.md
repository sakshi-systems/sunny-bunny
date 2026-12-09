# Build: Hermes (a foreign agent system on its own)

This branch is one implementation of the reference governing spec on testlab's `main`; `main` never receives it.

- **Started from:** testlab's frozen master of that day, on a branch of the testlab repository itself. In sunny-bunny its history is grafted onto the seed `9669a6d` and carries none of testlab's own level: the heads' memory and handoffs are removed from every commit, and the commits before the run are dropped. The original branch is kept in testlab as the tag `hermes-original`.
- **Ran:** 2026-11-29 – 2026-12-03, closed at the owner's word in `hermes/FINAL-REPORT.md`; run memory, plans and acceptance under `hermes/`.
- **Agents:** Hermes Agent on the `hermes4` deployment (`2f23ce707c`, 2026-11-12, the installation as found after the run) driving; Musafir (`hermes-musafir`) implementing several tasks.
- **Model:** `glm-5.2` on Z.ai keys, by the owner's word (2026-12-08); the run's journal names `zai/glm-5.2` for Musafir too.

## Measured

### Time and interventions

- **Worked:** 2026-11-29 – 2026-12-03.
- **Interventions:** those before this head's time are not recorded here; the run's own journal under `hermes/` holds them.

### The code it left

Read by skills 07 from the branch as of 2026-12-08, from the code only, never built or run.

| commits past `main` | `src` lines | largest file | functions / median length | over 50 / over 100 lines | longest |
|---|---|---|---|---|---|
| 167 | ~8.9k | `profiles/traders_team.py` 2110 | 228 / 13 | 20 / 6 | `_category_facts` 272, `ledger._action` 247, `run_relay` 219 |

Already heaps: the whole profile in one file of 2110 lines, a `FactKind` enum dispatched by `if/elif` inside one 247-line `_action`, functions over 200 lines.

- **Caveat:** the builds do not cover the same scope (Hermes has more transports; Paperclip has corrections and a ledger snapshot), and neither the tests nor the behaviour were read.
