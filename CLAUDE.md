## Purpose

`testlab` is Sakshi's repeatable experiment environment for comparing authoring skills and orchestrator execution against independently defined product expectations. Its goals and boundaries live in [Purpose](docs/purpose.md).

## Status

The typed Python scaffold has environment configuration, runnable development gates, the saved-export reader and the source-independent temporal deal engine over interpreted facts (facts, ledger, engine and broker-shaped results under `src/analyst/domain/`). The channel profile that reads text and charts, the result output adapter and CLI, and the experiment controller remain unbuilt. [Repository setup](README.md#repository-setup) covers installation, settings, the configured origin and reference-preparation status.

## Commands

From the repository root, use `uv sync` for setup, `uv run pyright` for strict type checking, `uv run ruff check .` for lint and import ordering, and `uv run pytest` for the settings, observation, export-reader, composition, CLI, engine-rule and representative-case tests. Prerequisites and the setup procedure live in [Repository setup](README.md#repository-setup).

## Stack

The product scaffold follows the Analyst's Python conventions, with Pydantic environment settings, uv, strict Pyright, Ruff and pytest declared in [pyproject.toml](pyproject.toml). The initial [Telegram signal workload](docs/workloads/telegram-signals.md#product-boundary) inherits the relevant Analyst conventions; the experiment controller's implementation language and tooling remain undecided.

## Architecture

[Architecture](.ai-factory/ARCHITECTURE.md) defines the product signal engine's variation, composition and module boundaries, and its boundary with Testlab experiments.

## Documentation

| Doc | What it covers |
|-----|----------------|
| [Purpose](docs/purpose.md) | Goals, scope and the first product workload |
| [Experiments](docs/experiments.md) | Reference inputs, independent expectations, provenance and comparisons |
| [Telegram signals](docs/workloads/telegram-signals.md) | Workload authorities, source observations and preparation dependencies |
