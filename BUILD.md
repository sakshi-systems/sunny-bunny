# Build: Paperclip with Hermes agents on Superpowers (team mustAdont 2)

This branch is one implementation of the reference governing spec on sunny-bunny's `main`. `main` never receives it. It is the second Paperclip build, made by the same three roles as `paperclip/build`. The agents' memory was reset, and they worked on Superpowers skills and Z.ai keys, «для чистоты эксперимента».

- **Started from:** sunny-bunny `main` `51b12c7`, in a clean repository of its own (`sakshi-systems/testlab-paperclip-2`), branch `paperclip/build`. The branch is kept here as `paperclip-superpowers/build`.
- **Ran:** 2026-12-09 05:26 UTC to 2026-12-10 17:21 UTC, when Sauron closed MUSA-1 at `17de307`.
- **Orchestration:** Paperclip `paperclipai` 2026.1202.0 with adapter `hermes-paperclip-adapter` 2026.1202.0 and no run time limit.
  - `hermes_local` until 2026-12-09 12:07 UTC.
  - `hermes_gateway` from then on, against a managed Hermes gateway on the same machine (`127.0.0.1:8645/p/<agent>`).
- **Agents:** Hermes Agent v1.0.0 (`2e0157dd93`), run as user `paperclip`, one profile each.
  - Sauron assigns, Angmar implements, Khamul reviews; only Sauron assigns.
  - The company's skills are Superpowers (brainstorming, test-driven development, writing and executing plans, requesting and receiving code review, verification before completion, and the rest of the set) plus Paperclip's own `paperclip` skill, synced by Paperclip.
  - The agents wrote Hermes skills of their own as they went (`skill_manage`).
- **Model:** `glm-5.4` on Z.ai keys.
  - Until 2026-12-10 ~12:20 UTC: Sauron and Khamul on `musafir-sub-8`, Angmar on `musafir-sub-15`.
  - From then on, on the owner's word: Sauron on `-15`, Angmar on `-8`.
  - A quota watchdog pauses an agent at 90 % of either window.
- **Passed in by the board:**
  - the owner's answers, verbatim (O29–O46 in `reference/telegram-signals/owner-answers.md` on `main`);
  - the test bot's token and channel id, through the Hermes profiles' environment, on 2026-12-10;
  - four postings into the test channel for the live smoke.

## Measured

### Time and interventions

- **Worked:** about 36 h wall clock, 2026-12-09 05:26 UTC to 2026-12-10 17:21 UTC.
  - Standing time was not measured as a sum.
  - The longest stall was the identity fault below, from about 07:47 to 12:07 UTC on 2026-12-09.
  - Owner's answers waited on him; the team built on meanwhile.
- **Interventions, by cause** (the platform's faults and their recovery are described in testlab's `docs/paperclip-on-the-stand.md`):
  - **The platform, under the setup's choice of `hermes_local`.** The shared auto-started Hermes gateway handed every agent the identity of the run that had started it, and reviewers' decisions were refused (422/403).
    - The board recorded the reviewer's decision verbatim, twice each on MUSA-2 and MUSA-3.
    - It unblocked MUSA-2 from a "Choose a reviewer" stop.
    - The adapter was switched to `hermes_gateway` on the owner's «2». The pause for the switch cancelled three runs.
  - **The platform: Hermes's own gates,** which ask a human that Paperclip never reaches.
    - The instruction-file guard refused CLAUDE.md edits. The board committed the rows (`865b34d`, `cb25c55`), then the guard was switched off on the owner's word.
    - Command approval held a command on MUSA-6. Approvals were switched off on his word, and the board answered «proceed» and unblocked MUSA-6.
  - **The platform: adapter failures.** Two of Khamul's runs failed with an adapter `ZodError` (08:03 and 09:07 UTC on 2026-12-09); both recovered on the next wake.
  - **Infrastructure.**
    - The host was rebooted at 09:14 UTC on 2026-12-09 for a resize. The board cancelled Khamul's dead run and woke him.
    - On 2026-12-10 at 06:19 UTC the daily unattended upgrade restarted the gateway (needrestart after libc). Paperclip continued the cut run by itself, with no intervention.
  - **A missing resource.**
    - The bot token was not given until 2026-12-10, the outside actor's omission. Phase 7 was accepted without the smoke, which ran at the end.
    - The smoke needed four postings: two sets of eight forwards, then two more sets with a plain copy of 9053, because the Bot API cannot edit a forward and delivers a bot no update for its own edit. The last of these was edited from the owner's account.
  - **Setup change mid-run.** The key swap of 2026-12-10 ~12:20 UTC was made during Angmar's smoke run, with no pause.
  - **The owner's questions.** 11 cards from all three agents: Sauron 5, Angmar 4 (the smoke's postings), Khamul 2. 23 questions were answered, against 8 cards and 6 answered questions in `paperclip/build`. That build had no live smoke, so the four posting cards have no counterpart there. The owner's own impression: «на суперпаверс в инбокс гораздо больше прилетает, чем на голом пэперклипе».
  - **Two readings settled by the team.** Two readings that the reviews raised after O46 were settled by Sauron himself, reading the owner's «или сам реши» wider than the five questions it answered.

### What it reports of itself

Sauron's closing comment on MUSA-1 (2026-12-10 17:21 UTC):
- **Gates:** pyright, ruff and 1400 tests pass at `17de307`.
- **Acceptance:** all 100 corpus cases pass, 88 field for field and 12 over a declared difference.
- **Live smoke:** run against «Mozart Analyst Test» on 2026-12-10. The evidence is in `docs/live-smoke.md`.
- **What it does not claim:**
  - the owner's verdict;
  - deletions observed live, since the Bot API cannot see them;
  - the MTProto relay (O28);
  - the readings it carries as uncertain.

### The code it left

Read from the branch at `17de307`, from the code only, never built or run. The numbers come from testlab's `scripts/measure-ref.sh`; the engine and the profile's reader were read whole.

| commits past `main` | `src` lines | largest file | functions / median length | over 50 / over 100 lines | longest |
|---|---|---|---|---|---|
| 87 | ~9.4k in 47 files | `domain/channel/engine.py` 1527 | 349 / 8 | 18 / 0 | `_position_fact` 92 |

Complexity: median 3, 52 functions over 10 and 18 over 20. The worst are `_retraction` 49, `_segment` 47 and `_entry_fill` 41. Duplication is 0.3 % of lines.

**Kind model.** Each fact is its own class in a union discriminated on `kind`. `DealEngine._apply_one` dispatches it through an `isinstance` chain with a typed `else`, so a new kind is a class and one branch, and the type checker should catch a missing branch.
- A position-style kind such as `StopSuppress` touches six source files: the fact, the re-export, the vocabulary, the engine, and the profile's `positions.py` and `profile.py`.
- A kind that carries levels also reaches `charts.needs_chart`, `charts.resolve` and the JSON output's role tables. Their defaults return silently.
- Entry-side kinds are dispatched by string family rather than by class.

**Heaps.**
- The engine is one class, `DealEngine`, of about 1350 lines and 59 methods. It holds the fold, the ledger, the results, tombstones, retraction replay and bulk scopes.
- The handler preamble, the unborn guard, take construction and stop resolution are copied across the handlers.
- The profile's reader is split across seven modules under `profiles/mozart/`. The largest class is `MozartProfile`, at 595 of `profile.py`'s 883 lines.

**Layout.** Domain, ports, adapters, the channel's profile and composition are apart, and only `app/composition.py` imports adapters. `tests/test_domain_boundaries.py` pins these edges. The channel's grammar lives in `profiles/mozart/`, but the hue reader for its chart screenshots sits in `adapters/ocr/chart.py`.

**Against `paperclip/build`.** The kind model is the same, dispatched by `isinstance` rather than `match`. The engine heap is the same size. The reader is split where build 1's is one 1455-line file. There are 87 commits against 28.

- **Caveat:** the builds do not cover the same scope. This one has the live smoke, the deletion rules and O29–O46, which build 1 never met. Neither the tests nor the behaviour were read.
