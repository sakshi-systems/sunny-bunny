## Purpose

`sunny-bunny` is the clean assignment of a Telegram signal engine: the product's governing docs, architecture, roadmap, channel reference and starting scaffold, with nothing of how it is evaluated. `main` is the reference spec an agent system builds against; a build lives on a branch of its own from `main` and never lands on `main`. [README](README.md) tells what the repository is and how it grows.

## Status

The signal engine is built and composed end to end on the local path: the saved-export reader, the first channel's profile (text and chart evidence through in-process OCR), the temporal deal engine and the JSON output adapter are assembled by the composition root (`analyst.app.compose`), and `analyst run` prints the results over a saved export with a summary. The acceptance harness runs the composed pipeline over the export against the accepted corpus. Live Telegram receipt is a later phase. [Repository setup](README.md#repository-setup) covers installation, settings and the configured origin; [Running the engine](README.md#running-the-engine) the result CLI.

## Commands

From the repository root, use `uv sync` for setup, `uv run pyright` for strict type checking, `uv run ruff check .` for lint and import ordering, and `uv run pytest` for the test suite (the acceptance harness included), and `uv run analyst run --export DIR --summary` to run the engine over a saved export. Prerequisites and the setup procedure live in [Repository setup](README.md#repository-setup).

## Stack

The product scaffold follows the Analyst's Python conventions, with Pydantic environment settings, uv, strict Pyright, Ruff and pytest declared in [pyproject.toml](pyproject.toml). The [Telegram signal workload](docs/workloads/telegram-signals.md#product-boundary) inherits the relevant Analyst conventions.

## Architecture

[Architecture](.ai-factory/ARCHITECTURE.md) defines the product signal engine's variation, composition and module boundaries, and the later adapter that lies outside it.

## Documentation

| Doc | What it covers |
|-----|----------------|
| [Telegram signals](docs/workloads/telegram-signals.md) | Product boundary, first-channel chart grammar, source observations, contract readiness, corpus and the later adapter |
| [Telegram signals contract](docs/workloads/telegram-signals-contract.md) | Source observations, interpreted facts, temporal ledger rules, the broker-shaped result, readiness marks, no-signal and uncertainty, and the rulings index |
| [Acceptance corpus](reference/telegram-signals/expectations/README.md) | The accepted expected results — each marked read or derived — or explicit uncertainty for a bounded set of channel messages, the cases that pin the delete semantics, and the readings re-derived under the rulings of 2026-12-09 |
| [Architecture](.ai-factory/ARCHITECTURE.md) | Variation axes, composition root, dependency rules and the module template |
| [Product roadmap](.ai-factory/roadmaps/trickster77777.md) | The phases from input facts to accepted product behavior |
| [Rules](.ai-factory/RULES.md) | Project-specific counter-default rules, none established |
| [Channel reference](reference/telegram-signals/owner-answers.md) | The owner's answers beside the saved channel export |
