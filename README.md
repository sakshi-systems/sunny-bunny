# Testlab

> Repeatable product experiments for Sakshi's planning skills and orchestrator.

Testlab compares planning from the same reference prompt, execution from the same prepared roadmap, and their combinations. Independent expected outcomes establish whether the resulting product works.

## Status

This repository contains a runnable typed Python product scaffold with environment configuration and development gates, the saved-export reader and the source-independent temporal deal engine over interpreted facts, alongside the workload documentation and roadmap. The channel profile that reads text and charts, the result output adapter and CLI, and the experiment controller are not implemented; no benchmark has run.

The first workload develops real Telegram text/image extraction into broker-compatible signals from captured inputs. Its source corpus is the saved channel export in [reference/telegram-signals/ChatExport_2026-11-02_sample/](reference/telegram-signals/ChatExport_2026-11-02_sample/), and the owner's answers to the questions an earlier run put to him are in [reference/telegram-signals/owner-answers.md](reference/telegram-signals/owner-answers.md); they are not a complete set of expected results.

## Repository setup

The repository's `origin` is [mind-systems/testlab](https://github.com/mind-systems/testlab.git).

Install Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, install the package and its development tools:

```sh
uv sync
```

Run the project gates from the same directory:

```sh
uv run pyright
uv run ruff check .
uv run pytest
```

These commands check strict typing, lint and import ordering, and the settings, observation, export-reader, composition, CLI, deal-engine rule and representative-case tests. Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, and `ANALYST_CHANNEL_ID` supplies an optional signed integer. Telegram requires a channel ID; export does not. Invalid values fail validation. Constructing settings requires no credentials, network access or database.

The `analyst observations --export <dir>` console script reads a saved Telegram export through the source port and prints one JSON object per observation, in the export's order and original time zone; `--from`/`--to` restrict the message id range inclusively, `--limit N` caps the output and `--json` prints one array. It exits 2 on a usage error and 1 on an unreadable export. Selecting `telegram` fails with a not-yet-available error until the live adapter exists.

The passing scaffold supplies the future reusable code starting state. A frozen baseline commit and accepted benchmark result remain unrecorded; [baseline preparation](.ai-factory/ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) governs freezing that state. The canonical corpus and the owner's answers are recorded under [reference/telegram-signals/](reference/telegram-signals/).

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index, and [.ai-factory/ROADMAP.md](.ai-factory/ROADMAP.md) for the planning sequence.
