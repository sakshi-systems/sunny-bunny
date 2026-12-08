# Testlab

> Repeatable product experiments for Sakshi's planning skills and orchestrator.

Testlab compares planning from the same reference prompt, execution from the same prepared roadmap, and their combinations. Independent expected outcomes establish whether the resulting product works.

## Status

This repository contains a runnable typed Python product scaffold with environment configuration and development gates, alongside the workload documentation and roadmap. The signal engine and experiment controller are not implemented; no benchmark has run.

The first workload develops real Telegram text/image extraction into broker-compatible signals from captured inputs. Its source corpus is the saved channel export in [reference/telegram-signals/ChatExport_2026-11-02_sample/](reference/telegram-signals/ChatExport_2026-11-02_sample/), and the owner's answers to the questions an earlier run put to him are in [reference/telegram-signals/owner-answers.md](reference/telegram-signals/owner-answers.md); they are not a complete set of expected results.

## Repository setup

The repository's `origin` is [mind-systems/testlab](https://github.com/mind-systems/testlab.git).

Install Python 3.12 to 3.14 and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, install the package and its development tools:

```sh
uv sync
```

Run the project gates from the same directory:

```sh
uv run pyright
uv run ruff check .
uv run pytest
```

These commands check strict typing, lint and import ordering, and the settings regression cases. Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, and `ANALYST_CHANNEL_ID` supplies an optional signed integer. Telegram requires a channel ID; export does not. Invalid values fail validation. Constructing settings requires no credentials, network access or database. The live relay's settings, its Telegram API credentials, the path of its stored session and the media root its photos land in, are a second settings class that composition builds only when the telegram source runs. `ANALYST_TELEGRAM_API_ID` and `ANALYST_TELEGRAM_API_HASH` hold the Telegram API credentials, `ANALYST_TELEGRAM_SESSION` holds the stored session's path without the `.session` suffix, and `ANALYST_TELEGRAM_MEDIA_ROOT` holds the one directory live photos land in. In telegram mode `ANALYST_CHANNEL_ID` is the channel's marked `-100…` form: the form Telegram clients show, which the library takes as given. The session file lies outside the repository, and no credential is a repository file. `analyst-signals` takes a saved-export path in export mode and no path in telegram mode, and refuses a path and a mode that disagree. `analyst-live-check <export path>` is the owner's step that compares live receipt with the export. It requires `ANALYST_CHANNEL_ID` and the four `ANALYST_TELEGRAM_` variables (`API_ID`, `API_HASH`, `SESSION`, `MEDIA_ROOT`), and when the session holds no authorization it logs in at the terminal, asking for the phone, the code and the password. Whoever holds the session file it writes holds that Telegram account, which is why the file lies outside the repository. [Observations](docs/workloads/telegram-signals.md#observations) (Checking live receipt) states what it prints.

The passing scaffold supplies the future reusable code starting state. A frozen baseline commit and accepted benchmark result remain unrecorded; [baseline preparation](.ai-factory/ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) governs freezing that state. The canonical corpus and the owner's answers are recorded under [reference/telegram-signals/](reference/telegram-signals/).

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index, and [.ai-factory/ROADMAP.md](.ai-factory/ROADMAP.md) for the planning sequence.
